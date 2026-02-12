"""OCR 引擎单例 (PaddleOCR 3.4.0 新 API)

使用单例模式确保 PaddleOCR 模型只初始化一次,常驻内存
解决每次请求 12 秒初始化时间的问题
"""
import asyncio
import time
import logging
from typing import Dict, List, Optional, Any
from api.config import settings

logger = logging.getLogger(__name__)


class OCREngine:
    """
    OCR 引擎单例 (PaddleOCR 3.4.0)

    核心功能:
    1. 单例模式: 确保全局只有一个模型实例
    2. 常驻内存: 模型在应用启动时加载,后续请求直接使用
    3. 线程安全: 使用 asyncio.Lock() 确保初始化的原子性
    4. 新 API: 使用 predict() 方法(PaddleOCR 3.x)
    5. PDF 内置支持: 无需手动转换

    性能提升:
    - 应用启动: 初始化 12 秒(一次性)
    - 每次请求: 推理 0.6 秒(从 12.6 秒降至 0.6 秒,约 20 倍提升)
    """

    _instance: Optional['OCREngine'] = None
    _model: Optional[Any] = None
    _lock = asyncio.Lock()
    _initialized = False

    def __new__(cls):
        """实现单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self) -> None:
        """
        初始化 PaddleOCR 3.4.0 模型

        在应用启动时调用,只执行一次

        Raises:
            RuntimeError: 如果模型加载失败
        """
        if self._initialized:
            return

        async with self._lock:
            # 双重检查: 可能在等待锁期间已被其他协程初始化
            if self._initialized:
                return

            try:
                logger.info("🚀 开始初始化 PaddleOCR 3.4.0 模型...")
                logger.info(f"   - 语言: {settings.ocr_lang}")
                logger.info(f"   - GPU: {settings.ocr_use_gpu}")
                logger.info(f"   - 模型版本: PP-OCRv4 (服务器级高性能模型)")

                # 动态导入 PaddleOCR (只在需要时导入)
                from paddleocr import PaddleOCR

                # 设备配置
                device = 'gpu:0' if settings.ocr_use_gpu else 'cpu'

                # 初始化模型 (使用新 API 参数)
                # 注意: PaddleOCR 3.x 移除了 show_log 参数
                # 默认日志级别为 ERROR,已经足够安静
                # 如需完全禁用日志,设置环境变量: DISABLE_AUTO_LOGGING_CONFIG=1
                self._model = PaddleOCR(
                    ocr_version='PP-OCRv4',  # 服务器级模型
                    use_doc_unwarping=False,  # 避免文档弯曲处理
                    use_textline_orientation=True,  # 文本行方向检测
                    lang=settings.ocr_lang,
                    device=device,
                )

                self._initialized = True
                logger.info("✅ PaddleOCR 3.4.0 模型初始化完成")

            except Exception as e:
                logger.error(f"❌ PaddleOCR 模型初始化失败: {str(e)}")
                raise RuntimeError(f"OCR 模型初始化失败: {str(e)}")

    async def predict(self, file_path: str) -> Dict:
        """
        OCR 推理 (使用 PaddleOCR 3.4.0 新 predict() API)

        支持图片和 PDF 文件直接识别

        Args:
            file_path: 文件路径(图片或PDF)

        Returns:
            {
                "text": "完整文本",
                "blocks": [...],
                "inferenceTime": 0.63
            }

        Raises:
            RuntimeError: 如果模型未初始化
            ValueError: 如果文件路径无效
        """
        if not self._initialized:
            raise RuntimeError("OCR 模型未初始化,请先调用 initialize()")

        if not self._model:
            raise RuntimeError("OCR 模型未加载")

        import os
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在: {file_path}")

        start_time = time.time()

        try:
            # 使用新 API: predict() 方法
            # 直接支持 PDF,无需手动转图片
            result = list(self._model.predict(file_path))

            inference_time = time.time() - start_time

            # 解析结果 (PaddleOCR 3.4.0 新格式)
            # result 是一个列表,每个元素是一个 OCRResult 对象
            # 每个结果包含 .json 属性,返回字典结构
            blocks = []
            all_texts = []

            for ocr_result in result:
                # 灵活获取结果 - 兼容不同格式
                # 先检查是否直接是字典（PaddleOCR 3.4.0 常见格式）
                if isinstance(ocr_result, dict):
                    rec_texts = ocr_result.get('rec_texts', [])
                    rec_scores = ocr_result.get('rec_scores', [])
                    rec_polys = ocr_result.get('rec_polys', [])
                    logger.debug(f"结果类型: dict, 提取到 {len(rec_texts)} 条文本")
                elif hasattr(ocr_result, 'json'):
                    result_json = ocr_result.json
                    rec_texts = result_json.get('rec_texts', [])
                    rec_scores = result_json.get('rec_scores', [])
                    rec_polys = result_json.get('rec_polys', [])
                    logger.debug(f"结果类型: object with .json, 提取到 {len(rec_texts)} 条文本")
                else:
                    rec_texts = getattr(ocr_result, 'rec_texts', [])
                    rec_scores = getattr(ocr_result, 'rec_scores', [])
                    rec_polys = getattr(ocr_result, 'rec_polys', [])
                    logger.debug(f"结果类型: other, 提取到 {len(rec_texts)} 条文本")

                # 构建文本块
                for idx, text in enumerate(rec_texts):
                    confidence = rec_scores[idx] if idx < len(rec_scores) else 0.0
                    # 转换 numpy 数组为列表
                    if idx < len(rec_polys):
                        poly = rec_polys[idx]
                        bbox = poly.tolist() if hasattr(poly, 'tolist') else list(poly)
                    else:
                        bbox = []

                    blocks.append({
                        "text": text,
                        "bbox": bbox,
                        "confidence": float(confidence)
                    })
                    all_texts.append(text)

            # 计算页数
            page_count = len(result)

            logger.info(f"OCR 识别完成: {page_count} 页, {len(blocks)} 个文本块, 耗时 {inference_time:.2f} 秒")
            if all_texts:
                logger.info(f"识别的文本 (前 3 条): {all_texts[:3]}")
            else:
                logger.warning("未识别到任何文本!")

            return {
                "pageCount": page_count,
                "text": "\n".join(all_texts),
                "blocks": blocks,
                "inferenceTime": round(inference_time, 2),
                "source": "ocr"
            }

        except Exception as e:
            logger.error(f"OCR 推理失败: {str(e)}")
            raise RuntimeError(f"OCR 识别失败: {str(e)}")

    def is_initialized(self) -> bool:
        """
        检查模型是否已初始化

        Returns:
            模型是否已初始化
        """
        return self._initialized and self._model is not None


# 全局 OCR 引擎实例
ocr_engine = OCREngine()
