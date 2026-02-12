#!/bin/bash

echo "========================================"
echo "zhpt-ocr-server (Python) 启动脚本"
echo "========================================"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "检查并安装依赖..."
pip install -r requirements.txt -q

# 创建必要的目录
mkdir -p WebAnnexFile
mkdir -p TemporaryFile
mkdir -p DataBackupFile

# 复制配置文件
if [ ! -f ".env" ]; then
    echo "创建配置文件..."
    cp .env.example .env
fi

# 启动服务
echo "启动服务..."
python -m app.main
