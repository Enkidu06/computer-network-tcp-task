#!/usr/bin/env python3
import socket
import random
import time
import struct

PORT = 8890
LOSS_RATE = 20  # 只对DATA包生效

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
    return {
        'magic': h[0], 'type': h[1], 'seq': h[2],
        'student_id': h[4], 'enki_len': h[8], 'ciel_len': h[9]
    }


sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('0.0.0.0', PORT))
print(f"Server on {PORT}, Data Loss={LOSS_RATE}%")
print(f"StudentID: {STUDENT_ID}\n")

expected = 1

while True:
    data, addr = sock.recvfrom(2048)

    if len(data) < 18:
        print(f"Too short: {len(data)}B")
        continue

    h = unpack_header(data)
    if not h:
        print("Unpack failed")
        continue

    if h['magic'] != MAGIC:
        print(f"Bad magic: {h['magic']}")
        continue

    sid_check = h['student_id'] ^ 0x5A3C
    if not (0 <= sid_check <= 9999):
        print(f"Bad StudentID: {h['student_id']} -> {sid_check}")
        continue

    msg_type = h['type']
    seq = h['seq']

    # 只对DATA包丢包，SYN和FIN不丢
    if msg_type == DATA and random.randint(1, 100) <= LOSS_RATE:
        print(f"DROP DATA seq={seq}")
        continue

    if msg_type == SYN:
        print(f"SYN from {addr}, seq={seq}")
        resp = pack_header(SYN_ACK, 0, WINDOW, get_timestamp(), 0, 0)
        sock.sendto(resp, addr)
        print(f"SYN-ACK sent")

    elif msg_type == DATA:
        print(f"DATA seq={seq}, expected={expected}")
        if seq == expected:
            expected += 1
        resp = pack_header(ACK, 0, WINDOW, get_timestamp(), 0, expected)
        sock.sendto(resp, addr)
        print(f"ACK {expected}")

    elif msg_type == FIN:
        print(f"FIN from {addr}")
        resp = pack_header(FIN, 0, 0, get_timestamp(), 0, 0)
        sock.sendto(resp, addr)
        print("FIN-ACK sent")