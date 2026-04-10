# -*- coding: utf-8 -*-
"""
测试提取Midjourney详情页面的Prompt信息
"""

import asyncio
from playwright.async_api import async_playwright
import json
from pathlib import Path
import sys

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 测试配置
DATA_DIR = project_root / 'data'
AUTH_STATE_PATH = DATA_DIR / 'nijijourney_auth_state.json'


async def test_detail_page():
    """测试访问详情页面提取Prompt"""
    async with async_playwright() as p:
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

        # 加载保存的登录状态
        try:
            with open(AUTH_STATE_PATH, 'r', encoding='utf-8') as f:
                auth_state = json.load(f)

            context = await browser.new_context(
                storage_state=auth_state,
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            )
            print("已加载登录状态")
        except Exception as e:
            print(f"未找到登录状态: {e}")
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            )

        page = await context.new_page()

        # 访问imagine页面获取图片链接
        print("正在访问imagine页面...")
        await page.goto('https://www.midjourney.com/imagine',
                      wait_until='networkidle',
                      timeout=60000)

        await asyncio.sleep(3)

        # 获取第一个图片的详情链接
        detail_url = await page.evaluate("""
            () => {
                const links = Array.from(document.querySelectorAll('a[href*="/jobs/"]'));
                if (links.length > 0) {
                    return links[0].getAttribute('href');
                }
                return null;
            }
        """)

        if detail_url:
            print(f"找到详情链接: {detail_url}")

            # 访问详情页面
            full_url = f"https://www.midjourney.com{detail_url}"
            print(f"正在访问详情页面: {full_url}")

            await page.goto(full_url,
                          wait_until='networkidle',
                          timeout=60000)

            await asyncio.sleep(5)

            # 获取页面HTML
            page_html = await page.content()
            print(f"页面HTML长度: {len(page_html)}")

            # 获取页面标题
            title = await page.title()
            print(f"页面标题: {title}")

            # 提取所有文本内容
            all_text = await page.evaluate("""
                () => {
                    return document.body.textContent;
                }
            """)

            print(f"页面文本长度: {len(all_text)}")
            print(f"页面文本前1000字符:\n{all_text[:1000]}")

            # 查找可能的prompt输入框
            prompts = await page.evaluate("""
                () => {
                    const results = [];
                    const inputs = document.querySelectorAll('textarea, input[type="text"], [contenteditable="true"]');
                    inputs.forEach((input, index) => {
                        const text = input.value || input.textContent || '';
                        if (text && text.length > 5) {
                            results.push({
                                index: index,
                                tag: input.tagName,
                                id: input.id,
                                class: input.className,
                                value: text.substring(0, 200)
                            });
                        }
                    });
                    return results;
                }
            """)

            print(f"\n找到的输入框:")
            for prompt in prompts:
                print(f"  {prompt}")

            # 分析页面结构
            page_structure = await page.evaluate("""
                () => {
                    const result = {
                        buttons: [],
                        divs: [],
                        scripts: [],
                        allText: document.body.textContent.substring(0, 500)
                    };

                    // 查找所有按钮
                    const buttons = document.querySelectorAll('button');
                    buttons.forEach((btn, index) => {
                        if (index < 10) {
                            result.buttons.push({
                                text: btn.textContent.substring(0, 50),
                                id: btn.id,
                                class: btn.className.substring(0, 50)
                            });
                        }
                    });

                    // 查找主要div结构
                    const mainDivs = document.querySelectorAll('div[class]');
                    mainDivs.forEach((div, index) => {
                        if (index < 5) {
                            result.divs.push({
                                id: div.id,
                                class: div.className.substring(0, 100),
                                text: div.textContent.substring(0, 100)
                            });
                        }
                    });

                    // 查找脚本
                    const scripts = document.querySelectorAll('script');
                    scripts.forEach((script, index) => {
                        if (index < 3) {
                            const content = script.textContent ? script.textContent.substring(0, 100) : 'empty';
                            result.scripts.push({
                                src: script.src,
                                content: content
                            });
                        }
                    });

                    return result;
                }
            """)

            print(f"\n页面结构分析:")
            print(f"  按钮数量: {len(page_structure['buttons'])}")
            for btn in page_structure['buttons']:
                print(f"    - {btn}")

            print(f"  主要div结构:")
            for div in page_structure['divs']:
                print(f"    - {div}")

            print(f"\n页面文本前500字符: {page_structure['allText']}")

            # 尝试获取所有图片信息
            image_info = await page.evaluate("""
                () => {
                    const images = Array.from(document.querySelectorAll('img'));
                    return images.map(img => ({
                        src: img.src.substring(0, 100),
                        alt: img.alt,
                        class: img.className.substring(0, 50)
                    }));
                }
            """)

            print(f"\n找到 {len(image_info)} 个图片:")
            for img in image_info:
                print(f"  - {img}")

            print("\n按回车键关闭浏览器...")
            input()
        else:
            print("未找到详情链接")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_detail_page())
