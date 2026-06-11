========================================
TCP Socket编程课设 - Task1
学号：241002510
姓名：刘新晨
========================================

一、运行环境
-----------
- 操作系统：Windows 10/11
- Python版本：Python 3.8
- 依赖库：仅使用Python标准库，无需额外安装

二、文件说明
-----------
- reversetcpserver.py  : 服务端程序
- reversetcclient.py   : 客户端程序
- input.txt            : 测试输入文件（英文ASCII文本）
- run_log.txt          : 运行日志（程序自动生成）
- reversed_output.txt  : 反转结果输出（程序自动生成）

三、运行步骤
-----------

1. 启动服务端
   打开命令行终端，进入Task1目录，执行：
   > python reversetcpserver.py
   
   看到以下输出表示服务端启动成功：
   [时间] Server started on 0.0.0.0:8888

2. 启动客户端（另开一个终端）
   在同一个目录下执行：
   > python reversetcclient.py 127.0.0.1 8888 50 100 input.txt

   参数说明：
   - 127.0.0.1 : 服务器IP地址（本机）
   - 8888      : 服务器端口号
   - 50        : 最小块长度(Lmin)
   - 100       : 最大块长度(Lmax)
   - input.txt : 输入文件名

四、运行结果
-----------
- 客户端终端会逐行显示每块的反转结果
  格式： "x: 反转后的文本"
- 程序运行后自动生成 reversed_output.txt（完整反转文件）
- 程序运行后自动生成 run_log.txt（收发事件日志）

五、预期输出示例
---------------
客户端终端输出：
1: .gnimmargorp tekcos PCT rof elif tset a si siht dlrow olleH
2: .sdrow tnereffid dna senil elpitlum niatnoc dluohs tI
3: .kcolb yb txet siht esrever lliw eW
4: .regral elif eht ekam ot enil driht eht si sihT

六、注意事项
-----------
1. 必须先启动服务端，再启动客户端
2. 输入文件必须为全英文ASCII可打印字符
3. 默认端口为8888，如需修改请更改代码中的port值
4. 使用Ctrl+C可终止服务端运行