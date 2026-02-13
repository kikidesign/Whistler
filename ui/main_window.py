"""
主窗口
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QTableWidget, QPushButton, QLabel,
    QHeaderView, QMenuBar, QToolBar, QStatusBar, QTableWidgetItem
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
import config
from .dialogs import AddStockDialog


class StockTab:
    """股票标签页"""
    def __init__(self, market_id, market_name):
        self.market_id = market_id
        self.market_name = market_name
        self.table = QTableWidget()
        self.setup_table()

    def setup_table(self):
        """设置表格"""
        self.table.setColumnCount(len(config.TABLE_COLUMNS))
        self.table.setHorizontalHeaderLabels([col["title"] for col in config.TABLE_COLUMNS])

        # 设置列宽
        for i, col in enumerate(config.TABLE_COLUMNS):
            self.table.setColumnWidth(i, col["width"])

        # 设置表格属性
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.tabs = {}  # market_id -> StockTab
        self.setup_ui()
        self.setup_menu()
        self.setup_status_bar()

    def setup_ui(self):
        """设置界面"""
        self.setWindowTitle(config.WINDOW_TITLE)
        self.resize(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)

        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局
        main_layout = QVBoxLayout(central_widget)

        # 工具栏
        toolbar_layout = QHBoxLayout()
        self.btn_add = QPushButton("添加股票")
        self.btn_refresh = QPushButton("刷新")
        self.btn_settings = QPushButton("设置")

        self.btn_add.clicked.connect(self.on_add_stock)
        self.btn_refresh.clicked.connect(self.on_refresh)
        self.btn_settings.clicked.connect(self.on_settings)

        toolbar_layout.addWidget(self.btn_add)
        toolbar_layout.addWidget(self.btn_refresh)
        toolbar_layout.addWidget(self.btn_settings)
        toolbar_layout.addStretch()

        main_layout.addLayout(toolbar_layout)

        # Tab Widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)

        # 创建默认 Tab
        for market_id in config.DEFAULT_TABS:
            market_name = config.MARKETS.get(market_id, market_id)
            self.create_tab(market_id, market_name)

        main_layout.addWidget(self.tab_widget)

        # 图表区域（预留）
        self.chart_label = QLabel("图表区域 - K线图/分时图")
        self.chart_label.setMinimumHeight(200)
        self.chart_label.setAlignment(Qt.AlignCenter)
        self.chart_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        main_layout.addWidget(self.chart_label)

        # 状态栏
        self.status_label = QLabel("准备就绪")

    def setup_menu(self):
        """设置菜单栏"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件")

        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 编辑菜单
        edit_menu = menubar.addMenu("编辑")

        add_action = QAction("添加股票", self)
        add_action.setShortcut("Ctrl+A")
        add_action.triggered.connect(self.on_add_stock)
        edit_menu.addAction(add_action)

        # 帮助菜单
        help_menu = menubar.addMenu("帮助")

        about_action = QAction("关于", self)
        help_menu.addAction(about_action)

    def setup_status_bar(self):
        """设置状态栏"""
        self.statusBar().addWidget(self.status_label)

    def create_tab(self, market_id, market_name):
        """创建新的 Tab"""
        if market_id in self.tabs:
            return

        stock_tab = StockTab(market_id, market_name)
        self.tabs[market_id] = stock_tab

        index = self.tab_widget.addTab(stock_tab.table, market_name)
        self.tab_widget.setCurrentIndex(index)

    def close_tab(self, index):
        """关闭 Tab"""
        if index < 0 or index >= self.tab_widget.count():
            return

        # TODO: 检查 Tab 是否有股票，有则提示
        # 简单实现：直接关闭
        widget = self.tab_widget.widget(index)
        tab_text = self.tab_widget.tabText(index)

        # 找到对应的 market_id 并移除
        for market_id, tab in list(self.tabs.items()):
            if tab.table == widget:
                del self.tabs[market_id]
                break

        self.tab_widget.removeTab(index)
        self.status_label.setText(f"已关闭 {tab_text} 标签页")

    def add_stock(self, code, name, market_id, alert_price=None):
        """添加股票到对应 Tab"""
        if market_id not in self.tabs:
            # Tab 已关闭，重新创建
            market_name = config.MARKETS.get(market_id, market_id)
            self.create_tab(market_id, market_name)

        tab = self.tabs[market_id]
        table = tab.table

        row = table.rowCount()
        table.insertRow(row)

        # 填充数据
        table.setItem(row, 0, self.create_item(code))
        table.setItem(row, 1, self.create_item(name))
        table.setItem(row, 2, self.create_item("--"))
        table.setItem(row, 3, self.create_item("--", color="gray"))
        table.setItem(row, 4, self.create_item(alert_price or "--"))
        table.setItem(row, 5, self.create_item("编辑"))

    def create_item(self, text, color=None):
        """创建表格项"""
        item = QTableWidgetItem(str(text))
        item.setTextAlignment(Qt.AlignCenter)
        if color:
            item.setForeground(Qt.GlobalColor.gray if color == "gray" else Qt.GlobalColor.red)
        return item

    def update_status(self, message):
        """更新状态栏"""
        self.status_label.setText(message)

    def on_add_stock(self):
        """添加股票按钮事件"""
        data = AddStockDialog.add_stock(self)
        if data:
            self.add_stock(
                data["code"],
                data["name"],
                data["market_id"],
                data["alert_price"]
            )
            self.update_status(f"已添加: {data['code']} - {data['name']}")

    def on_refresh(self):
        """刷新按钮事件"""
        # TODO: 实现数据刷新
        self.update_status("正在刷新数据...")

    def on_settings(self):
        """设置按钮事件"""
        # TODO: 实现设置对话框
        self.update_status("设置功能开发中...")
