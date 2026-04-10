# -*- coding: utf-8 -*-
"""
通过滚动测试Midjourney API分页
"""
import asyncio
import json
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright

# 获取项目根目录
project_root = Path(__file__).parent
user_id = "d18f1164-c522-4ade-a95a-06e6999e742f"


async def test_scroll_pagination():
    """测试滚动分页功能"""
    print("=" * 60)
    print("Midjourney API 滚动分页测试")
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
            headless=False,  # 显示浏览器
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

                            # 显示cursor信息
                            if 'cursor' in parsed_data:
                                cursor = parsed_data['cursor']
                                print(f"  Cursor: {cursor[:50]}...")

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
                print("ERROR 被重定向到登录页面，登录状态可能失效")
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

        print(f"\n初始获取到 {len(api_responses)} 个API响应")

        if len(api_responses) == 0:
            print("ERROR 没有获取到任何API响应")
            await browser.close()
            return

        # 分析第一个响应
        first_response = api_responses[0]
        print(f"第一个响应的字段: {list(first_response.keys())}")
        if 'data' in first_response:
            print(f"第一个响应的data数量: {len(first_response['data'])}")

        # 开始滚动分页
        print(f"\n开始滚动分页...")
        max_scrolls = 20  # 最多滚动20次
        last_response_count = len(api_responses)
        total_jobs = 0

        for scroll_num in range(1, max_scrolls + 1):
            print(f"\n第 {scroll_num} 次滚动...")

            # 滚动到页面底部
            try:
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)  # 等待API响应

                # 检查是否有新的API响应
                current_response_count = len(api_responses)
                new_responses = current_response_count - last_response_count

                if new_responses > 0:
                    print(f"OK 触发了 {new_responses} 个新API响应")
                    last_response_count = current_response_count

                    # 计算新增的任务数
                    new_jobs = 0
                    for i in range(last_response_count - new_responses, last_response_count):
                        if 'data' in api_responses[i]:
                            new_jobs += len(api_responses[i]['data'])
                    total_jobs += new_jobs
                    print(f"  新增任务: {new_jobs} 个")
                    print(f"  累计任务: {total_jobs} 个")
                else:
                    print(f"没有新的API响应，可能已获取全部数据")
                    # 再等待一次确认
                    await asyncio.sleep(2)
                    if len(api_responses) == last_response_count:
                        print(f"确认已无更多数据")
                        break

            except Exception as e:
                print(f"ERROR 滚动失败: {e}")
                break

        # 统计总任务数
        all_jobs = []
        for response_data in api_responses:
            if 'data' in response_data:
                jobs = response_data['data']
                all_jobs.extend(jobs)

        print(f"\n{'='*60}")
        print(f"滚动分页测试完成")
        print(f"{'='*60}")
        print(f"总滚动次数: {scroll_num}")
        print(f"总API响应: {len(api_responses)}")
        print(f"总任务数: {len(all_jobs)}")

        # 计算时间范围
        if all_jobs:
            times = []
            for job in all_jobs:
                if 'enqueue_time' in job and job['enqueue_time']:
                    try:
                        times.append(job['enqueue_time'])
                    except:
                        pass
            if times:
                times.sort()
                print(f"时间范围: {times[0]} 到 {times[-1]}")

        # 保存详细结果
        test_result_path = project_root / 'data' / 'scroll_pagination_result.json'
        test_result = {
            'timestamp': datetime.now().isoformat(),
            'total_scrolls': scroll_num,
            'total_api_responses': len(api_responses),
            'total_jobs': len(all_jobs),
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
    asyncio.run(test_scroll_pagination())
