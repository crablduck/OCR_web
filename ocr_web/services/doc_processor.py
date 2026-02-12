"""文档处理器 (PaddleOCR 3.4.0 简化版)

处理 .docx/.pdf 等文档文件
PDF 文件直接使用 PaddleOCR 内置支持,无需手动转换
"""
import os
import logging
from typing import Dict
from services.ocr_engine import ocr_engine
from api.utils.file_path import is_supported_document_format

logger = logging.getLogger(__name__)


class DocProcessor:
    """
    文档处理器 (PaddleOCR 3.4.0 版本)

    支持的格式:
    - .docx: 直接提取文本
    - .pdf: 直接使用 PaddleOCR 内置支持(无需 pdf2image)
    - .doc: 提示转换为 .docx

    简化:
    - PDF 处理无需手动转图片
    - 减少依赖: 移除 pdf2image
    - 减少代码: 删除临时文件管理逻辑
    """

    async def process(self, file_path: str) -> Dict:
        """
        处理文档文件

        Args:
            file_path: 文档文件路径

        Returns:
            {
                "text": "识别的文本",
                "blocks": [...],
                "inferenceTime": 0.63,
                "source": "docx_extraction" | "ocr"
            }

        Raises:
            ValueError: 如果文件格式不支持
            FileNotFoundError: 如果文件不存在
        """
        # 检查文件格式
        if not is_supported_document_format(file_path):
            ext = os.path.splitext(file_path)[1]
            raise ValueError(
                f"不支持的文档格式: {ext}"
            )

        # 检查文件是否存在
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文档文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()

        logger.info(f"处理文档: {file_path} (格式: {ext})")

        if ext == '.docx':
            return await self._process_docx(file_path)
        elif ext == '.pdf':
            # PaddleOCR 3.4.0 内置 PDF 支持,直接处理
            return await ocr_engine.predict(file_path)
        elif ext == '.doc':
            # 老版本的 .doc 格式
            return await self._process_doc(file_path)
        else:
            raise ValueError(f"不支持的文档格式: {ext}")

    async def _process_docx(self, file_path: str) -> Dict:
        """
        处理 DOCX 文件

        使用 python-docx 直接提取文本,无需 OCR

        Args:
            file_path: DOCX 文件路径

        Returns:
            识别结果
        """
        try:
            from docx import Document

            doc = Document(file_path)

            # 提取所有段落文本
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)

            # 提取表格文本
            tables = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join([cell.text for cell in row.cells])
                    if row_text.strip():
                        tables.append(row_text)

            # 合并所有文本
            all_text = paragraphs + tables
            full_text = "\n".join(all_text)

            logger.info(
                f"DOCX 处理完成: {len(paragraphs)} 个段落, "
                f"{len(tables)} 个表格"
            )

            return {
                "text": full_text,
                "blocks": [
                    {
                        "text": text,
                        "bbox": None,
                        "confidence": 1.0
                    }
                    for text in all_text
                ],
                "inferenceTime": 0.0,
                "source": "docx_extraction"
            }

        except Exception as e:
            logger.error(f"DOCX 处理失败: {str(e)}")
            raise RuntimeError(f"DOCX 文件解析失败: {str(e)}")

    async def _process_doc(self, file_path: str) -> Dict:
        """
        处理老版本的 DOC 文件

        老版本的 .doc 格式需要额外的库支持(如 antiword),
        这里建议用户转换为 .docx 格式

        Args:
            file_path: DOC 文件路径

        Returns:
            错误提示
        """
        logger.warning(f"检测到老版本 DOC 文件: {file_path}")

        return {
            "text": "",
            "blocks": [],
            "inferenceTime": 0.0,
            "source": "error",
            "error": (
                "不支持老版本的 .doc 格式,请将其转换为 .docx 格式。"
                "可以在 Microsoft Word 或 LibreOffice 中打开并另存为 .docx 格式。"
            )
        }


# 全局文档处理器实例
doc_processor = DocProcessor()
