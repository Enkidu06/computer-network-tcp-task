#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UDP Reliable Server - Task2
学号：241002510  姓名：刘新晨
"""

import socket
import random
import time
import struct
import logging
from datetime import datetime

# ==================== 配置 ====================
PORT = 8890
LOSS_RATE = 20  # 只对DATA包丢包

# 协议常量
MAGIC = 0x06
STUDENT_ID = 21490  # 2510 XOR 0x5A3C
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


def get_server_time():
    """获取服务器当前时间戳（秒）"""
    return int(time.time())


def pack_header(typ, seq, win, ts, dlen, ack):
    """打包18字节协议首部"""
    return struct.pack('!BBBB H H H I H H',
        MAGIC, typ, seq, 0,
        STUDENT_ID, win, 0, ts,
        dlen, ack)


def pack_ack_with_time(typ, seq, win, ts, dlen, ack, server_time):
    """打包带服务器时间的ACK报文（22字节）"""
    header = struct.pack('!BBBB H H H I H H',
        MAGIC, typ, seq, 0,
        STUDENT_ID, win, 0, ts,
        dlen, ack)
    header += struct.pack('!I', server_time)
    return header


def unpack_header(data):
    """解包18字节协议首部"""
    if len(data) < 18:
        return None
    h = struct.unpack('!BBBB H H H I H H', data[:18])
    return {
        'magic': h[0], 'type': h[1], 'seq': h[2],
        'student_id': h[4], 'enki_len': h[8], 'ciel_len': h[9]
    }


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('0.0.0.0', PORT))
    logger.info(f"UDP Server started on port {PORT}")
    logger.info(f"StudentID: {STUDENT_ID}, Data Loss Rate: {LOSS_RATE}%")
    
    expected = 1
    
    while True:
        try:
            data, addr = sock.recvfrom(2048)
            
            if len(data) < 18:
                logger.warning(f"Packet too short: {len(data)}B from {addr}")
                continue
            
            h = unpack_header(data)
            if not h or h['magic'] != MAGIC:
                logger.warning(f"Invalid packet from {addr}")
                continue
            
            # 验证StudentID
            sid_check = h['student_id'] ^ 0x5A3C
            if not (0 <= sid_check <= 9999):
                logger.warning(f"Bad StudentID: {h['student_id']} from {addr}")
                continue
            
            msg_type = h['type']
            seq = h['seq']
            
            # 只对DATA包丢包
            if msg_type == DATA and random.randint(1, 100) <= LOSS_RATE:
                logger.info(f"[DROP] DATA seq={seq} from {addr}")
                continue
            
            if msg_type == SYN:
                logger.info(f"[SYN] Received from {addr}, seq={seq}")
                resp = pack_header(SYN_ACK, 0, WINDOW, get_timestamp(), 0, 0)
                sock.sendto(resp, addr)
                logger.info(f"[SYN-ACK] Sent to {addr}")
                
            elif msg_type == DATA:
                logger.info(f"[DATA] Received seq={seq}, expected={expected}")
                if seq == expected:
                    expected += 1
                # 发送带服务器时间的ACK
                server_time = get_server_time()
                resp = pack_ack_with_time(ACK, 0, WINDOW, get_timestamp(), 0, expected, server_time)
                sock.sendto(resp, addr)
                server_time_str = datetime.fromtimestamp(server_time).strftime('%H:%M:%S')
                logger.info(f"[ACK] Sent ack={expected}, server_time={server_time_str} to {addr}")
                
            elif msg_type == FIN:
                logger.info(f"[FIN] Received from {addr}")
                resp = pack_header(FIN, 0, 0, get_timestamp(), 0, 0)
                sock.sendto(resp, addr)
                logger.info(f"[FIN-ACK] Sent to {addr}")
                logger.info("Connection closed")
                
        except KeyboardInterrupt:
            logger.info("Server stopped by user")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
    
    sock.close()


if __name__ == '__main__':
    main()