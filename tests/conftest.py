# -*- coding: utf-8 -*-
"""
测试配置文件
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# 测试配置
TEST_CONFIG = {
    'data_dir': project_root / 'data',
    'auth_state_file': project_root / 'data' / 'nijijourney_auth_state.json',
    'api_response_file': project_root / 'data' / 'api_response.json',
}


def pytest_configure(config):
    """Pytest 配置钩子"""
    # 可以在这里添加全局测试配置
    pass
