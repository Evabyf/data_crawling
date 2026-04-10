# -*- coding: utf-8 -*-
"""
测试时间解析功能
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.crawlers.nijijourney_crawler import NijijourneyCrawler

def test_time_parsing():
    """测试时间解析"""
    print("=" * 60)
    print("时间解析测试")
    print("=" * 60)

    crawler = NijijourneyCrawler()

    # 配置的时间范围
    print(f"\n配置的时间范围: {crawler.start_date.strftime('%Y-%m-%d %H:%M:%S')} - {crawler.end_date.strftime('%Y-%m-%d %H:%M:%S')}")

    test_cases = [
        ("Today", "今天"),
        ("Yesterday", "昨天"),
        ("2 days ago", "2天前"),
        ("mar 28, 2026", "具体日期-3月28日"),
        ("mar 27, 2026", "具体日期-3月27日"),
        ("mar 26, 2026", "具体日期-3月26日"),
    ]

    print("\n解析结果:")
    for time_text, description in test_cases:
        parsed = crawler.parse_time_text(time_text)
        parsed_str = parsed.strftime('%Y-%m-%d %H:%M:%S')
        in_range = crawler.is_within_time_range(parsed)
        status = "[范围内]" if in_range else "[范围外]"

        print(f"{description:15s} '{time_text}' -> {parsed_str} {status}")

    print("\n测试完成！")
    crawler.db.close()

if __name__ == "__main__":
    test_time_parsing()
