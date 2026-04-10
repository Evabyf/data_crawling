# -*- coding: utf-8 -*-
"""
统一的进度条配置
"""

from pathlib import Path

# 获取项目根目录
project_root = Path(__file__).parent.parent.parent


# 通用进度条配置
COMMON_PROGRESS_CONFIG = {
    'bar_format': '{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]'
}

# 小红书进度条配置
XHS_PROGRESS_CONFIG = {
    **COMMON_PROGRESS_CONFIG,
    'desc': '小红书爬取进度',
    'unit': '篇',
}

# Midjourney 进度条配置
MIDJOURNEY_PROGRESS_CONFIG = {
    **COMMON_PROGRESS_CONFIG,
    'desc': 'Midjourney爬取进度',
    'unit': '条',
}

# API 爬虫进度条配置
API_PROGRESS_CONFIG = {
    **COMMON_PROGRESS_CONFIG,
    'desc': 'API爬取进度',
    'unit': '条',
}


def get_progress_config(platform: str):
    """
    根据平台获取进度条配置

    Args:
        platform: 平台名称 ('xhs', 'midjourney', 'api')

    Returns:
        dict: 进度条配置字典
    """
    config_map = {
        'xhs': XHS_PROGRESS_CONFIG,
        'midjourney': MIDJOURNEY_PROGRESS_CONFIG,
        'api': API_PROGRESS_CONFIG,
    }

    return config_map.get(platform, COMMON_PROGRESS_CONFIG)
