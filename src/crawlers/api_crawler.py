# -*- coding: utf-8 -*-
"""
使用Midjourney API直接获取Prompt数据 - 纯监听模式
只监听浏览器触发的API响应，不手动调用API
"""

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright
from ..core.db_manager import DatabaseManager
from ..config.nijijourney_config import (
    MYSQL_CONFIG, TABLE_NAME, PLATFORM_CONFIG,
    EXCLUDED_OPERATIONS, VIDEO_INDICATORS
)

# 获取项目根目录
project_root = Path(__file__).parent.parent.parent

# 时间范围配置
TIME_RANGE = PLATFORM_CONFIG.get('time_range', {})


class ApiCrawler:
    """使用API的爬虫类 - 纯监听模式"""

    def __init__(self):
        """初始化爬虫"""
        self.db = DatabaseManager(MYSQL_CONFIG)
        self.db.table_name = TABLE_NAME
        self.db.create_table()

        # 从存储的用户信息中提取user_id
        self.user_id = self._extract_user_id()

        # API基础URL
        self.api_base = "https://www.midjourney.com/api/imagine"

        # 时间范围相关变量
        self.min_generation_time = None  # 记录所有API响应中的最小生成时间
        self.time_range_reached = False  # 标记是否已达到时间范围

    def _extract_user_id(self):
        """从用户信息中提取user_id"""
        try:
            # 从之前的测试中我们知道user_id
            return "d18f1164-c522-4ade-a95a-06e6999e742f"
        except:
            return None

    async def start(self):
        """启动爬虫"""
        print("=" * 60)
        print("Midjourney API 爬虫启动 [v3.0 - 纯监听模式]")
        print("=" * 60)
        print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"用户ID: {self.user_id}")

        # 显示时间范围配置
        if TIME_RANGE:
            print(f"\n时间范围配置:")
            print(f"  开始时间: {TIME_RANGE.get('start_date', 'N/A')}")
            print(f"  结束时间: {TIME_RANGE.get('end_date', 'N/A')}")
            print(f"  ⚠️  只会插入此时间范围内的数据")
        else:
            print(f"\n时间范围配置: 未配置（将获取所有数据）")

        print()

        async with async_playwright() as p:
            # 加载登录状态
            try:
                auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
                with open(auth_state_path, 'r', encoding='utf-8') as f:
                    auth_state = json.load(f)
                print("✓ 成功加载登录状态")

                # 检查登录状态的有效性
                cookies = auth_state.get('cookies', [])
                if cookies:
                    print(f"  - Cookies数量: {len(cookies)}")
                    # 检查是否有认证相关的cookie
                    auth_cookies = [c for c in cookies if 'auth' in c.get('name', '').lower()]
                    if auth_cookies:
                        print(f"  - 认证Cookie数量: {len(auth_cookies)}")
                    else:
                        print("⚠ 警告: 未找到认证相关的Cookie")
            except Exception as e:
                auth_state = None
                print(f"⚠ 无法加载登录状态: {e}")
                print("⚠ 将以未登录状态运行，可能无法获取数据")

            print("\n启动浏览器...")
            browser = await p.chromium.launch(
                channel='chrome',
                headless=False,  # 改为非headless模式，让浏览器可见
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                ]
            )
            print("✓ 浏览器启动成功（窗口应该已打开）")

            context = await browser.new_context(
                storage_state=auth_state,
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            )

            page = await context.new_page()
            print("✓ 页面创建完成\n")

            # 收集API响应
            api_responses = []
            seen_cursors = set()  # 记录已处理的cursor，避免重复

            # 统计信息
            stats = {
                'api_calls': 0,      # 接口调用次数
                'crawled_count': 0,   # 爬取的数据条数
                'inserted_count': 0,   # 实际插入的数据条数
                'skipped_count': 0,    # 跳过的数据条数（超时范围）
            }

            async def handle_response(response):
                url = response.url
                if '/api/imagine?' in url and response.status == 200:
                    try:
                        content_type = response.headers.get('content-type', '')
                        if 'application/json' in content_type:
                            data = await response.text()
                            parsed_data = json.loads(data)

                            # 检查是否是新响应（通过cursor判断）
                            if 'cursor' in parsed_data:
                                cursor = parsed_data['cursor']
                                if cursor not in seen_cursors:
                                    seen_cursors.add(cursor)
                                    api_responses.append(parsed_data)
                                    stats['api_calls'] += 1

                                    # 记录响应详情
                                    jobs = parsed_data.get('data', [])
                                    job_count = len(jobs)
                                    stats['crawled_count'] += job_count

                                    # 检查时间范围
                                    response_min_time = self._get_response_min_time(jobs)
                                    if response_min_time:
                                        if self.min_generation_time is None or response_min_time < self.min_generation_time:
                                            self.min_generation_time = response_min_time

                                    print(f"✓ 新API响应 #{len(api_responses)}: 获取 {job_count} 个任务")
                                    print(f"  Cursor: {cursor[:50]}...")
                                    if response_min_time:
                                        print(f"  本批最早时间: {response_min_time}")

                                    # 检查是否已达到时间范围
                                    if self._check_time_range_reached(self.min_generation_time):
                                        self.time_range_reached = True
                                        print(f"\n✓ 已达到时间范围起点（{TIME_RANGE.get('start_date', 'N/A')}）")
                                        print(f"  当前最早数据时间: {self.min_generation_time}")
                            else:
                                # 已处理过这个cursor，跳过
                                pass
                    except Exception as e:
                        print(f"✗ 处理API响应失败: {e}")
                        print(f"  URL: {url}")

            page.on('response', handle_response)

            # 访问页面触发API调用
            print("正在访问页面...")
            try:
                await page.goto('https://www.midjourney.com/imagine',
                              wait_until='networkidle',
                              timeout=60000)
                print("✓ 页面加载完成")

                # 检查页面是否正确加载
                page_title = await page.title()
                print(f"  页面标题: {page_title}")

                # 检查是否被重定向到登录页
                current_url = page.url
                print(f"  当前URL: {current_url}")

                if 'login' in current_url.lower():
                    print("✗ 警告: 被重定向到登录页面，登录状态可能失效")
                    print("  请检查登录状态文件或重新登录")
                elif 'imagine' not in current_url.lower():
                    print(f"⚠ 警告: 页面URL异常，可能未正确加载")

            except Exception as e:
                print(f"✗ 页面加载失败: {e}")
                await browser.close()
                return

            # 等待初始API响应
            print("等待初始API响应...")
            await asyncio.sleep(5)
            print(f"✓ 初始获取到 {len(api_responses)} 个API响应")

            if not api_responses:
                print("\n⚠ 未获取到初始API响应，无法继续")
                print("请检查浏览器登录状态后重试")
                await browser.close()
                return

            # 检查时间范围配置
            if TIME_RANGE:
                print(f"\n时间范围检查:")
                print(f"  目标开始时间: {TIME_RANGE.get('start_date', 'N/A')}")
                if self.min_generation_time:
                    print(f"  当前最早数据: {self.min_generation_time}")
                    if self._check_time_range_reached(self.min_generation_time):
                        print(f"  ✓ 已达到时间范围起点，无需继续等待其他接口")
                        print(f"  → 当前数据已满足时间范围要求")
                        self.time_range_reached = True
                    else:
                        print(f"  ⚠ 尚未达到时间范围起点")
                        print(f"  → 需要等待其他接口调用以获取更早的数据")
                else:
                    print(f"  ⚠ 当前数据无时间信息，无法判断时间范围")
                    print(f"  → 将继续监听接口调用")
            else:
                print(f"\n时间范围未配置，将获取所有可用数据")

            # 保存前2个接口的数据到数据库
            print("\n" + "=" * 60)
            print("保存初始API响应的数据到数据库（带时间范围过滤）")
            print("=" * 60)

            initial_jobs_count = 0
            for response_data in api_responses:
                if 'data' in response_data:
                    jobs = response_data['data']
                    print(f"  - API响应: {len(jobs)} 条数据")
                    initial_jobs_count += len(jobs)

                    # 实时保存到数据库（带时间范围过滤）
                    batch_inserted = 0
                    batch_skipped = 0
                    for i, job in enumerate(jobs):
                        try:
                            prompt_data = self._parse_job_data(job)
                            if prompt_data:
                                # 检查是否在时间范围内
                                if self._is_data_in_time_range(prompt_data.get('generation_time')):
                                    self.db.insert_item(prompt_data)
                                    batch_inserted += 1
                                    stats['inserted_count'] += 1
                                else:
                                    batch_skipped += 1
                                    stats['skipped_count'] += 1
                            if (i + 1) % 1000 == 0:
                                print(f"    已处理 {i + 1}/{len(jobs)} 条数据 (插入: {batch_inserted}, 跳过: {batch_skipped})")
                        except Exception as e:
                            print(f"    ✗ 处理第 {i+1} 条数据失败: {e}")
                    print(f"    ✓ 本批处理完成: 插入 {batch_inserted} 条, 跳过 {batch_skipped} 条")

            print(f"\n✓ 初始API响应数据处理完成")
            print(f"{'='*60}")
            print(f"📊 初始阶段统计：")
            print(f"  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            print(f"  📡 调用接口次数: {stats['api_calls']}")
            print(f"  📥 爬取数据条数: {stats['crawled_count']}")
            print(f"  💾 插入数据条数: {stats['inserted_count']}")
            print(f"  ⏭️  跳过数据条数: {stats['skipped_count']} (超出时间范围）")
            print(f"  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            if TIME_RANGE:
                print(f"\n📅 时间范围: {TIME_RANGE.get('start_date', 'N/A')} ~ {TIME_RANGE.get('end_date', 'N/A')}")
                if self.min_generation_time:
                    print(f"  最早获取数据: {self.min_generation_time}")
                    if self._check_time_range_reached(self.min_generation_time):
                        print(f"\n✅ 时间范围已满足，无需继续爬取")
                        print(f"\n✓ 数据已保存到数据库")
                        await browser.close()
                        self.db.close()
                        return
                    else:
                        print(f"\n⏳ 尚未达到时间范围起点，需要继续爬取")
                else:
                    # 没有时间信息，无法判断时间范围
                    print(f"\n⚠️  所有数据都没有时间信息，无法判断时间范围")
                    print(f"  → 将尝试爬取所有可用数据")
            else:
                print(f"\n✓ 数据已保存到数据库")

            # 如果已达到时间范围，直接退出
            if self.time_range_reached:
                await browser.close()
                self.db.close()
                return

            # 开始循环：通过触发页面滚动来获取更多API响应
            print("\n" + "=" * 60)
            print("开始循环获取数据（通过触发页面滚动）")
            print("=" * 60)
            print("\n📝 工作原理：")
            print("  - 不手动调用API")
            print("  - 通过程序触发页面滚动")
            print("  - 页面自动触发API调用")
            print("  - 监听并捕获API响应")
            if TIME_RANGE:
                print("  - 过滤超出时间范围的数据")
            print("  - 实时保存到数据库\n")

            max_rounds = 200  # 最多200轮
            round_count = 0
            no_new_data_count = 0
            previous_api_count = len(api_responses)

            while round_count < max_rounds:
                round_count += 1

                # 检查是否有新数据
                current_api_count = len(api_responses)
                if current_api_count == previous_api_count:
                    no_new_data_count += 1
                else:
                    no_new_data_count = 0
                    previous_api_count = current_api_count

                # 如果连续3轮没有新数据，可能已经到顶部了
                if no_new_data_count >= 3:
                    print(f"\n⚠ 连续 {no_new_data_count} 轮没有新API响应")
                    print("⚠ 可能已经到达数据顶部或页面需要刷新")
                    print("\n请选择操作:")
                    print("  1. 刷新页面继续（推荐）")
                    print("  2. 退出程序")

                    choice = input("\n请输入选择 (1/2，默认1): ").strip() or "1"

                    if choice == "1":
                        print("\n✓ 刷新页面...")
                        # 刷新页面
                        await page.reload(wait_until='networkidle')
                        await asyncio.sleep(3)
                        # 重置计数器
                        no_new_data_count = 0
                        previous_api_count = len(api_responses)
                    else:
                        print("\n✓ 用户选择退出")
                        break
                else:
                    no_new_data_count = 0

                print(f"\n{'='*60}")
                print(f"🔄 第 {round_count} 轮触发页面加载")
                print(f"{'='*60}")
                print(f"当前已获取 {current_api_count} 个API响应")

                # 等待用户确认
                print("\n📋 请在浏览器中执行以下操作：")
                print("  1. 向下滚动页面到底部（建议滚动10-20次）")
                print("  2. 点击几张图片触发页面交互")
                print("  3. 等待5-10秒让新数据完全加载")
                print("\n操作完成后请按回车键继续...")
                input()

                # 更新cookies
                print("正在更新浏览器cookies...")
                try:
                    updated_storage_state = await context.storage_state()
                    auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
                    with open(auth_state_path, 'w', encoding='utf-8') as f:
                        json.dump(updated_storage_state, f, ensure_ascii=False, indent=2)
                    print("✓ 登录状态已更新并保存")
                except Exception as e:
                    print(f"⚠ 更新登录状态失败: {e}")
                print()

                # 通过JavaScript滚动页面（模拟用户操作）
                print("正在触发页面滚动加载更多数据...")

                # 获取页面高度
                scroll_info = await page.evaluate("""
                    () => {
                        return {
                            scrollHeight: document.body.scrollHeight,
                            scrollTop: window.scrollY,
                            clientHeight: window.innerHeight
                        };
                    }
                """)

                print(f"  页面信息: scrollHeight={scroll_info['scrollHeight']}, scrollTop={scroll_info['scrollTop']}")

                # 滚动到页面底部
                await page.evaluate("""
                    () => {
                        window.scrollTo({
                            top: document.body.scrollHeight,
                            behavior: 'smooth'
                        });
                    }
                """)

                # 等待新数据加载
                await asyncio.sleep(3)
                
                # 检查是否有新的API响应
                new_api_count = len(api_responses)
                if new_api_count > current_api_count:
                    new_responses = new_api_count - current_api_count
                    print(f"  ✓ 新增 {new_responses} 个API响应")

                    # 保存新数据到数据库
                    for i in range(current_api_count, new_api_count):
                        response_data = api_responses[i]
                        if 'data' in response_data:
                            jobs = response_data['data']
                            print(f"   保存API响应 #{i+1}: {len(jobs)} 条数据")

                            # 检查本批数据的时间范围
                            response_min_time = self._get_response_min_time(jobs)
                            if response_min_time:
                                if self.min_generation_time is None or response_min_time < self.min_generation_time:
                                    self.min_generation_time = response_min_time
                                print(f"     本批最早时间: {response_min_time}")

                            # 保存新数据到数据库（带时间范围过滤）
                            batch_inserted = 0
                            batch_skipped = 0
                            for j, job in enumerate(jobs):
                                try:
                                    prompt_data = self._parse_job_data(job)
                                    if prompt_data:
                                        # 检查是否在时间范围内
                                        if self._is_data_in_time_range(prompt_data.get('generation_time')):
                                            self.db.insert_item(prompt_data)
                                            batch_inserted += 1
                                            stats['inserted_count'] += 1
                                        else:
                                            batch_skipped += 1
                                            stats['skipped_count'] += 1
                                    if (j + 1) % 1000 == 0:
                                        print(f"    已处理 {j + 1}/{len(jobs)} 条数据 (插入: {batch_inserted}, 跳过: {batch_skipped})")
                                except Exception as e:
                                    print(f"    ✗ 保存数据失败: {e}")
                            print(f"  ✓ 本批处理完成: 插入 {batch_inserted} 条, 跳过 {batch_skipped} 条")

                            # 检查是否已达到时间范围
                            if self._check_time_range_reached(self.min_generation_time):
                                print(f"\n{'='*60}")
                                print(f"✓ 已达到时间范围起点（{TIME_RANGE.get('start_date', 'N/A')}）")
                                print(f"  当前最早数据时间: {self.min_generation_time}")
                                print(f"✓ 无需继续爬取更多数据")
                                print(f"{'='*60}")
                                self.time_range_reached = True
                                break

                    # 如果达到时间范围，直接退出并显示统计
                    if self.time_range_reached:
                        break

                    # 更新前一次的数量
                    current_api_count = new_api_count
                else:
                    print(f"  ⚠ 没有新的API响应")

                # 每轮都更新cookies
                try:
                    updated_storage_state = await context.storage_state()
                    auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
                    with open(auth_state_path, 'w', encoding='utf-8') as f:
                        json.dump(updated_storage_state, f, ensure_ascii=False, indent=2)
                    print("  ✓ 已更新cookies")
                except Exception as e:
                    print(f"  ⚠ 更新cookies失败: {e}")

                print()

            print(f"\n{'='*60}")
            print(f"✓ 爬取任务完成")
            print(f"{'='*60}")
            print(f"\n📊 统计信息：")
            print(f"  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            print(f"  📡 调用接口次数: {stats['api_calls']}")
            print(f"  📥 爬取数据条数: {stats['crawled_count']}")
            print(f"  💾 插入数据条数: {stats['inserted_count']}")
            print(f"  ⏭️  跳过数据条数: {stats['skipped_count']} (超出时间范围）")
            print(f"  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            if TIME_RANGE:
                print(f"\n📅 时间范围: {TIME_RANGE.get('start_date', 'N/A')} ~ {TIME_RANGE.get('end_date', 'N/A')}")
                if self.min_generation_time:
                    print(f"  最早获取数据: {self.min_generation_time}")
            print(f"\n✓ 数据已保存到数据库")

            await browser.close()
            self.db.close()
            print("✓ 浏览器和数据库连接已关闭")

    def _parse_job_data(self, job):
        """解析任务数据"""
        try:
            # 检查必要的字段
            job_id = job.get('id', '')
            if not job_id:
                return None

            # 解析full_command获取prompt和参数
            full_command = job.get('full_command', '')
            prompt_text, params = self._parse_full_command(full_command)

            # 生成图片URL
            image_url = f"https://cdn.midjourney.com/{job_id}/0_0_640_N.webp?method=shortest"

            # 解析时间
            enqueue_time = job.get('enqueue_time', '')
            generation_time = None

            if enqueue_time:
                try:
                    generation_time = datetime.fromisoformat(enqueue_time.replace('Z', '+00:00'))
                    generation_time_str = generation_time.strftime('%Y-%m-%d %H:%M:%S')
                except Exception as e:
                    # 只在严重错误时输出日志
                    if 'enqueue_time' not in str(e):
                        print(f"⚠ 时间解析失败: {e}")
                    generation_time_str = ''
                    generation_time = None
            else:
                generation_time_str = ''

            # 检查是否有有效的prompt或参数
            if not prompt_text.strip() and not any(params.values()):
                # 如果没有prompt也没有参数，返回None
                return None

            # 生成数据字典
            prompt_data = {
                'generation_time': generation_time_str,
                'image_1_url': image_url,
                'prompt_text': prompt_text,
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
                'profile_p': params.get('profile', ''),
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

            # 减少日志输出频率
            return prompt_data

        except Exception as e:
            # 只在关键错误时输出
            if 'job' not in str(e):
                print(f"⚠ 解析任务数据异常: {e}")
            return None

    def _parse_full_command(self, full_command):
        """解析full_command获取prompt和参数"""
        prompt_text = ''
        params = {}

        try:
            # 提取所有--参数
            param_pattern = r'--(\w+)(?:\s+([^-]+))?'
            matches = re.findall(param_pattern, full_command)

            for param_name, param_value in matches:
                param_value = param_value.strip() if param_value else ''
                params[param_name.lower()] = param_value

            # 移除所有参数，剩下的就是prompt
            prompt_text = re.sub(r'--\w+(?:\s+[^-]+)?', '', full_command).strip()

            return prompt_text, params

        except Exception as e:
            print(f"解析full_command失败: {e}")
            return full_command, {}

    def _get_response_min_time(self, jobs):
        """获取一批数据中最早的生成时间"""
        if not jobs:
            return None

        min_time = None
        for job in jobs:
            enqueue_time = job.get('enqueue_time', '')
            if enqueue_time:
                try:
                    generation_time = datetime.fromisoformat(enqueue_time.replace('Z', '+00:00'))
                    if min_time is None or generation_time < min_time:
                        min_time = generation_time
                except Exception:
                    pass  # 忽略解析失败的时间

        return min_time.strftime('%Y-%m-%d %H:%M:%S') if min_time else None

    def _check_time_range_reached(self, current_min_time_str):
        """检查是否已达到时间范围的起点"""
        if not TIME_RANGE or not TIME_RANGE.get('start_date'):
            return False  # 没有配置时间范围，不限制

        if not current_min_time_str:
            return False  # 没有时间信息，无法判断

        try:
            start_date = datetime.strptime(TIME_RANGE['start_date'], '%Y-%m-%d')
            current_min_time = datetime.strptime(current_min_time_str, '%Y-%m-%d %H:%M:%S')

            # 如果当前最早时间早于或等于开始时间，说明已经到达时间范围起点
            return current_min_time <= start_date
        except Exception as e:
            print(f"⚠ 时间范围检查失败: {e}")
            return False

    def _is_data_in_time_range(self, generation_time_str):
        """检查单条数据是否在时间范围内"""
        if not TIME_RANGE or not TIME_RANGE.get('start_date'):
            return True  # 没有配置时间范围，全部数据都有效

        if not generation_time_str:
            return False  # 没有时间信息，视为超出范围

        try:
            start_date = datetime.strptime(TIME_RANGE['start_date'], '%Y-%m-%d')
            end_date = None
            if TIME_RANGE.get('end_date'):
                end_date = datetime.strptime(TIME_RANGE['end_date'], '%Y-%m-%d')
                # 设置结束日期为当天的23:59:59
                from datetime import timedelta
                end_date = end_date.replace(hour=23, minute=59, second=59)

            generation_time = datetime.strptime(generation_time_str, '%Y-%m-%d %H:%M:%S')

            # 检查是否在时间范围内
            in_range = generation_time >= start_date
            if end_date:
                in_range = in_range and generation_time <= end_date

            return in_range
        except Exception as e:
            print(f"⚠ 检查数据时间范围失败: {e}")
            return False


async def main():
    """主函数"""
    crawler = ApiCrawler()
    await crawler.start()


if __name__ == "__main__":
    asyncio.run(main())
