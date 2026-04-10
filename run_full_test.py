# -*- coding: utf-8 -*-
"""运行完整 Midjourney 页面爬虫测试"""
import asyncio
from src.crawlers.nijijourney_crawler import NijijourneyCrawler

async def main():
    print("=" * 60)
    print("开始完整 Midjourney 页面爬虫测试")
    print("=" * 60)
    print()
    print("预期：获取 249 条数据（2026-03-25 到 2026-03-28）")
    print("预计耗时：约 10-15 分钟（200 次滚动）")
    print()
    print("第一条数据预期内容：")
    print("  时间：2026-03-28")
    print("  图片：https://cdn.midjourney.com/f60db171-97cf-4060-abe3-6a4bc2233265/0_0_640_N.webp...")
    print("  Prompt：dreamlike cozy illustration, a peaceful tea time...")
    print("  参数：7, 9:16, 200, alu89f2")
    print()

    crawler = NijijourneyCrawler()
    await crawler.start()

    print()
    print("=" * 60)
    print("爬虫执行完成")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
