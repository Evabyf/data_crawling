# -*- coding: utf-8 -*-
"""
小红书创作平台数据爬虫（重构版）
使用 Playwright 实现浏览器自动化，继承自 BaseCrawler
"""

import asyncio
import random
import re
from datetime import datetime, timedelta
from ..core.base_crawler import BaseCrawler
from ..core.db_manager import DatabaseManager
from ..config.config import (
    MYSQL_CONFIG,
    TABLE_NAME,
    BASE_URL,
    BROWSER_CONFIG,
    AUTH_STATE_FILE,
    ANTI_DETECTION_CONFIG,
    PROGRESS_CONFIG
)


class XiaohongshuCrawler(BaseCrawler):
    """小红书爬虫类（重构版）"""

    def __init__(self):
        """初始化爬虫"""
        self.db = DatabaseManager(MYSQL_CONFIG)
        self.db.create_table()

        # 平台配置
        platform_config = {
            'platform_name': '小红书',
            'item_name': '笔记',
            'base_url': BASE_URL,
            'auth_state_file': AUTH_STATE_FILE,
            'viewport': {'width': 1920, 'height': 1080},
            'browser_config': BROWSER_CONFIG,
            'anti_detection_config': ANTI_DETECTION_CONFIG,
            'progress_config': PROGRESS_CONFIG,
        }

        # 初始化基类
        super().__init__(platform_config, self.db)

        # 小红书特有属性
        self.unique_key = 'id'

    async def extract_items_from_page(self):
        """从当前页面提取笔记数据"""
        notes = []

        try:
            await asyncio.sleep(1)

            all_notes_data = await self.page.evaluate("""
                () => {
                    const notes = document.querySelectorAll('.note');
                    const results = [];

                    for (let i = 0; i < notes.length; i++) {
                        try {
                            const note = notes[i];

                            // 提取笔记ID
                            let noteId = '';
                            try {
                                const dataImpression = note.getAttribute('data-impression');
                                if (dataImpression) {
                                    const impressionData = JSON.parse(dataImpression.replace(/&quot;/g, '"'));
                                    noteId = impressionData?.noteTarget?.value?.noteId || '';
                                }
                            } catch (e) {}

                            if (!noteId) {
                                noteId = 'note_' + i + '_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
                            }

                            // 提取封面图片URL
                            let coverUrl = '';
                            try {
                                const imgDiv = note.querySelector('.img');
                                if (imgDiv) {
                                    const imgElement = imgDiv.querySelector('img');
                                    if (imgElement) {
                                        coverUrl = imgElement.src || imgElement.getAttribute('data-src') || '';
                                    }
                                }
                            } catch (e) {}

                            // 提取标题
                            let title = '';
                            for (const selector of ['.title', '[class*="title"]', 'h3', 'h4', '.note-title']) {
                                try {
                                    const titleElement = note.querySelector(selector);
                                    if (titleElement && titleElement.textContent.trim()) {
                                        title = titleElement.textContent.trim();
                                        break;
                                    }
                                } catch (e) {}
                            }

                            // 提取笔记类型
                            let noteType = 'note';
                            try {
                                const imgDiv = note.querySelector('.img');
                                if (imgDiv && imgDiv.innerHTML.toLowerCase().includes('video')) {
                                    noteType = 'video';
                                }
                            } catch (e) {}

                            // 提取发布时间
                            let timeText = '';
                            for (const selector of ['.time', '[class*="time"]', '[class*="date"]', '.publish-time']) {
                                try {
                                    const timeElement = note.querySelector(selector);
                                    if (timeElement && timeElement.textContent.trim()) {
                                        timeText = timeElement.textContent.trim();
                                        break;
                                    }
                                } catch (e) {}
                            }

                            // 提取统计数据
                            let stats = {read_count: 0, like_count: 0, fav_count: 0, comment_count: 0, share_count: 0, imp_count: 0};

                            try {
                                const iconList = note.querySelector('.icon_list');
                                if (iconList) {
                                    const iconSpans = iconList.querySelectorAll('.icon span');
                                    for (let j = 0; j < Math.min(iconSpans.length, 5); j++) {
                                        const text = iconSpans[j].textContent;
                                        const num = text.match(/\\d+/g) ? parseInt(text.match(/\\d+/g)[0]) : 0;
                                        if (j === 0) stats.read_count = num;
                                        else if (j === 1) stats.like_count = num;
                                        else if (j === 2) stats.fav_count = num;
                                        else if (j === 3) stats.comment_count = num;
                                        else if (j === 4) stats.share_count = num;
                                    }
                                    stats.imp_count = stats.read_count;
                                }
                            } catch (e) {
                                // 备用方法：从整个笔记文本中提取数字
                                const allText = note.textContent;
                                const numbers = allText.match(/\\d+/g);
                                if (numbers && numbers.length >= 5) {
                                    stats.read_count = parseInt(numbers[0]);
                                    stats.like_count = parseInt(numbers[1]);
                                    stats.fav_count = parseInt(numbers[2]);
                                    stats.comment_count = parseInt(numbers[3]);
                                    stats.share_count = parseInt(numbers[4]);
                                    stats.imp_count = parseInt(numbers[0]);
                                } else if (numbers && numbers.length > 0) {
                                    stats.read_count = parseInt(numbers[0]);
                                }
                            }

                            results.push({
                                id: noteId,
                                cover_url: coverUrl,
                                title: title,
                                type: noteType,
                                timeText: timeText,
                                read_count: stats.read_count,
                                like_count: stats.like_count,
                                fav_count: stats.fav_count,
                                comment_count: stats.comment_count,
                                share_count: stats.share_count,
                                imp_count: stats.imp_count
                            });
                        } catch (e) {
                            console.log(`提取第 ${i + 1} 个笔记时出错:`, e);
                        }
                    }

                    return {success: true, notes: results, count: results.length};
                }
            """)

            if all_notes_data.get('success') and all_notes_data.get('notes'):
                notes_list = all_notes_data['notes']
                print(f"找到 {len(notes_list)} 个笔记元素")

                for note_info in notes_list:
                    note_data = {
                        'id': note_info['id'],
                        'cover_url': note_info['cover_url'],
                        'title': note_info['title'],
                        'type': note_info['type'],
                        'post_time': self.parse_time(note_info['timeText']),
                        'read_count': note_info['read_count'],
                        'like_count': note_info['like_count'],
                        'fav_count': note_info['fav_count'],
                        'comment_count': note_info['comment_count'],
                        'share_count': note_info['share_count'],
                        'imp_count': note_info['imp_count']
                    }

                    if note_data.get('id') or note_data.get('title'):
                        notes.append(note_data)

        except Exception as e:
            print(f"从页面提取笔记数据时出错: {e}")
            import traceback
            traceback.print_exc()

        return notes

    def parse_item_data(self, raw_data):
        """解析原始笔记数据"""
        # 小红书的数据已经在 extract_items_from_page 中解析好了
        # 这里直接返回原始数据
        return raw_data

    async def scroll_and_load(self):
        """滚动小红书页面（使用.content容器）"""
        try:
            before_height = await self.page.evaluate("document.body.scrollHeight")
            before_note_count = await self.page.evaluate("document.querySelectorAll('.note').length")
            print(f"  滚动前：页面高度={before_height}, 笔记数量={before_note_count}")

            container_info = await self._get_container_info()

            if not container_info.get('exists'):
                # 没有找到.content容器，使用window滚动
                await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
                after_height = await self.page.evaluate("document.body.scrollHeight")
                after_note_count = await self.page.evaluate("document.querySelectorAll('.note').length")
            else:
                max_scroll = container_info['maxScroll']
                target_scroll = max_scroll - 500

                if container_info['scrollTop'] >= max_scroll - 600:
                    target_scroll = max_scroll
                    print(f"  已接近底部，直接滚动到底部...")
                else:
                    print(f"  滚动到目标位置：{target_scroll}px (距底部500px)")

                await self.page.evaluate(f"""
                    () => {{
                        const container = document.querySelector('.content');
                        if (container) {{
                            container.scrollTo({{top: {target_scroll}, behavior: 'smooth'}});
                        }}
                    }}
                """)

                await asyncio.sleep(2)

                after_info = await self._get_container_info()
                after_height = after_info.get('scrollHeight', before_height)
                after_note_count = await self.page.evaluate("document.querySelectorAll('.note').length")

                print(f"  滚动后：页面高度={after_height}, 笔记数量={after_note_count}")

                if after_note_count == before_note_count:
                    print(f"  未检测到新笔记，尝试滚动到底部...")
                    await self.page.evaluate("""
                        () => {
                            const container = document.querySelector('.content');
                            if (container) {
                                container.scrollTop = container.scrollHeight - container.clientHeight;
                            }
                        }
                    """)
                    await asyncio.sleep(2)

                    final_note_count = await self.page.evaluate("document.querySelectorAll('.note').length")
                    final_height = await self.page.evaluate("""
                        () => document.querySelector('.content')?.scrollHeight || document.body.scrollHeight
                    """)

                    after_note_count = final_note_count
                    after_height = final_height
                    print(f"  滚动到底部后：页面高度={final_height}, 笔记数量={final_note_count}")

            height_diff = after_height - before_height
            note_diff = after_note_count - before_note_count

            if height_diff > 0 or note_diff > 0:
                print(f"  ✅ 页面高度增加 {height_diff}px，新增 {note_diff} 条笔记")
            else:
                print(f"  ⚠️  页面高度未变化 ({before_height} -> {after_height})，笔记数量未变化 ({before_note_count} -> {after_note_count})")

        except Exception as e:
            print(f"滚动页面时出错: {e}")
            import traceback
            traceback.print_exc()

    async def _get_container_info(self):
        """获取.content容器信息"""
        return await self.page.evaluate("""
            () => {
                const container = document.querySelector('.content');
                if (!container) return {exists: false};
                return {
                    exists: true,
                    scrollHeight: container.scrollHeight,
                    scrollTop: container.scrollTop,
                    clientHeight: container.clientHeight,
                    maxScroll: container.scrollHeight - container.clientHeight,
                    isAtBottom: container.scrollTop >= container.scrollHeight - container.clientHeight - 50
                };
            }
        """)

    async def get_total_items_count(self):
        """获取笔记总数"""
        try:
            # 方法1: 从tab-title元素中提取总数
            try:
                element = await self.page.wait_for_selector(
                    "//span[contains(text(),'全部笔记')]",
                    timeout=5000
                )
                if element:
                    text = await element.text_content()
                    match = re.search(r'全部笔记\s*\((\d+)\)', text)
                    if match:
                        self.total_items = int(match.group(1))
                        print(f"从页面tab标题获取到笔记总数: {self.total_items}")
                        return
            except:
                pass

            # 方法2: 尝试查找包含总数的其他元素
            for selector in ["//span[contains(text(),'共')]", "//div[contains(@class,'count')]", "//span[contains(@class,'total')]"]:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        text = await element.text_content()
                        numbers = re.findall(r'\d+', text)
                        if numbers:
                            self.total_items = int(numbers[0])
                            print(f"从页面获取到笔记总数: {self.total_items}")
                            return
                except:
                    continue

            # 方法3: 从数据库获取已有数量作为参考
            db_count = self.db.get_total_count()
            if db_count > 0:
                self.total_items = db_count
                print(f"无法从页面获取总数，使用数据库已有数量: {self.total_items}")
            else:
                self.total_items = 0
                print("无法获取笔记总数，将使用无限进度条")

        except Exception as e:
            print(f"获取笔记总数时出错: {e}")
            self.total_items = 0

    def parse_time(self, time_text):
        """解析时间文本"""
        if not time_text:
            return None

        try:
            if '刚刚' in time_text:
                return datetime.now()

            minutes_match = re.search(r'(\d+)\s*分钟前', time_text)
            if minutes_match:
                return datetime.now() - timedelta(minutes=int(minutes_match.group(1)))

            hours_match = re.search(r'(\d+)\s*小时前', time_text)
            if hours_match:
                return datetime.now() - timedelta(hours=int(hours_match.group(1)))

            days_match = re.search(r'(\d+)\s*天前', time_text)
            if days_match:
                return datetime.now() - timedelta(days=int(days_match.group(1)))

            date_match = re.search(r'(\d{4})-(\d{1,2})-(\d{1,2})', time_text)
            if date_match:
                return datetime(year=int(date_match.group(1)), month=int(date_match.group(2)), day=int(date_match.group(3)))

            chinese_date_match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日(?:\s+(\d{1,2}):(\d{1,2}))?', time_text)
            if chinese_date_match:
                year, month, day, hour, minute = chinese_date_match.groups()
                if hour and minute:
                    return datetime(year=int(year), month=int(month), day=int(day), hour=int(hour), minute=int(minute))
                return datetime(year=int(year), month=int(month), day=int(day))

            return None

        except Exception as e:
            print(f"解析时间时出错: {e}")
            return None


async def main():
    """主函数"""
    crawler = XiaohongshuCrawler()
    await crawler.start()


if __name__ == "__main__":
    asyncio.run(main())
