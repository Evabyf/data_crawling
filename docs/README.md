# 多平台数据爬虫

基于 Python + Playwright 实现的多平台数据爬取工具，目前已支持小红书和 NijiJourney 两个平台，支持自动登录、数据提取、进度显示和MySQL存储。

## 功能特点

### 通用功能
- ✅ 自动保存和复用登录状态
- ✅ 实时进度显示
- ✅ 智能风控策略（可配置随机延时）
- ✅ 数据自动去重和更新
- ✅ 支持断点续传
- ✅ 全中文注释
- ✅ 支持多种浏览器（Chrome、Edge、Chromium）
- ✅ 基于抽象基类的可扩展架构

### 小红书
- ✅ 提取笔记完整信息（标题、发布时间、观看/评论/点赞/收藏/转发次数）
- ✅ 智能滚动加载机制（使用.content容器）
- ✅ 纯JavaScript数据提取（避免ElementHandle问题）

### NijiJourney
- ✅ 提取Prompt完整信息（文字提示词、图片提示词、各种MJ参数）
- ✅ 鼠标滚轮滚动（根据图片高度决定滚动距离）
- ✅ 支持时间范围过滤
- ✅ 自动排除视频和特定操作（排除、扩图、编辑、放大）
- ✅ 支持国外网站（增加延时参数）

## 系统要求

- Python 3.8+
- MySQL 5.7+
- 网络连接

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 Playwright 浏览器

```bash
# 安装默认Chromium浏览器
playwright install chromium

# 如果要使用Chrome或Edge，需要安装对应的浏览器
# Chrome和Edge通常系统已安装，不需要额外安装
```

### 3. 配置 MySQL 数据库

```sql
CREATE DATABASE IF NOT EXISTS data_xhs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. 配置浏览器（可选）

编辑 `config.py` 文件中的 `BROWSER_CONFIG`：

```python
BROWSER_CONFIG = {
    'headless': False,   # 是否无头模式（不显示浏览器）
    'timeout': 30000,     # 超时时间（毫秒）
    'channel': 'chrome',    # 浏览器类型：'chrome'、'msedge'、'chromium'
}
```

**支持的浏览器类型**：
- `'chrome'` - 使用系统安装的Google Chrome
- `'msedge'` - 使用系统安装的Microsoft Edge
- `'chromium'` - 使用Playwright内置的Chromium（默认）

## 使用方法

### 统一启动脚本（推荐）

使用 `main.py` 统一启动所有平台爬虫：

```bash
# 爬取小红书数据
python main.py xhs

# 爬取Midjourney数据
python main.py mid

# 查看可用平台列表
python main.py list
```

#### 首次使用

1. **运行爬虫脚本**
2. **浏览器自动打开**
   - 浏览器会自动打开并导航到对应平台
   - 会显示启动的浏览器类型（如"已启动浏览器：chrome"）
   - 等待页面加载完成
3. **手动登录**
   - 在浏览器中完成登录操作
   - 登录成功后，在命令行中按回车键继续
4. **自动爬取**
   - 脚本会自动保存登录状态到 `data/` 文件夹
   - 开始爬取数据并显示进度条
   - 数据实时存储到MySQL数据库

#### 后续使用

```bash
# 小红书
python main.py xhs

