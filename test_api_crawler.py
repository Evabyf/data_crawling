# -*- coding: utf-8 -*-
"""
测试api_crawler修改是否生效
"""

from src.crawlers.api_crawler import ApiCrawler
import inspect

# 检查ApiCrawler类的docstring
crawler_class = ApiCrawler
docstring = crawler_class.__doc__

print("=" * 60)
print("检查ApiCrawler版本")
print("=" * 60)
print(f"类文档字符串: {docstring}")

if "v2.0" in docstring:
    print("✓ 检测到版本v2.0 - 代码已更新")
else:
    print("✗ 未检测到版本v2.0 - 可能是旧版本")

print()

# 检查start方法的代码
print("=" * 60)
print("检查start方法开头代码")
print("=" * 60)
start_source = inspect.getsource(crawler_class.start)
first_lines = start_source.split('\n')[:10]
for i, line in enumerate(first_lines, 1):
    print(f"{i}: {line}")
