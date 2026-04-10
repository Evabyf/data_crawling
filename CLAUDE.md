# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

多平台数据爬虫项目，使用 Python + Playwright 实现浏览器自动化，支持小红书和 NijiJourney/Midjourney 平台的数据爬取。

## 常用命令

### 爬取数据

```bash
# 小红书爬虫
python main.py xhs

# Midjourney/NijiJourney 页面模式
python main.py mid

# Midjourney API 模式
python main.py api

# 查看可用平台列表
python main.py list
```

### 测试

```bash
# 测试数据提取功能
python tests/test_extract.py

# 测试网络请求监听
python tests/test_network.py

# 使用 pytest 运行所有测试
pytest tests/ -v -s
```

### 手动登录

```bash
# 手动登录工具
python src/utils/manual_login.py
```

### 依赖安装

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器
playwright install chromium
playwright install chrome  # 可选：使用系统 Chrome
```

## 架构说明

### 核心架构模式

项目采用基于抽象基类的多平台爬虫架构：

1. **`BaseCrawler`** (src/core/base_crawler.py) - 抽象基类
   - 提供通用功能：浏览器管理、登录状态持久化、数据库操作、进度显示、反风控延时
   - 定义抽象方法：`extract_items_from_page()`, `scroll_and_load()`, `parse_item_data()`

2. **平台爬虫** (src/crawlers/)
   - `XiaohongshuCrawler` - 小红书爬虫
   - `NijijourneyCrawler` - NijiJourney 页面模式爬虫
   - `ApiCrawler` - Midjourney API 模式爬虫

3. **数据库管理** (src/core/db_manager.py)
   - `DatabaseManager` 类处理所有数据库连接和操作
   - 支持多表结构：`note_infos` (小红书) 和 `midjourney_prompts` (Midjourney)
   - 自动去重：小红书使用 `id`，Midjourney 使用 `image_1_url` + `prompt_text`

### 关键设计原则

- **纯 JavaScript 数据提取**：避免 Playwright ElementHandle 垃圾回收问题
- **登录状态持久化**：自动保存/加载到 `data/*.json` 文件
- **智能去重**：内存 + 数据库双重去重机制
- **反风控策略**：随机延时、平滑滚动、最大滚动次数限制

## 数据库配置

### 小红书表 (note_infos)

- 主键：`db_id` (自增 UUID)
- 唯一键：`id` (笔记 ID)
- 索引：`create_db_time`, `update_db_time`

### Midjourney 表 (midjourney_prompts)

- 主键：`id` (自增)
- 复合唯一键：`unique_url_prompt` (`image_1_url`, `prompt_text`)
- 索引：`generation_time`

## 浏览器支持

三种浏览器模式（在 config 中通过 `channel` 参数配置）：

- `chrome` - 使用系统安装的 Google Chrome
- `msedge` - 使用系统安装的 Microsoft Edge
- `chromium` - 使用 Playwright 内置的 Chromium（默认）

## 反风控配置

每个平台有独立的风控参数：

- `min_delay` / `max_delay` - 操作间随机延时
- `max_scrolls` - 最大滚动次数限制
- `scroll_load_delay` - 滚动后等待加载时间
- `max_no_data` - 连续无数据次数限制

## 配置文件位置

- `src/config/config.py` - 通用配置 + 小红书配置
- `src/config/nijijourney_config.py` - NijiJourney 特定配置
- `data/auth_state.json` - 小红书登录状态
- `data/nijijourney_auth_state.json` - NijiJourney 登录状态

## 扩展新平台

1. 在 `src/crawlers/` 创建新爬虫类，继承 `BaseCrawler`
2. 在 `src/config/` 创建对应的配置文件
3. 实现三个抽象方法：
   - `extract_items_from_page()` - 使用 JavaScript 从页面提取数据
   - `scroll_and_load()` - 实现平台特定的滚动加载逻辑
   - `parse_item_data(raw_data)` - 解析原始数据为标准格式
4. 在 `src/core/db_manager.py` 的 `create_table()` 方法中添加新表结构
5. 在 `main.py` 中注册新平台选项
6. 创建对应的启动脚本（可选）

## 重要注意事项

1. **首次运行**：需要手动登录，登录状态会保存到本地文件
2. **国外网站**：NijiJourney 加载较慢，已增加延时参数
3. **数据去重**：小红书使用笔记 ID，Midjourney 使用图片 URL 中的 UUID
4. **滚动机制**：
   - 小红书：使用 `.content` 容器滚动
   - NijiJourney：使用鼠标滚轮滚动
5. **安全规范**：遵守平台服务条款，避免频繁爬取
