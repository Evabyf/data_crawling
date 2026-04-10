# 测试说明

本项目包含用于测试数据爬取功能的测试脚本。

## 测试文件

### `test_extract.py`
测试从 Midjourney 详情页面提取 Prompt 信息的功能。

```bash
python tests/test_extract.py
```

**功能：**
- 访问 Midjourney Imagine 页面
- 查找并访问详情页面
- 提取页面上的 Prompt 信息
- 分析页面结构

### `test_network.py`
测试监听网络请求以查找 API 调用。

```bash
python tests/test_network.py
```

**功能：**
- 监听网络请求
- 捕获 API 响应
- 保存 API 响应到 `data/api_response.json`

## 运行测试

### 单独运行测试

```bash
# 测试数据提取
python tests/test_extract.py

# 测试网络请求
python tests/test_network.py
```

### 使用 pytest 运行（推荐）

```bash
# 安装 pytest
pip install pytest

# 运行所有测试
pytest tests/

# 运行特定测试
pytest tests/test_extract.py
pytest tests/test_network.py

# 显示详细输出
pytest tests/ -v

# 显示打印输出
pytest tests/ -s
```

## 测试配置

测试配置位于 `tests/conftest.py` 文件中。

### 配置项

```python
TEST_CONFIG = {
    'data_dir': project_root / 'data',  # 数据目录
    'auth_state_file': project_root / 'data' / 'nijijourney_auth_state.json',  # 登录状态文件
    'api_response_file': project_root / 'data' / 'api_response.json',  # API 响应文件
}
```

## 测试前准备

1. **确保已安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **准备登录状态**
   - 首次运行需要手动登录
   - 登录状态会保存到 `data/nijijourney_auth_state.json`

3. **确保数据库连接**
   - MySQL 服务已启动
   - 数据库 `data_xhs` 已创建

## 测试说明

### test_extract.py
- 测试页面导航和元素提取
- 验证登录状态加载
- 检查数据提取逻辑

### test_network.py
- 测试 API 监听功能
- 验证响应捕获
- 检查数据保存

## 注意事项

1. **网络连接**：确保网络连接稳定
2. **登录状态**：确保登录状态文件有效
3. **浏览器**：测试会打开浏览器窗口
4. **手动操作**：某些测试需要手动操作（如登录）
5. **等待时间**：测试可能需要等待页面加载

## 故障排除

### 登录失败
- 删除登录状态文件：`rm data/nijijourney_auth_state.json`
- 重新运行测试并手动登录

### 页面加载超时
- 检查网络连接
- 增加超时时间
- 尝试使用 VPN（国外网站）

### 数据提取失败
- 检查页面结构是否改变
- 使用浏览器开发者工具检查元素
- 更新选择器

## 添加新测试

创建新的测试文件：

```python
# -*- coding: utf-8 -*-
"""
测试描述
"""

import asyncio
from playwright.async_api import async_playwright

async def test_new_feature():
    """测试新功能"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        # 测试代码
        await page.goto('https://example.com')

        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_new_feature())
```
