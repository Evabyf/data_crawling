# -*- coding: utf-8 -*-
"""
NijiJourney 数据爬取配置文件
"""

import pymysql.cursors
from pathlib import Path
from .progress import MIDJOURNEY_PROGRESS_CONFIG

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
TABLE_NAME = 'midjourney_prompts'

# NijiJourney 配置
PLATFORM_CONFIG = {
    'platform_name': 'NijiJourney',
    'item_name': 'Prompt',
    'base_url': 'https://www.midjourney.com/imagine',
    'auth_state_file': str(project_root / 'data' / 'nijijourney_auth_state.json'),
    'viewport': {'width': 1920, 'height': 1080},

    # 浏览器配置
    'browser_config': {
        'headless': False,
        'timeout': 60000,
        'channel': 'chrome',  # 'chrome', 'msedge', 'chromium'
        'args': [
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-web-security',
            '--disable-features=IsolateOrigins,site-per-process',
        ]
    },

    # 浏览器上下文配置
    'context_config': {
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'locale': 'en-US',
        'timezone_id': 'America/New_York',
        'viewport': {'width': 1920, 'height': 1080},
        'ignore_https_errors': True,
    },

    # 风控参数
    'anti_detection_config': {
        'min_delay': 1,          # 最小延时3秒
        'max_delay': 3,          # 最大延时5秒
        'max_scrolls': 200,      # 最大滚动次数（增加到200次）
        'max_no_data': 5,        # 连续无数据最大次数
        'scroll_load_delay': 3,   # 滚动后等待加载的时间
    },

    # 进度显示配置（使用统一的进度配置）
    'progress_config': MIDJOURNEY_PROGRESS_CONFIG,

    # 时间范围配置
    'time_range': {
        'start_date': '2026-03-29',  # 开始时间 YYYY-MM-DD
        'end_date': '2026-04-10',    # 结束时间 YYYY-MM-DD
    },
}

# 需要排除的操作类型
EXCLUDED_OPERATIONS = ['排除', '扩图', '编辑', '放大', 'Upscale', 'Pan', 'Zoom']

# 需要排除的视频标识
VIDEO_INDICATORS = ['video', '.mp4', '.mov', '.webm', '.avi']
