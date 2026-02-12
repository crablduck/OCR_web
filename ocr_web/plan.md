# 实施计划: zhpt-ocr-server Python 迁移

## 📌 需求重述 (最终版)

**核心理解**:
- 接口层参考 zhpt-ocr-server 项目,保持接口契约一致
- 实际 OCR 识别使用用户已部署的 **PaddleOCR 3.4.0**
- **使用新 API**: `predict()` 方法(而非旧版的 `ocr()`)
- 接口逻辑与 Java 版本保持一致(路径映射、错误处理等)

具体要求:
- ✅ **接口完全兼容**: `POST /ocr-server/ocr/doc`
- ✅ **使用 PaddleOCR 3.4.0 新 API**: `predict()` + `PP-OCRv4` 模型
- ✅ **简化 PDF 处理**: 直接使用 PaddleOCR 内置 PDF 支持
- ✅ **常驻内存架构**: 避免每次请求的 12 秒初始化
- ✅ **文件路径映射**: 支持 `WebAnnexFile/...` 路径解析
- ✅ **GPU 加速**: 利用已配置的 CUDA 12.9.86 (`device='gpu:0'`)

**现有环境**:
- Python 3.10.19 ✅
- PaddleOCR 3.4.0 ✅
- PaddlePaddle 3.2.0 ✅
- CUDA 12.9.86 可用 ✅

**关键变更**: 从旧 API (`ocr()`) 迁移到新 API (`predict()`)

---

## 📊 现有接口分析

### 原接口规范
```
URL: POST http://172.16.2.244:35003/ocr-server/ocr/doc

请求体:
{
  "filePath": "WebAnnexFile/349057407209541/2026/698d4749782ee96e2943bb46.doc"
}

预期响应格式 (基于标准 OCR 接口):
{
  "code": 200,
  "message": "success",
  "data": {
    "text": "识别的完整文本",
    "blocks": [
      {
        "text": "文本块内容",
        "bbox": [x1, y1, x2, y2],
        "confidence": 0.95
      }
    ],
    "inferenceTime": 0.63
  }
}
```

### 文件路径映射机制 (从 zhpt-server 分析)

**Java 实现**:
```java
// 配置常量
ConfigConst.WEB_ANNEX_FOLDER = "WebAnnexFile"

// 路径获取
ConfigValueUtil.getWebAnnexFilePath() -> "WebAnnexFile/"

// 映射逻辑
filePath: "WebAnnexFile/349057407209541/2026/file.doc"
实际路径: {WebAnnexFilePath}/WebAnnexFile/349057407209541/2026/file.doc
```

---

## 🏗️ 实施阶段

### Phase 1: 项目结构搭建

**目录结构**:
```
ocr_web/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理 (映射 application.yml)
│   ├── schemas.py           # Pydantic 数据模型
│   └── utils/
│       ├── __init__.py
│       └── file_path.py     # 文件路径解析工具
├── services/
│   ├── __init__.py
│   ├── ocr_engine.py        # OCR 引擎单例
│   ├── doc_processor.py     # 文档处理器 (.doc/.docx/.pdf)
│   └── image_processor.py   # 图片处理器
├── routers/
│   ├── __init__.py
│   └── ocr.py               # OCR 路由 (保持 /ocr-server/ocr/doc)
├── tests/
│   ├── __init__.py
│   ├── test_api.py          # API 测试
│   └── test_ocr_engine.py   # OCR 引擎测试
├── requirements.txt
├── Dockerfile
└── config.yaml              # 配置文件
```

### Phase 2: 文件路径映射实现

**2.1 配置管理 (`config.py`)**:
```python
import os
from pydantic import BaseSettings

class Settings(BaseSettings):
    # 文件路径配置 (映射 Java application.yml)
    web_annex_file_path: str = "WebAnnexFile"
    data_backup_file_path: str = "DataBackupFile"
    temporary_file_path: str = "TemporaryFile"

    # OCR 配置
    ocr_use_gpu: bool = True
    ocr_lang: str = "ch"  # 中文

    class Config:
        env_file = ".env"
```

**2.2 路径解析工具 (`utils/file_path.py`)**:
```python
import os
from app.config import settings

def resolve_web_annex_path(file_path: str) -> str:
    """
    解析 WebAnnexFile 路径 (映射 Java ConfigValueUtil.getWebAnnexFilePath())

    Args:
        file_path: "WebAnnexFile/349057407209541/2026/file.doc"

    Returns:
        实际文件系统路径
    """
    if file_path.startswith("WebAnnexFile/"):
        # 提取相对路径
        relative_path = file_path[len("WebAnnexFile/"):]
        # 构建完整路径
        base_path = settings.web_annex_file_path
        return os.path.join(base_path, relative_path)

    return file_path
```

