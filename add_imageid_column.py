# -*- coding: utf-8 -*-
"""添加 imageId 字段到数据库"""
from src.core.db_manager import DatabaseManager
from src.config.nijijourney_config import MYSQL_CONFIG, TABLE_NAME

db = DatabaseManager(MYSQL_CONFIG)
db.table_name = TABLE_NAME

# 添加 imageId 字段
alter_sql = f'ALTER TABLE {TABLE_NAME} ADD COLUMN imageId VARCHAR(255) UNIQUE AFTER id'

try:
    with db.connection.cursor() as cursor:
        cursor.execute(alter_sql)
        db.connection.commit()
    print('成功添加 imageId 字段')
except Exception as e:
    if 'Duplicate column name' in str(e):
        print('imageId 字段已存在')
    else:
        print(f'添加字段失败: {e}')

db.close()
