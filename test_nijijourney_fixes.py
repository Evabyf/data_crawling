# -*- coding: utf-8 -*-
"""
测试 NijiJourney 爬虫修复功能
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.db_manager import DatabaseManager
from src.config.nijijourney_config import MYSQL_CONFIG, TABLE_NAME

def test_database_connection():
    """测试数据库连接"""
    print("=" * 60)
    print("测试 1: 数据库连接")
    print("=" * 60)

    try:
        db = DatabaseManager(MYSQL_CONFIG)
        db.table_name = TABLE_NAME
        db.create_table()
        db.ensure_composite_unique_index()
        print("[OK] 数据库连接成功")
        print(f"[OK] 表 {MYSQL_CONFIG['database']}.{TABLE_NAME} 已准备就绪")
        db.close()
        return True
    except Exception as e:
        print(f"[FAIL] 数据库连接失败: {e}")
        return False

def test_composite_unique_index():
    """测试复合唯一索引"""
    print("\n" + "=" * 60)
    print("测试 2: 复合唯一索引")
    print("=" * 60)

    try:
        db = DatabaseManager(MYSQL_CONFIG)
        db.table_name = TABLE_NAME

        with db.connection.cursor() as cursor:
            # 检查索引
            check_sql = f"""
            SELECT index_name, column_name
            FROM information_schema.STATISTICS
            WHERE table_schema = %s
              AND table_name = %s
              AND index_name = 'unique_url_prompt'
            """
            cursor.execute(check_sql, (MYSQL_CONFIG['database'], TABLE_NAME))
            results = cursor.fetchall()

            if results:
                print(f"[OK] 复合唯一索引已存在:")
                for row in results:
                    print(f"    - 索引: {row['index_name']}, 字段: {row['column_name']}")
            else:
                print("[FAIL] 复合唯一索引不存在，尝试添加...")
                if db.ensure_composite_unique_index():
                    print("[OK] 索引添加成功")

        db.close()
        return True
    except Exception as e:
        print(f"[FAIL] 索引检查失败: {e}")
        return False

def test_time_range_filter():
    """测试时间范围过滤"""
    print("\n" + "=" * 60)
    print("测试 3: 时间范围过滤")
    print("=" * 60)

    from src.crawlers.nijijourney_crawler import NijijourneyCrawler

    try:
        crawler = NijijourneyCrawler()

        # 测试一些时间
        test_cases = [
            ("Today", "今天"),
            ("Yesterday", "昨天"),
            ("2026-03-29", "今天"),
            ("2026-03-28", "昨天"),
            ("2026-03-01", "本月开始"),
        ]

        print(f"配置的时间范围: {crawler.start_date.date()} - {crawler.end_date.date()}")

        for time_text, description in test_cases:
            parsed_time = crawler.parse_time_text(time_text)
            within_range = crawler.is_within_time_range(parsed_time)
            status = "[OK]" if within_range else "[FAIL]"
            print(f"{status} {description:15s} -> {parsed_time.strftime('%Y-%m-%d')} ({'范围内' if within_range else '范围外'})")

        crawler.db.close()
        return True
    except Exception as e:
        print(f"[FAIL] 时间范围测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_insert_update_logic():
    """测试插入和更新逻辑"""
    print("\n" + "=" * 60)
    print("测试 4: 插入和更新逻辑")
    print("=" * 60)

    try:
        db = DatabaseManager(MYSQL_CONFIG)
        db.table_name = TABLE_NAME

        # 准备测试数据
        test_url = "https://cdn.midjourney.com/test-uuid-1234567890123456789012345678901234567"
        test_prompt = "test prompt for composite key"

        test_data = {
            'generation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'image_1_url': test_url,
            'prompt_text': test_prompt,
            'version_niji': '6',
            'aspect_ar': '16:9',
        }

        # 清理可能存在的测试数据
        print("清理旧测试数据...")
        with db.connection.cursor() as cursor:
            cursor.execute(f"""
                DELETE FROM `{db.db_name}`.`{db.table_name}`
                WHERE `image_1_url` LIKE 'test-uuid%'
            """)
            db.connection.commit()

        # 第一次插入（应该是 INSERT）
        print("\n第一次插入 (应该显示 [INSERT])...")
        insert_sql = f"""
        INSERT INTO `{db.db_name}`.`{db.table_name}`
        (generation_time, image_1_url, prompt_text, version_niji, aspect_ar)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
        version_niji = VALUES(version_niji),
        aspect_ar = VALUES(aspect_ar)
        """
        with db.connection.cursor() as cursor:
            cursor.execute(insert_sql, (
                test_data['generation_time'],
                test_data['image_1_url'],
                test_data['prompt_text'],
                test_data['version_niji'],
                test_data['aspect_ar'],
            ))
            db.connection.commit()

        # 查询是否插入成功
        with db.connection.cursor() as cursor:
            cursor.execute(f"""
                SELECT * FROM `{db.db_name}`.`{db.table_name}`
                WHERE `image_1_url` = %s AND `prompt_text` = %s
            """, (test_url, test_prompt))
            result = cursor.fetchone()

            if result:
                print(f"[OK] 插入成功，ID: {result['id']}")
            else:
                print("[FAIL] 插入失败")
                db.close()
                return False

        # 第二次插入相同的 URL 和 prompt（应该是 UPDATE）
        print("\n第二次插入相同数据 (应该显示 [UPDATE])...")
        updated_data = test_data.copy()
        updated_data['version_niji'] = '7'  # 修改版本号
        updated_data['aspect_ar'] = '9:16'  # 修改宽高比

        with db.connection.cursor() as cursor:
            cursor.execute(insert_sql, (
                updated_data['generation_time'],
                updated_data['image_1_url'],
                updated_data['prompt_text'],
                updated_data['version_niji'],
                updated_data['aspect_ar'],
            ))
            db.connection.commit()

        # 查询是否更新成功
        with db.connection.cursor() as cursor:
            cursor.execute(f"""
                SELECT * FROM `{db.db_name}`.`{db.table_name}`
                WHERE `image_1_url` = %s AND `prompt_text` = %s
            """, (test_url, test_prompt))
            result = cursor.fetchone()

            if result:
                if result['version_niji'] == '7' and result['aspect_ar'] == '9:16':
                    print(f"[OK] 更新成功，ID: {result['id']}")
                    print(f"[OK] 字段已更新: version_niji={result['version_niji']}, aspect_ar={result['aspect_ar']}")
                else:
                    print(f"[FAIL] 更新失败，字段未更新")
                    print(f"    期望: version_niji=7, aspect_ar=9:16")
                    print(f"    实际: version_niji={result['version_niji']}, aspect_ar={result['aspect_ar']}")
            else:
                print("[FAIL] 查询失败")

        # 第三次插入不同 prompt（应该是新的 INSERT）
        print("\n第三次插入不同 prompt (应该显示 [INSERT])...")
        new_prompt = "different test prompt"
        with db.connection.cursor() as cursor:
            cursor.execute(insert_sql, (
                test_data['generation_time'],
                test_data['image_1_url'],
                new_prompt,
                test_data['version_niji'],
                test_data['aspect_ar'],
            ))
            db.connection.commit()

        # 验证新记录是否插入
        with db.connection.cursor() as cursor:
            cursor.execute(f"""
                SELECT COUNT(*) as count FROM `{db.db_name}`.`{db.table_name}`
                WHERE `image_1_url` = %s
            """, (test_url,))
            result = cursor.fetchone()

            if result['count'] == 2:
                print(f"[OK] 不同 prompt 的新记录插入成功，总记录数: {result['count']}")
            else:
                print(f"[FAIL] 期望 2 条记录，实际: {result['count']} 条")

        # 清理测试数据
        print("\n清理测试数据...")
        with db.connection.cursor() as cursor:
            cursor.execute(f"""
                DELETE FROM `{db.db_name}`.`{db.table_name}`
                WHERE `image_1_url` LIKE 'test-uuid%'
            """)
            db.connection.commit()
        print("[OK] 测试数据已清理")

        db.close()
        return True

    except Exception as e:
        print(f"[FAIL] 插入更新测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_current_data_count():
    """查询当前数据库中今天的数据量"""
    print("\n" + "=" * 60)
    print("测试 5: 查询当前数据")
    print("=" * 60)

    try:
        db = DatabaseManager(MYSQL_CONFIG)
        db.table_name = TABLE_NAME

        today = datetime.now().strftime('%Y-%m-%d')

        with db.connection.cursor() as cursor:
            # 查询今天的数据
            cursor.execute(f"""
                SELECT
                    COUNT(*) as total,
                    DATE(generation_time) as date
                FROM `{db.db_name}`.`{db.table_name}`
                WHERE DATE(generation_time) = %s
                GROUP BY DATE(generation_time)
            """, (today,))
            result = cursor.fetchone()

            if result:
                print(f"[OK] 今天 ({today}) 的数据量: {result['total']} 条")
            else:
                print(f"[FAIL] 今天 ({today}) 没有数据")

            # 按日期分组统计
            print("\n按日期分组统计:")
            cursor.execute(f"""
                SELECT
                    DATE(generation_time) as date,
                    COUNT(*) as count
                FROM `{db.db_name}`.`{db.table_name}`
                GROUP BY DATE(generation_time)
                ORDER BY date DESC
                LIMIT 10
            """)
            results = cursor.fetchall()

            for row in results:
                print(f"    {row['date']}: {row['count']} 条")

        db.close()
        return True

    except Exception as e:
        print(f"[FAIL] 数据查询失败: {e}")
        return False

def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("NijiJourney 爬虫修复功能测试")
    print("=" * 60)
    print()

    results = []

    # 运行所有测试
    results.append(("数据库连接", test_database_connection()))
    results.append(("复合唯一索引", test_composite_unique_index()))
    results.append(("时间范围过滤", test_time_range_filter()))
    results.append(("插入更新逻辑", test_insert_update_logic()))
    results.append(("当前数据统计", test_current_data_count()))

    # 显示测试结果汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[OK 通过]" if result else "[FAIL 失败]"
        print(f"{status} {test_name}")

    print(f"\n总计: {passed}/{total} 测试通过")

    if passed == total:
        print("\n🎉 所有测试通过！可以开始爬取数据。")
    else:
        print(f"\nWARNING  有 {total - passed} 个测试失败，请检查错误信息。")

if __name__ == "__main__":
    main()
