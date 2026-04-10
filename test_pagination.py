# -*- coding: utf-8 -*-
"""
测试Midjourney API分页功能
"""
import asyncio
import json
import urllib.parse
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright

# 获取项目根目录
project_root = Path(__file__).parent
user_id = "d18f1164-c522-4ade-a95a-06e6999e742f"
api_base = "https://www.midjourney.com/api/imagine"


async def test_pagination():
    """测试分页功能"""
    print("=" * 60)
    print("Midjourney API 分页测试")
    print("=" * 60)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"用户ID: {user_id}")
    print()

    async with async_playwright() as p:
        # 加载登录状态
        try:
            auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
            with open(auth_state_path, 'r', encoding='utf-8') as f:
                auth_state = json.load(f)
            print("OK 成功加载登录状态")
        except Exception as e:
            print(f"ERROR 无法加载登录状态: {e}")
            return

        print("\n启动浏览器...")
        browser = await p.chromium.launch(
            channel='chrome',
            headless=False,  # 显示浏览器，方便观察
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
        api_urls = []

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

                        if 'data' in parsed_data:
                            job_count = len(parsed_data['data'])
                            print(f"OK API响应 #{len(api_responses)}: 获取 {job_count} 个任务")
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

        # 开始分页测试
        print(f"\n初始获取到 {len(api_responses)} 个API响应")

        if api_responses:
            # 从第一个API响应中提取cursor
            current_cursor = None
            first_response = api_responses[0]

            print(f"第一个响应的字段: {list(first_response.keys())}")

            if 'cursor' in first_response:
                current_cursor = first_response['cursor']
                print(f"OK 从第一个API响应中提取到cursor: {current_cursor[:50]}...")

            if 'data' in first_response:
                print(f"第一个响应的data数量: {len(first_response['data'])}")

            if not current_cursor:
                print("WARNING 未找到cursor，无法继续分页")
            else:
                print(f"\n开始分页测试...")
                max_pages = 10  # 最多测试10页
                page_count = 0
                total_jobs = 0

                while current_cursor and page_count < max_pages:
                    page_count += 1
                    print(f"\n{'='*60}")
                    print(f"请求第 {page_count} 页数据...")
                    print(f"{'='*60}")

                    # 构建API URL
                    page_size = 10000
                    api_url = f"{api_base}?user_id={user_id}&page_size={page_size}&cursor={urllib.parse.quote(current_cursor)}"
                    print(f"请求URL: {api_url}")

                    try:
                        # 使用JavaScript的fetch在页面上下文中发起请求
                        js_script = f'''
                        (async () => {{
                            try {{
                                const response = await fetch("{api_url}", {{
                                    method: 'GET',
                                    headers: {{
                                        'Accept': 'application/json',
                                        'Content-Type': 'application/json',
                                    }}
                                }});

                                const status = response.status;
                                if (status === 200) {{
                                    const data = await response.json();
                                    return {{ success: true, status: status, data: data }};
                                }} else {{
                                    const errorText = await response.text();
                                    return {{ success: false, status: status, error: errorText }};
                                }}
                            }} catch (error) {{
                                return {{ success: false, error: error.message }};
                            }}
                        }})()
                        '''

                        result = await page.evaluate(js_script)

                        if result.get('success'):
                            response_data = result['data']
                            print(f"OK 响应状态: {result['status']}")

                            # 输出响应的所有字段
                            print(f"响应字段: {list(response_data.keys())}")

                            if 'data' in response_data:
                                jobs = response_data['data']
                                print(f"OK 第 {page_count} 页: 获取 {len(jobs)} 个任务")
                                total_jobs += len(jobs)

                                if len(jobs) == 0:
                                    print(f"OK 第 {page_count} 页没有数据，已获取全部数据")
                                    break
                            else:
                                print(f"ERROR 第 {page_count} 页: 响应中没有data字段")
                                break

                            # 检查checkpoint
                            if 'checkpoint' in response_data:
                                checkpoint = response_data['checkpoint']
                                print(f"Checkpoint: {checkpoint[:50] if checkpoint else 'null'}...")

                            # 获取下一个cursor
                            next_cursor = response_data.get('cursor', '')
                            if next_cursor:
                                current_cursor = next_cursor
                                print(f"下一个cursor: {current_cursor[:50]}...")
                            else:
                                print(f"响应中没有cursor字段，分页结束")
                                break

                            # 保存响应
                            api_responses.append(response_data)
                            api_urls.append(api_url)

                        else:
                            status = result.get('status', 'unknown')
                            error = result.get('error', 'unknown')
                            print(f"ERROR 请求失败")
                            print(f"  状态码: {status}")
                            print(f"  错误: {error[:200]}...")
                            break

                    except Exception as e:
                        print(f"ERROR 请求异常: {e}")
                        break

                print(f"\n{'='*60}")
                print(f"分页测试完成")
                print(f"{'='*60}")
                print(f"共请求: {page_count} 页")
                print(f"总任务数: {total_jobs} 个")
                print(f"总API响应: {len(api_responses)} 个")

                # 保存测试结果
                test_result_path = project_root / 'data' / 'pagination_test_result.json'
                test_result = {
                    'timestamp': datetime.now().isoformat(),
                    'total_pages': page_count,
                    'total_jobs': total_jobs,
                    'total_api_responses': len(api_responses),
                    'user_id': user_id,
                    'api_responses': api_responses
                }

                with open(test_result_path, 'w', encoding='utf-8') as f:
                    json.dump(test_result, f, indent=2, ensure_ascii=False)

                print(f"OK 测试结果已保存到: {test_result_path}")

        print("\n等待5秒后关闭浏览器...")
        await asyncio.sleep(5)

        await browser.close()
        print("OK 浏览器已关闭")


if __name__ == "__main__":
    asyncio.run(test_pagination())
