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
    
    logger.info(f"Starting transmission: {TOTAL_PACKETS} packets, timeout={TIMEOUT*1000}ms")
    
    while base <= TOTAL_PACKETS:
        # 发送窗口内未确认的包
        while next_seq < base + WINDOW_SIZE and next_seq <= TOTAL_PACKETS:
            if not acked[next_seq]:
                pkt = pack_header(DATA, next_seq, WINDOW, get_timestamp(),
                                  len(data_list[next_seq - 1]['data']), 0)
                pkt += data_list[next_seq - 1]['data']
                sock.sendto(pkt, addr)
                sent_count += 1
                seg = data_list[next_seq - 1]
                logger.info(f"[DATA] Sent seq={next_seq} (bytes {seg['start']}-{seg['end']})")
            next_seq += 1
        
        # 接收ACK
        try:
            data, _ = sock.recvfrom(1024)
            h = unpack_header(data)
            if h and h['type'] == ACK:
                ack = h['ciel_len']
                logger.info(f"[ACK] Received ack={ack}")
                
                if ack > base:
                    for i in range(base, ack):
                        if not acked[i]:
                            acked[i] = True
                            seg = data_list[i - 1]
                            logger.info(f"[CONFIRM] Packet {i} (bytes {seg['start']}-{seg['end']}) confirmed")
                    base = ack
                    logger.info(f"[WINDOW] Base moved to {base}")
        except socket.timeout:
            logger.warning(f"[TIMEOUT] No response for {TIMEOUT*1000}ms, retransmitting base={base}")
            retrans_count += 1
            next_seq = base
    
    logger.info(f"Transmission complete: sent={sent_count}, retrans={retrans_count}")
    return sent_count, retrans_count, acked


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
    sent_count, retrans_count, acked = send_data(sock, addr, data_list)
    
    # 四次挥手
    four_way_handshake(sock, addr)
    
    # 统计
    confirmed = sum(1 for i in range(1, TOTAL_PACKETS + 1) if acked[i])
    logger.info("=" * 50)
    logger.info("Statistics")
    logger.info("=" * 50)
    logger.info(f"Total sent packets: {sent_count}")
    logger.info(f"Retransmissions: {retrans_count}")
    logger.info(f"Confirmed packets: {confirmed}/{TOTAL_PACKETS}")
    if sent_count > 0:
        loss_rate = (1 - confirmed / sent_count) * 100
        logger.info(f"Packet loss rate: {loss_rate:.2f}%")
    logger.info("=" * 50)
    
    sock.close()
    logger.info("Client closed")


if __name__ == '__main__':
    main()