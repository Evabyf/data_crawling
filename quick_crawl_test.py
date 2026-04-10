# -*- coding: utf-8 -*-
"""
快速测试 NijiJourney 爬虫功能
只爬取少量数据进行验证
"""

import sys
import asyncio
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.crawlers.nijijourney_crawler import NijijourneyCrawler
from src.core.db_manager import DatabaseManager
from src.config.nijijourney_config import MYSQL_CONFIG, TABLE_NAME

def print_data_summary():
    """打印当前数据摘要"""
    print("=" * 60)
    print("当前数据库数据摘要")
    print("=" * 60)

    db = DatabaseManager(MYSQL_CONFIG)
    db.table_name = TABLE_NAME

    try:
        with db.connection.cursor() as cursor:
            # 总数
            cursor.execute(f"SELECT COUNT(*) as total FROM `{db.db_name}`.`{db.table_name}`")
            total = cursor.fetchone()['total']
            print(f"总数据量: {total} 条")

            # 按日期分组
            cursor.execute(f"""
                SELECT
                    DATE(generation_time) as date,
                    COUNT(*) as count,
                    SUM(CASE WHEN DATE(create_db_time) = CURDATE() THEN 1 ELSE 0 END) as today_inserted
                FROM `{db.db_name}`.`{db.table_name}`
                GROUP BY DATE(generation_time)
                ORDER BY date DESC
                LIMIT 5
            """)
            results = cursor.fetchall()

            print("\n最近5天的数据:")
            for row in results:
                today_mark = " [今天新增]" if row['today_inserted'] > 0 else ""
                print(f"  {row['date']}: {row['count']} 条{today_mark}")

    except Exception as e:
        print(f"查询失败: {e}")
    finally:
        db.close()

async def quick_test():
    """快速测试爬虫"""
    print("=" * 60)
    print("NijiJourney 快速爬取测试")
    print("=" * 60)
    print()
    print("测试目标:")
    print("1. 验证时间范围过滤")
    print("2. 验证复合唯一键去重")
    print("3. 验证 INSERT/UPDATE 逻辑")
    print()
    print("按回车键开始... (Ctrl+C 取消)")
    input()

    try:
        # 创建爬虫实例
        crawler = NijijourneyCrawler()

        print(f"时间范围: {crawler.start_date.date()} - {crawler.end_date.date()}")
        print()

        # 开始爬取（只进行少量滚动）
        print("开始爬取（将只滚动少量次数进行测试）...")
        print()

        # 启动爬虫
        await crawler.start()

        print()
        print("=" * 60)
        print("爬取完成！")
        print("=" * 60)
        print()

        # 显示数据摘要
        print_data_summary()

    except KeyboardInterrupt:
        print("\n\n用户中断测试")
    except Exception as e:
        print(f"\n测试过程中出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(quick_test())