# Midjourney
python main.py mid
```

脚本会自动加载之前保存的登录状态，无需重新登录。

### 分平台启动脚本

如果需要单独运行各平台的爬虫：

#### 小红书爬虫

```bash
python main.py xhs
```

#### Midjourney/NijiJourney 爬虫

```bash
python scripts/run_nijijourney.py
```

#### 使用说明

1. 按回车键开始
2. 首次运行需要手动登录
3. 登录状态会保存到 `data/nijijourney_auth_state.json`
4. 数据会保存到 MySQL 的 `data_xhs.midjourney_prompts` 表
5. 支持时间范围过滤（在 `src/config/nijijourney_config.py` 中配置）
6. 自动排除视频和特定操作的 Prompt

## 项目结构

```
data_crawling/
├── src/                              # 源代码
│   ├── core/                         # 核心模块
│   │   ├── base_crawler.py            # 爬虫基类
│   │   └── db_manager.py              # 数据库管理
│   ├── crawlers/                     # 平台爬虫
│   │   ├── xhs_crawler.py           # 小红书爬虫
│   │   ├── nijijourney_crawler.py    # NijiJourney爬虫
│   │   └── api_crawler.py           # API爬虫
│   ├── config/                       # 配置文件
│   │   ├── config.py                # 通用配置
│   │   └── nijijourney_config.py    # NijiJourney配置
│   └── utils/                       # 工具函数
│       └── manual_login.py          # 手动登录工具
├── scripts/                         # 启动脚本
│   └── run_nijijourney.py          # NijiJourney启动脚本
├── tests/                           # 测试文件
│   ├── test_extract.py              # 数据提取测试
│   └── test_network.py             # 网络请求测试
├── data/                           # 数据和状态文件
│   ├── auth_state.json             # 小红书登录状态
│   ├── nijijourney_auth_state.json # NijiJourney登录状态
│   └── api_response.json          # API响应数据
├── docs/                           # 文档
│   ├── CLAUDE.md                  # Claude Code 项目指南
│   ├── README.md                  # 使用说明（本文件）
│   └── PROJECT_STRUCTURE.md        # 项目结构说明
├── main.py                         # 统一启动脚本
├── requirements.txt                 # 依赖包列表
└── .gitignore                      # Git忽略配置
```

详细的项目结构说明请查看 [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)。

## 数据库表结构

### 小红书笔记表 (note_infos)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | VARCHAR(64) | 笔记ID |
| db_id | VARCHAR(32) | 主键（UUID） |
| cover_url | VARCHAR(500) | 封面图片地址 |
| title | VARCHAR(255) | 笔记标题 |
| type | VARCHAR(10) | 笔记类型（note/video） |
| audit_status | TINYINT | 审核状态 |
| post_time | DATETIME | 发布时间 |
| update_time | DATETIME | 笔记更新时间 |
| user_update_time | DATETIME | 用户更新时间 |
| imp_count | INT | 曝光量 |
| read_count | INT | 阅读数 |
| coverClickRate | DOUBLE | 封面点击率 |
| like_count | INT | 点赞数 |
| comment_count | INT | 评论数 |
| fav_count | INT | 收藏数 |
| increase_fans_count | INT | 新增粉丝数量 |
| share_count | INT | 分享数 |
| view_time_avg | DOUBLE | 平均观看时长（秒） |
| danmaku_count | INT | 弹幕数 |
| record_id | INT | 获取记录编码 |
| create_db_time | DATETIME | 创建时间 |
| update_db_time | DATETIME | 数据库更新时间 |
| del_flag | TINYINT | 删除标志 |

### NijiJourney Prompt表 (midjourney_prompts)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | ID（主键，自增） |
| generation_time | DATETIME | 生成时间 |
| image_1_url | VARCHAR(500) | 生成图片地址 |
| prompt_text | VARCHAR(255) | 文字提示词 |
| prompt_image | TEXT | 图片提示词 |
| no_prompt | TEXT | 无提示词 |
| version_v | VARCHAR(50) | 模型版本 |
| version_niji | VARCHAR(50) | Niji版本 |
| aspect_ar | VARCHAR(50) | 宽高比 |
| iw | VARCHAR(50) | 图片权重 |
| sw | VARCHAR(50) | 风格重量 |
| sv | VARCHAR(50) | 风格参考版本 |
| oref_ow | VARCHAR(50) | 全参考 |
| chaos_c | VARCHAR(50) | 混沌 |
| profile_p | VARCHAR(500) | 个性化 |
| quality_q | VARCHAR(50) | 质量 |
| seed | VARCHAR(50) | 种子 |
| raw | VARCHAR(50) | RAW 模式 |
| stylize_s | VARCHAR(50) | 风格化 |
| sref | VARCHAR(500) | 风格参考 |
| tile | VARCHAR(50) | 无缝重复的图案 |
| draft | VARCHAR(50) | Draft模式 |
| weird_w | VARCHAR(50) | 奇怪 |
| create_db_time | DATETIME | 创建时间 |
| update_db_time | DATETIME | 数据库更新时间 |
| del_flag | TINYINT | 删除标志 |

## 配置说明

### 小红书配置 (config.py)

```python
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'data_xhs',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}
```

### 浏览器配置

```python
BROWSER_CONFIG = {
    'headless': False,      # 是否无头模式（不显示浏览器窗口）
    'timeout': 30000,        # 超时时间（毫秒）
    'channel': 'chrome',      # 浏览器类型：'chrome'、'msedge'、'chromium'
}
```

### NijiJourney 配置 (nijijourney_config.py)

```python
# 数据库表名
TABLE_NAME = 'midjourney_prompts'