### Phase 3: OCR 引擎实现 (核心 - PaddleOCR 3.4.0 新 API)

**关键更新**: 使用 `predict()` 方法而非旧版的 `ocr()`,简化 PDF 处理

**3.1 单例 OCR 引擎 (`services/ocr_engine.py`) - 使用新 API**:
```python
import asyncio
import time
import logging
from typing import Dict, List, Optional, Any
from app.config import settings

logger = logging.getLogger(__name__)

class OCREngine:
    """
    单例 OCR 引擎 (PaddleOCR 3.4.0)

    核心特性:
    1. 单例模式: 全局只有一个模型实例
    2. 常驻内存: 启动时初始化,后续直接使用
    3. 新 API: 使用 predict() 方法(简化代码)
    4. GPU 支持: device='gpu:0'
    5. PDF 内置支持: 无需手动转图片
    """
    _instance: Optional['OCREngine'] = None
    _model: Optional[Any] = None
    _lock = asyncio.Lock()
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self) -> None:
        """初始化 PaddleOCR 3.4.0 模型"""
        if self._initialized:
            return

        async with self._lock:
            if self._initialized:
                return

            try:
                logger.info("🚀 初始化 PaddleOCR 3.4.0 模型...")
                logger.info(f"   - 语言: {settings.ocr_lang}")
                logger.info(f"   - GPU: {settings.ocr_use_gpu}")
                logger.info(f"   - 模型版本: PP-OCRv4 (服务器级)")

                # 导入 PaddleOCR
                from paddleocr import PaddleOCR

                # 使用新 API 配置
                device = 'gpu:0' if settings.ocr_use_gpu else 'cpu'

                self._model = PaddleOCR(
                    ocr_version='PP-OCRv4',  # 服务器级模型
                    use_doc_unwarping=False,  # 避免弯曲
                    use_textline_orientation=True,
                    lang=settings.ocr_lang,
                    device=device,
                    show_log=False
                )

                self._initialized = True
                logger.info("✅ PaddleOCR 模型初始化完成")

            except Exception as e:
                logger.error(f"❌ 模型初始化失败: {str(e)}")
                raise RuntimeError(f"OCR 模型初始化失败: {str(e)}")

    async def predict(self, file_path: str) -> Dict:
        """
        OCR 推理 (使用新 predict() API)

        Args:
            file_path: 文件路径(支持图片和 PDF)

        Returns:
            {
                "text": "完整文本",
                "blocks": [...],
                "inferenceTime": 0.63
            }
        """
        if not self._initialized:
            raise RuntimeError("OCR 模型未初始化")

        start_time = time.time()

        try:
            # ���用新 API: predict() 方法
            result = list(self._model.predict(file_path))

            inference_time = time.time() - start_time

            # 解析结果 (新格式)
            blocks = []
            all_texts = []

            for page_result in result:
                # page_result 包含该页的所有识别结果
                for res in page_result:
                    # res 是对象,包含 box/text/confidence 属性
                    blocks.append({
                        "text": res.text,
                        "bbox": res.box,  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
                        "confidence": res.confidence
                    })
                    all_texts.append(res.text)

            return {
                "text": "\n".join(all_texts),
                "blocks": blocks,
                "inferenceTime": round(inference_time, 2),
                "source": "ocr"
            }

        except Exception as e:
            logger.error(f"OCR 推理失败: {str(e)}")
            raise RuntimeError(f"OCR 识别失败: {str(e)}")

    def is_initialized(self) -> bool:
        """检查模型是否已初始化"""
        return self._initialized and self._model is not None

# 全局实例
ocr_engine = OCREngine()
```

**关键变更说明**:
1. ✅ 使用 `predict()` 替代 `ocr()` - PaddleOCR 3.x 新 API
2. ✅ 添加 `ocr_version='PP-OCRv4'` - 服务器级高性能模型
3. ✅ 使用 `device='gpu:0'` 替代 `use_gpu=True` - 更精确的 GPU 控制
4. ✅ 添加 `use_doc_unwarping=False` - 避免文档弯曲处理
5. ✅ 结果访问方式改变: `res.box`, `res.text`, `res.confidence` (对象属性)
6. ✅ 直接支持 PDF: 无需 `pdf2image` 转换

