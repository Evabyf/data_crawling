# -*- coding: utf-8 -*-
"""测试 Midjourney 页面爬虫"""
import asyncio
from src.crawlers.nijijourney_crawler import NijijourneyCrawler

async def main():
    print("=" * 60)
    print("开始测试 Midjourney 页面爬虫")
    print("=" * 60)
    print()

    crawler = NijijourneyCrawler()
    await crawler.start()

    print()
    print("=" * 60)
    print("爬虫执行完成")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
