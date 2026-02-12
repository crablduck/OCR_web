"""文件路径解析工具

映射 Java FilePathUtil 和 ConfigValueUtil 的路径处理逻辑
"""
import os
from api.config import settings


def resolve_web_annex_path(file_path: str) -> str:
    """
    解析 WebAnnexFile 路径

    对应 Java: ConfigValueUtil.getWebAnnexFilePath() + FilePathUtil 处理

    Args:
        file_path: WebAnnexFile/349057407209541/2026/file.doc
                  或 349057407209541/2026/file.doc

    Returns:
        实际文件系统路径

    Examples:
        >>> resolve_web_annex_path("WebAnnexFile/test/file.doc")
        "/app/WebAnnexFile/test/file.doc"

        >>> resolve_web_annex_path("test/file.doc")
        "/app/WebAnnexFile/test/file.doc"
    """
    if not file_path:
        raise ValueError("文件路径不能为空")

    # 移除 WebAnnexFile/ 前缀(如果存在)
    if file_path.startswith("WebAnnexFile/"):
        relative_path = file_path[len("WebAnnexFile/"):]
    elif file_path.startswith("WebAnnexFile\\"):
        relative_path = file_path[len("WebAnnexFile\\"):]
    else:
        relative_path = file_path

    # 获取基础路径
    base_path = settings.web_annex_file_path

    # 构建完整路径
    full_path = os.path.join(base_path, relative_path)

    # 规范化路径(处理 .. 和其他安全问题)
    full_path = os.path.normpath(full_path)

    # 确保路径在允许的基础目录下(防止路径遍历攻击)
    real_base_path = os.path.realpath(base_path)
    real_full_path = os.path.realpath(full_path)

    if not real_full_path.startswith(real_base_path):
        raise ValueError(
            f"非法的文件路径: {file_path} "
            f"(解析后的路径不在允许的目录内)"
        )

    return real_full_path


def get_file_extension(file_path: str) -> str:
    """
    获取文件扩展名(小写)

    Args:
        file_path: 文件路径

    Returns:
        扩展名(如: .docx, .pdf)
    """
    _, ext = os.path.splitext(file_path)
    return ext.lower()


def is_supported_image_format(file_path: str) -> bool:
    """
    检查是否为支持的图片格式

    Args:
        file_path: 文件路径

    Returns:
        是否为支持的图片格式
    """
    supported_formats = {
        '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif',
        '.gif', '.webp'
    }
    return get_file_extension(file_path) in supported_formats


def is_supported_document_format(file_path: str) -> bool:
    """
    检查是否为支持的文档格式

    Args:
        file_path: 文件路径

    Returns:
        是否为支持的文档格式
    """
    supported_formats = {
        '.doc', '.docx', '.pdf'
    }
    return get_file_extension(file_path) in supported_formats


def is_supported_format(file_path: str) -> bool:
    """
    检查是否为支持的格式(图片或文档)

    Args:
        file_path: 文件路径

    Returns:
        是否为支持的格式
    """
    return (is_supported_image_format(file_path) or
            is_supported_document_format(file_path))
