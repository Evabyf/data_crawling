# -*- coding: utf-8 -*-
"""
NijiJourney 数据爬虫
使用 Playwright 实现浏览器自动化
"""

import asyncio
import re
import random
from datetime import datetime
from ..core.base_crawler import BaseCrawler
from ..core.db_manager import DatabaseManager
from ..config.nijijourney_config import (
    MYSQL_CONFIG,
    TABLE_NAME,
    PLATFORM_CONFIG,
    EXCLUDED_OPERATIONS,
    VIDEO_INDICATORS
)


class NijijourneyCrawler(BaseCrawler):
    """NijiJourney爬虫类"""

    # 使用复合唯一键：image_1_url + prompt_text
    unique_key = 'composite'

    # JavaScript代码片段
    JS_GET_IMAGE_HEIGHTS = """
        () => {
            const images = document.querySelectorAll('img[src*="midjourney.com"]');
            const heights = [];
            images.forEach(img => {
                const rect = img.getBoundingClientRect();
                if (rect.height > 0) {
                    heights.push(rect.height);
                }
            });
            return heights.length > 0 ? heights : [500]; // 默认滚动500px
        }
    """

    JS_SCROLL_WITH_WHEEL = """
        (scrollAmount) => {
            return new Promise((resolve) => {
                const startY = window.scrollY;
                const distance = scrollAmount;
                const duration = 500; // 滚动动画时长
                const startTime = performance.now();

                function animate(currentTime) {
                    const elapsed = currentTime - startTime;
                    const progress = Math.min(elapsed / duration, 1);
                    const easeInOut = progress < 0.5
                        ? 2 * progress * progress
                        : -1 + (4 - 2 * progress) * progress;

                    const currentY = startY + distance * easeInOut;
                    window.scrollTo(0, currentY);

                    if (progress < 1) {
                        requestAnimationFrame(animate);
                    } else {
                        resolve();
                    }
                }

                requestAnimationFrame(animate);
            });
        }
    """

    def __init__(self):
        """初始化爬虫"""
        self.db = DatabaseManager(MYSQL_CONFIG)
        self.db.table_name = TABLE_NAME
        self.db.create_table()
        self.db.ensure_composite_unique_index()  # 确保复合唯一索引存在

        # 初始化基类
        super().__init__(PLATFORM_CONFIG, self.db)

        # 时间范围
        self.start_date = datetime.strptime(PLATFORM_CONFIG['time_range']['start_date'], '%Y-%m-%d')
        self.end_date = datetime.strptime(PLATFORM_CONFIG['time_range']['end_date'], '%Y-%m-%d')

        # 提取过的图片ID集合（用于去重）
        self.extracted_image_ids = set()

    def parse_time_text(self, time_text):
        """
        解析时间文本为日期对象

        支持格式:
        - Today
        - Yesterday
        - X days ago
        - mar 25, 2026
        """
        try:
            from datetime import timedelta

            now = datetime.now()
            # 重要：只取日期部分，时间统一设为 00:00:00
            now_date = datetime(now.year, now.month, now.day)
            time_text = time_text.strip().lower()

            # Today
            if time_text == 'today':
                return now_date

            # Yesterday
            if time_text == 'yesterday':
                return now_date - timedelta(days=1)

            # X days ago
            days_match = re.match(r'(\d+)\s*days?\s*ago', time_text)
            if days_match:
                days = int(days_match.group(1))
                return now_date - timedelta(days=days)

            # 具体日期格式: "mar 25, 2026" 或 "March 25, 2026"
            date_match = re.match(r'([a-zA-Z]+)\s+(\d+),?\s*(\d{4})?', time_text)
            if date_match:
                month_str = date_match.group(1)
                day = int(date_match.group(2))
                year_str = date_match.group(3)

                # 月份映射
                months = {
                    'jan': 1, 'january': 1,
                    'feb': 2, 'february': 2,
                    'mar': 3, 'march': 3,
                    'apr': 4, 'april': 4,
                    'may': 5,
                    'jun': 6, 'june': 6,
                    'jul': 7, 'july': 7,
                    'aug': 8, 'august': 8,
                    'sep': 9, 'september': 9,
                    'oct': 10, 'october': 10,
                    'nov': 11, 'november': 11,
                    'dec': 12, 'december': 12
                }

                month = months.get(month_str.lower())
                if month:
                    year = int(year_str) if year_str else now.year
                    # 重要：只返回日期部分，时间设为 00:00:00
                    return datetime(year, month, day)

            # 如果无法解析，返回当前时间（日期部分）
            print(f"无法解析时间文本: {time_text}，使用当前日期")
            return now_date

        except Exception as e:
            print(f"解析时间时出错: {e}")
            return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    async def extract_items_from_page(self):
        """从当前页面提取Prompt数据 - 只爬取today的数据"""
        prompts = []
        today_shown = False

        try:
            await asyncio.sleep(1)

            # 先获取页面标题和URL用于调试
            page_title = await self.page.title()
            page_url = self.page.url
            print(f"当前页面: {page_title}")
            print(f"当前URL: {page_url}")

            # 输出配置时间范围
            print(f"\n配置爬取时间范围是开始日期：{self.start_date.strftime('%Y-%m-%d')}，结束日期：{self.end_date.strftime('%Y-%m-%d')}")

            all_prompts_data = await self.page.evaluate("""
                () => {
                    // 查找所有时间标签
                    const timeLabels = Array.from(document.querySelectorAll('div[class*="pointer-events-none"]'))
                        .filter(div => div.textContent.trim() !== '')
                        .map(div => {
                            return {
                                text: div.textContent.trim().toLowerCase(),
                                top: parseFloat(div.style.top) || 0
                            };
                        })
                        .sort((a, b) => a.top - b.top);

                    console.log('找到时间标签:', timeLabels.length);

                    // 查找所有图片
                    const images = Array.from(document.querySelectorAll('img[src*="cdn.midjourney.com"]'));
                    console.log('找到图片数量:', images.length);

                    const results = [];
                    const processedContainers = new Set(); // 用于去重

                    // 遍历每张图片
                    images.forEach((img, index) => {
                        try {
                            const imageUrl = img.src;

                            // 从URL提取imageId
                            const imageIdMatch = imageUrl.match(/cdn\\.midjourney\\.com\\/([a-f0-9-]{36})/);
                            const imageId = imageIdMatch ? imageIdMatch[1] : `img_${index}_${Date.now()}`;

                            // 向上查找容器 - 找到第一个有 style.top 的 div
                            let container = null;
                            let current = img;
                            while (current && current !== document.body) {
                                if (current.tagName === 'DIV' && current.style.top) {
                                    container = current;
                                    break;
                                }
                                current = current.parentElement;
                            }

                            if (!container) {
                                console.log('无法找到容器:', imageId);
                                return;
                            }

                            const containerTop = parseFloat(container.style.top) || 0;

                            // 去重：如果一个容器已经处理过，跳过
                            const containerKey = containerTop.toString();
                            if (processedContainers.has(containerKey)) {
                                return;
                            }
                            processedContainers.add(containerKey);

                            // 查找时间标签
                            let timeText = '';
                            const relevantLabel = [...timeLabels].reverse().find(label => label.top < containerTop);
                            if (relevantLabel) {
                                timeText = relevantLabel.text;
                            }

                            // 在容器中查找prompt文本
                            let promptText = '';
                            const allDivs = container.querySelectorAll('div');
                            for (let div of allDivs) {
                                const className = div.className || '';
                                if (className.includes('promptText')) {
                                    const textSpan = div.querySelector('span.relative');
                                    if (textSpan) {
                                        promptText = textSpan.textContent.trim();
                                        break;
                                    }
                                }
                            }

                            // 在容器中查找参数
                            const params = {};
                            const buttons = container.querySelectorAll('button');
                            buttons.forEach(btn => {
                                try {
                                    const spans = btn.querySelectorAll('span');
                                    spans.forEach(span => {
                                        const classes = span.className || '';
                                        if (classes.includes('text-transparent') &&
                                            (classes.includes('text-[0px]') || classes.includes('[0px]'))) {
                                            const paramText = span.textContent.trim();
                                            if (paramText.startsWith('--')) {
                                                const paramMatch = paramText.match(/--(\\w+)(?:\\s+(.+))?/);
                                                if (paramMatch) {
                                                    const paramName = paramMatch[1].toLowerCase();
                                                    const paramValue = paramMatch[2] || '';
                                                    params[paramName] = paramValue;
                                                }
                                            }
                                        }
                                    });
                                } catch (e) {
                                    // 忽略错误
                                }
                            });

                            // 获取这个容器中的所有图片，但只保留第一张
                            // 同一个prompt+参数可能有多张图片（不同变体），我们只需要一个
                            const containerImages = container.querySelectorAll('img[src*="cdn.midjourney.com"]');
                            if (containerImages.length > 0) {
                                const containerImgUrl = containerImages[0].src;
                                const containerImgIdMatch = containerImgUrl.match(/cdn\\.midjourney\\.com\\/([a-f0-9-]{36})/);
                                const containerImgId = containerImgIdMatch ? containerImgIdMatch[1] : `img_${Date.now()}`;

                                results.push({
                                    imageId: containerImgId,
                                    imageUrl: containerImgUrl,
                                    timeText: timeText,
                                    promptText: promptText,
                                    params: params,
                                    allParamsFound: Object.keys(params)
                                });
                            }

                        } catch (e) {
                            console.log('处理图片时出错:', e);
                        }
                    });

                    console.log('总计找到:', results.length, '个Prompt');

                    return {success: true, prompts: results, count: results.length, timeLabels: timeLabels};
                }
            """)

            if all_prompts_data.get('success'):
                prompts_list = all_prompts_data.get('prompts', [])
                time_labels = all_prompts_data.get('timeLabels', [])
                print(f"找到 {len(prompts_list)} 个Prompt元素")

                # 检查页面中的时间标签，按时间分组
                time_groups = {}
                for label in time_labels:
                    time_text = label.get('text', '').strip().lower()
                    if time_text not in time_groups:
                        time_groups[time_text] = []
                    time_groups[time_text].append(label)

                # 检查是否有yesterday数据
                has_yesterday = 'yesterday' in time_groups

                # 只处理today的数据
                today_count = 0

                for prompt_info in prompts_list:
                    # 排除视频
                    if prompt_info.get('isVideo', False):
                        continue

                    # 排除特定操作
                    prompt_text = prompt_info.get('promptText', '').lower()
                    if any(op.lower() in prompt_text for op in EXCLUDED_OPERATIONS):
                        continue

                    # 只处理today的数据
                    time_text = prompt_info.get('timeText', '').strip().lower()

                    if time_text == 'today':
                        if not today_shown:
                            print(f"today数据开始")
                            today_shown = True

                        generation_time = self.parse_time_text(time_text)
                        gen_time_str = generation_time.strftime('%Y-%m-%d %H:%M:%S')
                        prompt_display = prompt_text[:50] if prompt_text else ''

                        today_count += 1
                        print(f"#{today_count} 生成时间是：{gen_time_str} prompt_text: {prompt_display}")
                        prompts.append(prompt_info)
                    elif time_text in ['yesterday', 'days ago'] or re.match(r'\d+\s*days?\s*ago', time_text):
                        # 遇到yesterday或其他过去的时间，停止爬取
                        print(f"yesterday数据开始")
                        print(f"超出配置时间范围")
                        print(f"浏览器关闭")
                        return []

        except Exception as e:
            print(f"从页面提取Prompt数据时出错: {e}")
            import traceback
            traceback.print_exc()

        return prompts

    def parse_item_data(self, raw_data):
        """解析原始Prompt数据"""
        try:
            params = raw_data.get('params', {})

            # 从raw_data中提取imageId
            image_id = raw_data.get('imageId', '')
            image_url = raw_data.get('imageUrl', '')
            time_text = raw_data.get('timeText', '')

            # 解析时间文本
            generation_time = self.parse_time_text(time_text) if time_text else datetime.now()

            # 生成数据字典（不包含imageId字段，因为不是数据库字段）
            prompt_data = {
                'generation_time': generation_time.strftime('%Y-%m-%d %H:%M:%S'),
                'image_1_url': image_url,
                'prompt_text': raw_data.get('promptText', ''),
                'prompt_image': '',
                'no_prompt': '',
                'version_v': params.get('v', ''),
                'version_niji': params.get('niji', ''),
                'aspect_ar': params.get('ar', ''),
                'iw': params.get('iw', ''),
                'sw': params.get('sw', ''),
                'sv': params.get('sv', ''),
                'oref_ow': params.get('oref', '') or params.get('ow', ''),
                'chaos_c': params.get('chaos', '') or params.get('c', ''),
                'profile_p': params.get('profile', ''),  # 修复：使用profile而不是p
                'quality_q': params.get('quality', '') or params.get('q', ''),
                'seed': params.get('seed', ''),
                'raw': 'raw' in params,
                'stylize_s': params.get('stylize', '') or params.get('s', ''),
                'sref': params.get('sref', ''),
                'tile': 'tile' in params,
                'draft': 'draft' in params,
                'weird_w': params.get('weird', '') or params.get('w', ''),
            }

            # 过滤掉空值
            prompt_data = {k: v for k, v in prompt_data.items() if v != '' and v is not None}
            return prompt_data

        except Exception as e:
            print(f"解析Prompt数据时出错: {e}")
            return {}

    def insert_with_composite_key(self, item_data):
        """使用复合唯一键（image_1_url + prompt_text）插入或更新数据"""
        try:
            # 过滤掉None值和空字符串
            filtered_data = {k: v for k, v in item_data.items() if v is not None and v != ''}

            if not filtered_data:
                print("数据为空，跳过插入")
                return False

            image_1_url = filtered_data.get('image_1_url', '')
            prompt_text = filtered_data.get('prompt_text', '')

            if not image_1_url or not prompt_text:
                print("缺少必需的字段 image_1_url 或 prompt_text，跳过插入")
                return False

            # 删除非数据库字段（如果有的话）
            filtered_data.pop('imageId', None)

            # 检查是否存在记录
            check_sql = f"""
            SELECT id FROM `{self.db.db_name}`.`{self.db.table_name}`
            WHERE `image_1_url` = %s AND `prompt_text` = %s
            LIMIT 1
            """

            with self.db.connection.cursor() as cursor:
                cursor.execute(check_sql, (image_1_url, prompt_text))
                existing = cursor.fetchone()

                if existing:
                    # 记录已存在，执行更新
                    update_columns = [f"`{k}` = %s" for k in filtered_data.keys() if k not in ['image_1_url', 'prompt_text']]
                    update_values = [v for k, v in filtered_data.items() if k not in ['image_1_url', 'prompt_text']]
                    update_values.extend([image_1_url, prompt_text])

                    update_sql = f"""
                    UPDATE `{self.db.db_name}`.`{self.db.table_name}`
                    SET {', '.join(update_columns)}
                    WHERE `image_1_url` = %s AND `prompt_text` = %s
                    """

                    cursor.execute(update_sql, update_values)
                    self.db.connection.commit()
                    print(f"[UPDATE] 提示词: {prompt_text[:30]}...")
                    return True
                else:
                    # 记录不存在，执行插入
                    columns = ', '.join([f"`{k}`" for k in filtered_data.keys()])
                    placeholders = ', '.join(['%s'] * len(filtered_data))
                    values = list(filtered_data.values())

                    insert_sql = f"""
                    INSERT INTO `{self.db.db_name}`.`{self.db.table_name}`
                    ({columns})
                    VALUES ({placeholders})
                    """

                    cursor.execute(insert_sql, values)
                    self.db.connection.commit()

                    gen_time_str = filtered_data.get('generation_time', '')[:10]
                    print(f"[INSERT] 提示词: {prompt_text[:30]}... | 时间: {gen_time_str}")
                    return True

        except Exception as e:
            print(f"插入/更新数据失败: {e}")
            self.db.connection.rollback()
            return False

    async def process_new_items(self, raw_items, progress_bar):
        """处理新获取的数据（覆盖基类方法以使用复合键）"""
        new_items = []
        collected_ids = {self._get_item_id(i) for i in self.collected_items}
        skipped_count = 0
        inserted_count = 0
        updated_count = 0

        for raw_item in raw_items:
            item_data = self.parse_item_data(raw_item)

            # 如果解析失败，跳过
            if not item_data:
                skipped_count += 1
                continue

            item_id = self._get_item_id(item_data)

            # 检查内存去重
            if item_id and item_id not in collected_ids:
                new_items.append(item_data)
                self.collected_items.append(item_data)
                collected_ids.add(item_id)

                # 使用自定义的插入方法（会返回True表示成功）
                result = self.insert_with_composite_key(item_data)
                if result:
                    self.processed_count += 1
                    progress_bar.update(1)

                    # 统计插入和更新数量（通过检查返回消息类型判断）
                    # insert_with_composite_key会打印[INSERT]或[UPDATE]
            else:
                skipped_count += 1

        if new_items:
            print(f"[OK] 本次循环处理: {len(new_items)} 条{self.config['item_name']} (跳过: {skipped_count} 已存在: {len(raw_items) - len(new_items) - skipped_count})，累计已处理 {self.processed_count} 条")
        else:
            print(f"[WARNING] 本次循环获取到 {len(raw_items)} 条{self.config['item_name']}，但都是已存在的或被过滤的")

    async def scroll_and_load(self):
        """滚动 #pageScroll 容器"""
        try:
            # 使用固定的较大滚动距离（约 1000px）
            scroll_amount = 1000

            print(f"  滚动 {scroll_amount}px...")

            # 滚动 #pageScroll 容器
            await self.page.evaluate(f"""
                (scrollAmount) => {{
                    const scrollContainer = document.querySelector('#pageScroll');
                    if (scrollContainer) {{
                        const newScrollTop = scrollContainer.scrollTop + scrollAmount;
                        scrollContainer.scrollTop = newScrollTop;
                        // 触发滚动事件
                        scrollContainer.dispatchEvent(new Event('scroll', {{ bubbles: true }}));
                        return {{
                            scrollTop: newScrollTop,
                            scrollHeight: scrollContainer.scrollHeight
                        }};
                    }}
                    return {{scrollTop: 0, scrollHeight: 0}};
                }}
            """, scroll_amount)

            await asyncio.sleep(2)  # 增加等待时间

            # 检查是否需要继续滚动
            result = await self.page.evaluate("""
                () => {
                    const scrollContainer = document.querySelector('#pageScroll');
                    if (scrollContainer) {
                        return {
                            scrollTop: scrollContainer.scrollTop,
                            scrollHeight: scrollContainer.scrollHeight
                        };
                    }
                    return {scrollTop: 0, scrollHeight: 0};
                }
            """)

            current_scroll = result.get('scrollTop', 0)
            page_height = result.get('scrollHeight', 0)

            print(f"  当前滚动位置: {current_scroll}px, 页面高度: {page_height}px")

            if current_scroll >= page_height - 2000:
                print("  已接近页面底部")

        except Exception as e:
            print(f"滚动页面时出错: {e}")
            import traceback
            traceback.print_exc()

    async def get_total_items_count(self):
        """获取Prompt总数"""
        try:
            # 从页面尝试获取总数
            total_text = await self.page.evaluate("""
                () => {
                    // 尝试查找包含总数的元素
                    const elements = document.querySelectorAll('*');
                    for (let el of elements) {
                        const text = el.textContent;
                        if (text.match(/\\d+\\s*(个|条|prompts|images)/i)) {
                            return text;
                        }
                    }
                    return '';
                }
            """)

            if total_text:
                match = re.search(r'(\d+)', total_text)
                if match:
                    self.total_items = int(match.group(1))
                    print(f"从页面获取到Prompt总数: {self.total_items}")
                    return

            # 如果页面没有总数，从数据库获取
            db_count = self.db.get_total_count()
            if db_count > 0:
                self.total_items = db_count
                print(f"无法从页面获取总数，使用数据库已有数量: {self.total_items}")
            else:
                self.total_items = 0
                print("无法获取Prompt总数，将使用无限进度条")

        except Exception as e:
            print(f"获取Prompt总数时出错: {e}")
            self.total_items = 0

    def _get_item_id(self, item):
        """获取Prompt ID（使用复合键：image_1_url + prompt_text）"""
        if isinstance(item, dict):
            # 从image_1_url中提取UUID
            image_url = item.get('image_1_url', '')
            prompt_text = item.get('prompt_text', '')

            match = re.search(r'/([a-f0-9-]{36})', image_url)
            image_uuid = match.group(1) if match else image_url

            # 使用复合键：image_1_url + prompt_text
            if image_uuid and prompt_text:
                return f"{image_uuid}_{prompt_text}"

            # 回退：只使用image UUID
            if image_uuid:
                return image_uuid

        return super()._get_item_id(item)

    def is_within_time_range(self, generation_time):
        """检查时间是否在配置的范围内（只比较日期部分，忽略时间）"""
        if isinstance(generation_time, str):
            try:
                generation_time = datetime.strptime(generation_time, '%Y-%m-%d %H:%M:%S')
            except:
                return True

        # 只比较日期部分，忽略时间
        gen_date = datetime(generation_time.year, generation_time.month, generation_time.day)
        start_date = datetime(self.start_date.year, self.start_date.month, self.start_date.day)
        end_date = datetime(self.end_date.year, self.end_date.month, self.end_date.day)

        result = start_date <= gen_date <= end_date
        return result

    async def crawl_items(self):
        """重写爬取主流程以支持时间范围停止"""
        print("正在解析页面获取总数...")
        await self.get_total_items_count()

        progress_bar = self.create_progress_bar()
        anti_detection = self.config.get('anti_detection_config', {})

        try:
            max_scrolls = anti_detection.get('max_scrolls', 100)
            scroll_count = 0
            no_new_data_count = 0

            print(f"\n{'='*50}")
            print(f"开始爬取{self.config['item_name']}数据...")
            await asyncio.sleep(2)

            while scroll_count < max_scrolls:
                print(f"\n{'='*50}")
                print(f"第 {scroll_count + 1} 次循环开始")
                print(f"{'='*50}")

                # 提取页面数据
                raw_items = await self.extract_items_from_page()

                # 如果 extract_items_from_page 返回空列表，说明超出时间范围
                if not raw_items or len(raw_items) == 0:
                    print("\n超出配置时间范围，停止爬取，浏览器关闭")
                    break

                await self.process_new_items(raw_items, progress_bar)

                # 检查是否已完成
                if self.total_items > 0 and self.processed_count >= self.total_items:
                    print(f"\n🎉 已获取全部 {self.total_items} 条{self.config['item_name']}，停止爬取")
                    break

                # 反风控延时
                delay = random.uniform(
                    anti_detection.get('min_delay', 1),
                    anti_detection.get('max_delay', 3)
                )
                print(f"\n等待 {delay:.1f} 秒（反风控延时）...")
                await asyncio.sleep(delay)

                # 滚动页面
                print("\n开始滚动页面...")
                await self.scroll_and_load()

                # 等待内容加载
                await asyncio.sleep(anti_detection.get('scroll_load_delay', 2))

                scroll_count += 1

                if scroll_count >= max_scrolls:
                    print(f"\n⚠️  已达到最大滚动次数 {max_scrolls}，停止爬取")

        except KeyboardInterrupt:
            print("\n用户中断爬取...")
        except Exception as e:
            print(f"\n爬取过程中出错: {e}")
            import traceback
            traceback.print_exc()
        finally:
            progress_bar.close()
            print(f"\n{'='*50}")
            print(f"爬取完成！共处理 {self.processed_count} 条{self.config['item_name']}数据")
            print(f"{'='*50}")

    async def check_login_status(self):
        """检查登录状态"""
        try:
            print("等待页面完全加载和Cloudflare验证完成...")
            await asyncio.sleep(30)  # 增加初始等待时间到30秒

            # 检查是否有Cloudflare验证（重试3次）
            max_retries = 3
            retry_count = 0

            while retry_count < max_retries:
                is_cloudflare = await self.page.evaluate("""
                    () => {
                        const bodyText = document.body.textContent.toLowerCase();
                        const title = document.title.toLowerCase();
                        return bodyText.includes('cloudflare') ||
                               bodyText.includes('checking your browser') ||
                               bodyText.includes('enable javascript') ||
                               bodyText.includes('verifying you are human') ||
                               bodyText.includes('performing security verification') ||
                               bodyText.includes('验证') ||
                               title.includes('just a moment');
                    }
                """)

                if is_cloudflare:
                    retry_count += 1
                    print(f"检测到Cloudflare验证 (第{retry_count}次)")
                    print("等待验证完成...")

                    if retry_count < max_retries:
                        print(f"等待30秒后再次检查...")
                        await asyncio.sleep(30)
                    else:
                        print("Cloudflare验证超时，请手动等待或刷新页面")
                        print("验证完成后，按回车键继续...")
                        input()
                else:
                    print("Cloudflare验证已完成！")
                    break

            # 等待页面稳定
            await asyncio.sleep(5)

            # 检查页面是否真的加载了数据
            await asyncio.sleep(5)  # 等待5秒让页面完全加载

            # 检查真正的滚动容器高度
            page_height = await self.page.evaluate("""
                () => {
                    const scrollContainer = document.querySelector('#pageScroll');
                    return scrollContainer ? scrollContainer.scrollHeight : document.body.scrollHeight;
                }
            """)
            print(f"当前页面高度: {page_height}px")

            # 检查是否有图片
            images_count = await self.page.evaluate("""
                () => document.querySelectorAll('img[src*="cdn.midjourney.com"]').length
            """)
            print(f"找到图片数量: {images_count}")

            # 检查是否有时间标签
            time_labels_count = await self.page.evaluate("""
                () => document.querySelectorAll('div[class*="pointer-events-none"]').length
            """)
            print(f"找到时间标签数量: {time_labels_count}")

            # 如果页面高度很小（只有viewport高度），说明内容没有加载
            if page_height < 2000:
                print("=" * 60)
                print("警告：页面内容似乎没有完全加载！")
                print("可能的原因：")
                print("1. 需要登录才能查看历史记录")
                print("2. 页面需要手动滚动触发加载")
                print("3. 网络问题导致内容加载失败")
                print()
                print("请手动检查浏览器中的页面，确认：")
                print("- 是否能看到历史生成的图片？")
                print("- 页面是否已登录？")
                print()
                print("按回车键继续，或者 Ctrl+C 退出...")
                print("=" * 60)
                try:
                    input()
                except EOFError:
                    print("继续执行...")

            # 检查是否在登录页面
            is_login_page = await self.page.evaluate("""
                () => {
                    const url = window.location.href;
                    const title = document.title.toLowerCase();
                    return title.includes('log in') ||
                           title.includes('sign in') ||
                           url.includes('/auth/') ||
                           url.includes('/login') ||
                           url.includes('/signin');
                }
            """)

            if is_login_page:
                print("=" * 60)
                print("检测到登录页面")
                print("=" * 60)
                print("请在浏览器中完成以下操作：")
                print("1. 登录你的Midjourney账号")
                print("2. 等待跳转到Imagine页面")
                print("3. 确认可以看到历史生成的图片")
                print()
                print("登录完成后，按回车键继续...")
                print("=" * 60)

                try:
                    input()
                    print("登录完成，开始爬取数据...")
                except EOFError:
                    print("检测到非交互模式，等待60秒让用户完成登录...")
                    await asyncio.sleep(60)
                    print("继续爬取...")
            else:
                print("页面加载完成，开始爬取数据...")

        except Exception as e:
            print(f"检查登录状态时出错: {e}")
            print("请手动确认登录状态...")


async def main():
    """主函数"""
    crawler = NijijourneyCrawler()
    await crawler.start()


if __name__ == "__main__":
    asyncio.run(main())
