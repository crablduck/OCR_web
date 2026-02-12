"""
PaddleOCR 服务 - 优化版本
特性：
1. 单例模式 - 只初始化一次
2. 模型预加载到 GPU
3. 支持批量处理
4. 异步处理支持
"""
import os
import time
import threading
from paddleocr import PaddleOCR
from typing import List, Dict, Union
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

class OCRService:
    """
    PaddleOCR 单例服务
    - 只初始化一次，保持实例常驻
    - 支持多线程并发
    - 自动 GPU 内存管理
    """
    _instance = None
    _lock = threading.Lock()
    _ocr = None

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # 如果已经初始化，跳过
        if self._ocr is not None:
            return

        self._init_start = time.time()
        print("🔧 初始化 PaddleOCR 服务...")

        # 初始化 OCR 实例
        self._ocr = PaddleOCR(
            use_textline_orientation=True,
            lang='ch',
            device='gpu:0',
            # 优化参数
            det_db_box_thresh=0.5,      # 检测框阈值
            det_db_unclip_ratio=1.6,    # 检测框扩展比例
            rec_batch_num=6,            # 识别批处理大小（可根据显存调整）
            max_batch_size=8,           # 最大批处理大小
            enable_mkldnn=True,         # 启用 MKL 加速（CPU 部分）
        )

        self._init_time = time.time() - self._init_start
        print(f"✅ OCR 服务初始化完成 ({self._init_time:.2f}s)")

    @property
    def ocr(self):
        """获取 OCR 实例"""
        return self._ocr

    @property
    def init_time(self):
        """获取初始化时间"""
        return self._init_time

    def predict_single(self, image_path: str) -> List[str]:
        """
        预测单张图片

        Args:
            image_path: 图片路径

        Returns:
            识别的文本列表
        """
        result = list(self._ocr.predict(image_path))
        texts = []
        for page_result in result:
            if 'rec_texts' in page_result:
                texts.extend(page_result['rec_texts'])
        return texts

    def predict_batch(self, image_paths: List[str], max_workers: int = 4) -> Dict[str, List[str]]:
        """
        批量预测图片（多线程）

        Args:
            image_paths: 图片路径列表
            max_workers: 最大线程数

        Returns:
            {图片路径: 识别文本列表}
        """
        results = {}

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.predict_single, path): path for path in image_paths}

            for future in futures:
                path = futures[future]
                try:
                    results[path] = future.result()
                except Exception as e:
                    print(f"❌ 处理失败 {path}: {e}")
                    results[path] = []

        return results


# ============================================================
# FastAPI 服务版本（如果需要 HTTP API）
# ============================================================

try:
    from fastapi import FastAPI, File, UploadFile, HTTPException
    from fastapi.responses import JSONResponse
    import uvicorn
    from pydantic import BaseModel
    import tempfile
    import shutil

    app = FastAPI(title="PaddleOCR Service", version="1.0.0")

    # 全局 OCR 服务实例
    ocr_service = None

    class OCRRequest(BaseModel):
        """OCR 请求模型"""
        image_paths: List[str]

    @app.on_event("startup")
    async def startup_event():
        """服务启动时初始化 OCR"""
        global ocr_service
        print("\n" + "="*60)
        print("🚀 启动 PaddleOCR 服务...")
        print("="*60)
        ocr_service = OCRService()
        print("="*60)
        print("✅ 服务就绪，等待请求...")
        print("="*60 + "\n")

    @app.get("/")
    async def root():
        """健康检查"""
        return {
            "service": "PaddleOCR API",
            "status": "running",
            "init_time": ocr_service.init_time if ocr_service else 0
        }

    @app.get("/health")
    async def health():
        """健康检查"""
        return {
            "status": "healthy",
            "ocr_initialized": ocr_service is not None
        }

    @app.post("/ocr/file")
    async def ocr_file(file: UploadFile = File(...)):
        """
        上传文件进行 OCR 识别

        Args:
            file: 上传的图片文件

        Returns:
            JSON 格式的识别结果
        """
        if ocr_service is None:
            raise HTTPException(status_code=503, detail="OCR service not initialized")

        # 保存临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name

        try:
            start_time = time.time()
            texts = ocr_service.predict_single(tmp_path)
            elapsed = time.time() - start_time

            return {
                "success": True,
                "filename": file.filename,
                "text_count": len(texts),
                "elapsed_time": elapsed,
                "texts": texts
            }
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    @app.post("/ocr/batch")
    async def ocr_batch(request: OCRRequest):
        """
        批量 OCR 识别

        Args:
            request: 包含图片路径列表的请求

        Returns:
            JSON 格式的批量识别结果
        """
        if ocr_service is None:
            raise HTTPException(status_code=503, detail="OCR service not initialized")

        start_time = time.time()
        results = ocr_service.predict_batch(request.image_paths)
        elapsed = time.time() - start_time

        return {
            "success": True,
            "total_images": len(request.image_paths),
            "elapsed_time": elapsed,
            "results": results
        }

    def run_server(host: str = "0.0.0.0", port: int = 8000):
        """运行 FastAPI 服务器"""
        uvicorn.run(app, host=host, port=port)

    FASTAPI_AVAILABLE = True

except ImportError:
    FASTAPI_AVAILABLE = False
    print("⚠️  FastAPI 未安装，HTTP API 功能不可用")
    print("   安装命令: pip install fastapi uvicorn python-multipart")


# ============================================================
# 命令行测试
# ============================================================

def benchmark_service(pdf_path: str):
    """测试服务性能"""
    print("="*60)
    print("📊 OCR 服务性能测试")
    print("="*60)

    # 初始化服务
    service = OCRService()

    print(f"\n初始化时间: {service.init_time:.2f}s")

    # 测试单次预测
    print(f"\n测试文件: {pdf_path}")
    start = time.time()
    texts = service.predict_single(pdf_path)
    elapsed = time.time() - start

    print(f"识别文本数: {len(texts)}")
    print(f"识别时间: {elapsed:.2f}s")
    print(f"总耗时: {service.init_time + elapsed:.2f}s")

    # 如果有多个文件，测试批处理
    print("\n" + "="*60)


if __name__ == "__main__":
    # 测试服务
    pdf_path = r"D:\learn_code\JupyterProject\test_pdf.pdf"

    if os.path.exists(pdf_path):
        benchmark_service(pdf_path)
    else:
        print(f"文件不存在: {pdf_path}")
        print("\n启动服务模式...")
        if FASTAPI_AVAILABLE:
            run_server()
        else:
            print("请先安装 FastAPI: pip install fastapi uvicorn")
