#!/usr/bin/env python3
"""
情感机器人主启动文件
整合后端API服务和前端静态文件服务器
"""

import argparse
import threading
import time
import os
import sys
import logging
from pathlib import Path

# pysqlite3-binary 替换系统 sqlite3，解决 ChromaDB 要求 sqlite3 >= 3.35 的版本兼容问题
__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')

# 加载环境变量（必须在其他模块导入之前执行）
from dotenv import load_dotenv
load_dotenv("config.env")

import uvicorn
import http.server
import socketserver
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers import chat as chat_router
from backend.routers import auth as auth_router

# 配置参数
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
FRONTEND_DIR = Path(__file__).parent / "frontend"

# 统一日志配置
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# 创建FastAPI应用
app = FastAPI(title="情感机器人 ForU API", version="1.0.0")

# 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth_router.router)
app.include_router(chat_router.router)

class FrontendHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)
    
    def end_headers(self):
        # 添加CORS头信息，允许跨域访问
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()
    
    def do_OPTIONS(self):
        # 处理OPTIONS预检请求
        self.send_response(200)
        self.end_headers()

def start_backend():
    """启动后端API服务"""
    print(f"启动后端服务，端口: {BACKEND_PORT}")
    # 设置正确的监视目录为项目根目录
    uvicorn.run("main:app", host="0.0.0.0", port=BACKEND_PORT, reload=True, reload_dirs=[str(Path(__file__).parent)])

def start_frontend():
    """启动前端静态文件服务器"""
    # 检查前端目录是否存在
    if not FRONTEND_DIR.exists():
        print(f"错误: 前端目录 {FRONTEND_DIR} 不存在")
        sys.exit(1)
    
    # 切换到前端目录
    os.chdir(FRONTEND_DIR)
    
    print(f"启动前端服务，端口: {FRONTEND_PORT}")
    
    # 启动HTTP服务器
    with socketserver.TCPServer(("", FRONTEND_PORT), FrontendHandler) as httpd:
        print(f"前端服务器启动成功!")
        print("按 Ctrl+C 停止服务器")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n前端服务器已停止")

def main():
    """主函数，根据命令行参数启动服务"""
    parser = argparse.ArgumentParser(description='情感机器人服务启动器')
    parser.add_argument('--backend', action='store_true', help='仅启动后端服务')
    parser.add_argument('--frontend', action='store_true', help='仅启动前端服务')
    parser.add_argument('--both', action='store_true', help='同时启动后端和前端服务')
    
    args = parser.parse_args()
    
    # 默认行为：同时启动两个服务
    if not any([args.backend, args.frontend, args.both]):
        args.both = True
    
    if args.both:
        print("同时启动后端和前端服务...")
        # 在新线程中启动前端服务
        frontend_thread = threading.Thread(target=start_frontend)
        frontend_thread.daemon = True
        frontend_thread.start()
        
        # 给前端服务一点启动时间
        time.sleep(2)
        
        # 在主线程中启动后端服务
        start_backend()
    elif args.backend:
        print("仅启动后端服务...")
        start_backend()
    elif args.frontend:
        print("仅启动前端服务...")
        start_frontend()

if __name__ == "__main__":
    main()