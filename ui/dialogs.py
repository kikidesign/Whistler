"""
对话框
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QComboBox, QLabel, QMessageBox
)
from PySide6.QtCore import Qt
import config


class AddStockDialog(QDialog):
    """添加股票对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.code = ""
        self.name = ""
        self.market_id = ""
        self.alert_price = None
        self.setup_ui()

    def setup_ui(self):
        """设置界面"""
        self.setWindowTitle("添加股票")
        self.setModal(True)
        self.setFixedWidth(400)

        layout = QVBoxLayout(self)

        # 表单布局
        form_layout = QFormLayout()

        # 市场选择
        self.market_combo = QComboBox()
        self.market_combo.addItems([config.MARKETS[m] for m in config.DEFAULT_TABS])
        form_layout.addRow("市场:", self.market_combo)

        # 股票代码
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("例如: 600519, 00700.HK, AAPL")
        form_layout.addRow("股票代码:", self.code_input)

        # 股票名称
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("例如: 贵州茅台, 腾讯控股, 苹果")
        form_layout.addRow("股票名称:", self.name_input)

        # 预警价格
        self.alert_input = QLineEdit()
        self.alert_input.setPlaceholderText("可选，留空则不设置")
        form_layout.addRow("预警价格:", self.alert_input)

        layout.addLayout(form_layout)

        # 说明文字
        hint = QLabel("提示: 美股代码为字母(如AAPL)，港股可用.HK后缀")
        hint.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(hint)

        # 按钮
        button_layout = QHBoxLayout()
        self.btn_ok = QPushButton("确定")
        self.btn_cancel = QPushButton("取消")

        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(self.btn_ok)
        button_layout.addWidget(self.btn_cancel)

        layout.addLayout(button_layout)

    def get_data(self):
        """获取输入的数据"""
        market_index = self.market_combo.currentIndex()
        market_id = config.DEFAULT_TABS[market_index]

        code = self.code_input.text().strip()
        name = self.name_input.text().strip()
        alert_price = self.alert_input.text().strip()

        if not code:
            QMessageBox.warning(self, "错误", "请输入股票代码")
            return None

        if not name:
            QMessageBox.warning(self, "错误", "请输入股票名称")
            return None

        alert_price = float(alert_price) if alert_price else None

        return {
            "code": code,
            "name": name,
            "market_id": market_id,
            "alert_price": alert_price
        }

    @staticmethod
    def add_stock(parent=None):
        """静态方法：弹出对话框并获取数据"""
        dialog = AddStockDialog(parent)
        if dialog.exec() == QDialog.Accepted:
            return dialog.get_data()
        return None
