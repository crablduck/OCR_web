"""远程文件下载服务

支持从文件服务器 HTTP URL 下载文件到本地临时目录
"""
import os
import httpx
import logging
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin
from api.config import settings

logger = logging.getLogger(__name__)


class FileDownloader:
    """文件下载器"""

    def __init__(self):
        self.client = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.client = httpx.AsyncClient(
            timeout=settings.file_server_timeout,
            headers=settings.file_server_headers  # 使用配置的 headers
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.client:
            await self.client.aclose()

    async def download_file(
        self,
        file_path: str,
        save_to_local: bool = False
    ) -> tuple[bytes, Optional[str]]:
        """
        从文件服务器下载文件

        Args:
            file_path: 文件相对路径,如 "WebAnnexFile/349057407209541/2026/doc.pdf"
            save_to_local: 是否保存到临时文件(大文件推荐)

        Returns:
            (文件内容, 临时文件路径(如果save_to_local=True))

        Raises:
            httpx.HTTPError: 下载失败
            ValueError: 文件路径无效
        """
        # 构建完整的下载 URL
        download_url = self._build_url(file_path)

        logger.info(f"下载文件: {download_url}")

        try:
            response = await self.client.get(download_url)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")
            content_length = response.headers.get("content-length", "0")

            logger.info(
                f"下载成功: {content_length} bytes, "
                f"Content-Type: {content_type}"
            )

            if save_to_local:
                # 保存到临时文件
                suffix = Path(file_path).suffix
                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=suffix
                ) as tmp_file:
                    tmp_file.write(response.content)
                    tmp_path = tmp_file.name

                logger.info(f"临时文件已保存: {tmp_path}")
                return response.content, tmp_path
            else:
                return response.content, None

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP 错误: {e.response.status_code} - {e.request.url}")
            raise
        except httpx.RequestError as e:
            logger.error(f"请求错误: {e}")
            raise

    def _build_url(self, file_path: str) -> str:
        """
        构建完整的文件下载 URL

        Args:
            file_path: 文件相对路径

        Returns:
            完整的 HTTP URL
        """
        clean_path = file_path.lstrip("/")
        base_url = settings.file_server_url.rstrip("/")

        # 检查是否需要添加 WebAnnexFile 前缀
        if not clean_path.startswith("WebAnnexFile/"):
            full_path = f"{base_url}/WebAnnexFile/{clean_path}"
        else:
            full_path = f"{base_url}/{clean_path}"

        return full_path

    @staticmethod
    def cleanup_temp_file(temp_path: str) -> None:
        """
        清理临时文件

        Args:
            temp_path: 临时文件路径
        """
        try:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)
                logger.info(f"临时文件已删除: {temp_path}")
        except Exception as e:
            logger.warning(f"删除临时文件失败: {e}")


# 全局下载器实例
file_downloader = FileDownloader()


async def download_with_context(file_path: str, save_to_local: bool = True) -> tuple[bytes, str]:
    """
    便捷函数：使用上下文管理器下载文件

    Args:
        file_path: 文件相对路径
        save_to_local: 是否保存到临时文件

    Returns:
        (文件内容, 临时文件路径)
    """
    async with file_downloader as downloader:
        content, temp_path = await downloader.download_file(file_path, save_to_local)
        return content, temp_path
