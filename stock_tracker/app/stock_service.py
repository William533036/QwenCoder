"""
股票数据服务模块
负责获取、处理和存储股票历史行情数据
支持增量更新，完善的异常处理和日志记录
"""
import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import akshare as ak

# 配置常量
MAX_RETRIES = 3
RETRY_DELAY = 2  # 秒

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def get_stock_history(symbol: str, name: str, years: int = 2) -> Optional[List[Dict]]:
    """
    获取指定股票的历史行情数据
    
    Args:
        symbol: 股票代码（6 位数字）
        name: 股票名称（用于日志）
        years: 获取多少年的数据，默认 2 年
        
    Returns:
        包含日期、周数、涨跌幅的字典列表，失败返回 None
    """
    for attempt in range(MAX_RETRIES):
        try:
            # 计算开始日期（2 年前）
            end_date = datetime.now()
            start_date = end_date - timedelta(days=years * 365)
            
            start_str = start_date.strftime("%Y%m%d")
            end_str = end_date.strftime("%Y%m%d")
            
            logger.info(f"正在获取 {name}({symbol}) 从 {start_str} 到 {end_str} 的数据... (尝试 {attempt + 1}/{MAX_RETRIES})")
            
            # 使用 akshare 获取 A 股历史行情
            # stock_zh_a_hist 支持所有 A 股（沪深）
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_str,
                end_date=end_str,
                adjust="qfq"  # 前复权
            )
            
            if df is None or df.empty:
                logger.warning(f"{name}({symbol}) 未获取到数据")
                return None
            
            # 处理数据：提取日期、周数、涨跌幅
            records = []
            for _, row in df.iterrows():
                date_str = row['日期'] if '日期' in row else str(row['date'])
                
                # 解析日期并计算周数
                try:
                    date_obj = datetime.strptime(str(date_str), "%Y-%m-%d")
                except ValueError:
                    try:
                        date_obj = datetime.strptime(str(date_str), "%Y%m%d")
                    except ValueError:
                        continue
                
                week_num = date_obj.isocalendar()[1]  # ISO 周数
                
                # 获取涨跌幅（百分比）
                change_pct = row['涨跌幅'] if '涨跌幅' in row else row.get('pct_chg', 0)
                
                # 保留 2 位小数
                change_pct = round(float(change_pct), 2)
                
                records.append({
                    "date": date_obj.strftime("%Y-%m-%d"),
                    "week": week_num,
                    "change_pct": change_pct
                })
            
            logger.info(f"{name}({symbol}) 成功获取 {len(records)} 条记录")
            return records
            
        except Exception as e:
            logger.error(f"获取 {name}({symbol}) 数据失败 (尝试 {attempt + 1}/{MAX_RETRIES}): {str(e)}", exc_info=False)
            if attempt < MAX_RETRIES - 1:
                logger.info(f"等待 {RETRY_DELAY} 秒后重试...")
                time.sleep(RETRY_DELAY)
            else:
                logger.error(f"{name}({symbol}) 已达最大重试次数，跳过")
                return None
    
    return None


def load_existing_data(data_file: Path) -> Dict[str, List[Dict]]:
    """
    加载已存在的 JSON 数据
    
    Args:
        data_file: JSON 文件路径
        
    Returns:
        字典格式的股票数据，如果文件不存在返回空字典
    """
    if not data_file.exists():
        logger.info("数据文件不存在，将创建新文件")
        return {}
    
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            logger.info(f"成功加载现有数据，包含 {len(data)} 只股票")
            return data
    except json.JSONDecodeError as e:
        logger.error(f"JSON 解析失败：{e}，将创建新文件")
        return {}
    except Exception as e:
        logger.error(f"读取数据文件失败：{e}")
        return {}


def save_data(data: Dict[str, List[Dict]], data_file: Path) -> bool:
    """
    保存数据到 JSON 文件
    
    Args:
        data: 股票数据字典
        data_file: 目标文件路径
        
    Returns:
        成功返回 True，失败返回 False
    """
    try:
        # 确保目录存在
        data_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入临时文件后重命名，避免写入冲突
        temp_file = data_file.with_suffix('.tmp')
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 原子操作：重命名临时文件
        temp_file.replace(data_file)
        
        logger.info(f"数据已成功保存到 {data_file}")
        return True
        
    except Exception as e:
        logger.error(f"保存数据失败：{e}", exc_info=True)
        # 清理临时文件
        temp_file = data_file.with_suffix('.tmp')
        if temp_file.exists():
            temp_file.unlink()
        return False


def fetch_all_stocks(stocks_config: Dict[str, str], data_file: Path) -> Dict[str, List[Dict]]:
    """
    获取所有股票的数据并合并到现有数据中（增量更新）
    
    Args:
        stocks_config: 股票配置字典 {名称：代码}
        data_file: 数据文件路径
        
    Returns:
        完整的股票数据字典
    """
    # 加载现有数据
    existing_data = load_existing_data(data_file)
    
    total_records = 0
    
    for name, symbol in stocks_config.items():
        try:
            # 获取该股票的历史数据
            new_records = get_stock_history(symbol, name)
            
            if new_records:
                # 更新或添加该股票的数据
                existing_data[name] = new_records
                total_records += len(new_records)
                
                # 短暂延迟，避免 API 限流
                time.sleep(1)
            else:
                logger.warning(f"跳过 {name}，未能获取数据")
                
        except Exception as e:
            logger.error(f"处理 {name} 时发生错误：{e}", exc_info=True)
            continue
    
    # 保存完整数据
    if save_data(existing_data, data_file):
        logger.info(f"✅ 所有股票数据处理完成，共 {total_records} 条记录")
    else:
        logger.error("❌ 数据保存失败")
    
    return existing_data


if __name__ == "__main__":
    """
    直接运行此模块将执行数据获取和保存
    用法：python -m app.stock_service
    """
    from config import STOCKS, DATA_FILE
    
    print("🚀 开始获取股票数据...")
    print(f"📁 数据将保存到：{DATA_FILE}")
    print(f"📊 股票列表：{list(STOCKS.keys())}")
    print("-" * 50)
    
    result = fetch_all_stocks(STOCKS, DATA_FILE)
    
    print("-" * 50)
    if result:
        print(f"✅ 完成！共处理 {len(result)} 只股票")
        for name, records in result.items():
            print(f"   {name}: {len(records)} 条记录")
    else:
        print("❌ 处理失败，请查看日志文件 logs/app.log")
