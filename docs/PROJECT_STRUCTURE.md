# 项目结构说明

```
data_crawling/
├── src/                              # 源代码目录
│   ├── __init__.py                    # 包初始化文件
│   ├── core/                         # 核心模块
│   │   ├── __init__.py
│   │   ├── base_crawler.py            # 爬虫抽象基类
│   │   └── db_manager.py              # 数据库管理类
│   ├── crawlers/                     # 平台爬虫实现
│   │   ├── __init__.py
│   │   ├── xhs_crawler.py           # 小红书爬虫
│   │   ├── nijijourney_crawler.py    # NijiJourney爬虫
│   │   └── api_crawler.py           # API爬虫
│   ├── config/                       # 配置文件
│   │   ├── __init__.py
│   │   ├── config.py                # 通用配置
│   │   └── nijijourney_config.py    # NijiJourney配置
│   └── utils/                       # 工具函数
│       ├── __init__.py
│       └── manual_login.py          # 手动登录工具
├── scripts/                         # 启动脚本目录
│   └── run_nijijourney.py          # NijiJourney启动脚本
├── tests/                           # 测试文件目录
│   ├── __init__.py
│   ├── test_extract.py              # 数据提取测试
│   └── test_network.py             # 网络请求测试
├── data/                           # 数据和状态文件目录
│   ├── auth_state.json             # 小红书登录状态
│   ├── nijijourney_auth_state.json # NijiJourney登录状态
│   └── api_response.json          # API响应数据
├── docs/                           # 文档目录
│   ├── CLAUDE.md                  # Claude Code 项目指南
│   ├── README.md                  # 使用说明
│   └── PROJECT_STRUCTURE.md        # 项目结构说明（本文件）
├── .venv/                          # 虚拟环境（自动生成）
├── .gitignore                      # Git忽略文件配置
├── main.py                         # 小红书爬虫主启动脚本
└── requirements.txt                 # 依赖包列表
```

## 目录说明

### src/ - 源代码
存放所有源代码文件，按照功能模块划分。

#### src/core/ - 核心模块
- `base_crawler.py`: 所有平台爬虫的抽象基类，提供通用功能
- `db_manager.py`: 数据库管理类，处理连接、表创建和数据插入

#### src/crawlers/ - 平台爬虫
各平台的具体爬虫实现，继承自 `BaseCrawler`:
- `xhs_crawler.py`: 小红书创作平台爬虫
- `nijijourney_crawler.py`: NijiJourney 爬虫
- `api_crawler.py`: API 方式爬虫

#### src/config/ - 配置文件
存放各平台的配置信息：
- `config.py`: 通用配置（数据库、浏览器、风控参数）
- `nijijourney_config.py`: NijiJourney 特定配置

#### src/utils/ - 工具函数
辅助工具和实用函数：
- `manual_login.py`: 手动完成登录和 Cloudflare 验证

### scripts/ - 启动脚本
存放各平台的启动入口脚本：
- `run_nijijourney.py`: NijiJourney 爬虫启动脚本

### tests/ - 测试文件
测试和调试脚本：
- `test_extract.py`: 测试数据提取功能
- `test_network.py`: 测试网络请求监听

### data/ - 数据和状态文件
存放运行时生成的数据文件：
- 登录状态文件（auth_state.json）
- API 响应数据（api_response.json）
- 其他临时数据

### docs/ - 文档
项目相关文档：
- `CLAUDE.md`: Claude Code 使用指南
- `README.md`: 项目使用说明
- `PROJECT_STRUCTURE.md`: 项目结构说明

### 根目录文件
- `main.py`: 小红书爬虫主启动脚本
- `requirements.txt`: Python 依赖包列表
- `.gitignore`: Git 版本控制忽略配置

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

### 分平台启动

如果需要单独运行各平台的爬虫：

#### 小红书爬虫
```bash
python main.py xhs
```

#### Midjourney/NijiJourney 爬虫
```bash
python scripts/run_nijijourney.py
```

### 运行测试
```bash
# 测试数据提取
python tests/test_extract.py

# 测试网络请求
python tests/test_network.py
```

### 手动登录
```bash
python src/utils/manual_login.py
```

## 扩展新平台

1. 在 `src/crawlers/` 中创建新的爬虫类，继承 `BaseCrawler`
2. 在 `src/config/` 中创建配置文件
3. 在 `scripts/` 中创建启动脚本
4. 更新相关文档
