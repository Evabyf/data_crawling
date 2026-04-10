# -*- coding: utf-8 -*-
"""
监听网络请求查找API获取prompt
"""

import asyncio
import json
from playwright.async_api import async_playwright
from pathlib import Path
import sys

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 测试配置
DATA_DIR = project_root / 'data'
AUTH_STATE_PATH = DATA_DIR / 'nijijourney_auth_state.json'
API_RESPONSE_PATH = DATA_DIR / 'api_response.json'


async def test_network_requests():
    """测试监听网络请求"""
    async with async_playwright() as p:
        # 加载登录状态
        try:
            with open(AUTH_STATE_PATH, 'r', encoding='utf-8') as f:
                auth_state = json.load(f)
        except Exception as e:
            print(f"未找到登录状态: {e}")
            auth_state = None

        browser = await p.chromium.launch(
            channel='chrome',
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
            ]
        )

        context = await browser.new_context(
            storage_state=auth_state,
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        )

        page = await context.new_page()

        # 监听网络请求
        api_requests = []

        async def handle_request(route, request):
            url = request.url
            if 'api' in url or 'job' in url:
                print(f"[请求] {url}")

            route.continue_()

        async def handle_response(response):
            url = response.url
            # 特别关注imagine API
            if '/api/imagine' in url:
                print(f"[关键API] {url} - 状态: {response.status}")
                try:
                    content_type = response.headers.get('content-type', '')
                    if 'application/json' in content_type:
                        data = await response.text()
                        if data:
                            # 保存到文件
                            with open(API_RESPONSE_PATH, 'w', encoding='utf-8') as f:
                                f.write(data)
                            print(f"[已保存] API响应已保存到 api_response.json")
                            print(f"[数据预览] {data[:1000]}")
                except Exception as e:
                    print(f"[错误] 获取响应失败: {e}")
            elif 'api' in url or 'job' in url:
                print(f"[其他API] {url} - 状态: {response.status}")

        page.on('route', handle_request)
        page.on('response', handle_response)

        # 访问imagine页面
        print("正在访问imagine页面...")
        await page.goto('https://www.midjourney.com/imagine',
                      wait_until='networkidle',
                      timeout=60000)

        print("\n页面加载完成，等待10秒...")
        await asyncio.sleep(10)

        print("\n按回车键关闭浏览器...")
        input()

        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_network_requests())
