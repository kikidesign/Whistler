"""
配置文件
"""
# 界面配置
WINDOW_TITLE = "股票监控"
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 700

# 刷新配置
DEFAULT_REFRESH_INTERVAL = 15  # 秒

# 市场配置
MARKETS = {
    "sh_a": "沪A股",
    "hk": "港股",
    "us": "美股"
}

# 默认 Tab 列表
DEFAULT_TABS = ["sh_a", "hk", "us"]

# 表格列配置
TABLE_COLUMNS = [
    {"key": "code", "title": "代码", "width": 100},
    {"key": "name", "title": "名称", "width": 150},
    {"key": "price", "title": "现价", "width": 100},
    {"key": "change", "title": "涨跌幅", "width": 100},
    {"key": "alert_price", "title": "预警价", "width": 100},
    {"key": "actions", "title": "操作", "width": 120}
]
