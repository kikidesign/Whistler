"""
股票数据获取模块
支持 A股 (AKShare)、美股 (yfinance)、港股 (yfinance)
"""
import threading
import time
from typing import Dict, List, Optional, Callable
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.stock_parser import StockParser


class StockData:
    """股票数据"""
    def __init__(self):
        self.code = ""           # 股票代码
        self.name = ""           # 股票名称
        self.price = 0.0         # 现价
        self.change = 0.0        # 涨跌幅
        self.change_amount = 0.0  # 涨跌额
        self.open_price = 0.0    # 开盘价
        self.high_price = 0.0    # 最高价
        self.low_price = 0.0     # 最低价
        self.volume = 0          # 成交量
        self.timestamp = 0       # 更新时间戳

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'code': self.code,
            'name': self.name,
            'price': self.price,
            'change': self.change,
            'change_amount': self.change_amount,
            'timestamp': self.timestamp
        }


class KlineData:
    """K线数据"""
    def __init__(self):
        self.dates = []      # 日期列表
        self.opens = []      # 开盘价列表
        self.highs = []      # 最高价列表
        self.lows = []       # 最低价列表
        self.closes = []     # 收盘价列表
        self.volumes = []    # 成交量列表


class DataFetcher:
    """数据获取器"""

    def __init__(self):
        self._stocks = {}  # code -> {'market': str, 'name': str}
        self._callbacks = []  # 回调函数列表
        self._running = False
        self._thread = None
        self._interval = 15  # 默认15秒刷新一次

        # 延迟导入（避免启动失败）
        self._akshare = None
        self._yf = None

    def _import_libraries(self):
        """延迟导入数据库"""
        if self._akshare is None:
            try:
                import akshare as ak
                self._akshare = ak
            except ImportError:
                print("Warning: akshare not installed")
                self._akshare = False

        if self._yf is None:
            try:
                import yfinance as yf
                self._yf = yf
            except ImportError:
                print("Warning: yfinance not installed")
                self._yf = False

    def add_stock(self, code: str, name: str = "") -> bool:
        """
        添加股票到监控列表

        Args:
            code: 股票代码
            name: 股票名称（可选）

        Returns:
            bool: 是否添加成功
        """
        # 解析代码
        parsed = StockParser.parse(code)
        if parsed['market'] == 'unknown':
            print(f"Unknown stock code: {code}")
            return False

        # 自动识别名称
        if not name:
            name = self._fetch_stock_name(code, parsed['market'])

        self._stocks[code] = {
            'market': parsed['market'],
            'name': name or parsed['code']
        }
        return True

    def remove_stock(self, code: str):
        """从监控列表移除股票"""
        if code in self._stocks:
            del self._stocks[code]

    def get_stocks(self) -> List[dict]:
        """获取所有监控的股票列表"""
        return [{'code': code, **info} for code, info in self._stocks.items()]

    def _fetch_stock_name(self, code: str, market: str) -> str:
        """获取股票名称"""
        self._import_libraries()

        try:
            if market in ['sh_a', 'sz_a']:
                # A股使用 AKShare
                if self._akshare and self._akshare is not False:
                    # 格式化代码：沪市加前缀sh，深市加前缀sz
                    ak_code = code
                    if market == 'sh_a':
                        ak_code = f"sh{code}"
                    else:
                        ak_code = f"sz{code}"

                    try:
                        info = self._akshare.stock_individual_info_em(symbol=code)
                        if not info.empty:
                            return info.iloc[0, 1]  # 获取股票名称
                    except:
                        pass

            elif market in ['hk', 'us']:
                # 港股和美股使用 yfinance
                if self._yf and self._yf is not False:
                    yf_code = code
                    if market == 'hk':
                        yf_code = code.replace('.HK', '.HK')

                    try:
                        ticker = self._yf.Ticker(yf_code)
                        info = ticker.info
                        return info.get('longName', '') or info.get('shortName', '')
                    except:
                        pass
        except Exception as e:
            print(f"Error fetching name for {code}: {e}")

        return ""

    def fetch_single(self, code: str) -> Optional[StockData]:
        """
        获取单只股票的实时数据

        Args:
            code: 股票代码

        Returns:
            StockData 或 None
        """
        if code not in self._stocks:
            return None

        info = self._stocks[code]
        market = info['market']

        self._import_libraries()
        data = StockData()
        data.code = code
        data.name = info['name']
        data.timestamp = time.time()

        try:
            if market in ['sh_a', 'sz_a']:
                return self._fetch_a_stock(code, data)
            elif market == 'hk':
                return self._fetch_hk_stock(code, data)
            elif market == 'us':
                return self._fetch_us_stock(code, data)
        except Exception as e:
            print(f"Error fetching {code}: {e}")

        return data

    def _fetch_a_stock(self, code: str, data: StockData) -> StockData:
        """获取A股数据"""
        if not self._akshare or self._akshare is False:
            return data

        try:
            # 使用 akshare 获取实时行情
            df = self._akshare.stock_zh_a_spot_em()

            # 查找对应股票
            # akshare 返回的代码格式：000001（不带前缀）
            stock_row = df[df['代码'] == code]

            if not stock_row.empty:
                row = stock_row.iloc[0]
                data.price = float(row['最新价']) if row['最新价'] != '-' else 0
                data.change_amount = float(row['涨跌额']) if row['涨跌额'] != '-' else 0
                change_pct = row['涨跌幅']
                data.change = float(change_pct) if change_pct != '-' else 0
                data.open_price = float(row['今开']) if row['今开'] != '-' else 0
                data.high_price = float(row['最高']) if row['最高'] != '-' else 0
                data.low_price = float(row['最低']) if row['最低'] != '-' else 0
                data.volume = int(row['成交量']) if row['成交量'] != '-' else 0
        except Exception as e:
            print(f"AStock fetch error: {e}")

        return data

    def _fetch_hk_stock(self, code: str, data: StockData) -> StockData:
        """获取港股数据"""
        if not self._yf or self._yf is False:
            return data

        try:
            yf_code = code  # 如 00700.HK
            ticker = self._yf.Ticker(yf_code)
            info = ticker.history(period="1d", interval="1d")

            if not info.empty:
                row = info.iloc[-1]
                data.price = float(row['Close'])
                data.open_price = float(row['Open'])
                data.high_price = float(row['High'])
                data.low_price = float(row['Low'])
                data.volume = int(row['Volume'])

                # 计算涨跌幅
                prev_close = ticker.info.get('previousClose', data.price)
                if prev_close and prev_close > 0:
                    data.change_amount = data.price - prev_close
                    data.change = (data.change_amount / prev_close) * 100
        except Exception as e:
            print(f"HK stock fetch error: {e}")

        return data

    def _fetch_us_stock(self, code: str, data: StockData) -> StockData:
        """获取美股数据"""
        if not self._yf or self._yf is False:
            return data

        try:
            ticker = self._yf.Ticker(code)
            info = ticker.info
            hist = ticker.history(period="1d", interval="1d")

            if not hist.empty:
                row = hist.iloc[-1]
                data.price = float(row['Close'])
                data.open_price = float(row['Open'])
                data.high_price = float(row['High'])
                data.low_price = float(row['Low'])
                data.volume = int(row['Volume'])

                prev_close = info.get('previousClose', data.price)
                if prev_close and prev_close > 0:
                    data.change_amount = data.price - prev_close
                    data.change = (data.change_amount / prev_close) * 100

            # 从 info 获取名称
            if not data.name:
                data.name = info.get('longName', '') or info.get('shortName', '')
        except Exception as e:
            print(f"US stock fetch error: {e}")

        return data

    def fetch_all(self) -> Dict[str, StockData]:
        """获取所有监控股票的数据"""
        results = {}
        for code in self._stocks:
            results[code] = self.fetch_single(code)
        return results

    def add_callback(self, callback: Callable[[Dict[str, StockData]], None]):
        """添加数据更新回调"""
        self._callbacks.append(callback)

    def start(self, interval: int = 15):
        """
        开始自动刷新

        Args:
            interval: 刷新间隔（秒）
        """
        if self._running:
            return

        self._interval = interval
        self._running = True
        self._thread = threading.Thread(target=self._refresh_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """停止自动刷新"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    def _refresh_loop(self):
        """刷新循环"""
        while self._running:
            try:
                data = self.fetch_all()
                for callback in self._callbacks:
                    try:
                        callback(data)
                    except Exception as e:
                        print(f"Callback error: {e}")
            except Exception as e:
                print(f"Refresh error: {e}")

            # 等待指定间隔
            for _ in range(self._interval * 10):
                if not self._running:
                    break
                time.sleep(0.1)

    def fetch_kline_data(self, code: str, period: str = "daily", count: int = 30) -> Optional[KlineData]:
        """
        获取K线数据

        Args:
            code: 股票代码
            period: 周期 (daily=日K, weekly=周K, monthly=月K)
            count: 获取数量（天数）

        Returns:
            KlineData 或 None
        """
        if code not in self._stocks:
            return None

        info = self._stocks[code]
        market = info['market']
        self._import_libraries()

        kline_data = KlineData()

        try:
            if market in ['sh_a', 'sz_a']:
                return self._fetch_a_kline(code, period, count)
            elif market == 'hk':
                return self._fetch_hk_kline(code, period, count)
            elif market == 'us':
                return self._fetch_us_kline(code, period, count)
        except Exception as e:
            print(f"Error fetching kline for {code}: {e}")

        return kline_data if kline_data.dates else None

    def _fetch_a_kline(self, code: str, period: str, count: int) -> Optional[KlineData]:
        """获取A股K线数据"""
        if not self._akshare or self._akshare is False:
            return None

        try:
            # akshare 的 period 参数: daily - 日K, weekly - 周K, monthly - 月K
            ak_period = "daily" if period == "daily" else ("weekly" if period == "weekly" else "monthly")

            # 获取历史行情数据
            df = self._akshare.stock_zh_a_hist(symbol=code, period=ak_period, adjust="qfq")

            if df.empty:
                return None

            # 取最近 count 条数据
            df = df.tail(count)

            kline_data = KlineData()
            for _, row in df.iterrows():
                kline_data.dates.append(str(row['日期']))
                kline_data.opens.append(float(row['开盘']))
                kline_data.highs.append(float(row['最高']))
                kline_data.lows.append(float(row['最低']))
                kline_data.closes.append(float(row['收盘']))
                kline_data.volumes.append(float(row['成交量']) if row['成交量'] != '-' else 0)

            return kline_data if kline_data.dates else None
        except Exception as e:
            print(f"A stock kline error: {e}")
        return None

    def _fetch_hk_kline(self, code: str, period: str, count: int) -> Optional[KlineData]:
        """获取港股K线数据"""
        if not self._yf or self._yf is False:
            return None

        try:
            yf_code = code  # 如 00700.HK
            ticker = self._yf.Ticker(yf_code)

            # yfinance period: 1mo=1月, 3mo=3月, 6mo=6月, 1y=1年
            # interval: 1d=日K, 1wk=周K, 1mo=月K
            yf_period = "1mo" if count <= 30 else ("3mo" if count <= 90 else "1y")
            yf_interval = "1d" if period == "daily" else ("1wk" if period == "weekly" else "1mo")

            df = ticker.history(period=yf_period, interval=yf_interval)

            if df.empty:
                return None

            # 取最近 count 条数据
            df = df.tail(count)

            kline_data = KlineData()
            for idx, row in df.iterrows():
                kline_data.dates.append(str(idx.date()))
                kline_data.opens.append(float(row['Open']))
                kline_data.highs.append(float(row['High']))
                kline_data.lows.append(float(row['Low']))
                kline_data.closes.append(float(row['Close']))
                kline_data.volumes.append(float(row['Volume']))

            return kline_data if kline_data.dates else None
        except Exception as e:
            print(f"HK stock kline error: {e}")
        return None

    def _fetch_us_kline(self, code: str, period: str, count: int) -> Optional[KlineData]:
        """获取美股K线数据"""
        if not self._yf or self._yf is False:
            return None

        try:
            ticker = self._yf.Ticker(code)

            yf_period = "1mo" if count <= 30 else ("3mo" if count <= 90 else "1y")
            yf_interval = "1d" if period == "daily" else ("1wk" if period == "weekly" else "1mo")

            df = ticker.history(period=yf_period, interval=yf_interval)

            if df.empty:
                return None

            df = df.tail(count)

            kline_data = KlineData()
            for idx, row in df.iterrows():
                kline_data.dates.append(str(idx.date()))
                kline_data.opens.append(float(row['Open']))
                kline_data.highs.append(float(row['High']))
                kline_data.lows.append(float(row['Low']))
                kline_data.closes.append(float(row['Close']))
                kline_data.volumes.append(float(row['Volume']))

            return kline_data if kline_data.dates else None
        except Exception as e:
            print(f"US stock kline error: {e}")
        return None


# 测试
if __name__ == "__main__":
    fetcher = DataFetcher()

    # 测试添加股票
    print("Testing stock parser...")
    test_codes = [
        ("600519", "贵州茅台"),
        ("000001", "平安银行"),
        ("00700.HK", "腾讯控股"),
        ("AAPL", "苹果"),
    ]

    for code, name in test_codes:
        result = fetcher.add_stock(code, name)
        print(f"Add {code} ({name}): {result}")

    # 获取数据
    print("\nFetching data...")
    data = fetcher.fetch_all()
    for code, stock_data in data.items():
        print(f"{code}: {stock_data.to_dict()}")
