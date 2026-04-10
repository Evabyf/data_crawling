# -*- coding: utf-8 -*-
"""
使用Midjourney API直接获取Prompt数据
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
                headless=True,  # 使用headless模式
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                ]
            )
            print("✓ 浏览器启动成功")

            context = await browser.new_context(
                storage_state=auth_state,
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            )

            page = await context.new_page()
            print("✓ 页面创建完成\n")

            # 收集API响应
            api_responses = []
            api_urls = []  # 记录API响应的URL
            last_response_time = None

            async def handle_response(response):
                url = response.url
                if '/api/imagine?' in url and response.status == 200:
                    try:
                        content_type = response.headers.get('content-type', '')
                        if 'application/json' in content_type:
                            data = await response.text()
                            parsed_data = json.loads(data)
                            api_responses.append(parsed_data)
                            api_urls.append(url)

                            # 记录响应详情
                            if 'data' in parsed_data:
                                job_count = len(parsed_data['data'])
                                print(f"✓ API响应 #{len(api_responses)}: 获取 {job_count} 个任务")
                                print(f"  URL: {url[:100]}...")

                                # 输出cursor信息
                                if 'cursor' in parsed_data:
                                    cursor = parsed_data['cursor']
                                    print(f"  Cursor: {cursor[:50]}...")

                                # 输出响应的所有字段
                                print(f"  响应字段: {list(parsed_data.keys())}")

                                # 记录最新的响应时间
                                nonlocal last_response_time
                                last_response_time = datetime.now()
                            else:
                                print(f"⚠ API响应 #{len(api_responses)}: 无data字段")
                                print(f"  响应内容: {str(parsed_data)[:200]}...")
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

                # 截图保存（用于调试）
                try:
                    screenshot_path = project_root / 'data' / 'debug_screenshot.png'
                    await page.screenshot(path=str(screenshot_path))
                    print(f"✓ 调试截图已保存到: {screenshot_path}")
                except Exception as e:
                    print(f"⚠ 截图失败: {e}")

            except Exception as e:
                print(f"✗ 页面加载失败: {e}")
                await browser.close()
                return

            # 等待初始API响应
            print("等待初始API响应...")
            await asyncio.sleep(5)
            print(f"✓ 初始获取到 {len(api_responses)} 个API响应")

            # 主动循环调用API获取全部数据（基于cursor分页）
            print("\n开始基于cursor循环获取全部数据...")

            import urllib.parse

            if api_responses:
                # 从第一个API响应中提取cursor
                current_cursor = None

                # 从第一个API响应的响应体中获取cursor
                if api_responses:
                    first_response = api_responses[0]
                    if 'cursor' in first_response:
                        current_cursor = first_response['cursor']
                        print(f"✓ 从第一个API响应中提取到cursor: {current_cursor[:50]}...")

                # 获取base_url
                base_url = self.api_base
                print(f"  Base URL: {base_url}")

                if not current_cursor:
                    print("⚠ 未找到cursor，无法继续分页")
                else:
                    print(f"✓ 找到cursor，开始循环请求")

                    max_pages = 50  # 最多请求50页，防止无限循环
                    page_count = 0

                    while current_cursor and page_count < max_pages:
                        page_count += 1
                        print(f"\n请求第 {page_count} 页数据...")

                        # 构建API URL
                        page_size = 10000
                        api_url = f"{base_url}?user_id={self.user_id}&page_size={page_size}&cursor={urllib.parse.quote(current_cursor)}"

                        try:
                            # 使用JavaScript的fetch在页面上下文中发起请求
                            print(f"  发起请求: {api_url[:100]}...")

                            # 在页面上下文中使用fetch，避免被Cloudflare拦截
                            js_script = f'''
                            (async () => {{
                                async function fetchApi() {{
                                    try {{
                                        const response = await fetch("{api_url}", {{
                                            method: 'GET',
                                            headers: {{
                                                'Accept': 'application/json',
                                                'Content-Type': 'application/json',
                                            }}
                                        }});

                                        if (response.ok) {{
                                            const data = await response.json();
                                            return {{ success: true, data: data, status: response.status }};
                                        }} else {{
                                            const errorText = await response.text();
                                            return {{ success: false, status: response.status, error: errorText }};
                                        }}
                                    }} catch (error) {{
                                        return {{ success: false, error: error.message }};
                                    }}
                                }}
                                return await fetchApi();
                            }})()
                            '''

                            result = await page.evaluate(js_script)

                            if result.get('success'):
                                response_data = result['data']
                                print(f"  响应状态: {result['status']}")

                                if 'data' in response_data:
                                    jobs = response_data['data']
                                    print(f"✓ 第 {page_count} 页: 获取 {len(jobs)} 个任务")

                                    if len(jobs) == 0:
                                        print(f"✓ 第 {page_count} 页没有数据，已获取全部数据")
                                        break
                                else:
                                    print(f"✗ 第 {page_count} 页: 响应中没有data字段")
                                    break

                                # 保存响应
                                api_responses.append(response_data)
                                api_urls.append(api_url)

                                # 尝试从响应中获取下一个cursor
                                next_cursor = response_data.get('cursor', '')
                                if next_cursor:
                                    current_cursor = next_cursor
                                    print(f"  下一个cursor: {current_cursor[:50]}...")
                                else:
                                    print(f"  响应中没有cursor字段，分页可能结束")
                                    break
                            else:
                                status = result.get('status', 'unknown')
                                error = result.get('error', 'unknown')
                                print(f"✗ 第 {page_count} 页: HTTP状态码 {status}")
                                print(f"  错误内容: {error[:200]}...")
                                break

                        except Exception as e:
                            print(f"✗ 第 {page_count} 页: 请求失败 - {e}")
                            break

                    print(f"\n✓ 循环获取完成，共请求 {page_count} 页")

            print(f"\n✓ 总计收到 {len(api_responses)} 个API响应")
            print(f"注意: 已测试分页功能，当前页面无法触发更多API请求")
            print(f"总数据量: {sum(len(r.get('data', [])) for r in api_responses) if api_responses else 0} 个任务")
            print()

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
                            print(f"✗ 数据库插入失败 (任务 #{i+1}): {db_error}")
                            error_count += 1
                    else:
                        empty_count += 1
                except Exception as e:
                    print(f"✗ 处理任务 #{i+1} 失败: {e}")
                    error_count += 1

                # 每1000个任务输出一次进度
                if (i + 1) % 1000 == 0:
                    print(f"⏳ 处理进度: {i + 1}/{len(all_jobs)} ({((i + 1) / len(all_jobs) * 100):.1f}%)")

            print(f"\n✓ 处理完成!")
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
                print(f"\n⚠ 警告: 实际保存数量明显低于获取数量")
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


async def main():
    """主函数"""
    crawler = ApiCrawler()
    await crawler.start()


if __name__ == "__main__":
    asyncio.run(main())
