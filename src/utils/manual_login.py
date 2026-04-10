# -*- coding: utf-8 -*-
"""
NijiJourney 手动登录脚本
用于完成Cloudflare验证和登录
"""

import asyncio
from playwright.async_api import async_playwright
import json
import sys
from pathlib import Path

# 获取项目根目录
project_root = Path(__file__).parent.parent.parent


async def manual_login():
    """手动完成登录和Cloudflare验证"""
    async with async_playwright() as p:
        print("=" * 60)
        print("NijiJourney 手动登录和验证")
        print("=" * 60)
        print()

        # 启动浏览器（带反检测配置）
        print("正在启动浏览器...")
        browser = await p.chromium.launch(
            channel='chrome',
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )

        # 创建上下文（模拟真实用户）
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='en-US',
            timezone_id='America/New_York',
            ignore_https_errors=True,
        )

        page = await context.new_page()

        # 移除自动化标识
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => false
            });
        """)

        # 导航到登录页面
        print("正在打开 NijiJourney...")
        print()
        await page.goto('https://nijijourney.com/imagine',
                      wait_until='domcontentloaded',
                      timeout=60000)

        print("=" * 60)
        print("浏览器已打开，请完成以下步骤：")
        print("1. 等待Cloudflare验证完成（可能需要1-3分钟）")
        print("2. 登录NijiJourney账号")
        print("3. 确保能看到你生成的历史图片")
        print()
        print("完成后按回车键保存登录状态...")
        print("=" * 60)

        # 等待用户完成登录
        input()

        # 保存登录状态
        print("正在保存登录状态...")
        auth_state = await context.storage_state()
        auth_state_path = project_root / 'data' / 'nijijourney_auth_state.json'
        with open(auth_state_path, 'w', encoding='utf-8') as f:
            json.dump(auth_state, f, ensure_ascii=False, indent=2)

        print(f"✓ 登录状态已保存到 {auth_state_path}")
        print()

        # 验证保存的状态
        print("验证登录状态...")
        await page.goto('https://nijijourney.com/imagine',
                      wait_until='domcontentloaded',
                      timeout=60000)

        await asyncio.sleep(3)

        # 检查页面标题
        title = await page.title()
        print(f"当前页面标题: {title}")

        # 检查是否还有Cloudflare验证
        body_text = await page.evaluate("() => document.body.textContent.toLowerCase()")
        if 'cloudflare' in body_text or 'verifying' in body_text or 'just a moment' in body_text.lower():
            print("⚠️  警告: 仍然检测到验证页面")
            print("建议: 刷新页面后再次保存状态")
            print("按回车键继续...")
            input()
        else:
            print("✓ 验证通过！可以开始爬取数据了")

        # 等待几秒让用户确认
        print()
        print("按回车键关闭浏览器...")
        input()

        # 关闭浏览器
        await browser.close()
        print()
        print("=" * 60)
        print("完成！现在可以运行爬虫了")
        print("命令: .venv/Scripts/python.exe run_nijijourney.py")
        print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(manual_login())
    except KeyboardInterrupt:
        print("\n用户中断操作")
        sys.exit(0)
    except Exception as e:
        print(f"\n发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