# NijiJourney 配置
PLATFORM_CONFIG = {
    'platform_name': 'NijiJourney',
    'item_name': 'Prompt',
    'base_url': 'https://nijijourney.com/imagine',
    'auth_state_file': 'nijijourney_auth_state.json',

    # 浏览器配置
    'browser_config': {
        'headless': False,
        'timeout': 30000,
        'channel': 'chrome',
    },

    # 风控参数
    'anti_detection_config': {
        'min_delay': 2,      # 最小延时（国外网站加载较慢）
        'max_delay': 5,      # 最大延时
        'max_scrolls': 200,  # 最大滚动次数
        'scroll_load_delay': 3,  # 滚动后等待加载的时间
    },

    # 时间范围配置
    'time_range': {
        'start_date': '2024-01-01',  # 开始时间 YYYY-MM-DD
        'end_date': '2026-12-31',    # 结束时间 YYYY-MM-DD
    },
}

# 需要排除的操作类型
EXCLUDED_OPERATIONS = ['排除', '扩图', '编辑', '放大', 'Upscale', 'Pan', 'Zoom']
```

### 风控配置（通用）

```python
ANTI_DETECTION_CONFIG = {
    'min_delay': 1,           # 最小延时（秒）
    'max_delay': 3,           # 最大延时（秒）
    'retry_times': 3,         # 失败重试次数
    'scroll_delay': 2,         # 滚动延时（秒）
    'scroll_load_delay': 2,     # 滚动加载等待时间（秒）
}
```

## 架构说明

### 基类 BaseCrawler

提供所有平台爬虫的通用功能：
- 浏览器管理（启动、关闭）
- 登录状态保存/加载
- 数据库管理
- 进度条显示
- 风控延时
- 数据爬取主流程

### 子类实现

每个平台需要实现以下方法：
- `extract_items_from_page()` - 从页面提取数据
- `scroll_and_load()` - 滚动页面并加载新内容
- `parse_item_data(raw_data)` - 解析原始数据

### 添加新平台

1. 创建新的配置文件（如 `xxx_config.py`）
2. 创建新的爬虫类（如 `xxx_crawler.py`）继承 `BaseCrawler`
3. 实现必需的抽象方法
4. 更新 `db_manager.py` 中的 `create_table()` 方法以支持新平台的表结构

## 查看数据

### 查看总数据量

```sql
SELECT COUNT(*) as total FROM note_infos;
```

### 查看最新10条数据

```sql
SELECT * FROM note_infos ORDER BY create_db_time DESC LIMIT 10;
```

### 查看数据统计

```sql
SELECT
    COUNT(*) as total_notes,
    SUM(read_count) as total_reads,
    SUM(imp_count) as total_impressions,
    SUM(comment_count) as total_comments,
    SUM(like_count) as total_likes,
    SUM(fav_count) as total_favs,
    SUM(share_count) as total_shares
FROM note_infos;
```

### 查看 NijiJourney 最新数据

```sql
SELECT * FROM midjourney_prompts ORDER BY create_db_time DESC LIMIT 10;
```

### 查看 NijiJourney 数据统计

```sql
SELECT
    COUNT(*) as total_prompts,
    COUNT(DISTINCT version_niji) as niji_versions,
    COUNT(DISTINCT aspect_ar) as aspect_ratios
