#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCP Reverse Client - 课设Task1客户端
功能：分块发送文本文件，接收反转结果
"""

import socket
import struct
import random
import sys
import os
from datetime import datetime
import logging

class ReverseTCPClient:
    """反转客户端"""
    
    def __init__(self, server_ip, server_port, lmin, lmax, file_path, seed=None):
        self.server_ip = server_ip
        self.server_port = server_port
        self.lmin = lmin
        self.lmax = lmax
        self.file_path = file_path
        self.seed = seed if seed else random.randint(1, 10000)
        self.sock = None
        self.setup_logging()
        
    def setup_logging(self):
        """配置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='[%(asctime)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler('run_log.txt', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def read_file(self):
        """读取文件内容"""
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read()
            # 验证是否只包含ASCII可打印字符
            try:
                content.decode('ascii')
            except UnicodeDecodeError:
                raise ValueError("File must contain only ASCII printable characters")
            return content
        except FileNotFoundError:
            raise FileNotFoundError(f"File {self.file_path} not found")
    
    def split_into_blocks(self, content):
        """分块算法：除最后一块外，每块长度在[Lmin, Lmax]随机"""
        random.seed(self.seed)  # 设置随机种子，保证可重现
        blocks = []
        remaining = len(content)
        
        self.logger.info(f"Total file size: {remaining} bytes")
        self.logger.info(f"Lmin={self.lmin}, Lmax={self.lmax}, seed={self.seed}")
        
        while remaining > 0:
            if remaining <= self.lmax:
                # 最后一块
                blocks.append(remaining)
                break
            else:
                # 随机生成块大小
                chunk_size = random.randint(self.lmin, self.lmax)
                blocks.append(chunk_size)
                remaining -= chunk_size
        
        self.logger.info(f"Split into {len(blocks)} blocks: {blocks}")
        return blocks
    
    def connect(self):
        """连接到服务器"""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.server_ip, self.server_port))
        self.logger.info(f"Connected to {self.server_ip}:{self.server_port}")
    
    def send_initialization(self, n):
        """发送Initialization报文"""
        # Type=1 (2字节) + N (4字节)
        msg = struct.pack('!HI', 1, n)
        self.sock.send(msg)
        self.logger.info(f"SEND [Initialization] N={n}")
    
    def receive_agree(self):
        """接收Agree报文"""
        header = self.recv_exact(2)  # Type占2字节
        type_val = struct.unpack('!H', header)[0]
        if type_val != 2:
            raise ValueError(f"Expected Type=2, got {type_val}")
        self.logger.info("RECV [Agree]")
    
    def send_request(self, data):
        """发送reverseRequest报文"""
        length = len(data)
        header = struct.pack('!HI', 3, length)  # Type=3 + Length
        self.sock.send(header + data)
        self.logger.info(f"SEND [reverseRequest] length={length}")
    
    def receive_answer(self):
        """接收reverseAnswer报文"""
        # 接收头部 (Type + Length)
        header = self.recv_exact(6)
        type_val = struct.unpack('!H', header[:2])[0]
        length = struct.unpack('!I', header[2:6])[0]
        
        if type_val != 4:
            raise ValueError(f"Expected Type=4, got {type_val}")
        
        # 接收反转数据
        data = self.recv_exact(length)
        self.logger.info(f"RECV [reverseAnswer] length={length}")
        return data
    
    def recv_exact(self, num_bytes):
        """精确接收指定字节数"""
        data = b''
        while len(data) < num_bytes:
            chunk = self.sock.recv(num_bytes - len(data))
            if not chunk:
                raise ConnectionError("Connection closed by server")
            data += chunk
        return data
    
    def run(self):
        """执行主流程"""
        try:
            # 1. 读取文件
            content = self.read_file()
            
            # 2. 分块
            blocks = self.split_into_blocks(content)
            n = len(blocks)
            
            # 3. 连接服务器
            self.connect()
            
            # 4. 发送Initialization
            self.send_initialization(n)
            
            # 5. 接收Agree
            self.receive_agree()
            
            # 6. 逐块处理
            offset = 0
            all_reversed = []
            
            for i, block_size in enumerate(blocks, 1):
                # 取出当前块数据
                data = content[offset:offset+block_size]
                
                # 发送请求
                self.send_request(data)
                
                # 接收反转结果
                reversed_data = self.receive_answer()
                
                # 显示在终端
                print(f"{i}: {reversed_data.decode('ascii')}")
                
                # 保存结果
                all_reversed.append(reversed_data)
                
                offset += block_size
            
            # 7. 输出完整反转文件
            output_file = 'reversed_output.txt'
            with open(output_file, 'wb') as f:
                f.write(b''.join(all_reversed))
            
            self.logger.info(f"Complete! Output saved to {output_file}")
            
        except Exception as e:
            self.logger.error(f"Error: {e}")
            raise
        finally:
            if self.sock:
                self.sock.close()

def main():
    """命令行入口"""
    if len(sys.argv) != 6:
        print("Usage: python reversetcclient.py <server_ip> <server_port> <lmin> <lmax> <file_path>")
        print("Example: python reversetcclient.py 127.0.0.1 8888 50 100 input.txt")
        sys.exit(1)
    
    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])
    lmin = int(sys.argv[3])
    lmax = int(sys.argv[4])
    file_path = sys.argv[5]
    
    # 可选：指定随机种子（用于调试和验收）
    seed = 42  # 固定种子便于验收时复现
    
    client = ReverseTCPClient(server_ip, server_port, lmin, lmax, file_path, seed)
    client.run()

if __name__ == '__main__':
    main()