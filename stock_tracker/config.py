"""
配置文件 - 股票追踪器
包含股票列表、数据路径、日志配置等常量
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# 股票配置 (名称: 代码)
# 注意：粤电力 A(000539.SZ)、中煤能源 (601898.SH) 需要带市场后缀
STOCKS = {
    "银之杰": "300085",      # 创业板
    "英杰电气": "300827",     # 创业板
    "粤电力 A": "000539",     # 深市
    "中煤能源": "601898",     # 沪市
    "华自科技": "300490",     # 创业板
}

# 数据文件路径
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "stocks.json"

# 日志配置
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "app.log"

# API 超时设置（秒）
API_TIMEOUT = 30

# 重试配置
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

# 确保目录存在
DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)