**3.2 文档处理器 (`services/doc_processor.py`) - 简化版**:
```python
import os
import tempfile
from typing import Dict
from docx import Document
from services.ocr_engine import ocr_engine

class DocProcessor:
    """
    文档处理器

    变更: 简化 PDF 处理(直接使用 PaddleOCR 内置支持)
    """

    async def process(self, file_path: str) -> Dict:
        """处理文档文件"""
        ext = os.path.splitext(file_path)[1].lower()

        if ext in ['.docx']:
            return await self._process_docx(file_path)
        elif ext == '.pdf':
            # 直接处理 PDF,无需转图片
            return await ocr_engine.predict(file_path)
        elif ext == '.doc':
            return await self._process_doc(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

    async def _process_docx(self, file_path: str) -> Dict:
        """处理 DOCX 文件"""
        try:
            from docx import Document

            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]

            # 提取表格
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text for cell in row.cells])
                    if row_text.strip():
                        paragraphs.append(row_text)

            text = "\n".join(paragraphs)

            return {
                "text": text,
                "blocks": [{"text": t, "bbox": None, "confidence": 1.0} for t in paragraphs],
                "inferenceTime": 0.0,
                "source": "docx_extraction"
            }

        except Exception as e:
            raise RuntimeError(f"DOCX 解析失败: {str(e)}")

    async def _process_doc(self, file_path: str) -> Dict:
        """处理老版本 DOC"""
        # 建议转换为 DOCX
        return {
            "text": "",
            "blocks": [],
            "inferenceTime": 0.0,
            "source": "error",
            "error": "老版本 .doc 格式不支持,请转换为 .docx"
        }

# 全局实例
doc_processor = DocProcessor()
```

**简化说���**:
- ✅ **PDF 直接处理**: 使用 `ocr_engine.predict(pdf_path)` - PaddleOCR 3.4.0 内置支持
- ✅ **无需 pdf2image**: 删除外部转换依赖
- ✅ **无需临时文件**: 减少磁盘 I/O
- ✅ **代码更简洁**: 减少约 50 行代码

### Phase 4: FastAPI 应用实现

**4.1 应用入口 (`app/main.py`)**:
```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from services.ocr_engine import ocr_engine
import logging

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化 OCR 模型
    await ocr_engine.initialize()
    yield
    # 关闭时清理资源
    logger.info("🛑 应用关闭")

app = FastAPI(
    title="zhpt-ocr-server (Python)",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
from routers import ocr
app.include_router(ocr.router, tags=["OCR"])

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}
```

**4.2 OCR 路由 (`routers/ocr.py`)** - **关键:保持接口兼容**:
```python
from fastapi import APIRouter, HTTPException
from app.schemas import OCRRequest, OCRResponse
from app.utils.file_path import resolve_web_annex_path
from services.doc_processor import doc_processor
from services.image_processor import image_processor
import os

router = APIRouter()

@router.post("/ocr-server/ocr/doc", response_model=OCRResponse)
async def ocr_doc(request: OCRRequest):
    """
    OCR 文档识别接口

    **兼容原 Java 接口**:
    - URL: POST /ocr-server/ocr/doc
    - 请求: {"filePath": "WebAnnexFile/..."}
    - 响应: {code, message, data}
    """
    try:
        # 1. 解析文件路径
        file_path = request.filePath
        if not file_path:
            raise HTTPException(status_code=400, detail="filePath is required")

        # 2. 路径映射 (WebAnnexFile -> 实际路径)
        actual_path = resolve_web_annex_path(file_path)

        # 3. 检查文件是否存在
        if not os.path.exists(actual_path):
            raise HTTPException(
                status_code=404,
                detail=f"文件不存在: {actual_path}"
            )

        # 4. 根据文件类型处理
        ext = os.path.splitext(actual_path)[1].lower()

        if ext in ['.doc', '.docx', '.pdf']:
            result = await doc_processor.process(actual_path)
        elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
            result = await image_processor.process(actual_path)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {ext}"
            )

        # 5. 返回响应 (兼容 Java 格式)
        return OCRResponse(
            code=200,
            message="success",
            data=result
        )

    except Exception as e:
        logger.error(f"OCR 处理错误: {str(e)}")
        return OCRResponse(
            code=500,
            message=str(e),
            data=None
        )
```

