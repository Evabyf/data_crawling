# -*- coding: utf-8 -*-
"""
小红书数据爬取配置文件
"""

import pymysql.cursors
from pathlib import Path
from .progress import XHS_PROGRESS_CONFIG

# 获取项目根目录
project_root = Path(__file__).parent.parent.parent

# MySQL数据库配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'data_xhs',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

# 数据库表名
TABLE_NAME = 'note_infos'

# 小红书创作平台URL
BASE_URL = 'https://creator.xiaohongshu.com/new/note-manager'

# Playwright配置
BROWSER_CONFIG = {
    'headless': False,  # 显示浏览器窗口，便于调试
    'timeout': 30000,   # 超时时间30秒
    'channel': 'chrome',  # 浏览器类型：'chrome', 'msedge', 'chromium'(默认)
}

# 登录状态保存文件
AUTH_STATE_FILE = str(project_root / 'data' / 'auth_state.json')

# 风控参数
ANTI_DETECTION_CONFIG = {
    'min_delay': 1,      # 最小延时1秒（滚动之间的延时）
    'max_delay': 3,      # 最大延时3秒
    'retry_times': 3,    # 失败重试次数
    'scroll_delay': 2,   # 滚动后等待加载的时间2秒
    'scroll_load_delay': 2,  # 滚动到特定位置后等待加载的时间
}

# 进度显示配置（使用统一的进度配置）
PROGRESS_CONFIG = XHS_PROGRESS_CONFIG
