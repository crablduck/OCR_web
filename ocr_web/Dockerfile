# ==================== 基础镜像 ====================
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# ==================== 安装系统依赖 ====================
# PaddleOCR 和 pdf2image 需要的系统库
RUN apt-get update && apt-get install -y \
    # 基础工具
    libgomp1 \
    libglib2.0-0 \
    # 图像处理库
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    # PDF 处理 (poppler)
    poppler-utils \
    # LibreOffice (用于老版本 DOC 转换,可选)
    # libreoffice \
    # 清理缓存
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# ==================== 复制依赖文件 ====================
COPY requirements.txt .

# ==================== 安装 Python 依赖 ====================
RUN pip install --no-cache-dir -r requirements.txt

# ==================== 复制应用代码 ====================
COPY . .

# ==================== 创建必要的目录 ====================
# 创建 WebAnnexFile 目录
RUN mkdir -p /app/WebAnnexFile

# ==================== 暴露端口 ====================
# 对应 Java 版本的端口 35003
EXPOSE 35003

# ==================== 健康检查 ====================
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:35003/health')" || exit 1

# ==================== 启动命令 ====================
# 使用 UVicorn 启动 ASGI 服务器
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "35003", \
     "--workers", "1", \
     "--log-level", "info"]