**4.3 数据模型 (`app/schemas.py`)**:
```python
from pydantic import BaseModel
from typing import List, Optional

class OCRRequest(BaseModel):
    """OCR 请求模型"""
    filePath: str  # 保持 Java 命名风格

class OCRBlock(BaseModel):
    """OCR 文本块"""
    text: str
    bbox: Optional[List[List[int]]]  # [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
    confidence: float

class OCRData(BaseModel):
    """OCR 响应数据"""
    text: str
    blocks: List[OCRBlock]
    inferenceTime: float

class OCRResponse(BaseModel):
    """OCR 响应模型 (兼容 Java 格式)"""
    code: int
    message: str
    data: Optional[OCRData]
```

### Phase 5: 部署配置

**5.1 Dockerfile**:
```dockerfile
FROM python:3.10-slim

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    libgomp1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . /app
WORKDIR /app

# 暴露端口
EXPOSE 35003

# 启动命令 (UVicorn)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "35003"]
```

**5.2 requirements.txt** - 简化依赖:
```
# Web 框架
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6

# 数据验证
pydantic==2.5.0
pydantic-settings==2.1.0

# OCR 引擎 (使用现有安装的 3.4.0)
# paddleocr  # 已安装: 3.4.0
# paddlepaddle  # 已安装: 3.2.0

# 文档处理 (简化)
python-docx==1.1.0
# pdf2image 不再需要 - PaddleOCR 3.4.0 内置 PDF 支持
# Pillow 依赖由 PaddleOCR 管理
```

**依赖简化**:
- ✅ 移除 `pdf2image` - PaddleOCR 3.4.0 内置 PDF 支持
- ✅ 移除 `Pillow` - 由 PaddleOCR 自动管理
- ✅ 保留 `python-docx` - DOCX 文件解析
- ✅ 使用现有 PaddleOCR 3.4.0 - 无需在 requirements.txt 中指定

**5.3 docker-compose.yml** (可选):
```yaml
version: '3.8'
services:
  ocr-server:
    build: .
    ports:
      - "35003:35003"
    volumes:
      - ./WebAnnexFile:/app/WebAnnexFile  # 挂载文件目录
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

---

## ⚠️ 风险评估

| 风险 | 级别 | 缓解措施 |
|------|------|----------|
| **文件路径不一致** | 🟡 中 | 提供配置文件支持自定义路径映射 |
| **响应格式差异** | 🟢 低 | 严格遵循 Java 接口的响应结构 |
| **GPU 内存不足** | 🟡 中 | 监控 GPU 使用,设置请求队列 |
| **并发性能** | 🟢 低 | FastAPI 异步处理,性能优于 Java 同步 |
| **模型加载失败** | 🟡 中 | 健康检查接口,失败自动重启 |
| **文档格式兼容性** | 🟢 低 | PaddleOCR 支持主流格式 |

---

## 📊 预期效果对比

### Java 版本 (假设)
```
每次请求: 初始化 12s + 推理 0.6s = 12.6s
并发: 受限于 Java 线程池
内存: 每个请求可能重复加载模型
```

### Python 版本 (优化后)
```
应用启动: 初始化 12s (一次性)
每次请求: 推理 0.6s ✅
并发: 异步处理,支持更高并发
内存: 模型常驻内存
```

**性能提升**: ~20 倍 (12.6s → 0.6s)

---

## 🧪 验证测试

### 1. 单元测试
```bash
# 测试 OCR 引擎
pytest tests/test_ocr_engine.py

# 测试路径解析
pytest tests/test_file_path.py
```

### 2. API 集成测试
```bash
# 启动服务
uvicorn app.main:app --port 35003

# 测试接口
curl -X POST http://localhost:35003/ocr-server/ocr/doc \
  -H "Content-Type: application/json" \
  -d '{"filePath": "WebAnnexFile/test/example.docx"}'
```

### 3. 性能测试
```bash
# 使用 Apache Bench 测试并发
ab -n 1000 -c 10 -p test.json -T application/json \
   http://localhost:35003/ocr-server/ocr/doc
