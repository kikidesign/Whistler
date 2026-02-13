"""
股票代码解析工具
"""
import re


class StockParser:
    """股票代码解析器"""

    # 市场代码定义
    MARKET_SH_A = "sh_a"   # 沪A股
    MARKET_SZ_A = "sz_a"   # 深A股
    MARKET_HK = "hk"       # 港股
    MARKET_US = "us"       # 美股

    # 正则表达式模式
    PATTERN_SH = re.compile(r'^60\d{4}$')          # 沪市 600000, 601000, 603000, 605000
    PATTERN_SZ_MAIN = re.compile(r'^00[012]\d{3}$')  # 深市主板 000xxx, 001xxx, 002xxx
    PATTERN_SZ_CHUANG = re.compile(r'^30\d{4}$')    # 创业板 300xxx
    PATTERN_SZ_KCB = re.compile(r'^688\d{3}$')     # 科创板 688xxx
    PATTERN_SZ_BEIJING = re.compile(r'^[48]\d{4}$')  # 北交所 8xxxx, 4xxxx

    PATTERN_HK_SUFFIX = re.compile(r'^\d{4,5}\.HK$', re.IGNORECASE)  # 00700.HK
    PATTERN_HK_NO_SUFFIX = re.compile(r'^0{0,3}\d{4,5}$')  # 0700, 00700, 000700

    PATTERN_US = re.compile(r'^[A-Z]{1,5}$')       # 美股字母代码

    @classmethod
    def parse(cls, code: str) -> dict:
        """
        解析股票代码，返回市场信息

        Args:
            code: 股票代码，如 600519, 00700.HK, AAPL

        Returns:
            dict: {
                'code': str,      # 标准化后的代码
                'market': str,    # 市场代码
                'market_name': str  # 市场名称
            }
        """
        code = code.strip().upper()

        # 检查美股 (字母代码)
        if cls.PATTERN_US.match(code):
            return {
                'code': code,
                'market': cls.MARKET_US,
                'market_name': '美股'
            }

        # 检查港股 (带.HK后缀)
        if cls.PATTERN_HK_SUFFIX.match(code):
            code_only = code.replace('.HK', '').zfill(5)  # 补零到5位
            return {
                'code': f"{code_only}.HK",
                'market': cls.MARKET_HK,
                'market_name': '港股'
            }

        # 检查A股 - 沪市 (必须在港股纯数字检查之前)
        if cls.PATTERN_SH.match(code):
            return {
                'code': code,
                'market': cls.MARKET_SH_A,
                'market_name': '沪A股'
            }

        # 检查A股 - 深市 (必须在港股纯数字检查之前)
        if (cls.PATTERN_SZ_MAIN.match(code) or
            cls.PATTERN_SZ_CHUANG.match(code) or
            cls.PATTERN_SZ_KCB.match(code) or
            cls.PATTERN_SZ_BEIJING.match(code)):
            return {
                'code': code,
                'market': cls.MARKET_SZ_A,
                'market_name': '深A股'
            }

        # 检查港股 (不带后缀，纯数字) - 在A股检查之后
        # 港股通常是4-5位数字，且不以60,30,688开头(排除A股)
        if cls.PATTERN_HK_NO_SUFFIX.match(code):
            # 排除A股前缀
            if not code.startswith(('60', '30', '688', '000', '001', '002')):
                code_only = code.zfill(5)
                return {
                    'code': f"{code_only}.HK",
                    'market': cls.MARKET_HK,
                    'market_name': '港股'
                }

        # 无法识别
        return {
            'code': code,
            'market': 'unknown',
            'market_name': '未知市场'
        }

    @classmethod
    def is_valid_code(cls, code: str) -> bool:
        """检查是否是有效的股票代码格式"""
        result = cls.parse(code)
        return result['market'] != 'unknown'

    @classmethod
    def get_market_group(cls, market: str) -> str:
        """
        获取市场分组 (用于 Tab 分组)

        将沪A股和深A股合并为 A股
        """
        if market in [cls.MARKET_SH_A, cls.MARKET_SZ_A]:
            return "sh_a"  # 沪A股 Tab
        return market


if __name__ == "__main__":
    # 测试
    test_codes = ["600519", "000001", "300750", "00700.HK", "0700", "AAPL", "TSLA"]
    for code in test_codes:
        result = StockParser.parse(code)
        print(f"{code}: {result}")
