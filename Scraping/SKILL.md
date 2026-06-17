---
name: qichacha-crawler
description: >-
  企查查(qcc.com)企业信息爬虫。当用户要求查询企业工商信息、股东、主要人员、
  对外投资、风险信息时使用。支持单企业查询和批量查询。返回结构化表格。
  
  Triggers: "查公司", "查一下", "企业信息", "工商信息", "企查查",
  "公司信息", "查企业", "查查", "qichacha", "qcc", "查询公司"

  Examples:
  - "帮我查一下腾讯科技(深圳)有限公司"
  - "查一下这些公司的工商信息：腾讯, 阿里, 百度"
  - "查询北京字节跳动的企业信息"
  - "批量查询 data/input/companies.csv 里的公司"
license: Proprietary
---

# 企查查爬虫 Skill — QCC Crawler

## 概述

这是一个基于 **Selenium + Chrome for Testing** 的企查查(qcc.com)爬虫。  
AI 代理通过终端调用爬虫脚本，查询企业信息并以表格形式返回。

**工作方式**：Python 脚本启动一个自包含的 Chrome 浏览器 → 访问 qcc.com → 搜索企业 → 提取信息 → 保存 CSV → AI 读取并展示为表格。

**查询字段（16项）**：

| # | 字段 | 说明 |
|---|------|------|
| 1 | 企业名称 | 完整中文名称 |
| 2 | 统一社会信用代码 | USCC |
| 3 | 法定代表人 | |
| 4 | 注册资本 | |
| 5 | 实缴资本 | |
| 6 | 成立日期 | |
| 7 | 经营状态 | 存续/注销/吊销等 |
| 8 | 经营范围 | |
| 9 | 所属行业 | |
| 10 | 股东信息 | 名称 + 持股比例 |
| 11 | 主要人员 | 姓名 + 职务 |
| 12 | 对外投资数量 | |
| 13 | 分支机构数量 | |
| 14 | 行政处罚 | |
| 15 | 开庭公告 | |
| 16 | 被执行人 | |

---

## 架构

```
用户请求 → AI Agent → python main.py --name "公司名"
                         ↓
                    session_manager.py (Chrome for Testing + 持久化 profile)
                         ↓
                    crawler.py (搜索 → 导航 → BS4解析)
                         ↓
                    models.py (CompanyInfo → CSV)
                         ↓
                    AI Agent → 读取 CSV → 展示表格
```

### 关键设计

| 决策 | 原因 |
|------|------|
| **Selenium + Chrome** | qcc.com 有 JS Challenge + SPA，requests 不可行 |
| **Chrome for Testing** | 自包含浏览器，无需系统安装 Chrome |
| **持久化 Profile** | cookie 保存到磁盘，登录状态跨会话保持 |
| **BS4 解析渲染后 HTML** | Chrome 执行 JS 后，BeautifulSoup 解析静态 HTML |
| **正则匹配文本** | qcc.com 使用随机 class 名，正则更稳定 |

---

## 环境要求

- **Python 3.10+**
- **pip 依赖**（已记录在 `Scraping/requirements.txt`）
- **网络**：能够访问 qcc.com (可能需要代理)

---

## 安装与初始化 (Setup)

> **仅在首次使用时执行。** 之后 AI 代理直接进入"查询流程"。

### Step 1: 安装 Python 依赖

```bash
pip install -r Scraping/requirements.txt
```

### Step 2: 修复平台路径（仅非 Windows 系统需要）

> ⚠️ `session_manager.py` 硬编码了 `win64` 路径。在 Linux/macOS 上会找不到 Chrome 二进制文件。

**需要修改 `Scraping/session_manager.py` 中的路径定义**，用平台检测替换硬编码路径：

替换这几行：
```python
CHROMEDRIVER_PATH = CFT_DIR / "chromedriver-win64" / "chromedriver.exe"
CHROME_BINARY = CFT_DIR / "chrome-win64" / "chrome.exe"
```

