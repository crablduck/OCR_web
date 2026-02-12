# zhpt-ocr-server (Python)

OCR 文档识别服务的 Python 实现,完全兼容 Java 版本接口。

## ✨ 特性

- ✅ **接口完全兼容**: 保持与 Java 版本相同的 URL、请求/响应格式
- ✅ **常驻内存**: OCR 模型初始化一次,后续请求直接推理(从 12.6s 降至 0.6s)
- ✅ **GPU 加速**: 支持 PaddleOCR 的 GPU 加速
- ✅ **多格式支持**: 图片(JPG/PNG/BMP)、PDF、DOCX
- ✅ **高性能**: 基于 FastAPI 异步框架
- ✅ **易部署**: Docker 容器化,支持 nvidia-docker

## 📊 性能对比

| 指标 | Java 版本 | Python 版本 | 提升 |
|------|-----------|-------------|------|
| 每次请求 | 12.6 秒 | 0.6 秒 | **20 倍** |
| 初始化方式 | 每次请求 | 应用启动 | - |
| 并发能力 | 线程池限制 | 异步高并发 | - |

## 🚀 快速开始

### 1. 使用 Docker (推荐)

```bash
# 构建镜像
docker build -t zhpt-ocr-server:python .

# 运行 (GPU 版本)
docker run -d \
  --name ocr-server \
  -p 35003:35003 \
  -v $(pwd)/WebAnnexFile:/app/WebAnnexFile \
  --gpus all \
  zhpt-ocr-server:python

# 运行 (CPU 版本)
docker run -d \
  --name ocr-server \
  -p 35003:35003 \
  -v $(pwd)/WebAnnexFile:/app/WebAnnexFile \
  -e OCR_USE_GPU=false \
  zhpt-ocr-server:python
```

### 2. 本地开发

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境
cp .env.example .env
# 编辑 .env 设置配置

# 创建文件目录
mkdir -p WebAnnexFile

# 启动服务
python -m app.main
```

## 📡 API 接口

### OCR 文档识别

```bash
POST /ocr-server/ocr/doc
Content-Type: application/json

{
  "filePath": "WebAnnexFile/349057407209541/2026/document.docx"
}
```

**响应示例 (成功)**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "text": "识别的完整文本...",
    "blocks": [
      {
        "text": "文本块",
        "bbox": [[x1,y1], [x2,y2], [x3,y3], [x4,y4]],
        "confidence": 0.95
      }
    ],
    "inferenceTime": 0.63,
    "source": "ocr"
  }
}
```

**响应示例 (失败)**:
```json
{
  "code": 404,
  "message": "文件不存在",
  "data": null
}
```

### 健康检查

```bash
GET /health
```

## 📁 项目结构

```
ocr_web/
├── app/
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   ├── schemas.py           # 数据模型
│   └── utils/
│       └── file_path.py     # 路径解析工具
├── services/
│   ├── ocr_engine.py        # OCR 引擎单例
│   ├── doc_processor.py     # 文档处理器
│   └── image_processor.py   # 图片处理器
├── routers/
│   └── ocr.py              # OCR 路由
├── tests/                   # 测试
├── WebAnnexFile/            # 文件存储目录
├── requirements.txt         # Python 依赖
├── Dockerfile              # Docker 配置
└── README.md
```

## ⚙️ 配置说明

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| `WEB_ANNEX_FILE_PATH` | `WebAnnexFile` | 文件存储路径 |
| `OCR_USE_GPU` | `true` | 是否使用 GPU |
| `OCR_LANG` | `ch` | OCR 语言 (ch/en) |
| `SERVER_PORT` | `35003` | 服务端口 |
| `LOG_LEVEL` | `INFO` | 日志级别 |

## 🔧 依赖说明

- **FastAPI**: 高性能异步 Web 框架
- **PaddleOCR**: 开源 OCR 引擎(支持中英文)
- **python-docx**: DOCX 文档处理
- **pdf2image**: PDF 转图片

## 📝 支持的文件格式

- **图片**: JPG, PNG, BMP, TIFF, GIF
- **文档**: DOCX, PDF
- **注意**: 老版本 .doc 建议转换为 .docx

## 🐳 Docker Compose 示例

```yaml
version: '3.8'
services:
  ocr-server:
    build: .
    ports:
      - "35003:35003"
    volumes:
      - ./WebAnnexFile:/app/WebAnnexFile
    environment:
      - OCR_USE_GPU=true
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

## 🧪 测试

```bash
# 健康检查
curl http://localhost:35003/health

# OCR 测试
curl -X POST http://localhost:35003/ocr-server/ocr/doc \
  -H "Content-Type: application/json" \
  -d '{"filePath": "WebAnnexFile/test/example.docx"}'
```

## 📄 许可证

本项目基于 zhpt-server 的 OCR 接口规范进行 Python 实现。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request!

## 📧 联系方式

如有问题,请提交 Issue。
