"""
股票监控 - 主程序入口 (Tkinter版本)
"""
import tkinter as tk
from tkinter import ttk, messagebox
import config
import sys
import os
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.data_fetcher import DataFetcher, StockData, KlineData
from utils.stock_parser import StockParser


class StockTab:
    """股票标签页"""
    def __init__(self, parent, market_id, market_name):
        self.market_id = market_id
        self.market_name = market_name
        self.frame = ttk.Frame(parent)
        self.stock_data = {}  # code -> StockData
        self.setup_table()

    def setup_table(self):
        """设置表格"""
        # 表格容器
        table_frame = ttk.Frame(self.frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 创建 Treeview
        columns = [col["key"] for col in config.TABLE_COLUMNS]
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=10)

        # 设置列标题和宽度
        for col in config.TABLE_COLUMNS:
            self.tree.heading(col["key"], text=col["title"])
            self.tree.column(col["key"], width=col["width"], anchor=tk.CENTER)

        # 滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def update_stock(self, code: str, data: StockData):
        """更新股票数据"""
        self.stock_data[code] = data

        # 查找是否已存在该股票
        for item_id in self.tree.get_children():
            if self.tree.item(item_id)['values'][0] == code:
                # 更新现有行
                values = self.tree.item(item_id)['values']
                new_values = list(values)
                new_values[2] = f"{data.price:.2f}" if data.price > 0 else "--"
                new_values[3] = self._format_change(data.change)
                self.tree.item(item_id, values=new_values)
                return

        # 不存在，添加新行
        self.tree.insert("", tk.END, values=(
            code,
            data.name,
            f"{data.price:.2f}" if data.price > 0 else "--",
            self._format_change(data.change),
            "--",
            "编辑"
        ))

    def _format_change(self, change: float) -> str:
        """格式化涨跌幅"""
        if change == 0:
            return "--"
        color = "+" if change > 0 else ""
        return f"{color}{change:.2f}%"

    def remove_stock(self, code: str):
        """移除股票"""
        self.stock_data.pop(code, None)
        for item_id in self.tree.get_children():
            if self.tree.item(item_id)['values'][0] == code:
                self.tree.delete(item_id)
                return

    def get_stocks(self) -> list:
        """获取所有股票代码"""
        return list(self.stock_data.keys())

    def set_on_double_click(self, callback):
        """设置双击事件回调"""
        self.tree.bind("<Double-Button-1>", lambda e: self.on_double_click(callback))

    def on_double_click(self, callback):
        """处理双击事件"""
        selection = self.tree.selection()
        if selection:
            item_id = selection[0]
            values = self.tree.item(item_id)['values']
            code = values[0]  # 股票代码在第一列
            name = values[1]  # 股票名称在第二列
            callback(code, name)