改为：
```python
import platform
_sys = platform.system().lower()
_mac = platform.machine().lower()
if _sys == "windows":
    _plat = "win64"
elif _sys == "linux":
    _plat = "linux64"
elif _sys == "darwin" and _mac == "arm64":
    _plat = "mac-arm64"
else:
    _plat = "mac-x64"

CHROMEDRIVER_PATH = CFT_DIR / f"chromedriver-{_plat}" / ("chromedriver.exe" if _sys == "windows" else "chromedriver")
CHROME_BINARY = CFT_DIR / f"chrome-{_plat}" / ("chrome.exe" if _sys == "windows" else "chrome")
```

### Step 3: 安装 Chrome for Testing

```bash
python Scraping/init_chrome.py
```

此脚本会自动下载与当前平台匹配的 Chrome for Testing 和 ChromeDriver。

### Step 4: 首次登录（需要用户手动操作）

> 第一次运行需要用户在打开的 Chrome 窗口手动登录 qcc.com。

```bash
python Scraping/main.py --dry-run
```

1. 脚本会自动打开 Chrome 窗口并导航到 qcc.com
2. 如果检测到未登录，会提示用户登录
3. **用户需在 Chrome 窗口中手动输入账号密码登录**
4. 登录成功后，会话会保存到 `.chrome-profile/` 目录
5. 之后所有查询都复用此会话（无需再次登录）

> **Cookie 有效期**：约 6 个月。过期后需重新执行 Step 4。

---

## 查询流程 (AI 代理执行)

### 模式 A: 单公司查询

**用户输入示例**: "帮我查一下腾讯科技(深圳)有限公司"

**AI 执行步骤**:

1. **激活虚拟环境**（如果有）：
   ```bash
   source .venv/bin/activate  # Linux/macOS
   # 或
   .venv\Scripts\activate     # Windows
   ```

2. **运行爬虫**：
   ```bash
   python Scraping/main.py --name "腾讯科技(深圳)有限公司"
   ```

3. **读取结果**：
   爬虫输出在 `Scraping/data/output/` 目录下，文件名格式 `single_<公司名>_<时间戳>.csv`。
   
   ```bash
   ls -t Scraping/data/output/single_*.csv | head -1
   ```
   
   然后用 Python 读取 CSV 内容。

4. **格式化展示为 Markdown 表格**：

```python
import csv, pathlib
# 找最新文件
out_dir = pathlib.Path("Scraping/data/output")
latest = max(out_dir.glob("single_*.csv"), key=lambda p: p.stat().st_mtime)
with open(latest, encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        # 展示为表格
        pass
```

**展示格式**：

```markdown
## 查询结果：{企业名称}

| 字段 | 值 |
|------|-----|
| 统一社会信用代码 | ... |
| 法定代表人 | ... |
| 注册资本 | ... |
| ... | ... |

### 股东信息
| 股东名称 | 持股比例 |
|----------|---------|
| ... | ...% |

### 主要人员
| 姓名 | 职务 |
|------|------|
| ... | ... |

### 风险指标
| 指标 | 数量 |
|------|------|
| 对外投资 | ... |
| 分支机构 | ... |
| 行政处罚 | ... |
| 开庭公告 | ... |
| 被执行人 | ... |
```

### 模式 B: 批量查询

**用户输入示例**: "查一下这几家公司的信息：腾讯科技、阿里巴巴、百度"

**AI 执行步骤**:

1. **准备批量输入文件**：

```python
import csv
companies = ["腾讯科技(深圳)有限公司", "阿里巴巴(中国)有限公司", "百度(中国)有限公司"]
with open("Scraping/data/input/batch.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["keyword"])
    for c in companies:
        w.writerow([c])
```

2. **运行批量爬虫**：
   ```bash
   python Scraping/main.py --batch Scraping/data/input/batch.csv
   ```
   
   > ⚠️ **注意**：`main.py` 中的 `--batch` 模式引用了 `batch_runner` 模块，但该模块不存在。  
   > 如果报错 `ModuleNotFoundError: No module named 'batch_runner'`，可改用**多次调用单公司模式**：
   > ```bash
   > for company in "腾讯科技(深圳)有限公司" "阿里巴巴(中国)有限公司" "百度(中国)有限公司"; do
   >   python Scraping/main.py --name "$company"
   > done
   > ```

