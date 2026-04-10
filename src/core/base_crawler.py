# -*- coding: utf-8 -*-
"""
爬虫基类 - 提供多平台爬虫的通用功能
"""

import asyncio
import json
import random
from pathlib import Path
from abc import ABC, abstractmethod
from playwright.async_api import async_playwright
from tqdm import tqdm
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    """爬虫抽象基类"""

    def __init__(self, config, db_manager):
        """
        初始化爬虫

        Args:
            config: 平台配置字典
            db_manager: 数据库管理器实例
        """
        self.config = config
        self.db = db_manager
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.collected_items = []
        self.total_items = 0
        self.processed_count = 0

    @abstractmethod
    async def extract_items_from_page(self):
        """从页面提取数据（子类必须实现）"""
        pass

    @abstractmethod
    async def scroll_and_load(self):
        """滚动页面并加载新内容（子类必须实现）"""
        pass

    @abstractmethod
    def parse_item_data(self, raw_data):
        """解析原始数据（子类必须实现）"""
        pass

    async def start(self):
        """启动爬虫"""
        print(f"正在启动 {self.config['platform_name']} 数据爬虫...")

        self.playwright = await async_playwright().start()
        auth_state_file = self.config.get('auth_state_file')

        # 启动浏览器
        await self._launch_browser()

        # 恢复或创建浏览器上下文
        await self._setup_browser_context(auth_state_file)

        # 导航到目标页面
        await self.page.goto(self.config['base_url'], wait_until='domcontentloaded', timeout=60000)

        # 检查登录状态
        await self.check_login_status()

        # 开始爬取数据
        await self.crawl_items()

        # 保存登录状态
        if auth_state_file:
            await self.save_auth_state(auth_state_file)

        # 关闭爬虫
        await self.close()

    async def _launch_browser(self):
        """启动浏览器"""
        browser_channel = self.config.get('browser_config', {}).get('channel', 'chromium')
        headless = self.config.get('browser_config', {}).get('headless', False)
        args = self.config.get('browser_config', {}).get('args', [])

        if browser_channel == 'chrome':
            self.browser = await self.playwright.chromium.launch(
                channel='chrome',
                headless=headless,
                args=args
            )
        elif browser_channel == 'msedge':
            self.browser = await self.playwright.chromium.launch(
                channel='msedge',
                headless=headless,
                args=args
            )
        else:  # chromium (默认)
            self.browser = await self.playwright.chromium.launch(
                headless=headless,
                args=args
            )

        print(f"已启动浏览器：{browser_channel}")

    async def _setup_browser_context(self, auth_state_file):
        """设置浏览器上下文"""
        auth_state_exists = auth_state_file and Path(auth_state_file).exists()
        context_config = self.config.get('context_config', {})
        viewport = context_config.get('viewport', {'width': 1920, 'height': 1080})

        # 构建上下文参数
        context_args = {
            'viewport': viewport,
            'ignore_https_errors': context_config.get('ignore_https_errors', False),
        }

        # 添加可选参数
        if 'user_agent' in context_config:
            context_args['user_agent'] = context_config['user_agent']
        if 'locale' in context_config:
            context_args['locale'] = context_config['locale']
        if 'timezone_id' in context_config:
            context_args['timezone_id'] = context_config['timezone_id']

        if auth_state_exists:
            with open(auth_state_file, 'r', encoding='utf-8') as f:
                auth_state = json.load(f)
            context_args['storage_state'] = auth_state
            self.context = await self.browser.new_context(**context_args)
            print("已加载保存的登录状态")
        else:
            self.context = await self.browser.new_context(**context_args)
            if auth_state_file:
                print("未找到登录状态，需要手动登录")
            else:
                print("未配置登录状态文件，直接开始爬取")

        self.page = await self.context.new_page()

        # 移除自动化标识
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => false
            });
        """)

    async def check_login_status(self):
        """检查登录状态（子类可覆盖）"""
        try:
            await asyncio.sleep(2)
            if self.config.get('auth_state_file'):
                print("请手动登录...")
                print("登录完成后，按回车键继续...")
                input()
                print("登录完成，开始爬取数据...")
        except Exception as e:
            print(f"检查登录状态时出错: {e}")
            print("请手动确认登录状态...")

    async def save_auth_state(self, auth_state_file):
        """保存登录状态到文件"""
        try:
            auth_state = await self.context.storage_state()
            with open(auth_state_file, 'w', encoding='utf-8') as f:
                json.dump(auth_state, f, ensure_ascii=False, indent=2)
            print(f"登录状态已保存到 {auth_state_file}")
        except Exception as e:
            print(f"保存登录状态失败: {e}")

    def create_progress_bar(self):
        """创建进度条"""
        progress_config = self.config.get('progress_config', {
            'desc': '爬取进度',
            'unit': '条',
            'bar_format': '{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]'
        })

        if self.total_items > 0:
            return tqdm(
                total=self.total_items,
                desc=progress_config['desc'],
                unit=progress_config['unit'],
                bar_format=progress_config['bar_format']
            )
        return tqdm(
            desc=progress_config['desc'],
            unit=progress_config['unit'],
            bar_format=progress_config['bar_format']
        )

    async def crawl_items(self):
        """爬取数据主流程"""
        print("正在解析页面获取总数...")
        await self.get_total_items_count()

        progress_bar = self.create_progress_bar()
        anti_detection = self.config.get('anti_detection_config', {})

        try:
            max_scrolls = anti_detection.get('max_scrolls', 100)
            scroll_count = 0
            last_count = 0
            no_new_data_count = 0

            print(f"开始爬取{self.config['item_name']}数据...")
            await asyncio.sleep(2)

            while scroll_count < max_scrolls:
                print(f"\n{'='*50}")
                print(f"第 {scroll_count + 1} 次循环开始")
                print(f"{'='*50}")

                # 提取页面数据
                raw_items = await self.extract_items_from_page()

                if not raw_items:
                    no_new_data_count += 1
                    print(f"未获取到数据，继续滚动...")
                    if no_new_data_count >= anti_detection.get('max_no_data', 3):
                        print("连续多次未获取到数据，可能已到底部，停止爬取")
                        break
                else:
                    no_new_data_count = 0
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

    async def process_new_items(self, raw_items, progress_bar):
        """处理新获取的数据"""
        new_items = []
        collected_ids = {self._get_item_id(i) for i in self.collected_items}
        unique_key = getattr(self, 'unique_key', 'id')

        for raw_item in raw_items:
            item_data = self.parse_item_data(raw_item)
            item_id = self._get_item_id(item_data)

            if item_id and item_id not in collected_ids:
                new_items.append(item_data)
                self.collected_items.append(item_data)
                collected_ids.add(item_id)
                self.db.insert_item(item_data, unique_key=unique_key)
                self.processed_count += 1
                progress_bar.update(1)

        if new_items:
            print(f"[OK] 本次循环新获取 {len(new_items)} 条{self.config['item_name']}，累计已处理 {self.processed_count} 条")
        else:
            print(f"[WARNING] 本次循环获取到 {len(raw_items)} 条{self.config['item_name']}，但都是已存在的，跳过")

    def _get_item_id(self, item):
        """获取项目ID（子类可覆盖）"""
        if isinstance(item, dict):
            return item.get('id', '')
        return str(item)

    async def get_total_items_count(self):
        """获取数据总数（子类可覆盖）"""
        try:
            # 从数据库获取已有数量作为参考
            db_count = self.db.get_total_count()
            if db_count > 0:
                self.total_items = db_count
                print(f"无法从页面获取总数，使用数据库已有数量: {self.total_items}")
            else:
                self.total_items = 0
                print("无法获取数据总数，将使用无限进度条")
        except Exception as e:
            print(f"获取数据总数时出错: {e}")
            self.total_items = 0

    async def close(self):
        """关闭爬虫"""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()

            self.db.close()
            print("爬虫已关闭")
        except Exception as e:
            print(f"关闭爬虫时出错: {e}")
