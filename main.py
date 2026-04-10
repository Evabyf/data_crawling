# -*- coding: utf-8 -*-
"""
多平台数据爬虫启动脚本
支持命令行参数选择爬取平台
"""

import asyncio
import sys
import argparse
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.crawlers.xhs_crawler import XiaohongshuCrawler
from src.crawlers.nijijourney_crawler import NijijourneyCrawler
from src.crawlers.api_crawler import ApiCrawler


def print_xhs_usage():
    """打印小红书爬虫使用说明"""
    print("="*60)
    print("小红书笔记爬虫")
    print("="*60)
    print()
    print("使用说明：")
    print("1. 首次运行需要手动登录")
    print("2. 登录状态会保存到 data/auth_state.json")
    print("3. 数据会保存到 MySQL 的 data_xhs.note_infos 表")
    print("4. 支持 Chrome、Edge、Chromium 浏览器")
    print("5. 自动去重和更新数据")
    print()


def print_midjourney_usage():
    """打印Midjourney爬虫使用说明"""
    print("="*60)
    print("Midjourney/NijiJourney Prompt 爬虫（页面模式）")
    print("="*60)
    print()
    print("使用说明：")
    print("1. 首次运行需要手动登录")
    print("2. 登录状态会保存到 data/nijijourney_auth_state.json")
    print("3. 数据会保存到 MySQL 的 data_xhs.midjourney_prompts 表")
    print("4. 支持时间范围过滤（在配置文件中设置）")
    print("5. 排除视频和特定操作的 Prompt")
    print()


def print_api_usage():
    """打印API爬虫使用说明"""
    print("="*60)
    print("Midjourney API 爬虫（API模式）")
    print("="*60)
    print()
    print("使用说明：")
    print("1. 首次运行需要手动登录")
    print("2. 登录状态会保存到 data/nijijourney_auth_state.json")
    print("3. 数据会保存到 MySQL 的 data_xhs.midjourney_prompts 表")
    print("4. 直接调用 Midjourney API 获取数据")
    print()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='多平台数据爬虫',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py xhs              # 爬取小红书数据
  python main.py mid             # 爬取Midjourney数据（页面模式）
  python main.py api             # 爬取Midjourney数据（API模式）
  python main.py --list          # 查看所有可用平台
        """
    )

    parser.add_argument(
        'platform',
        nargs='?',
        choices=['xhs', 'mid', 'api', 'list'],
        help='选择爬取平台: xhs(小红书), mid(Midjourney页面), api(Midjourney API), list(查看列表)'
    )

    args = parser.parse_args()

    # 如果没有参数，显示帮助
    if not args.platform:
        parser.print_help()
        return

    # 显示平台列表
    if args.platform == 'list':
        print("\n可用平台列表:")
        print("  xhs   - 小红书 (Xiaohongshu)")
        print("  mid   - Midjourney/NijiJourney (页面模式)")
        print("  api   - Midjourney (API模式)")
        print("\n使用方法:")
        print("  python main.py xhs")
        print("  python main.py mid")
        print("  python main.py api")
        return

    # 启动对应的爬虫
    if args.platform == 'xhs':
        print_xhs_usage()
        print("按回车键开始...")
        input()
        crawler = XiaohongshuCrawler()
        asyncio.run(crawler.start())

    elif args.platform == 'mid':
        print_midjourney_usage()
        print("按回车键开始...")
        input()
        crawler = NijijourneyCrawler()
        asyncio.run(crawler.start())

    elif args.platform == 'api':
        print_api_usage()
        print("按回车键开始...")
        input()
        crawler = ApiCrawler()
        asyncio.run(crawler.start())


if __name__ == "__main__":
    main()
