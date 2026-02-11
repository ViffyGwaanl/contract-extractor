"""
API配置与工具函数
"""

import os
import sys
from pathlib import Path
from functools import lru_cache
from typing import Optional

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import Config, get_config


@lru_cache()
def get_app_config() -> Config:
    """获取应用配置（缓存）"""
    return get_config(str(PROJECT_ROOT / "config.yaml"))


def get_upload_dir() -> Path:
    """获取上传目录"""
    upload_dir = PROJECT_ROOT / "contracts"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def get_output_dir() -> Path:
    """获取输出目录"""
    output_dir = PROJECT_ROOT / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def get_db_path() -> Path:
    """获取数据库路径"""
    return PROJECT_ROOT / "output" / "contracts.db"


def allowed_file(filename: str) -> bool:
    """检查文件类型是否允许"""
    ALLOWED_EXTENSIONS = {
        '.md', '.markdown', '.txt',
        '.pdf',
        '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'
    }
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


def get_file_type(filename: str) -> str:
    """获取文件类型"""
    ext = Path(filename).suffix.lower()
    if ext in ['.md', '.markdown', '.txt']:
        return 'markdown'
    elif ext == '.pdf':
        return 'pdf'
    elif ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp']:
        return 'image'
    return 'unknown'
