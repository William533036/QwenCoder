"""
FastAPI 主应用
提供 Web 服务和 API 接口
"""
import json
import logging
from pathlib import Path
from typing import List, Dict

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from config import DATA_FILE, STOCKS

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="股票追踪器",
    description="A 股股票涨跌幅每日记录系统",
    version="1.0.0"
)

# 设置模板和静态文件
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


# 自定义 Jinja2 过滤器
def get_change_class(change_pct: float) -> str:
    """
    根据涨跌幅返回对应的 CSS 类名
    A 股惯例：红涨绿跌
    """
    if change_pct > 0:
        return "change-up"
    elif change_pct < 0:
        return "change-down"
    else:
        return "change-flat"


def format_change(change_pct: float) -> str:
    """
    格式化涨跌幅显示，带 ± 符号
    """
    if change_pct > 0:
        return f"+{change_pct:.2f}%"
    elif change_pct < 0:
        return f"{change_pct:.2f}%"
    else:
        return "0.00%"


# 注册自定义过滤器
@app.on_event("startup")
async def startup_event():
    """应用启动时注册自定义过滤器"""
    from jinja2 import Environment
    # 获取 Jinja2 环境并注册过滤器
    env = templates.env
    env.filters["get_change_class"] = get_change_class
    env.filters["format_change"] = format_change


def load_stock_data() -> Dict[str, List[Dict]]:
    """
    加载股票数据
    
    Returns:
        股票数据字典
        
    Raises:
        HTTPException: 当数据文件不存在或读取失败时
    """
    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="数据文件不存在，请先运行初始化命令：python -m app.stock_service"
        )
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"JSON 解析失败：{e}")
        raise HTTPException(status_code=500, detail="数据文件格式错误")
    except Exception as e:
        logger.error(f"读取数据失败：{e}")
        raise HTTPException(status_code=500, detail="读取数据失败")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """
    首页 - TodoList 风格的股票展示页面
    """
    try:
        stock_data = load_stock_data()
    except HTTPException:
        # 如果数据不存在，显示提示信息
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "stocks": {},
                "error": "数据尚未初始化。请先运行：python -m app.stock_service"
            }
        )
    
    # 按日期倒序排序每条记录
    sorted_data = {}
    for name, records in stock_data.items():
        # 按日期降序排列（最新的在前）
        sorted_records = sorted(records, key=lambda x: x['date'], reverse=True)
        sorted_data[name] = sorted_records
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "stocks": sorted_data,
            "codes": STOCKS,
            "error": None
        }
    )


@app.get("/api/stocks")
async def get_stocks_api():
    """
    API 接口 - 获取所有股票数据（JSON 格式）
    """
    return load_stock_data()


@app.get("/api/stocks/{stock_name}")
async def get_single_stock_api(stock_name: str):
    """
    API 接口 - 获取单只股票数据
    """
    stock_data = load_stock_data()
    
    if stock_name not in stock_data:
        raise HTTPException(
            status_code=404,
            detail=f"未找到股票：{stock_name}。可用股票：{list(stock_data.keys())}"
        )
    
    return {
        "name": stock_name,
        "code": STOCKS.get(stock_name, "未知"),
        "records": stock_data[stock_name]
    }


@app.get("/health")
async def health_check():
    """
    健康检查接口
    """
    return {
        "status": "healthy",
        "data_file_exists": DATA_FILE.exists(),
        "stocks_count": len(STOCKS)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
