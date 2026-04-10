# -*- coding: utf-8 -*-
"""
NijiJourney 爬虫启动脚本
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.crawlers.nijijourney_crawler import NijijourneyCrawler


def main():
    """主函数"""
    print("="*60)
    print("NijiJourney Prompt 爬虫")
    print("="*60)
    print()
    print("使用说明：")
    print("1. 首次运行需要手动登录")
    print("2. 登录状态会保存到 nijijourney_auth_state.json")
    print("3. 数据会保存到 MySQL 的 data_xhs.midjourney_prompts 表")
    print("4. 支持时间范围过滤（在 nijijourney_config.py 中配置）")
    print("5. 排除视频和特定操作的 Prompt")
    print()
    print("按回车键开始...")
    input()

    # 运行爬虫
    crawler = NijijourneyCrawler()
    asyncio.run(crawler.start())


if __name__ == "__main__":
    main()
