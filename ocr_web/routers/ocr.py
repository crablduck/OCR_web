"""OCR 路由

提供与 Java 版本完全兼容的 OCR 接口

接口规范:
- URL: POST /ocr-server/ocr/doc
- 请求: {"filePath": "WebAnnexFile/..."}
- 响应: {code, message, data}

支持两种模式:
- 本地模式: 直接读取本地文件系统
- 远程模式: 从文件服务器 HTTP 下载后处理
"""
import os
import logging
from fastapi import APIRouter, HTTPException, status
from api.schemas import OCRRequest, OCRResponse, OCRData
from api.config import settings
from api.utils.file_path import (
    resolve_web_annex_path,
    is_supported_format,
    is_supported_image_format,
    is_supported_document_format
)
from services.image_processor import image_processor
from services.doc_processor import doc_processor
from services.file_downloader import download_with_context, FileDownloader

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/ocr-server/ocr/doc",
    response_model=OCRResponse,
    summary="OCR 文档识别",
    description="对文档进行 OCR 识别,支持图片、PDF、DOCX 等格式"
)
async def ocr_doc(request: OCRRequest) -> OCRResponse:
    """
    OCR 文档识别接口

    **完全兼容 Java 版本的接口规范**

    ## 请求格式
    ```json
    {
      "filePath": "WebAnnexFile/349057407209541/2026/document.docx"
    }
    ```

    ## 响应格式 (成功)
    ```json
    {
      "code": 200,
      "message": "success",
      "data": {
        "text": "识别的完整文本",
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

    ## 响应格式 (失败)
    ```json
    {
      "code": 404,
      "message": "文件不存在",
      "data": null
    }
    ```

    ## 支持的文件格式
    - 图片: JPG, PNG, BMP, TIFF, GIF
    - 文档: DOCX, PDF
    - DOC 格式建议转换为 DOCX

    ## 错误码
    - 200: 成功
    - 400: 请求参数错误
    - 404: 文件不存在
    - 500: 服务器内部错误
    """
    try:
        # ==================== 1. 参数验证 ====================
        file_path = request.filePath
        if not file_path:
            logger.warning("请求缺少 filePath 参数")
            return OCRResponse(
                code=400,
                message="filePath 参数不能为空",
                data=None
            )

        logger.info(f"收到 OCR 请求: {file_path}")

        # ==================== 2. 获取文件路径 (支持本地和远程两种模式) ====================
        temp_file_path = None  # 用于跟踪临时文件(远程模式)
        actual_path = None  # 实际处理的文件路径

        try:
            if settings.use_remote_download:
                # ===== 远程模式: 从 HTTP 下载文件 =====
                logger.info(f"使用远程下载模式: {settings.file_server_url}")
                download_url = settings.get_file_url(file_path)
                logger.info(f"下载 URL: {download_url}")

                try:
                    # 使用上下文管理器下载文件
                    _, temp_file_path = await download_with_context(
                        file_path,
                        save_to_local=True
                    )
                    actual_path = temp_file_path
                    logger.info(f"文件已下载到临时目录: {actual_path}")

                except Exception as e:
                    logger.error(f"文件下载失败: {str(e)}")
                    return OCRResponse(
                        code=404,
                        message=f"文件下载失败: {str(e)}",
                        data=None
                    )
            else:
                # ===== 本地模式: 直接读取文件系统 =====
                logger.info(f"使用本地文件模式: {settings.web_annex_file_path}")
                try:
                    actual_path = resolve_web_annex_path(file_path)
                except ValueError as e:
                    logger.warning(f"路径解析失败: {str(e)}")
                    return OCRResponse(
                        code=400,
                        message=f"非法的文件路径: {str(e)}",
                        data=None
                    )

                # 文件存在性检查
                if not os.path.exists(actual_path):
                    logger.warning(f"文件不存在: {actual_path}")
                    return OCRResponse(
                        code=404,
                        message=f"文件不存在: {file_path}",
                        data=None
                    )

                if not os.path.isfile(actual_path):
                    logger.warning(f"路径不是文件: {actual_path}")
                    return OCRResponse(
                        code=400,
                        message=f"路径不是有效的文件: {file_path}",
                        data=None
                    )

            # ==================== 3. 文件格式检查 ====================
            if not is_supported_format(actual_path):
                ext = os.path.splitext(actual_path)[1]
                logger.warning(f"不支持的文件格式: {ext}")
                return OCRResponse(
                    code=400,
                    message=f"不支持的文件格式: {ext}",
                    data=None
                )

            # ==================== 4. 文件大小检查 ====================
            file_size = os.path.getsize(actual_path)
            max_size = settings.max_file_size_mb * 1024 * 1024  # 从配置读取
            if file_size > max_size:
                logger.warning(f"文件过大: {file_size} bytes")
                return OCRResponse(
                    code=400,
                    message=f"文件过大({file_size / 1024 / 1024:.2f} MB),最大支持 {settings.max_file_size_mb} MB",
                    data=None
                )

            # ==================== 5. 根据文件类型处理 ====================
            ext = os.path.splitext(actual_path)[1].lower()

            try:
                if ext in ['.doc', '.docx', '.pdf']:
                    # 文档文件
                    logger.info(f"处理文档文件: {ext}")
                    result_data = await doc_processor.process(actual_path)
                elif is_supported_image_format(actual_path):
                    # 图片文件
                    logger.info(f"处理图片文件: {ext}")
                    result_data = await image_processor.process(actual_path)
                else:
                    # 理论上不会到这里(前面已检查)
                    return OCRResponse(
                        code=400,
                        message=f"不支持的文件格式: {ext}",
                        data=None
                    )

                # ==================== 6. 检查是否有错误 ====================
                if result_data.get('error'):
                    logger.warning(f"处理返回错误: {result_data['error']}")
                    return OCRResponse(
                        code=400,
                        message=result_data['error'],
                        data=None
                    )

                # ==================== 7. 返回成功响应 ====================
                logger.info(
                    f"OCR 识别成功: {len(result_data.get('blocks', []))} 个文本块, "
                    f"耗时 {result_data.get('inferenceTime', 0)} 秒"
                )

                return OCRResponse(
                    code=200,
                    message="success",
                    data=OCRData(**result_data)
                )

            except FileNotFoundError as e:
                logger.error(f"文件不存在: {str(e)}")
                return OCRResponse(
                    code=404,
                    message=f"文件不存在: {str(e)}",
                    data=None
                )

            except ValueError as e:
                logger.error(f"文件格式错误: {str(e)}")
                return OCRResponse(
                    code=400,
                    message=str(e),
                    data=None
                )

            except Exception as e:
                logger.error(f"处理失败: {str(e)}", exc_info=True)
                return OCRResponse(
                    code=500,
                    message=f"处理失败: {str(e)}",
                    data=None
                )

        finally:
            # ==================== 清理临时文件 (远程模式) ====================
            if temp_file_path:
                FileDownloader.cleanup_temp_file(temp_file_path)

    except Exception as e:
        # 捕获所有未预期的异常
        logger.error(f"OCR 接口异常: {str(e)}", exc_info=True)
        return OCRResponse(
            code=500,
            message=f"服务器内部错误: {str(e)}",
            data=None
        )
