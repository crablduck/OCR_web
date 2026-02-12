"""配置管理模块

映射 Java application.yml 配置
支持通过环境变量或 .env 文件配置
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """应用配置

    对应 Java application.yml 中的 config 节点
    支持通过环境变量或 .env 文件配置
    """

    # ==================== 文件服务器配置 ====================
    # 是否启用远程下载模式 (true=从HTTP下载, false=本地文件)
    use_remote_download: bool = True

    # 文件服务器 URL 前缀
    file_server_url: str = "http://172.16.2.244:35003/fileupload/"

    # 文件服务器访问超时时间(秒)
    file_server_timeout: int = 30

    # HTTP 请求头 (可选,用于鉴权等)
    file_server_headers: dict = {
        "User-Agent": "OCR-Service/1.0"
    }

    # ==================== 文件路径配置 ====================
    # 对应 Java: config.WebAnnexFilePath
    # 文件服务器本地挂载路径
    web_annex_file_path: str = "D:/WebAnnexFile"

    # 对应 Java: config.DataBackupFilePath
    data_backup_file_path: str = "DataBackupFile"

    # 对应 Java: config.TemporaryFilePath
    temporary_file_path: str = "TemporaryFile"

    # ==================== OCR 配置 ====================
    # 是否使用 GPU
    ocr_use_gpu: bool = Field(default=True, alias="ENABLE_GPU")

    # OCR 语言 (ch=中文, en=英文)
    ocr_lang: str = Field(default="ch", alias="OCR_LANG")

    # 是否使用角度分类器
    ocr_use_angle_cls: bool = True

    # ==================== 服务配置 ====================
    # 服务端口 (对应 Java: server.port)
    server_port: int = Field(default=8000, alias="PORT")

    # 服务主机
    server_host: str = Field(default="0.0.0.0", alias="HOST")

    # 日志级别
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # ==================== 安全配置 ====================
    # 最大文件大小 (MB)
    max_file_size_mb: int = Field(default=100, alias="MAX_FILE_SIZE_MB")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True  # 允许同时使用字段名和别名
    )

    def get_file_url(self, file_path: str) -> str:
        """
        拼接完整的文件访问 URL

        Args:
            file_path: 相对文件路径,如 "WebAnnexFile/349057407209541/2026/document.docx"

        Returns:
            完整的文件访问 URL

        Example:
            >>> settings = Settings()
            >>> url = settings.get_file_url("WebAnnexFile/349057407209541/2026/doc.pdf")
            >>> "http://172.16.2.244:35003/fileupload/WebAnnexFile/349057407209541/2026/doc.pdf"
        """
        clean_path = file_path.lstrip("/")
        base_url = self.file_server_url.rstrip("/")
        return f"{base_url}/{clean_path}"

    def print_config(self):
        """打印当前配置信息(启动时调用)"""
        print("=" * 50)
        print("OCR 服务配置")
        print("=" * 50)
        print(f"文件获取模式: {'远程HTTP下载' if self.use_remote_download else '本地文件路径'}")
        print(f"文件服务器 URL: {self.file_server_url}")
        print(f"文件存储根目录: {self.web_annex_file_path}")
        print(f"单文件最大大小: {self.max_file_size_mb} MB")
        print(f"GPU 加速: {'启用' if self.ocr_use_gpu else '禁用'}")
        print(f"OCR 语言: {self.ocr_lang}")
        print(f"服务地址: {self.server_host}:{self.server_port}")
        print("=" * 50)


# 全局配置实例
settings = Settings()


def get_web_annex_path(file_path: str) -> str:
    """
    获取 WebAnnexFile 完整路径

    对应 Java: ConfigValueUtil.getWebAnnexFilePath()

    Args:
        file_path: 相对文件路径

    Returns:
        完整文件路径
    """
    base_path = settings.web_annex_file_path
    if not base_path.endswith(os.sep):
        base_path = base_path + os.sep
    return os.path.join(base_path, file_path)
