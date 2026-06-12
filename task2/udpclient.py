#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UDP Reliable Client - Task2
学号：241002510  姓名：刘新晨
"""

import socket
import time
import random
import sys
import struct
import logging
import pandas as pd
from datetime import datetime

# ==================== 配置 ====================
TIMEOUT = 0.3
TOTAL_PACKETS = 30
WINDOW_SIZE = 5

# 协议常量
MAGIC = 0x06
STUDENT_ID = 21490
SYN = 1
SYN_ACK = 2
DATA = 3
ACK = 4
FIN = 5
WINDOW = 400

# ==================== 日志配置 ====================
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler('run_log.txt', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def get_timestamp():
    return int((time.time() * 1000) % 4294967296)


def pack_header(typ, seq, win, ts, dlen, ack):
    """打包18字节协议首部"""
    return struct.pack('!BBBB H H H I H H',
        MAGIC, typ, seq, 0,
        STUDENT_ID, win, 0, ts,
        dlen, ack)


def unpack_header(data):
    if len(data) < 18:
        return None
    h = struct.unpack('!BBBB H H H I H H', data[:18])
    return {'type': h[1], 'ciel_len': h[9]}


def unpack_ack_with_time(data):
    """解包带服务器时间的ACK（22字节）"""
    if len(data) < 22:
        return None, None
    h = struct.unpack('!BBBB H H H I H H', data[:18])
    server_time = struct.unpack('!I', data[18:22])[0]
    return {'type': h[1], 'ciel_len': h[9]}, server_time


def generate_data():
    """生成测试数据"""
    txt = "Hello Ciel! This is Enki's UDP reliable transmission test. " * 20
    data_list = []
    pos = 1
    for i in range(1, TOTAL_PACKETS + 1):
        size = random.randint(40, 80)
        d = txt[pos - 1:pos - 1 + size].encode()
        if len(d) < size:
            d += b'.' * (size - len(d))
        end = pos + len(d) - 1
        data_list.append({'seq': i, 'start': pos, 'end': end, 'data': d})
        pos = end + 1
    return data_list


def three_way_handshake(sock, addr):
    """三次握手"""
    logger.info("[SYN] Sent")
    sock.sendto(pack_header(SYN, 1, WINDOW, get_timestamp(), 0, 0), addr)
    
    try:
        data, _ = sock.recvfrom(1024)
        h = unpack_header(data)
        if h and h['type'] == SYN_ACK:
            logger.info("[SYN-ACK] Received")
            logger.info("[Handshake] Success")
            return True
    except socket.timeout:
        logger.error("[Handshake] Timeout")
    except Exception as e:
        logger.error(f"[Handshake] Error: {e}")
    return False


def send_data(sock, addr, data_list):
    """发送数据（GBN协议）"""
    base = 1
    next_seq = 1
    sent_count = 0
    retrans_count = 0
    acked = [False] * (TOTAL_PACKETS + 2)
    
    # RTT记录
    rtt_list = []
    send_time = {}
    
    logger.info(f"Starting transmission: {TOTAL_PACKETS} packets, timeout={TIMEOUT*1000}ms")
    
    while base <= TOTAL_PACKETS:
        # 发送窗口内未确认的包
        while next_seq < base + WINDOW_SIZE and next_seq <= TOTAL_PACKETS:
            if not acked[next_seq]:
                send_ts = time.time() * 1000
                send_time[next_seq] = send_ts
                pkt = pack_header(DATA, next_seq, WINDOW, get_timestamp(),
                                  len(data_list[next_seq - 1]['data']), 0)
                pkt += data_list[next_seq - 1]['data']
                sock.sendto(pkt, addr)
                sent_count += 1
                seg = data_list[next_seq - 1]
                print(f"第{next_seq}个（第{seg['start']}~{seg['end']}字节）client端已经发送")
                logger.info(f"[DATA] Sent seq={next_seq} (bytes {seg['start']}-{seg['end']})")
            next_seq += 1
        
        # 接收ACK
        try:
            data, _ = sock.recvfrom(1024)
            h, server_time = unpack_ack_with_time(data)
            if h and h['type'] == ACK:
                ack = h['ciel_len']
                recv_ts = time.time() * 1000
                
                # 格式化服务器时间
                server_time_str = datetime.fromtimestamp(server_time).strftime('%H:%M:%S') if server_time else "N/A"
                print(f"收到ACK {ack}, server时间={server_time_str}")
                logger.info(f"[ACK] Received ack={ack}, server_time={server_time_str}")
                
                if ack > base:
                    for i in range(base, ack):
                        if not acked[i]:
                            acked[i] = True
                            if i in send_time:
                                rtt = recv_ts - send_time[i]
                                rtt_list.append(rtt)
                                seg = data_list[i - 1]
                                print(f"第{i}个（第{seg['start']}~{seg['end']}字节）server端已经收到，RTT={rtt:.2f}ms")
                                logger.info(f"[RTT] seq={i}, rtt={rtt:.2f}ms")
                    base = ack
                    logger.info(f"[WINDOW] Base moved to {base}")
        except socket.timeout:
            print(f"[超时] {TIMEOUT*1000}ms内没有收到响应，重传第{base}个及之后的数据包")
            logger.warning(f"[TIMEOUT] No response for {TIMEOUT*1000}ms, retransmitting base={base}")
            retrans_count += 1
            next_seq = base
    
    logger.info(f"Transmission complete: sent={sent_count}, retrans={retrans_count}")
    return sent_count, retrans_count, acked, rtt_list


def four_way_handshake(sock, addr):
    """四次挥手"""
    logger.info("[FIN] Sent")
    sock.sendto(pack_header(FIN, TOTAL_PACKETS + 1, 0, get_timestamp(), 0, 0), addr)
    
    try:
        data, _ = sock.recvfrom(1024)
        h = unpack_header(data)
        if h and h['type'] == FIN:
            logger.info("[FIN-ACK] Received")
            logger.info("[Handshake] Connection closed")
            return True
    except socket.timeout:
        logger.warning("[FIN] Timeout")
    return False


def print_statistics(sent_count, retrans_count, acked, rtt_list):
    """打印统计信息（使用pandas）"""
    confirmed = sum(1 for i in range(1, TOTAL_PACKETS + 1) if acked[i])
    
    # 丢包率 = 30 ÷ 实际发送包数 × 100%
    if sent_count > 0:
        loss_rate = (TOTAL_PACKETS / sent_count) * 100
    else:
        loss_rate = 0
    
    print("\n" + "=" * 50)
    print("汇总统计")
    print("=" * 50)
    print(f"总发送包数（含重传）: {sent_count}")
    print(f"重传次数: {retrans_count}")
    print(f"成功确认包数: {confirmed}/{TOTAL_PACKETS}")
    print(f"丢包率: {loss_rate:.2f}%")
    
    if rtt_list:
        df = pd.DataFrame(rtt_list, columns=['RTT_ms'])
        print(f"\nRTT 统计 (ms):")
        print(f"  最小RTT: {df['RTT_ms'].min():.2f} ms")
        print(f"  最大RTT: {df['RTT_ms'].max():.2f} ms")
        print(f"  平均RTT: {df['RTT_ms'].mean():.2f} ms")
        print(f"  标准差: {df['RTT_ms'].std():.2f} ms")
    else:
        print("\nRTT 统计: 无数据")
    
    print("=" * 50)


def main():
    if len(sys.argv) != 3:
        print("Usage: python udpclient.py <server_ip> <server_port>")
        print("Example: python udpclient.py 127.0.0.1 8890")
        sys.exit(1)
    
    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])
    addr = (server_ip, server_port)
    
    logger.info("=" * 50)
    logger.info("UDP Reliable Client - Task2")
    logger.info("=" * 50)
    logger.info(f"Student ID: {STUDENT_ID}")
    logger.info(f"Server: {addr}")
    logger.info(f"Total packets: {TOTAL_PACKETS}")
    logger.info("=" * 50)
    
    # 创建socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(TIMEOUT)
    
    # 生成数据
    data_list = generate_data()
    logger.info(f"Generated {len(data_list)} data packets")
    
    # 三次握手
    if not three_way_handshake(sock, addr):
        logger.error("Connection failed!")
        sock.close()
        return
    
    # 发送数据
    sent_count, retrans_count, acked, rtt_list = send_data(sock, addr, data_list)
    
    # 四次挥手
    four_way_handshake(sock, addr)
    
    # 打印统计
    print_statistics(sent_count, retrans_count, acked, rtt_list)
    
    sock.close()
    logger.info("Client closed")


if __name__ == '__main__':
    main()