"""图片处理器

处理各种格式的图片文件,调用 OCR 引擎进行识别
"""
import os
import logging
from typing import Dict
from services.ocr_engine import ocr_engine
from api.utils.file_path import is_supported_image_format

logger = logging.getLogger(__name__)


class ImageProcessor:
    """图片处理器

    支持的格式: JPG, PNG, BMP, TIFF, GIF 等
    """

    async def process(self, image_path: str) -> Dict:
        """
        处理图片文件

        Args:
            image_path: 图片文件路径

        Returns:
            {
                "text": "识别的文本",
                "blocks": [...],
                "inferenceTime": 0.63,
                "source": "ocr"
            }

        Raises:
            ValueError: 如果文件格式不支持
            RuntimeError: 如果 OCR 识别失败
        """
        # 检查文件格式
        if not is_supported_image_format(image_path):
            raise ValueError(
                f"不支持的图片格式: {os.path.splitext(image_path)[1]}"
            )

        # 检查文件是否存在
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        logger.info(f"处理图片: {image_path}")

        # 调用 OCR 引擎进行识别
        result = await ocr_engine.predict(image_path)

        logger.info(
            f"图片处理完成: {len(result['blocks'])} 个文本块, "
            f"耗时 {result['inferenceTime']} 秒"
        )

        return result


# 全局图片处理器实例
image_processor = ImageProcessor()