class KlineChartWindow:
    """K线图窗口"""

    def __init__(self, parent, code: str, name: str, fetcher: DataFetcher):
        self.code = code
        self.name = name
        self.fetcher = fetcher
        self.current_period = "daily"
        self.current_count = 30

        self.window = tk.Toplevel(parent)
        self.window.title(f"{name} ({code}) - K线图")
        self.window.geometry("900x600")
        self.window.transient(parent)
        # 不使用 grab_set()，允许同时操作主窗口

        self.setup_ui()
        self.load_kline_data()

    def setup_ui(self):
        """设置界面"""
        # 工具栏
        toolbar = ttk.Frame(self.window)
        toolbar.pack(fill=tk.X, padx=5, pady=5)

        tk.Label(toolbar, text="周期:").pack(side=tk.LEFT, padx=2)

        self.period_var = tk.StringVar(value="daily")
        period_combo = ttk.Combobox(toolbar, textvariable=self.period_var,
                                   values=["daily", "weekly", "monthly"],
                                   state="readonly", width=8)
        period_combo.pack(side=tk.LEFT, padx=2)
        period_combo.bind("<<ComboboxSelected>>", self.on_period_changed)

        tk.Label(toolbar, text="  天数:").pack(side=tk.LEFT, padx=2)

        self.count_var = tk.StringVar(value="30")
        count_combo = ttk.Combobox(toolbar, textvariable=self.count_var,
                                  values=["15", "30", "60", "90", "180"],
                                  state="readonly", width=8)
        count_combo.pack(side=tk.LEFT, padx=2)
        count_combo.bind("<<ComboboxSelected>>", self.on_count_changed)

        ttk.Button(toolbar, text="刷新", command=self.load_kline_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="关闭", command=self.window.destroy).pack(side=tk.LEFT, padx=2)

        # K线图区域
        self.chart_frame = ttk.Frame(self.window)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 信息标签
        self.info_label = tk.Label(self.chart_frame, text="")
        self.info_label.pack(pady=5)

        # 画布容器
        canvas_frame = ttk.Frame(self.chart_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)

    def on_period_changed(self, event):
        """周期改变"""
        self.current_period = self.period_var.get()
        self.load_kline_data()

    def on_count_changed(self, event):
        """天数改变"""
        self.current_count = int(self.count_var.get())
        self.load_kline_data()

    def load_kline_data(self):
        """加载K线数据"""
        self.canvas.delete("all")

        kline_data = self.fetcher.fetch_kline_data(
            self.code,
            period=self.current_period,
            count=self.current_count
        )

        if not kline_data or not kline_data.dates:
            self.info_label.config(text="暂无K线数据")
            return

        self.draw_kline(kline_data)

        # 更新信息标签
        period_name = {"daily": "日K", "weekly": "周K", "monthly": "月K"}
        self.info_label.config(
            text=f"{self.name} ({self.code}) - {period_name.get(self.current_period, self.current_period)} "
                 f"- 共{len(kline_data.dates)}根K线"
        )

    def draw_kline(self, kline_data: KlineData):
        """绘制K线图"""
        self.canvas.update()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width < 100 or canvas_height < 100:
            self.canvas.after(100, self.draw_kline, kline_data)
            return

        padding = 50
        chart_width = canvas_width - 2 * padding
        chart_height = canvas_height - 2 * padding
        volume_height = chart_height * 0.2  # 成交量占20%高度
        price_height = chart_height - volume_height - 10  # 剩余给价格图

        if not kline_data.highs or not kline_data.lows:
            return

        # 计算价格范围
        max_price = max(kline_data.highs)
        min_price = min(kline_data.lows)
        price_range = max_price - min_price
        if price_range == 0:
            price_range = max_price * 0.01

        # 计算成交量范围
        max_volume = max(kline_data.volumes) if kline_data.volumes else 1
        if max_volume == 0:
            max_volume = 1

        n = len(kline_data.dates)
        bar_width = chart_width / n * 0.7
        gap = chart_width / n * 0.3

        # 绘制
        for i in range(n):
            x = padding + i * (bar_width + gap) + gap / 2

            open_price = kline_data.opens[i]
            high_price = kline_data.highs[i]
            low_price = kline_data.lows[i]
            close_price = kline_data.closes[i]
            volume = kline_data.volumes[i]

            # 判断涨跌
            is_up = close_price >= open_price
            color = "#FF4444" if is_up else "#44FF44"  # 红涨绿跌（中国习惯）

            # 计算Y坐标
            high_y = padding + price_height * (1 - (high_price - min_price) / price_range)
            low_y = padding + price_height * (1 - (low_price - min_price) / price_range)
            open_y = padding + price_height * (1 - (open_price - min_price) / price_range)
            close_y = padding + price_height * (1 - (close_price - min_price) / price_range)

            # 绘制上下影线
            self.canvas.create_line(x, high_y, x, low_y, fill=color, width=1)

            # 绘制实体
            body_top = min(open_y, close_y)
            body_bottom = max(open_y, close_y)
            body_height = max(body_bottom - body_top, 1)
            self.canvas.create_rectangle(
                x - bar_width / 2, body_top,
                x + bar_width / 2, body_bottom,
                fill=color, outline=color
            )

            # 绘制成交量
            vol_bottom = canvas_height - padding
            vol_top = vol_bottom - volume_height * volume / max_volume
            self.canvas.create_rectangle(
                x - bar_width / 2, vol_top,
                x + bar_width / 2, vol_bottom,
                fill=color, outline=color
            )

            # 显示日期（每隔几个显示）
            step = max(1, n // 10)
            if i % step == 0:
                date_str = kline_data.dates[i]
                if len(date_str) > 10:
                    date_str = date_str[:10]
                self.canvas.create_text(
                    x, canvas_height - padding + 15,
                    text=date_str, font=("Arial", 8), angle=30
                )

        # 绘制价格轴
        for i in range(5):
            price = min_price + price_range * i / 4
            y = padding + price_height * (1 - i / 4)
            self.canvas.create_line(padding, y, padding + chart_width, y, fill="#CCCCCC", dash=(2, 2))
            self.canvas.create_text(padding - 10, y, text=f"{price:.2f}", anchor="e", font=("Arial", 8))

        # 绘制标题
        period_name = {"daily": "日K", "weekly": "周K", "monthly": "月K"}
        title = f"{self.name} ({self.code}) - {period_name.get(self.current_period, self.current_period)}"
        self.canvas.create_text(canvas_width / 2, 20, text=title, font=("Arial", 12, "bold"))

        # 绘制当前价
        if kline_data.closes:
            current_price = kline_data.closes[-1]
            change = 0
            if len(kline_data.closes) >= 2:
                prev_price = kline_data.closes[-2]
                change = ((current_price - prev_price) / prev_price) * 100 if prev_price > 0 else 0

            change_str = f"+{change:.2f}%" if change > 0 else f"{change:.2f}%"
            current_color = "#FF4444" if change >= 0 else "#44FF44"
            self.canvas.create_text(
                canvas_width - 100, 40,
                text=f"现价: {current_price:.2f}  ({change_str})",
                fill=current_color, font=("Arial", 11, "bold")
            )


class AddStockDialog:
    """添加股票对话框"""

    def __init__(self, parent, fetcher=None):
        self.result = None
        self.fetcher = fetcher
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("添加股票")
        self.dialog.geometry("450x320")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        # 设置对话框字体
        self.dialog.option_add("*Font", "Microsoft YaHei UI 11")

        self.setup_ui()
        self.dialog.wait_window()

    def setup_ui(self):
        """设置界面"""
        # 居中显示
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")

        frame = ttk.Frame(self.dialog, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        # 表单
        form_frame = ttk.Frame(frame)
        form_frame.pack(fill=tk.X)

        # 股票代码
        tk.Label(form_frame, text="股票代码:").grid(row=0, column=0, sticky=tk.W, pady=10)
        self.code_var = tk.StringVar()
        code_entry = ttk.Entry(form_frame, textvariable=self.code_var, width=25)
        code_entry.grid(row=0, column=1, pady=10)
        code_entry.bind("<FocusOut>", self.on_code_lost_focus)

        # 股票名称（自动识别）
        tk.Label(form_frame, text="股票名称:").grid(row=1, column=0, sticky=tk.W, pady=10)
        self.name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.name_var, width=25).grid(row=1, column=1, pady=10)

        # 市场（自动识别）
        tk.Label(form_frame, text="市场:").grid(row=2, column=0, sticky=tk.W, pady=10)
        self.market_var = tk.StringVar(value="自动识别")
        ttk.Entry(form_frame, textvariable=self.market_var, state="readonly", width=25).grid(row=2, column=1, pady=10)

        # 预警价格
        tk.Label(form_frame, text="预警价格:").grid(row=3, column=0, sticky=tk.W, pady=10)
        self.alert_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.alert_var, width=25).grid(row=3, column=1, pady=10)

        # 说明
        hint = tk.Label(frame, text="提示: 输入代码后自动识别市场\nA股: 600519  港股: 00700.HK  美股: AAPL",
                         foreground="gray")
        hint.pack(pady=(10, 10))

        # 按钮
        button_frame = ttk.Frame(frame)
        button_frame.pack()

        ttk.Button(button_frame, text="确定", command=self.ok_clicked, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.dialog.destroy, width=10).pack(side=tk.LEFT, padx=5)

    def on_code_lost_focus(self, event):
        """代码输入框失去焦点时自动识别"""
        code = self.code_var.get().strip()
        if not code:
            return

        # 解析代码
        parsed = StockParser.parse(code)
        if parsed['market'] != 'unknown':
            market_name = parsed['market_name']
            self.market_var.set(market_name)

            # 如果名称为空，尝试获取
            if not self.name_var.get() and self.fetcher:
                try:
                    name = self.fetcher._fetch_stock_name(code, parsed['market'])
                    if name:
                        self.name_var.set(name)
                except:
                    pass

    def ok_clicked(self):
        """确定按钮"""
        code = self.code_var.get().strip()
        name = self.name_var.get().strip()
        alert = self.alert_var.get().strip()

        if not code:
            messagebox.showwarning("错误", "请输入股票代码")
            return

        # 解析市场
        parsed = StockParser.parse(code)
        if parsed['market'] == 'unknown':
            messagebox.showwarning("错误", "无法识别股票代码，请检查格式")
            return

        market_id = parsed['market']
        if market_id in ['sh_a', 'sz_a']:
            market_id = 'sh_a'  # A股合并到沪A股 Tab

        if not name:
            name = code  # 使用代码作为名称

        self.result = {
            "code": code,
            "name": name,
            "market_id": market_id,
            "alert_price": float(alert) if alert else None
        }
        self.dialog.destroy()