3. **合并所有结果**：
   读取 `Scraping/data/output/` 下的所有 CSV 文件，合并为一个表格展示。

4. **展示格式**：

```markdown
## 批量查询结果

| 企业名称 | 统一社会信用代码 | 法定代表人 | 注册资本 | 经营状态 | 成立日期 |
|---------|----------------|-----------|---------|---------|---------|
| 腾讯科技 | ... | ... | ... | 存续 | ... |
| 阿里巴巴 | ... | ... | ... | 存续 | ... |
| 百度 | ... | ... | ... | 存续 | ... |

<details>
<summary>查看详细信息</summary>

### 腾讯科技(深圳)有限公司
- **股东**：... 
- **主要人员**：...
- **风险**：对外投资 N, 行政处罚 M

### 阿里巴巴(中国)有限公司
...
</details>
```

---

## 进阶用法

### 指定输出目录

```bash
python Scraping/main.py --name "公司名" --output-dir /path/to/output
```

### 每次爬取后关闭 Chrome

默认 Chrome 保持运行（加速后续查询）。如需每次关闭：

```bash
python Scraping/main.py --name "公司名" --kill
```

### 仅测试浏览器连接（不爬取）

```bash
python Scraping/main.py --dry-run
```

用于检查登录会话是否有效。

---

## 故障排除

### Chrome 启动失败

```
FileNotFoundError: ChromeDriver not found at ...
```

→ 未安装 Chrome for Testing。执行：
```bash
python Scraping/init_chrome.py
```

### 登录超时

```
Still on login page (XXs remaining)...
Login timeout. Aborting.
```

→ 用户未在 Chrome 窗口中手动登录。重新执行 `--dry-run`，**确保用户在 120 秒内完成登录**。

### 查不到数据

```
ValueError: No firm hash found for: XXXX
```

可能原因：
- 公司名称不准确 → 尝试更精确的名称
- qcc.com 上没有收录该公司
- 网络问题导致搜索结果未加载

建议：让用户提供更精确的企业全称，或用部分名称重试。

### Session 过期

爬虫跳转到登录页面 → 说明 Cookie 过期。

处理方式：通知用户需要重新登录，执行 `--dry-run` 流程。

### 平台路径错误 (Linux/macOS)

```
FileNotFoundError: Chrome binary not found at ... chrome-win64\chrome.exe
```

→ `session_manager.py` 中的路径硬编码了 Windows。按上文的"Step 2: 修复平台路径"进行修改。

### Batch 模式报错

```
ModuleNotFoundError: No module named 'batch_runner'
```

→ 回退到循环调用单公司模式（见"模式 B"的注意说明）。

---

## 限制说明

| 限制 | 说明 |
|------|------|
| **首次需要手动登录** | qcc.com 的反爬机制要求真实浏览器登录 |
| **Windows 路径硬编码** | `session_manager.py` 需手动修改才能跨平台 |
| **速度较慢** | 每家公司约 15-30 秒（Chrome 启动 + 页面渲染 + 解析） |
| **批量模式未实现** | `batch_runner` 模块缺失，批量需用循环替代 |
| **qcc.com 反爬** | 过于频繁查询可能触发验证码 |
| **Cookie 有效期** | 约 6 个月，过期需重新登录 |

---

## 文件结构

```
Scraping/
├── SKILL.md                 ← 本文件（AI Skill 指令）
├── AGENTS.md                ← 开发者文档
├── main.py                  ← CLI 入口
├── session_manager.py       ← Chrome 生命周期管理
├── crawler.py               ← 核心爬虫逻辑
├── models.py                ← 数据模型
├── constants.py             ← URL 和正则模式
├── init_chrome.py           ← Chrome for Testing 安装
├── config.yaml              ← 配置文件
├── requirements.txt         ← Python 依赖
├── .chrome-for-testing/     ← CfT 浏览器二进制（安装后生成）
├── .chrome-profile/         ← 持久化浏览器 profile（首次运行后生成）
├── data/
│   ├── input/               ← 批量查询输入
│   └── output/              ← 查询结果 CSV
└── logs/                    ← 日志文件
```