```

---

## 📝 关键文件清单

### 需要创建的文件:
- ✅ `app/main.py` - FastAPI 应用入口
- ✅ `app/config.py` - 配置管理
- ✅ `app/schemas.py` - 数据模型
- ✅ `app/utils/file_path.py` - 路径解析
- ✅ `services/ocr_engine.py` - OCR 引擎单例
- ✅ `services/doc_processor.py` - 文档处理器
- ✅ `services/image_processor.py` - 图片处理器
- ✅ `routers/ocr.py` - OCR 路由 (保持接口兼容)
- ✅ `requirements.txt` - 依赖清单
- ✅ `Dockerfile` - 容器化配置

### 参考的 Java 文件 (用于理解逻辑):
- `/var/tmp/vibe-kanban/worktrees/ad18-/zhpt-server/zhpt-common/.../ConfigConst.java`
- `/var/tmp/vibe-kanban/worktrees/ad18-/zhpt-server/zhpt-common/.../ConfigValueUtil.java`
- `/var/tmp/vibe-kanban/worktrees/ad18-/zhpt-server/.../FilePathUtil.java`

---

## 🎯 实施优先级

### P0 (核心功能)
1. ✅ 文件路径映射 (`utils/file_path.py`)
2. ✅ OCR 引擎单例 (`services/ocr_engine.py`) - **使用现有 PaddleOCR 3.4.0**
3. ✅ FastAPI 路由 (`routers/ocr.py`) - **保持接口兼容**
4. ✅ 应用启动和生命周期 (`app/main.py`)

### P1 (文档支持)
5. ✅ DOCX 处理器 (`services/doc_processor.py`)
6. ✅ PDF 处理器 (图片转换 + OCR)
7. ✅ 图片处理器 (`services/image_processor.py`)

### P2 (部署和测试)
8. ✅ Docker 配置 (利用现有环境)
9. ✅ 单元测试
10. ✅ 集成测试

---

## 🔄 代码迁移步骤

### 从旧 API (2.x) 迁移到新 API (3.x)

#### Step 1: 备份现有代码
```bash
cd /var/tmp/vibe-kanban/worktrees/4fd2-web/ocr_web
git add .
git commit -m "备份: 迁移到 PaddleOCR 3.x 新 API"
git branch backup-old-api
```

#### Step 2: 更新 services/ocr_engine.py

**修改 1: 初始化参数**
```python
# 旧代码
self._model = PaddleOCR(
    use_angle_cls=True,
    lang='ch',
    use_gpu=True,
    show_log=False
)

# 新代码
self._model = PaddleOCR(
    ocr_version='PP-OCRv4',  # 新增: 服务器级模型
    use_doc_unwarping=False,  # 新增: 避免弯曲
    use_textline_orientation=True,  # 新增: 文本行方向
    lang='ch',
    device='gpu:0',  # 改变: 更精确的 GPU 控制
    show_log=False
)
```

**修改 2: 推理方法**
```python
# 旧代码
result = self._model.ocr(image_path, cls=True)
if result and len(result) > 0 and result[0]:
    for line in result[0]:
        box = line[0]
        text_info = line[1]
        # 手动解析...

# 新代码
result = list(self._model.predict(file_path))
for page_result in result:
    for res in page_result:
        box = res.box  # 对象属性
        text = res.text
        confidence = res.confidence
```

#### Step 3: 简化 services/doc_processor.py

**删除 PDF 转换逻辑**:
```python
# 旧代码: 需要手动转 PDF
import pdf2image
images = pdf2image.convert_from_path(file_path)
for image in images:
    await ocr_engine.predict(image_path)

# 新代码: 直接处理 PDF
await ocr_engine.predict(file_path)  # 内置支持
```

#### Step 4: 更新 requirements.txt

```bash
# 移除不再需要的依赖
# pdf2image==1.16.3  # 删除
# Pillow==10.1.0  # 删除 (由 PaddleOCR 管理)

# 保留必要依赖
python-docx==1.1.0
```

#### Step 5: 测试验证

```bash
# 1. 启动服务
uvicorn app.main:app --port 35003

# 2. 测试 PDF 识别
curl -X POST http://localhost:35003/ocr-server/ocr/doc \
  -H "Content-Type: application/json" \
  -d '{"filePath": "WebAnnexFile/test.pdf"}'

# 3. 对比性能
# 查看日志中的 inferenceTime 是否正常
```

---

## 🚀 快速启动命令

```bash
# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境
cp .env.example .env
# 编辑 .env 设置 WebAnnexFilePath

# 4. 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 35003 --reload
```

---

## 📚 技术栈说明

| 组件 | Java 版本 | Python 版本 | 说明 |
|------|-----------|-------------|------|
| Web 框架 | Spring Boot | **FastAPI** | 异步高性能,自动生成 API 文档 |
| OCR 引擎 | 未知 | **PaddleOCR 3.4.0** | 使用现有部署,支持 CUDA 12.9.86 |
| 异步处理 | 同步/线程池 | **async/await** | 更高并发能力 |
| 配置管理 | application.yml | **Pydantic Settings** | 类型安全,支持环境变量 |
| 部署 | JAR/Tomcat | **Docker + UVicorn** | 轻量级,快速启动 |