class MainWindow:
    """主窗口"""

    def __init__(self):
        self.root = tk.Tk()
        self.tabs = {}  # market_id -> StockTab
        self.fetcher = DataFetcher()
        self._auto_refresh = True  # 默认开启自动刷新
        self._refresh_interval = 15  # 秒

        self.setup_ui()
        self.setup_menu()
        self.setup_fetcher_callbacks()

        # 启动时自动开启刷新
        self.fetcher.start(self._refresh_interval)

    def setup_ui(self):
        """设置界面"""
        self.root.title(config.WINDOW_TITLE)
        self.root.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")

        # 工具栏
        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(toolbar, text="添加股票", command=self.on_add_stock).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="刷新", command=self.on_refresh).pack(side=tk.LEFT, padx=2)

        self.btn_auto_refresh = ttk.Button(toolbar, text=f"自动刷新: 开 ({self._refresh_interval}s)", command=self.toggle_auto_refresh)
        self.btn_auto_refresh.pack(side=tk.LEFT, padx=2)

        ttk.Button(toolbar, text="设置", command=self.on_settings).pack(side=tk.LEFT, padx=2)

        # Notebook (Tab控件)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 创建默认 Tab
        for market_id in config.DEFAULT_TABS:
            market_name = config.MARKETS.get(market_id, market_id)
            self.create_tab(market_id, market_name)

        # 状态栏
        self.status_var = tk.StringVar(value="准备就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def setup_menu(self):
        """设置菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="退出", command=self.on_exit)

        # 编辑菜单
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="编辑", menu=edit_menu)
        edit_menu.add_command(label="添加股票", command=self.on_add_stock, accelerator="Ctrl+A")
        edit_menu.add_separator()
        edit_menu.add_command(label="清空当前列表", command=self.on_clear_current)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.on_about)

        # 绑定快捷键
        self.root.bind('<Control-a>', lambda e: self.on_add_stock())
        # 绑定双击重建 Tab
        self.notebook.bind("<Double-Button-1>", self.on_notebook_double_click)
        # 绑定右键关闭 Tab
        self.notebook.bind("<Button-3>", self.on_tab_right_click)

    def setup_fetcher_callbacks(self):
        """设置数据获取器回调"""
        self.fetcher.add_callback(self.on_data_updated)

    def create_tab(self, market_id, market_name):
        """创建新的 Tab"""
        if market_id in self.tabs:
            return self.tabs[market_id]

        stock_tab = StockTab(self.notebook, market_id, market_name)
        # 绑定双击显示K线图
        stock_tab.set_on_double_click(self.on_show_kline)
        self.tabs[market_id] = stock_tab

        self.notebook.add(stock_tab.frame, text=market_name)
        return stock_tab

    def close_tab_by_index(self, index):
        """关闭指定索引的 Tab"""
        if index < 0 or index >= self.notebook.index(tk.END):
            return

        # 检查 Tab 是否有股票
        tab_id = self.notebook.tabs()[index]

        # 找到对应的 market_id
        for market_id, tab in list(self.tabs.items()):
            if str(tab.frame) == tab_id:
                # 检查是否有股票数据
                if tab.get_stocks():
                    if not messagebox.askyesno("确认", f"{tab.market_name} 标签页中有股票，确定要关闭吗？"):
                        return
                del self.tabs[market_id]
                break

        tab_text = self.notebook.tab(index, "text")
        self.notebook.forget(index)
        self.status_var.set(f"已关闭 {tab_text} 标签页")

    def add_stock(self, code, name, market_id, alert_price=None):
        """添加股票到对应 Tab"""
        if market_id not in self.tabs:
            # Tab 已关闭，重新创建
            market_name = config.MARKETS.get(market_id, market_id)
            self.create_tab(market_id, market_name)

        tab = self.tabs[market_id]

        # 添加到数据获取器
        self.fetcher.add_stock(code, name)

        # 立即获取一次数据
        data = self.fetcher.fetch_single(code)
        if data:
            tab.update_stock(code, data)

    def on_add_stock(self):
        """添加股票"""
        dialog = AddStockDialog(self.root, self.fetcher)
        if dialog.result:
            data = dialog.result
            self.add_stock(
                data["code"],
                data["name"],
                data["market_id"],
                data["alert_price"]
            )
            self.status_var.set(f"已添加: {data['code']} - {data['name']}")

    def on_show_kline(self, code: str, name: str):
        """显示K线图"""
        KlineChartWindow(self.root, code, name, self.fetcher)
        self.status_var.set(f"查看K线图: {code} - {name}")

    def on_refresh(self):
        """手动刷新"""
        self.status_var.set("正在刷新数据...")
        self.fetcher.fetch_all()
        self.status_var.set("刷新完成")

    def toggle_auto_refresh(self):
        """切换自动刷新"""
        self._auto_refresh = not self._auto_refresh
        if self._auto_refresh:
            self.btn_auto_refresh.config(text=f"自动刷新: 开 ({self._refresh_interval}s)")
            self.fetcher.start(self._refresh_interval)
            self.status_var.set(f"自动刷新已开启，间隔 {self._refresh_interval} 秒")
        else:
            self.btn_auto_refresh.config(text="自动刷新: 关")
            self.fetcher.stop()
            self.status_var.set("自动刷新已关闭")

    def on_data_updated(self, data: dict):
        """数据更新回调"""
        for code, stock_data in data.items():
            # 找到对应的 Tab
            for market_id, tab in self.tabs.items():
                if code in tab.stock_data:
                    tab.update_stock(code, stock_data)
                    break

        # 更新状态栏
        import time
        timestamp = time.strftime("%H:%M:%S")
        total_stocks = sum(len(tab.stock_data) for tab in self.tabs.values())
        self.root.after(0, lambda: self.status_var.set(f"最后更新: {timestamp} | 共监控 {total_stocks} 只股票"))

    def on_clear_current(self):
        """清空当前列表"""
        current = self.notebook.index(self.notebook.select())
        if current < 0:
            return

        tab_id = self.notebook.tabs()[current]
        for market_id, tab in self.tabs.items():
            if str(tab.frame) == tab_id:
                if tab.get_stocks():
                    if messagebox.askyesno("确认", f"确定要清空 {tab.market_name} 的所有股票吗？"):
                        for code in list(tab.stock_data.keys()):
                            self.fetcher.remove_stock(code)
                            tab.remove_stock(code)
                        self.status_var.set(f"已清空 {tab.market_name}")
                break

    def on_settings(self):
        """设置"""
        dialog = SettingsDialog(self.root, self._refresh_interval, self.on_refresh_interval_changed)
        # 等待对话框关闭，添加异常处理
        try:
            if dialog.dialog.winfo_exists():
                self.root.wait_window(dialog.dialog)
        except tk.TclError:
            pass

    def on_refresh_interval_changed(self, interval):
        """刷新间隔改变"""
        self._refresh_interval = interval
        if self._auto_refresh:
            self.fetcher.stop()
            self.fetcher.start(self._refresh_interval)
            self.btn_auto_refresh.config(text=f"自动刷新: 开 ({self._refresh_interval}s)")

    def on_tab_right_click(self, event):
        """Tab 右键点击事件"""
        x, y = event.x, event.y
        try:
            tab_index = self.notebook.index(f"@{x},{y}")
            if tab_index >= 0:
                menu = tk.Menu(self.root, tearoff=0)
                menu.add_command(label="关闭标签页", command=lambda: self.close_tab_by_index(tab_index))
                menu.post(event.x_root, event.y_root)
        except:
            pass

    def on_notebook_double_click(self, event):
        """双击 Notebook 空白处重建 Tab"""
        x, y = event.x, event.y
        try:
            tab_index = self.notebook.index(f"@{x},{y}")
            if tab_index < 0:
                self.show_create_tab_menu(event)
        except:
            self.show_create_tab_menu(event)

    def show_create_tab_menu(self, event):
        """显示创建 Tab 的菜单"""
        existing = set(self.tabs.keys())
        all_tabs = set(config.DEFAULT_TABS)
        closed_tabs = all_tabs - existing

        if closed_tabs:
            menu = tk.Menu(self.root, tearoff=0)
            for market_id in sorted(closed_tabs):
                market_name = config.MARKETS.get(market_id, market_id)
                menu.add_command(label=market_name, command=lambda m=market_id, n=market_name: self.create_tab(m, n))
            menu.post(event.x_root, event.y_root)

    def on_about(self):
        """关于"""
        messagebox.showinfo("关于", f"{config.WINDOW_TITLE}\n\n版本: 1.0.0\n\n支持沪A股、港股、美股监控")

    def on_exit(self):
        """退出"""
        if self._auto_refresh:
            self.fetcher.stop()
        self.root.quit()

    def run(self):
        """运行主循环"""
        self.root.mainloop()


class SettingsDialog:
    """设置对话框"""
    def __init__(self, parent, current_interval, callback):
        self.callback = callback
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("设置")
        self.dialog.geometry("300x150")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        self.setup_ui(current_interval)
        self.dialog.wait_window()

    def setup_ui(self, current_interval):
        """设置界面"""
        frame = ttk.Frame(self.dialog, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="刷新间隔 (秒):").grid(row=0, column=0, sticky=tk.W, pady=10)

        self.interval_var = tk.StringVar(value=str(current_interval))
        interval_entry = ttk.Entry(frame, textvariable=self.interval_var, width=10)
        interval_entry.grid(row=0, column=1, pady=10, padx=10)

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=10)

        ttk.Button(button_frame, text="确定", command=self.ok_clicked).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.dialog.destroy).pack(side=tk.LEFT, padx=5)

    def ok_clicked(self):
        """确定"""
        try:
            interval = int(self.interval_var.get())
            if interval < 5:
                messagebox.showwarning("错误", "刷新间隔不能小于 5 秒")
                return
            self.callback(interval)
            self.dialog.destroy()
        except ValueError:
            messagebox.showwarning("错误", "请输入有效的数字")


def main():
    """主函数"""
    app = MainWindow()
    app.run()


if __name__ == "__main__":
    main()