FROM midjourney_prompts;
```

## 技术实现

### 小红书数据提取策略

### 数据提取策略

爬虫使用纯JavaScript一次性提取所有笔记数据，避免Playwright ElementHandle的垃圾回收问题：

- **笔记ID**：从 `data-impression` JSON属性中提取 `noteTarget.value.noteId`
- **统计数据**：从 `.icon_list .icon span` 元素中提取（阅读、点赞、收藏、评论、分享）
- **发布时间**：解析中文格式 "发布于 2024年12月04日 21:11"
- **笔记类型**：通过检查 `.img div` HTML中是否包含 'video' 来区分

### NijiJourney 数据提取策略

爬虫使用 JavaScript 从页面提取 Prompt 数据：

- **图片URL和ID**：从 `img[src*="midjourney.com"]` 元素中提取，使用UUID作为唯一标识
- **文字提示词**：从 `.promptText` 容器中提取文本内容
- **参数按钮**：从按钮中提取各种 MJ 参数（--ar, --niji, --raw, --stylize 等）
- **排除规则**：自动排除视频和包含特定操作类型的 Prompt（排除、扩图、编辑、放大）
- **时间过滤**：支持按时间范围过滤 Prompt

### 小红书滚动加载机制

小红书创作平台使用 `.content` 容器进行滚动，而非标准的 `window/body` 滚动：

1. 检测 `.content` 容器的滚动信息
2. 计算目标滚动位置（距离底部约500px）
3. 执行平滑滚动
4. 等待新内容加载（2秒）
5. 检测页面高度变化判断是否触发加载
6. 重复直到到达底部或无新数据

### NijiJourney 滚动加载机制

NijiJourney 使用鼠标滚轮滚动机制：

1. 获取当前图片的高度
2. 根据图片高度计算滚动距离（默认500px）
3. 使用 JavaScript 模拟鼠标滚轮滚动
4. 等待新内容加载（3秒）
5. 重复直到到达底部或无新数据

### 反风控策略

- **登录状态持久化**：通过保存的 `auth_state.json` 复用浏览器上下文
- **随机延时**：操作之间随机延时1-3秒（可配置）
- **模拟人类滚动**：使用平滑滚动，避免机械操作
- **保守限制**：最多滚动100-200次，避免无限循环
- **国外网站优化**：NijiJourney 增加了延时参数（2-5秒）

## 注意事项

### 通用注意事项

1. **首次运行**：需要手动登录，登录状态会保存到本地文件
2. **反风控**：已设置随机延时，请勿随意调整延时参数
3. **数据去重**：小红书使用笔记ID去重，NijiJourney 使用图片URL中的UUID去重
4. **网络环境**：确保网络连接稳定

### 小红书注意事项

⚠️ **重要提示**：
1. 请确保遵守小红书平台的服务条款
2. 不要过于频繁地运行爬虫
3. 建议在非高峰时段运行
4. 如遇到风控，请暂停并等待一段时间后重试
5. 建议使用Chrome浏览器获得更好的兼容性

### NijiJourney 注意事项

1. **国外网站**：NijiJourney 加载较慢，已增加延时参数
2. **时间范围**：在配置文件中设置时间范围进行过滤
3. **排除数据**：会自动排除视频和特定操作的 Prompt
4. **数据量**：可能有数十万条数据，预计耗时较长

### 风控相关

⚠️ **重要提示**：
1. 请确保遵守小红书平台的服务条款
2. 不要过于频繁地运行爬虫
3. 建议在非高峰时段运行
4. 如遇到风控，请暂停并等待一段时间后重试
5. 建议使用Chrome浏览器获得更好的兼容性

### 使用建议

1. **首次运行**：建议在非工作时间进行，避免影响正常使用
2. **数据更新**：根据需要定期运行以更新数据
3. **登录状态**：定期清理登录状态文件并重新登录以确保状态有效
4. **网络环境**：确保网络连接稳定
5. **浏览器选择**：Chrome浏览器兼容性最好，建议优先使用
6. **国外网站**：NijiJourney 建议在网络较好的时段运行

## 常见问题

### 通用问题

#### 1. 登录失败
- 检查网络连接
- 确认账号密码正确
- 尝试删除登录状态文件后重新运行
  ```bash
  # 小红书
  rm auth_state.json

  # NijiJourney
  rm nijijourney_auth_state.json
  ```
- 确认浏览器版本是否支持

#### 2. 数据库连接失败
- 确认MySQL服务已启动
- 检查用户名密码是否正确
- 确认数据库已创建
- 检查字符集配置是否正确

### 小红书问题

#### 3. 数据提取失败
- 检查页面结构是否发生变化
- 确认浏览器版本是否匹配
- 查看控制台错误信息
- 确认是否使用正确的浏览器类型

#### 4. 进度条卡住
- 可能是网络问题
- 检查是否触发风控
- 查看浏览器状态
- 检查 `.content` 容器是否存在

#### 5. 滚动无法加载更多
- 检查浏览器是否正常显示 `.content` 容器
- 确认页面是否正常加载
- 尝试调整滚动延时配置
- 检查是否到达页面底部

#### 6. ElementHandle错误
- 当前版本已使用纯JavaScript提取数据，应该不会出现此问题
- 如仍有问题，请确保使用最新版本的代码

### NijiJourney 问题

#### 7. 加载速度慢
- NijiJourney 是国外网站，加载较慢是正常的
- 已增加延时参数（2-5秒）以适应网络情况
- 建议在网络较好的时段运行

#### 8. 数据不完整
- 检查时间范围配置是否正确
- 确认排除规则是否合理
- 查看浏览器控制台是否有错误

#### 9. 滚动高度不正确
- 系统会自动检测图片高度
- 如果滚动高度不合适，可以手动调整代码中的默认值

### 1. 登录失败
- 检查网络连接
- 确认账号密码正确
- 尝试删除 `auth_state.json` 后重新运行
- 确认浏览器版本是否支持

### 2. 数据提取失败
- 检查页面结构是否发生变化
- 确认浏览器版本是否匹配
- 查看控制台错误信息
- 确认是否使用正确的浏览器类型

### 3. 进度条卡住
- 可能是网络问题
- 检查是否触发风控
- 查看浏览器状态
- 检查 `.content` 容器是否存在

### 4. 滚动无法加载更多
- 检查浏览器是否正常显示 `.content` 容器
- 确认页面是否正常加载
- 尝试调整滚动延时配置
- 检查是否到达页面底部

### 5. ElementHandle错误
- 当前版本已使用纯JavaScript提取数据，应该不会出现此问题
- 如仍有问题，请确保使用最新版本的代码

### 6. 数据库连接失败
- 确认MySQL服务已启动
- 检查用户名密码是否正确
- 确认数据库已创建
- 检查字符集配置是否正确

## 性能估算

基于1000篇笔记的爬取时间：

- **保守策略**（2-3秒延时）：约1-2小时
- **平衡策略**（1-2秒延时）：约0.5-1小时
- **激进策略**（0.5-1秒延时）：约0.3-0.5小时

*注：实际时间取决于网络速度、服务器响应时间和系统性能*

## 技术支持

如遇到问题，请检查：

1. Python和依赖包版本是否正确（`pip list`）
2. Playwright 浏览器是否正确安装（`playwright install --help`）
3. MySQL 连接配置是否正确（测试连接）
4. 网络连接是否正常（ping测试）
5. 浏览器配置是否正确（确认系统已安装对应浏览器）

## 更新日志

### v3.0 (当前版本 - 多平台架构)
- ✅ 重构为多平台架构，基于抽象基类 `BaseCrawler`
- ✅ 新增 NijiJourney 平台支持
- ✅ 支持鼠标滚轮滚动机制
- ✅ 支持时间范围过滤
- ✅ 自动排除视频和特定操作的 Prompt
- ✅ 优化国外网站加载（增加延时参数）
- ✅ 数据库管理器支持通用表结构

### v2.0
- ✅ 修复滚动加载机制，使用 `.content` 容器
- ✅ 改用纯JavaScript数据提取，避免ElementHandle问题
- ✅ 重构代码，消除重复逻辑
- ✅ 新增多浏览器支持（Chrome、Edge、Chromium）
- ✅ 优化性能和可维护性
- ✅ 代码行数减少31%

### v1.0
- ✅ 基础爬虫功能
- ✅ 数据库存储
- ✅ 进度显示
- ✅ 登录状态保存

## 扩展平台

### 添加新平台步骤

1. 创建新的配置文件（如 `xxx_config.py`）
2. 创建新的爬虫类（如 `xxx_crawler.py`）继承 `BaseCrawler`
3. 实现必需的抽象方法：
   - `extract_items_from_page()` - 从页面提取数据
   - `scroll_and_load()` - 滚动页面并加载新内容
   - `parse_item_data(raw_data)` - 解析原始数据
4. 更新 `db_manager.py` 中的 `create_table()` 方法以支持新平台的表结构
5. 创建启动脚本（如 `run_xxx.py`）
6. 更新 README.md 文档

## 免责声明

本工具仅供学习和研究使用。使用本工具爬取数据时，请确保：

1. 遵守相关平台的服务条款和用户协议（小红书、NijiJourney等）
2. 不用于商业用途
3. 不影响平台正常运行
4. 尊重他人知识产权
5. 合理控制爬取频率，避免对服务器造成压力
6. 仅爬取个人有权限访问的数据

作者不对使用本工具造成的任何后果负责。使用本工具即表示您同意遵守以上条款。
