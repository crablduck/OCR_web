"""OCR 服务启动入口

在 PyCharm 中运行此文件来启动服务
"""
import sys
from pathlib import Path

# 将项目根目录添加到 sys.path，使 Python 能识别 ocr_web 包
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

import uvicorn
from api.main import app
from api.config import settings

if __name__ == "__main__":
    # 打印配置信息
    settings.print_config()

    # 使用配置启动服务
    uvicorn.run(
        "api.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=True,
        log_level=settings.log_level.lower()
    )
