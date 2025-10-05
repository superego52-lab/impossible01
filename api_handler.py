# /AutoTradingSystem/api_handler.py
import win32com.client
import time
import config

class CybosAPI:
    """Cybos Plus API와의 모든 통신을 담당하는 클래스"""
    def __init__(self):
        self.obj_cp_status = win32com.client.Dispatch('CpUtil.CpCybos')
        self.obj_cp_trade = win32com.client.Dispatch('CpTrade.CpTdUtil')
        self.obj_code_mgr = win3com.client.Dispatch('CpUtil.CpCodeMgr')
        self._check_connection()
        self._trade_init()
        print("CybosAPI 핸들러가 성공적으로 초기화되었습니다.")

    def _check_connection(self):
        if self.obj_cp_status.IsConnect == 0:
            print("Cybos Plus 연결이 끊어져 있습니다. 프로그램을 종료합니다.")
            exit()
        print("Cybos Plus 연결 확인 완료.")

    def _trade_init(self):
        if self.obj_cp_trade.TradeInit(0) != 0:
            print("주문 초기화에 실패했습니다. 프로그램을 종료합니다.")
            exit()
        print("주문 초기화 완료.")

    def wait_request_limit(self, rq_type=1): # 0: 주문, 1: 시세
        """
        API 요청 제한을 회피하기 위한 대기 함수. (ref.py의 waitRqLimit 함수 기반)
        """
        remain_count = self.obj_cp_status.GetLimitRemainCount(rq_type)
        if remain_count <= 3:
            remain_time = self.obj_cp_status.LimitRequestRemainTime
            print(f"API 요청 제한 임박. {remain_time/1000}초 대기...")
            time.sleep(remain_time / 1000)

    # =================================================================
    # 계좌 및 주문 관련 함수
    # =================================================================
    def get_my_account_balance(self):
        """
        계좌 잔고를 조회하여 보유 종목 딕셔너리를 반환합니다.
        (z_all.py의 Cp6033 클래스 로직 통합)
        """
        self.wait_request_limit(0)
        
        try:
            acc = config.ACCOUNT_NUMBER
            acc_flag = self.obj_cp_trade.GoodsList(acc, 1)
        except Exception as e:
            print(f"계좌 정보({config.ACCOUNT_NUMBER}) 조회 실패: {e}")
            return {}

        obj_6033 = win32com.client.Dispatch("CpTrade.CpTd6033")
        obj_6033.SetInputValue(0, acc)
        obj_6033.SetInputValue(1, acc_flag[0])
        obj_6033.SetInputValue(2, 50) # 요청 건수

        print("계좌 잔고를 요청합니다...")
        obj_6033.BlockRequest()

        rq_status = obj_6033.GetDibStatus()
        if rq_status != 0:
            print(f"잔고 조회 통신 에러: {obj_6033.GetDibMsg1()}")
            return {}

        count = obj_6033.GetHeaderValue(7)
        print(f"보유 종목 수: {count}")

        holding_stocks = {}
        for i in range(count):
            code = obj_6033.GetDataValue(12, i)
            name = obj_6033.GetDataValue(0, i)
            quantity = obj_6033.GetDataValue(7, i)
            
            holding_stocks[code] = {'name': name, 'quantity': quantity}
            print(f" - {name} ({code}): {quantity}주")
            
        return holding_stocks

    def _execute_order(self, order_type, stock_code, quantity, price=0):
        """
        매수/매도 주문을 실행하는 내부 함수.
        (z_all.py의 buy_stock, sell_stock 함수 통합)
        """
        if config.PAPER_TRADING_MODE:
            print(f"[모의투자] {stock_code} {quantity}주 {'매수' if order_type == 2 else '매도'} 주문 시도 (가격: {price})")
            return True

        self.wait_request_limit(0)
        
        try:
            acc = config.ACCOUNT_NUMBER
            acc_flag = self.obj_cp_trade.GoodsList(acc, 1)

            order_obj = win32com.client.Dispatch("CpTrade.CpTd0311")
            order_obj.SetInputValue(0, order_type)  # 1: 매도, 2: 매수
            order_obj.SetInputValue(1, acc)
            order_obj.SetInputValue(2, acc_flag[0])
            order_obj.SetInputValue(3, stock_code)
            order_obj.SetInputValue(4, quantity)
            order_obj.SetInputValue(5, price)
            order_obj.SetInputValue(8, "01" if price > 0 else "03") # 01: 지정가, 03: 시장가

            order_obj.BlockRequest()
            
            rq_status = order_obj.GetDibStatus()
            if rq_status != 0:
                print(f"주문 실행 통신 에러: {order_obj.GetDibMsg1()}")
                return False
            return True
        except Exception as e:
            print(f"주문 실행 중 예외 발생: {e}")
            return False

    def buy_order(self, stock_code, quantity, price=0):
        """지정가 또는 시장가로 매수 주문을 실행합니다."""
        return self._execute_order(2, stock_code, quantity, price)

    def sell_order(self, stock_code, quantity, price=0):
        """지정가 또는 시장가로 매도 주문을 실행합니다."""
        return self._execute_order(1, stock_code, quantity, price)

    def liquidate_all_positions(self):
        """보유한 모든 종목을 시장가로 일괄 매도합니다."""
        print("!!! 모든 보유 포지션에 대한 일괄 매도를 시작합니다 !!!")
        holding_stocks = self.get_my_account_balance()
        if not holding_stocks:
            print("매도할 보유 종목이 없습니다.")
            return

        for code, info in holding_stocks.items():
            self.sell_order(code, info['quantity']) # 시장가 매도
            print(f"{info['name']} {info['quantity']}주 시장가 매도 실행")
        print("일괄 매도 주문이 모두 전송되었습니다.")

    # =================================================================
    # 시장 데이터 조회 함수
    # =================================================================
    def get_current_price(self, stock_code):
        """단일 종목의 현재가를 조회합니다."""
        self.wait_request_limit(1)
        
        obj_mst = win32com.client.Dispatch("Dscbo1.StockMst")
        obj_mst.SetInputValue(0, stock_code)
        obj_mst.BlockRequest()

        if obj_mst.GetDibStatus() != 0:
            return 0
        
        return obj_mst.GetHeaderValue(11) # 현재가

    def get_top_stocks_by_value(self, market_type='KOSDAQ', count=20):
        """
        거래대금 상위 종목 리스트를 조회합니다.
        (ref.py의 info_7043_2 아이디어와 CpSvrNew7254를 결합)
        """
        self.wait_request_limit(1)
        
        market_code = {'KOSPI': ord('1'), 'KOSDAQ': ord('2')}
        
        obj_7254 = win32com.client.Dispatch('CpSysDib.CpSvrNew7254')
        obj_7254.SetInputValue(0, market_code.get(market_type, ord('2'))) # 기본값 코스닥
        obj_7254.BlockRequest()

        if obj_7254.GetDibStatus() != 0:
            return []
        
        result_count = obj_7254.GetHeaderValue(0)
        results = []
        for i in range(min(result_count, count)):
            code = obj_7254.GetDataValue(0, i)
            name = self.obj_code_mgr.CodeToName(code)
            results.append({'code': code, 'name': name})
        
        print(f"[{market_type}] 거래대금 상위 {len(results)}개 종목 조회 완료.")
        return results

    def get_1min_chart_data(self, stock_code, count=100):
        """
        특정 종목의 1분봉 데이터를 조회합니다.
        (ref.py의 chart_simple3 함수 기반)
        """
        self.wait_request_limit(1)
        
        obj_chart = win32com.client.Dispatch("CpSysDib.StockChart")
        obj_chart.SetInputValue(0, stock_code)
        obj_chart.SetInputValue(1, ord('2')) # 개수 기준
        obj_chart.SetInputValue(4, count)
        obj_chart.SetInputValue(5, [0, 2, 3, 4, 5, 8]) # 날짜, 시, 고, 저, 종, 거래량
        obj_chart.SetInputValue(6, ord('m')) # 'm': 분봉
        obj_chart.SetInputValue(9, ord('1')) # 수정주가
        
        obj_chart.BlockRequest()

        if obj_chart.GetDibStatus() != 0:
            return []
            
        len_data = obj_chart.GetHeaderValue(3)
        chart_data = []
        for i in range(len_data):
            entry = {
                'date': obj_chart.GetDataValue(0, i),
                'open': obj_chart.GetDataValue(1, i),
                'high': obj_chart.GetDataValue(2, i),
                'low': obj_chart.GetDataValue(3, i),
                'close': obj_chart.GetDataValue(4, i),
                'volume': obj_chart.GetDataValue(5, i),
            }
            chart_data.append(entry)
            
        print(f"[{stock_code}] 1분봉 데이터 {len(chart_data)}개 조회 완료.")
        return chart_data

