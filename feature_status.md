자동매매 시스템 기능 구현 현황
업데이트 날짜: 2025-09-14

##凡例
| 상태 | 의미 |
| :--- | :--- |
| 완료 | 핵심 기능이 코드에 구현되어 즉시 사용 가능 |
| 구현 중 | 기본 구조(뼈대)는 코드에 있으나, 세부 로직 구현 필요 |
| 미완료 | 개념만 논의되었으며, 코드 작성이 필요한 기능 |

기능 분류

세부 기능

구현 상태

비고 (관련 파일)

1. 코어 엔진

Cybos Plus API 연동 및 초기화

완료

api_handler.py



지능형 요청 제한 처리

완료

api_handler.py (wait_request_limit)



주문 실행 모듈 (매수/매도)

완료

api_handler.py (buy_order, sell_order)



계좌 관리 모듈 (잔고 조회)

완료

api_handler.py (get_my_account_balance)

2. 전략 엔진

Phase 1: 스캘핑 전략 모듈

구현 중

strategies/strategy_scalping.py (뼈대만 구현됨. 실시간 틱/호가 분석 로직 추가 필요)



Phase 2: 트렌드 추종 전략 모듈

구현 중

strategies/strategy_trend.py (뼈대만 구현됨. 1분봉 분석 및 눌림목 판단 로직 추가 필요)

3. 시스템 제어

중앙 제어판 (기능별 On/Off)

완료

config.py



실행 시간 제어 (시작/종료)

완료

main.py, config.py



즉시 실행 모드

완료

main.py, config.py



일괄 청산 기능

완료

main.py, api_handler.py (liquidate_all_positions)



수동 비상 제어 (키보드 종료)

완료

main.py

4. 데이터 관리

효율적인 데이터 저장 (Parquet)

미완료

data_manager.py 파일 생성 및 로직 구현 필요



데이터베이스 도입 (시계열 DB)

미완료

장기 과제

5. 분석

백테스팅 프레임워크

미완료

백테스팅 전용 스크립트 및 로직 구현 필요



실시간 모의투자 (포워드 테스팅)

완료

config.py의 PAPER_TRADING_MODE 스위치로 제어

6. 아키텍처

모듈형 프로젝트 구조

완료

현재 파일 구조 (main, config, api_handler, strategies)



32/64비트 프로세스 분리

미완료

메시지 큐(예: Redis)를 이용한 프로세스 분리 아키텍처 구현 필요



GitHub 연동 개발 환경

개념 완료

코드가 아닌 개발 방식. 현재 논의 완료

