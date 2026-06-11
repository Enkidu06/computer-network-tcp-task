#!/usr/bin/env python3
import socket
import time
import random
import sys
import struct

TIMEOUT = 0.3
TOTAL = 30
WIN = 5

MAGIC = 0x06
STUDENT_ID = 21490
SYN = 1
SYN_ACK = 2
DATA = 3
ACK = 4
FIN = 5
WINDOW = 400


def get_timestamp():
    return int((time.time() * 1000) % 4294967296)


def pack_header(typ, seq, win, ts, dlen, ack):
    return struct.pack('!BBBB H H H I H H',
        MAGIC, typ, seq, 0,
        STUDENT_ID, win, 0, ts,
        dlen, ack)


def unpack_header(data):
    if len(data) < 18:
        return None
    h = struct.unpack('!BBBB H H H I H H', data[:18])
    return {'type': h[1], 'ciel_len': h[9]}


c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
c.settimeout(TIMEOUT)
addr = (sys.argv[1], int(sys.argv[2]))

txt = "Hello Ciel! Enki UDP test. " * 20
data_list = []
pos = 1
for i in range(1, TOTAL + 1):
    size = random.randint(40, 80)
    d = txt[pos - 1:pos - 1 + size].encode()
    if len(d) < size:
        d += b'.' * (size - len(d))
    end = pos + len(d) - 1
    data_list.append({'seq': i, 'start': pos, 'end': end, 'data': d})
    pos = end + 1

print(f"Ready to send {TOTAL} packets")
print(f"StudentID: {STUDENT_ID}\n")

# 三次握手
print("[三次握手]")
c.sendto(pack_header(SYN, 1, WINDOW, get_timestamp(), 0, 0), addr)
print("SYN sent")
try:
    data, server_addr = c.recvfrom(1024)  # 改用 recvfrom
    h = unpack_header(data)
    if h and h['type'] == SYN_ACK:
        print("[握手成功]\n")
    else:
        print("[握手失败]")
        exit()
except socket.timeout:
    print("[握手超时]")
    exit()
except Exception as e:
    print(f"[错误] {e}")
    exit()

# 发送数据
base = 1
next_seq = 1
sent_count = 0
retrans = 0
acked = [False] * (TOTAL + 2)

print("[数据传输]")

while base <= TOTAL:
    while next_seq < base + WIN and next_seq <= TOTAL:
        if not acked[next_seq]:
            pkt = pack_header(DATA, next_seq, WINDOW, get_timestamp(),
                              len(data_list[next_seq - 1]['data']), 0)
            pkt += data_list[next_seq - 1]['data']
            c.sendto(pkt, addr)
            sent_count += 1
            print(f"[发] {next_seq}")
        next_seq += 1

    try:
        data, _ = c.recvfrom(1024)
        h = unpack_header(data)
        if h and h['type'] == ACK:
            ack = h['ciel_len']
            print(f"[ACK] {ack}")
            if ack > base:
                for i in range(base, ack):
                    if not acked[i]:
                        acked[i] = True
                        print(f"[确认] {i}")
                base = ack
                print(f"[窗口] base={base}")
    except socket.timeout:
        print(f"[超时] 重传 base={base}")
        retrans += 1
        next_seq = base

print("\n[发送完成]")

# 四次挥手
print("[四次挥手]")
c.sendto(pack_header(FIN, TOTAL + 1, 0, get_timestamp(), 0, 0), addr)
try:
    data, _ = c.recvfrom(1024)
    h = unpack_header(data)
    if h and h['type'] == FIN:
        print("[挥手完成]")
except:
    pass

print("\n" + "=" * 40)
print(f"总发送: {sent_count}")
print(f"重传: {retrans}")
print(f"确认: {sum(acked)}/{TOTAL}")
print(f"StudentID: {STUDENT_ID}")
print("=" * 40)

c.close()