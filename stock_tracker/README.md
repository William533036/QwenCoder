# Stock Tracker - A股股票涨跌幅每日记录系统

## 项目简介
一个轻量级的 Python 项目，用于每日增量记录指定 A 股股票的涨跌幅数据，并提供类似 TodoList 风格的 Web 前端展示页面。

## 功能特性
- ✅ 使用 `akshare` 获取 A 股历史行情数据（免费、稳定）
- ✅ 支持 5 只股票：银之杰、英杰电气、粤电力 A、中煤能源、华自科技
- ✅ 数据存储为 JSON 格式，支持增量更新
- ✅ FastAPI + Jinja2 模板引擎构建的轻量级 Web 服务
- ✅ TodoList 风格前端界面，红涨绿跌颜色区分
- ✅ 响应式布局，简洁现代
- ✅ 完善的异常处理与日志记录

## 项目结构
```
stock_tracker/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 主应用
│   ├── stock_service.py     # 股票数据获取与处理逻辑
│   ├── templates/
│   │   └── index.html       # TodoList 风格前端模板
│   └── static/
│       └── style.css        # 自定义样式（可选）
├── data/
│   └── stocks.json          # 存储股票数据的 JSON 文件
├── logs/
│   └── app.log              # 应用日志
├── requirements.txt         # Python 依赖
├── config.py                # 配置文件
└── README.md                # 项目说明文档
```

## 快速开始

### 1. 安装依赖
```bash
cd stock_tracker
pip install -r requirements.txt
```

### 2. 初始化数据
```bash
python -m app.stock_service
```
这将获取最近 2 年的股票数据并保存到 `data/stocks.json`。

### 3. 启动 Web 服务
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. 访问页面
打开浏览器访问：http://localhost:8000

### 5. 定时任务配置（可选）
建议每天收盘后（如 15:30）执行一次数据更新：

**使用 cron (Linux/Mac):**
```bash
crontab -e
# 添加以下行（每天 15:30 执行）
30 15 * * 1-5 cd /path/to/stock_tracker && python -m app.stock_service >> logs/cron.log 2>&1
```

**使用 Windows 任务计划程序:**
- 创建基本任务，设置触发器为工作日 15:30
- 操作：启动程序 `python`，参数 `-m app.stock_service`，起始目录为项目路径

## 数据格式说明
JSON 数据结构示例：
```json
{
  "银之杰": [
    {
      "date": "2024-01-15",
      "week": 3,
      "change_pct": 2.35
    }
  ],
  ...
}
```

- `date`: 交易日期 (YYYY-MM-DD)
- `week`: 一年中的第几周
- `change_pct`: 涨跌幅百分比（保留 2 位小数，带 ± 符号由前端处理）

## 颜色规则
- 🔴 红色：涨幅 > 0
- 🟢 绿色：跌幅 < 0
- ⚪ 灰色：平盘 = 0

## 技术栈
- **后端**: FastAPI, Jinja2
- **数据源**: akshare
- **前端**: HTML5, CSS3, 原生 JavaScript
- **数据存储**: JSON 文件

## 注意事项
1. 首次运行需要较长时间获取历史数据（约 2 年）
2. 请确保网络连接正常，akshare 需要访问东方财富等数据源
3. 如遇 API 限流，程序会自动重试并记录日志
4. 生产环境建议使用 Gunicorn 部署 FastAPI

## License
MIT
