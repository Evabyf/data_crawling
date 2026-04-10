# -*- coding: utf-8 -*-
"""
使用Midjourney API直接获取Prompt数据 - 更新版（滚动分页）
"""

import asyncio
import json
import re
import urllib.parse
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright
from ..core.db_manager import DatabaseManager
from ..config.nijijourney_config import MYSQL_CONFIG, TABLE_NAME, PLATFORM_CONFIG

# 获取项目根目录
project_root = Path(__file__).parent.parent.parent


class ApiCrawler:
    """使用API的爬虫类"""

    def __init__(self):
        """初始化爬虫"""
        self.db = DatabaseManager(MYSQL_CONFIG)
        self.db.table_name = TABLE_NAME
        self.db.create_table()

        # 从存储的用户信息中提取user_id
        self.user_id = self._extract_user_id()

        # API基础URL
        self.api_base = "https://www.midjourney.com/api/imagine"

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
        print("Midjourney API 爬虫启动")
        print("=" * 60)
        print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"用户ID: {self.user_id}")
        print()

        async with async_playwright() as p:
            # 加载登录状态
            try:
                auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
                with open(auth_state_path, 'r', encoding='utf-8') as f:
                    auth_state = json.load(f)
                print("OK 成功加载登录状态")

                # 检查登录状态的有效性
                cookies = auth_state.get('cookies', [])
                if cookies:
                    print(f"  - Cookies数量: {len(cookies)}")
                    # 检查是否有认证相关的cookie
                    auth_cookies = [c for c in cookies if 'auth' in c.get('name', '').lower()]
                    if auth_cookies:
                        print(f"  - 认证Cookie数量: {len(auth_cookies)}")
                    else:
                        print("WARNING 警告: 未找到认证相关的Cookie")
            except Exception as e:
                auth_state = None
                print(f"WARNING 无法加载登录状态: {e}")
                print("WARNING 将以未登录状态运行，可能无法获取数据")

            print("\n启动浏览器...")
            browser = await p.chromium.launch(
                channel='chrome',
                headless=True,  # 使用headless模式
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                ]
            )
            print("OK 浏览器启动成功")

            context = await browser.new_context(
                storage_state=auth_state,
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            )

            page = await context.new_page()
            print("OK 页面创建完成\n")

            # 收集API响应
            api_responses = []
            api_urls = []  # 记录API响应的URL

            async def handle_response(response):
                url = response.url
                if '/api/imagine?' in url and response.status == 200:
                    try:
                        content_type = response.headers.get('content-type', '')
                        if 'application/json' in content_type:
                            data = await response.text()
                            parsed_data = json.loads(data)

                            # 检查是否为重复响应
                            response_str = json.dumps(parsed_data, sort_keys=True)
                            is_duplicate = False
                            for existing_response in api_responses:
                                existing_str = json.dumps(existing_response, sort_keys=True)
                                if existing_str == response_str:
                                    is_duplicate = True
                                    break

                            if not is_duplicate:
                                api_responses.append(parsed_data)
                                api_urls.append(url)

                                # 记录响应详情
                                if 'data' in parsed_data:
                                    job_count = len(parsed_data['data'])
                                    print(f"OK API响应 #{len(api_responses)}: 获取 {job_count} 个任务")

                            else:
                                print(f"Ignoring duplicate API response")
                    except Exception as e:
                        print(f"ERROR 处理API响应失败: {e}")

            page.on('response', handle_response)

            # 访问页面触发API调用
            print("正在访问页面...")
            try:
                await page.goto('https://www.midjourney.com/imagine',
                              wait_until='networkidle',
                              timeout=60000)
                print("OK 页面加载完成")

                # 检查页面是否正确加载
                current_url = page.url
                print(f"  当前URL: {current_url}")

                if 'login' in current_url.lower():
                    print("ERROR 警告: 被重定向到登录页面，登录状态可能失效")
                    await browser.close()
                    return

            except Exception as e:
                print(f"ERROR 页面加载失败: {e}")
                await browser.close()
                return

            # 等待初始API响应
            print("等待初始API响应...")
            for i in range(10):  # 最多等待10秒
                await asyncio.sleep(1)
                if len(api_responses) > 0:
                    break

            print(f"OK 初始获取到 {len(api_responses)} 个API响应")

            # 通过页面滚动触发更多API请求
            print("\n开始通过滚动获取更多数据...")

            max_scroll_cycles = 20  # 最多滚动20轮
            scroll_cycle = 0
            last_response_count = len(api_responses)
            no_new_data_count = 0

            while scroll_cycle < max_scroll_cycles and no_new_data_count < 3:
                scroll_cycle += 1
                print(f"\n第 {scroll_cycle} 轮滚动...")

                # 多次滚动到页面底部，确保触发懒加载
                for i in range(10):
                    try:
                        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        await asyncio.sleep(0.5)
                    except Exception as e:
                        print(f"滚动失败: {e}")
                        break

                # 等待API响应
                await asyncio.sleep(5)

                # 检查是否有新的API响应
                current_response_count = len(api_responses)
                new_responses = current_response_count - last_response_count

                if new_responses > 0:
                    print(f"OK 触发了 {new_responses} 个新API响应")
                    last_response_count = current_response_count
                    no_new_data_count = 0  # 重置计数器

                    # 计算新增的任务数
                    new_jobs = 0
                    for i in range(current_response_count - new_responses, current_response_count):
                        if 'data' in api_responses[i]:
                            new_jobs += len(api_responses[i]['data'])
                    print(f"  新增任务: {new_jobs} 个")

                else:
                    print(f"没有新的API响应 (第 {no_new_data_count + 1} 次)")
                    no_new_data_count += 1

                    if no_new_data_count >= 3:
                        print(f"连续3次无新数据，可能已获取全部数据")
                        break

                    # 尝试刷新页面来获取更多数据
                    print("尝试刷新页面...")
                    try:
                        await page.reload(wait_until='networkidle', timeout=60000)
                        await asyncio.sleep(5)

                        # 检查刷新后的响应
                        after_reload_count = len(api_responses)
                        if after_reload_count > current_response_count:
                            print(f"OK 刷新后新增 {after_reload_count - current_response_count} 个API响应")
                            last_response_count = after_reload_count
                            no_new_data_count = 0
                        else:
                            print(f"刷新后无新数据")
                    except Exception as e:
                        print(f"刷新失败: {e}")
                        break

            print(f"\nOK 滚动完成，共滚动 {scroll_cycle} 轮")
            print(f"OK 总计收到 {len(api_responses)} 个API响应")

            # 处理所有API响应
            all_jobs = []
            duplicate_count = 0
            seen_job_ids = set()

            for i, response_data in enumerate(api_responses):
                if 'data' in response_data:
                    jobs = response_data['data']
                    new_jobs = []
                    for job in jobs:
                        job_id = job.get('id', '')
                        if job_id and job_id not in seen_job_ids:
                            seen_job_ids.add(job_id)
                            new_jobs.append(job)
                        else:
                            duplicate_count += 1

                    all_jobs.extend(new_jobs)
                    print(f"处理API响应 #{i+1}: 新增 {len(new_jobs)} 个任务 (重复 {duplicate_count} 个)")

            print(f"总计获取 {len(all_jobs)} 个唯一任务")

            # 处理每个任务
            success_count = 0
            error_count = 0
            empty_count = 0
            time_range = {'earliest': None, 'latest': None}

            print("\n开始处理任务...")
            for i, job in enumerate(all_jobs):
                try:
                    prompt_data = self._parse_job_data(job)
                    if prompt_data:
                        # 检查时间范围
                        gen_time = prompt_data.get('generation_time', '')
                        if gen_time:
                            if time_range['earliest'] is None or gen_time < time_range['earliest']:
                                time_range['earliest'] = gen_time
                            if time_range['latest'] is None or gen_time > time_range['latest']:
                                time_range['latest'] = gen_time

                        # 插入数据库
                        try:
                            self.db.insert_item(prompt_data)
                            success_count += 1
                        except Exception as db_error:
                            print(f"ERROR 数据库插入失败 (任务 #{i+1}): {db_error}")
                            error_count += 1
                    else:
                        empty_count += 1
                except Exception as e:
                    print(f"ERROR 处理任务 #{i+1} 失败: {e}")
                    error_count += 1

                # 每1000个任务输出一次进度
                if (i + 1) % 1000 == 0:
                    print(f"进度 处理进度: {i + 1}/{len(all_jobs)} ({((i + 1) / len(all_jobs) * 100):.1f}%)")

            print(f"\nOK 处理完成!")
            print(f"  成功: {success_count}")
            print(f"  失败: {error_count}")
            print(f"  空数据: {empty_count}")
            print(f"  处理率: {(success_count / len(all_jobs) * 100):.1f}%")

            print(f"\n时间范围:")
            print(f"  最早: {time_range['earliest']}")
            print(f"  最晚: {time_range['latest']}")

            print(f"\n总体统计:")
            print(f"  API响应数量: {len(api_responses)}")
            print(f"  重复任务数量: {duplicate_count}")
            print(f"  唯一任务数量: {len(all_jobs)}")
            print(f"  实际保存数量: {success_count}")

            if success_count < len(all_jobs) * 0.9:
                print(f"\nWARNING 警告: 实际保存数量明显低于获取数量")
                print(f"  可能原因:")
                print(f"  1. 数据库中已存在重复数据")
                print(f"  2. 数据解析失败")
                print(f"  3. 空数据被过滤")

            print("\n" + "=" * 60)
            print("爬虫执行完成")
            print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 60)

            await browser.close()
            self.db.close()
            print("OK 浏览器和数据库连接已关闭")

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
                    generation_time_str = ''
                    generation_time = None
            else:
                generation_time_str = ''

            # 检查是否有有效的prompt或参数
            if not prompt_text.strip() and not any(params.values()):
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

            return prompt_data

        except Exception as e:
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


async def main():
    """主函数"""
    crawler = ApiCrawler()
    await crawler.start()


if __name__ == "__main__":
    asyncio.run(main())
