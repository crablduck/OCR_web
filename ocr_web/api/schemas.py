"""数据模型定义

使用 Pydantic 定义请求和响应模型,严格保持与 Java 接口的兼容性
"""
from typing import List, Optional, Any
from pydantic import BaseModel, Field


class OCRRequest(BaseModel):
    """
    OCR 请求模型

    对应 Java: @PostMapping("/doc") 的请求体

    保持 Java 命名风格: filePath (驼峰命名)
    """
    filePath: str = Field(
        ...,
        description="文件路径,如: WebAnnexFile/349057407209541/2026/file.doc",
        example="WebAnnexFile/349057407209541/2026/698d4749782ee96e2943bb46.doc"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "filePath": "WebAnnexFile/349057407209541/2026/document.docx"
            }
        }


class OCRBlock(BaseModel):
    """
    OCR 文本块模型

    包含识别的文本、坐标和置信度
    """
    text: str = Field(..., description="识别的文本内容")
    bbox: Optional[List[List[int]]] = Field(
        default=None,
        description="边界框坐标 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]"
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度 (0-1)")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "示例文本",
                "bbox": [[100, 50], [200, 50], [200, 80], [100, 80]],
                "confidence": 0.95
            }
        }


class OCRData(BaseModel):
    """
    OCR 响应数据模型

    包含完整的识别结果
    """
    text: str = Field(..., description="识别的完整文本")
    blocks: List[OCRBlock] = Field(..., description="文本块列表")
    inferenceTime: float = Field(..., description="推理耗时(秒)")

    # 可选字段
    source: Optional[str] = Field(
        default=None,
        description="数据源 (如: ocr, docx_extraction)"
    )
    pageCount: Optional[int] = Field(
        default=None,
        description="页数(针对 PDF 等多页文档)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "text": "识别的完整文本内容...",
                "blocks": [
                    {
                        "text": "第一行文本",
                        "bbox": [[100, 50], [200, 50], [200, 80], [100, 80]],
                        "confidence": 0.98
                    }
                ],
                "inferenceTime": 0.63,
                "source": "ocr",
                "pageCount": 1
            }
        }


class OCRResponse(BaseModel):
    """
    OCR 响应模型

    对应 Java: 统一的响应格式 {code, message, data}

    保持与 Java 版本的完全兼容
    """
    code: int = Field(..., description="响应码, 200=成功, 其他=失败")
    message: str = Field(..., description="响应消息")
    data: Optional[OCRData] = Field(default=None, description="OCR 识别结果")

    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "success",
                "data": {
                    "text": "识别的完整文本内容...",
                    "blocks": [
                        {
                            "text": "第一行文本",
                            "bbox": [[100, 50], [200, 50], [200, 80], [100, 80]],
                            "confidence": 0.98
                        }
                    ],
                    "inferenceTime": 0.63,
                    "source": "ocr"
                }
            }
        }


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    version: str = Field(..., description="版本号")
    ocr_initialized: bool = Field(..., description="OCR 引擎是否已初始化")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "ocr_initialized": True
            }
        }


class ErrorResponse(BaseModel):
    """错误响应模型"""
    code: int = Field(..., description="错误码")
    message: str = Field(..., description="错误消息")
    detail: Optional[str] = Field(default=None, description="详细错误信息")

    class Config:
        json_schema_extra = {
            "example": {
                "code": 404,
                "message": "文件不存在",
                "detail": "无法找到文件: /app/WebAnnexFile/test/file.doc"
            }
        }
