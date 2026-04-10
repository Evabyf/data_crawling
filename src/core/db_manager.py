# -*- coding: utf-8 -*-
"""
数据库管理模块
"""

import pymysql
from datetime import datetime
import logging
from ..config.config import TABLE_NAME

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseManager:
    """数据库管理类"""

    def __init__(self, config):
        """
        初始化数据库连接

        Args:
            config: 数据库配置字典
        """
        self.config = config
        self.db_name = config['database']  # 提取数据库名
        self.table_name = TABLE_NAME  # 从配置文件读取表名
        self.connection = None
        self.connect()

    def connect(self):
        """连接到MySQL数据库"""
        try:
            self.connection = pymysql.connect(**self.config)
            logger.info("成功连接到MySQL数据库")
            return True
        except Exception as e:
            logger.error(f"连接数据库失败: {e}")
            return False

    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("数据库连接已关闭")

    def create_table(self):
        """创建数据表"""
        # 根据表名选择不同的SQL
        if self.table_name == 'midjourney_prompts':
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS `{self.db_name}`.`{self.table_name}` (
                `id` INT NOT NULL AUTO_INCREMENT COMMENT 'ID，主键',
                `generation_time` DATETIME COMMENT '生成时间',
                `image_1_url` VARCHAR(500) COMMENT '生成图片地址',
                `prompt_text` VARCHAR(255) COMMENT '文字提示词',
                `prompt_image` TEXT COMMENT '图片提示词',
                `no_prompt` TEXT COMMENT '无提示词',
                `version_v` VARCHAR(50) COMMENT '模型版本',
                `version_niji` VARCHAR(50) COMMENT '模型版本',
                `aspect_ar` VARCHAR(50) COMMENT '宽高比',
                `iw` VARCHAR(50) COMMENT '图片权重',
                `sw` VARCHAR(50) COMMENT '风格重量',
                `sv` VARCHAR(50) COMMENT '风格参考版本',
                `oref_ow` VARCHAR(50) COMMENT '全参考',
                `chaos_c` VARCHAR(50) COMMENT '混沌',
                `profile_p` VARCHAR(500) COMMENT '个性化',
                `quality_q` VARCHAR(50) COMMENT '质量',
                `seed` VARCHAR(50) COMMENT '种子',
                `raw` VARCHAR(50) COMMENT 'RAW 模式',
                `stylize_s` VARCHAR(50) COMMENT '风格化',
                `sref` VARCHAR(500) COMMENT '风格参考',
                `tile` VARCHAR(50) COMMENT '无缝重复的图案',
                `draft` VARCHAR(50) COMMENT 'draft 以一半的 GPU 成本生成 V7 草稿图像',
                `weird_w` VARCHAR(50) COMMENT '奇怪',
                `create_db_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                `update_db_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '数据库更新时间',
                `del_flag` TINYINT DEFAULT 0 COMMENT '删除标志（0：正常，1：已删除）',
                PRIMARY KEY (`id`),
                UNIQUE KEY `unique_url_prompt` (`image_1_url`, `prompt_text`(255)),
                KEY `idx_generation_time` (`generation_time`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='提示词表';
            """
        else:  # 默认使用小红书笔记表结构
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS `{self.db_name}`.`{self.table_name}` (
                `id` VARCHAR(64) NOT NULL COMMENT '笔记ID，主键',
                `cover_url` VARCHAR(500) COMMENT '封面图片地址',
                `title` VARCHAR(255) COMMENT '笔记标题',
                `type` VARCHAR(10) COMMENT '笔记类型',
                `audit_status` TINYINT DEFAULT 0 COMMENT '审核状态（1表示通过，0表示未审核等）',
                `post_time` DATETIME COMMENT '发布时间',
                `update_time` DATETIME COMMENT '笔记更新时间',
                `user_update_time` DATETIME COMMENT '用户更新时间',
                `imp_count` INT DEFAULT 0 COMMENT '曝光量',
                `read_count` INT DEFAULT 0 COMMENT '阅读数',
                `coverClickRate` DOUBLE DEFAULT 0 COMMENT '封面点击率',
                `like_count` INT DEFAULT 0 COMMENT '点赞数',
                `comment_count` INT DEFAULT 0 COMMENT '评论数',
                `fav_count` INT DEFAULT 0 COMMENT '收藏数',
                `increase_fans_count` INT DEFAULT 0 COMMENT '新增粉丝数量',
                `share_count` INT DEFAULT 0 COMMENT '分享数',
                `view_time_avg` DOUBLE DEFAULT 0 COMMENT '平均观看时长（秒）',
                `danmaku_count` INT DEFAULT 0 COMMENT '弹幕数',
                `db_id` VARCHAR(32) NOT NULL DEFAULT (REPLACE(UUID(), '-', '')) COMMENT '短UUID，自动生成，唯一标识',
                `record_id` INT COMMENT '获取记录编码',
                `create_db_time` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
                `update_db_time` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '数据库更新时间',
                `del_flag` TINYINT DEFAULT 0 COMMENT '删除标志（0：正常，1：已删除）',
                PRIMARY KEY (`db_id`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='笔记信息表';
            """

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(create_table_sql)
                self.connection.commit()
                logger.info(f"数据表 {self.db_name}.{self.table_name} 创建成功或已存在")
                return True
        except Exception as e:
            logger.error(f"创建数据表失败: {e}")
            return False

    def ensure_composite_unique_index(self):
        """确保复合唯一索引存在（对于midjourney_prompts表）"""
        if self.table_name != 'midjourney_prompts':
            return True

        try:
            with self.connection.cursor() as cursor:
                # 检查索引是否存在
                check_sql = f"""
                SELECT COUNT(*) as count
                FROM information_schema.STATISTICS
                WHERE table_schema = %s
                  AND table_name = %s
                  AND index_name = 'unique_url_prompt'
                  AND stat_name = 'image_1_url'
                """
                cursor.execute(check_sql, (self.db_name, self.table_name))
                result = cursor.fetchone()

                if result['count'] == 0:
                    # 索引不存在，需要添加
                    logger.info(f"检测到复合唯一索引不存在，正在添加...")
                    add_index_sql = f"""
                    ALTER TABLE `{self.db_name}`.`{self.table_name}`
                    ADD UNIQUE KEY `unique_url_prompt` (`image_1_url`, `prompt_text`(255))
                    """
                    cursor.execute(add_index_sql)
                    self.connection.commit()
                    logger.info(f"成功添加复合唯一索引 unique_url_prompt")
                else:
                    logger.info(f"复合唯一索引已存在")
                return True
        except Exception as e:
            logger.warning(f"添加复合唯一索引时出错: {e}")
            # 不影响主流程，返回True继续
            return True

    def insert_note(self, note_data):
        """
        插入单条笔记数据

        Args:
            note_data: 笔记数据字典

        Returns:
            bool: 是否插入成功
        """
        insert_sql = f"""
        INSERT INTO `{self.db_name}`.`{self.table_name}`
        (id, cover_url, title, type, audit_status, post_time, update_time, user_update_time,
         imp_count, read_count, coverClickRate, like_count, comment_count, fav_count,
         increase_fans_count, share_count, view_time_avg, danmaku_count, record_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
        cover_url = VALUES(cover_url),
        title = VALUES(title),
        type = VALUES(type),
        audit_status = VALUES(audit_status),
        post_time = VALUES(post_time),
        update_time = VALUES(update_time),
        user_update_time = VALUES(user_update_time),
        imp_count = VALUES(imp_count),
        read_count = VALUES(read_count),
        coverClickRate = VALUES(coverClickRate),
        like_count = VALUES(like_count),
        comment_count = VALUES(comment_count),
        fav_count = VALUES(fav_count),
        increase_fans_count = VALUES(increase_fans_count),
        share_count = VALUES(share_count),
        view_time_avg = VALUES(view_time_avg),
        danmaku_count = VALUES(danmaku_count),
        record_id = VALUES(record_id)
        """

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(insert_sql, (
                    note_data.get('id'),
                    note_data.get('cover_url'),
                    note_data.get('title'),
                    note_data.get('type'),
                    note_data.get('audit_status', 0),
                    note_data.get('post_time'),
                    note_data.get('update_time'),
                    note_data.get('user_update_time'),
                    note_data.get('imp_count', 0),
                    note_data.get('read_count', 0),
                    note_data.get('coverClickRate', 0),
                    note_data.get('like_count', 0),
                    note_data.get('comment_count', 0),
                    note_data.get('fav_count', 0),
                    note_data.get('increase_fans_count', 0),
                    note_data.get('share_count', 0),
                    note_data.get('view_time_avg', 0),
                    note_data.get('danmaku_count', 0),
                    note_data.get('record_id')
                ))
                self.connection.commit()
                return True
        except Exception as e:
            logger.error(f"插入数据失败: {e}")
            self.connection.rollback()
            return False

    def batch_insert_notes(self, notes_list):
        """
        批量插入笔记数据

        Args:
            notes_list: 笔记数据列表

        Returns:
            tuple: (成功数量, 失败数量)
        """
        success_count = 0
        fail_count = 0

        try:
            with self.connection.cursor() as cursor:
                for note_data in notes_list:
                    try:
                        insert_sql = f"""
                        INSERT INTO `{self.db_name}`.`{self.table_name}`
                        (id, cover_url, title, type, audit_status, post_time, update_time, user_update_time,
                         imp_count, read_count, coverClickRate, like_count, comment_count, fav_count,
                         increase_fans_count, share_count, view_time_avg, danmaku_count, record_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                        cover_url = VALUES(cover_url),
                        title = VALUES(title),
                        type = VALUES(type),
                        audit_status = VALUES(audit_status),
                        post_time = VALUES(post_time),
                        update_time = VALUES(update_time),
                        user_update_time = VALUES(user_update_time),
                        imp_count = VALUES(imp_count),
                        read_count = VALUES(read_count),
                        coverClickRate = VALUES(coverClickRate),
                        like_count = VALUES(like_count),
                        comment_count = VALUES(comment_count),
                        fav_count = VALUES(fav_count),
                        increase_fans_count = VALUES(increase_fans_count),
                        share_count = VALUES(share_count),
                        view_time_avg = VALUES(view_time_avg),
                        danmaku_count = VALUES(danmaku_count),
                        record_id = VALUES(record_id)
                        """

                        cursor.execute(insert_sql, (
                            note_data.get('id'),
                            note_data.get('cover_url'),
                            note_data.get('title'),
                            note_data.get('type'),
                            note_data.get('audit_status', 0),
                            note_data.get('post_time'),
                            note_data.get('update_time'),
                            note_data.get('user_update_time'),
                            note_data.get('imp_count', 0),
                            note_data.get('read_count', 0),
                            note_data.get('coverClickRate', 0),
                            note_data.get('like_count', 0),
                            note_data.get('comment_count', 0),
                            note_data.get('fav_count', 0),
                            note_data.get('increase_fans_count', 0),
                            note_data.get('share_count', 0),
                            note_data.get('view_time_avg', 0),
                            note_data.get('danmaku_count', 0),
                            note_data.get('record_id')
                        ))
                        success_count += 1
                    except Exception as e:
                        logger.warning(f"插入单条数据失败: {e}")
                        fail_count += 1

                self.connection.commit()
                logger.info(f"批量插入完成: 成功 {success_count} 条, 失败 {fail_count} 条")

        except Exception as e:
            logger.error(f"批量插入失败: {e}")
            self.connection.rollback()

        return success_count, fail_count

    def insert_item(self, item_data, unique_key='id'):
        """
        插入单条通用数据

        Args:
            item_data: 数据字典
            unique_key: 唯一键字段名，如果为None则不使用去重逻辑

        Returns:
            bool: 是否插入成功
        """
        try:
            # 过滤掉None值和空字符串
            filtered_data = {k: v for k, v in item_data.items() if v is not None and v != ''}

            if not filtered_data:
                logger.warning("数据为空，跳过插入")
                return False

            columns = ', '.join([f"`{k}`" for k in filtered_data.keys()])
            placeholders = ', '.join(['%s'] * len(filtered_data))
            values = list(filtered_data.values())

            # 如果有唯一键且不为None，使用 ON DUPLICATE KEY UPDATE
            if unique_key and unique_key in filtered_data:
                update_columns = ', '.join([f"`{k}` = VALUES(`{k}`)" for k in filtered_data.keys() if k != unique_key])
                insert_sql = f"""
                INSERT INTO `{self.db_name}`.`{self.table_name}`
                ({columns})
                VALUES ({placeholders})
                ON DUPLICATE KEY UPDATE
                {update_columns}
                """
            else:
                insert_sql = f"""
                INSERT INTO `{self.db_name}`.`{self.table_name}`
                ({columns})
                VALUES ({placeholders})
                """

            with self.connection.cursor() as cursor:
                cursor.execute(insert_sql, values)
                self.connection.commit()
                return True
        except Exception as e:
            logger.error(f"插入数据失败: {e}")
            self.connection.rollback()
            return False

    def get_total_count(self):
        """
        获取数据库中已有的数据总数

        Returns:
            int: 数据总数
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(f"SELECT COUNT(*) as count FROM `{self.db_name}`.`{self.table_name}`")
                result = cursor.fetchone()
                return result['count'] if result else 0
        except Exception as e:
            logger.error(f"获取总数失败: {e}")
            return 0