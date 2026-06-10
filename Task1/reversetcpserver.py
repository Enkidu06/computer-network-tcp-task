#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TCP Reverse Server - 课设Task1服务端
功能：接收客户端分块文本，反转后返回
"""

import socket
import threading
import struct
from datetime import datetime
import logging

class ReverseTCPServer:
    """反转服务端，支持多客户端并发"""
    
    def __init__(self, host='0.0.0.0', port=8888):
        self.host = host
        self.port = port
        self.server_socket = None
        self.setup_logging()
        
    def setup_logging(self):
        """配置日志系统"""
        logging.basicConfig(
            level=logging.INFO,
            format='[%(asctime)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler('run_log.txt', encoding='utf-8'),
                logging.StreamHandler()  # 同时输出到控制台
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def start(self):
        """启动服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.logger.info(f"Server started on {self.host}:{self.port}")
            
            while True:
                client_sock, client_addr = self.server_socket.accept()
                self.logger.info(f"New connection from {client_addr}")
                # 为每个客户端创建新线程
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_sock, client_addr)
                )
                client_thread.daemon = True
                client_thread.start()
                
        except KeyboardInterrupt:
            self.logger.info("Server shutting down...")
        finally:
            if self.server_socket:
                self.server_socket.close()
    
    def handle_client(self, client_sock, client_addr):
        """处理单个客户端的请求"""
        try:
            # 1. 接收Initialization报文
            n = self.receive_initialization(client_sock)
            self.logger.info(f"Client {client_addr} requests {n} blocks to reverse")
            
            # 2. 发送Agree报文
            self.send_agree(client_sock)
            self.logger.info(f"Sent AGREE to {client_addr}")
            
            # 3. 循环处理N个reverseRequest
            for i in range(n):
                data = self.receive_request(client_sock)
                # 反转文本
                reversed_data = data[::-1]
                self.logger.info(f"Block {i+1}: '{data.decode()}' -> '{reversed_data.decode()}'")
                # 发送反转结果
                self.send_answer(client_sock, reversed_data)
                
            self.logger.info(f"Client {client_addr} completed")
            
        except Exception as e:
            self.logger.error(f"Error handling client {client_addr}: {e}")
        finally:
            client_sock.close()
    
    def receive_initialization(self, sock):
        """接收Initialization报文 (Type=1)
        格式: Type(2字节) + N(4字节)
        返回: N (块数)
        """
        header = self.recv_exact(sock, 6)  # 2+4字节
        type_val = struct.unpack('!H', header[:2])[0]  # !H = 无符号短整型(2字节)
        n = struct.unpack('!I', header[2:6])[0]  # !I = 无符号整型(4字节)
        
        if type_val != 1:
            raise ValueError(f"Expected Type=1, got {type_val}")
        
        self.logger.info(f"RECV [Initialization] N={n}")
        return n
    
    def send_agree(self, sock):
        """发送Agree报文 (Type=2)
        格式: Type(2字节)
        """
        agree_msg = struct.pack('!H', 2)  # Type=2
        sock.send(agree_msg)
        self.logger.info("SEND [Agree]")
    
    def receive_request(self, sock):
        """接收reverseRequest报文 (Type=3)
        格式: Type(2字节) + Length(4字节) + Data(变长)
        返回: Data (bytes)
        """
        # 接收头部
        header = self.recv_exact(sock, 6)
        type_val = struct.unpack('!H', header[:2])[0]
        length = struct.unpack('!I', header[2:6])[0]
        
        if type_val != 3:
            raise ValueError(f"Expected Type=3, got {type_val}")
        
        # 接收数据
        data = self.recv_exact(sock, length)
        self.logger.info(f"RECV [reverseRequest] length={length}")
        return data
    
    def send_answer(self, sock, data):
        """发送reverseAnswer报文 (Type=4)
        格式: Type(2字节) + Length(4字节) + reverseData(变长)
        """
        length = len(data)
        # 打包头部 (Type + Length)
        header = struct.pack('!HI', 4, length)  # !H=Type, !I=Length
        sock.send(header + data)
        self.logger.info(f"SEND [reverseAnswer] length={length}")
    
    def recv_exact(self, sock, num_bytes):
        """精确接收指定字节数"""
        data = b''
        while len(data) < num_bytes:
            chunk = sock.recv(num_bytes - len(data))
            if not chunk:
                raise ConnectionError("Connection closed unexpectedly")
            data += chunk
        return data

if __name__ == '__main__':
    server = ReverseTCPServer(host='0.0.0.0', port=8888)
    server.start()