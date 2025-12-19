"""
SonarQube Background Tasks Collector
메인 실행 파일
"""

import asyncio
import argparse
import logging
import sys
import os
import getpass
from datetime import datetime, timedelta
from pathlib import Path
import yaml

from src.scraper import SonarQubeScraper


def load_config(config_path: str = 'config/config.yaml') -> dict:
    """설정 파일 로드"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def parse_arguments():
    """명령줄 인수 파싱"""
    parser = argparse.ArgumentParser(
        description='SonarQube Background Tasks Collector',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
보안 참고사항:
  - 사용자명과 비밀번호는 CLI에서 입력하거나 환경 변수로 설정할 수 있습니다.
  - 환경 변수: SONARQUBE_USERNAME, SONARQUBE_PASSWORD
  - 비밀번호는 입력 시 화면에 표시되지 않습니다.
  - config.yaml 파일에는 자격증명을 저장하지 마세요.
        '''
    )
    
    parser.add_argument(
        '--start-date',
        type=str,
        help='조회 시작 날짜 (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--end-date',
        type=str,
        help='조회 종료 날짜 (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--date',
        type=str,
        help='특정 날짜 조회 (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='config/config.yaml',
        help='설정 파일 경로'
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        help='헤드리스 모드 실행'
    )
    
    parser.add_argument(
        '--username',
        type=str,
        help='SonarQube 사용자명 (입력하지 않으면 프롬프트 또는 환경 변수 사용)'
    )
    
    parser.add_argument(
        '--password',
        type=str,
        help='SonarQube 비밀번호 (입력하지 않으면 프롬프트 또는 환경 변수 사용, 보안상 권장하지 않음)'
    )
    
    parser.add_argument(
        '--no-prompt',
        action='store_true',
        help='자격증명 입력 프롬프트 비활성화 (환경 변수만 사용)'
    )
    
    return parser.parse_args()


def get_credentials(args) -> tuple[str, str]:
    """
    자격증명 가져오기 (우선순위: CLI 인수 > 환경 변수 > 프롬프트)
    
    Returns:
        tuple: (username, password)
    """
    username = None
    password = None
    
    # 1. CLI 인수 확인
    if args.username:
        username = args.username
        if args.password:
            password = args.password
        else:
            # 사용자명만 제공된 경우 비밀번호는 프롬프트 또는 환경 변수
            password = os.getenv('SONARQUBE_PASSWORD')
            if not password and not args.no_prompt:
                password = getpass.getpass("SonarQube 비밀번호: ")
    else:
        # 2. 환경 변수 확인
        username = os.getenv('SONARQUBE_USERNAME')
        password = os.getenv('SONARQUBE_PASSWORD')
        
        # 3. 프롬프트 (환경 변수도 없고 no-prompt가 아닌 경우)
        if not username and not args.no_prompt:
            username = input("SonarQube 사용자명: ").strip()
        
        if not password and not args.no_prompt:
            password = getpass.getpass("SonarQube 비밀번호: ")
    
    # 최종 검증
    if not username:
        raise ValueError("사용자명이 제공되지 않았습니다. CLI 인수(--username), 환경 변수(SONARQUBE_USERNAME), 또는 프롬프트를 사용하세요.")
    
    if not password:
        raise ValueError("비밀번호가 제공되지 않았습니다. CLI 인수(--password), 환경 변수(SONARQUBE_PASSWORD), 또는 프롬프트를 사용하세요.")
    
    return username, password


async def main():
    """메인 실행 함수"""
    args = parse_arguments()
    
    # 설정 로드
    config = load_config(args.config)
    
    # 자격증명 가져오기 (보안 강화)
    try:
        username, password = get_credentials(args)
    except ValueError as e:
        print(f"오류: {str(e)}")
        sys.exit(1)
    
    # config에 자격증명 설정 (메모리에만 저장)
    config['scraper']['username'] = username
    config['scraper']['password'] = password
    
    # 헤드리스 모드 설정 (명령줄 인수가 우선)
    if args.headless:
        config['scraper']['headless'] = True
    
    # 날짜 설정
    start_date = args.start_date
    end_date = args.end_date
    
    if args.date:
        # 특정 날짜 지정
        start_date = args.date
        end_date = args.date
    elif not start_date or not end_date:
        # 기본값: 오늘
        start_date = datetime.now().strftime("%Y-%m-%d")
        end_date = datetime.now().strftime("%Y-%m-%d")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/collector.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("SonarQube Background Tasks Collector 시작")
    logger.info(f"조회 기간: {start_date} ~ {end_date}")
    logger.info(f"사용자명: {username}")  # 비밀번호는 로그에 출력하지 않음
    logger.info("=" * 80)
    
    # 스크래퍼 생성 및 실행
    scraper = SonarQubeScraper(config)
    
    try:
        await scraper.collect_data(start_date, end_date)
        logger.info("데이터 수집 완료")
        
        # Windows에서 리소스 정리를 위한 짧은 대기
        await asyncio.sleep(0.5)
        
    except KeyboardInterrupt:
        logger.info("사용자에 의해 프로그램이 중단되었습니다.")
        raise  # 상위로 전달하여 정리 작업 수행
    except Exception as e:
        logger.error(f"데이터 수집 실패: {str(e)}")
        raise  # 상위로 전달하여 정리 작업 수행
    finally:
        # 리소스 정리 (항상 실행)
        try:
            logger.info("리소스 정리 중...")
            await scraper.close()
            # Windows에서 리소스 정리를 위한 추가 대기 (Playwright 내부 작업 완료 대기)
            # asyncio 이벤트 루프가 완전히 정리될 때까지 대기
            await asyncio.sleep(1.5)
            
            # 대기 중인 모든 작업 완료 대기 (최대 2초)
            try:
                # 현재 이벤트 루프의 모든 대기 중인 작업 확인
                pending_tasks = [t for t in asyncio.all_tasks() if not t.done()]
                if pending_tasks:
                    # 대기 중인 작업이 있으면 짧게 대기
                    await asyncio.sleep(0.5)
            except Exception:
                pass  # 이벤트 루프가 이미 종료된 경우 무시
            
            logger.info("리소스 정리 완료")
        except Exception as e:
            # 리소스 정리 중 발생하는 모든 예외 무시 (이미 종료된 경우)
            error_type = type(e).__name__
            if error_type != "InvalidStateError":
                logger.debug(f"리소스 정리 중 오류 발생 (무시됨): {str(e)}")


if __name__ == '__main__':
    # asyncio 이벤트 루프의 예외 핸들러 설정 (InvalidStateError 무시)
    original_exception_handler = None
    
    def custom_exception_handler(loop, context):
        """커스텀 예외 핸들러 (InvalidStateError 무시)"""
        exception = context.get('exception')
        if exception:
            error_type = type(exception).__name__
            # InvalidStateError는 Playwright 내부 연결 정리 중 발생하는 정상적인 상황
            if error_type == "InvalidStateError":
                return  # 완전히 무시 (로깅하지 않음)
        # 다른 예외는 기본 핸들러 사용
        if original_exception_handler:
            original_exception_handler(loop, context)
        else:
            # 기본 핸들러가 없으면 로깅만 (ERROR 레벨은 사용하지 않음)
            message = context.get('message', '')
            if message and 'Task exception was never retrieved' not in message:
                logging.getLogger(__name__).debug(f"이벤트 루프 예외: {message}")
    
    try:
        # asyncio.run() 내부에서 이벤트 루프를 만들기 전에 핸들러 설정
        # 하지만 asyncio.run()은 내부적으로 루프를 만들므로, 
        # 대신 직접 루프를 만들어서 사용
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        original_exception_handler = loop.get_exception_handler()
        loop.set_exception_handler(custom_exception_handler)
        
        try:
            loop.run_until_complete(main())
        except KeyboardInterrupt:
            print("\n프로그램이 중단되었습니다.")
            # 추가 정리 대기 (Playwright 내부 작업 완료 대기)
            import time
            time.sleep(1.5)
            sys.exit(0)
        except Exception as e:
            error_type = type(e).__name__
            # InvalidStateError는 내부 연결 정리 중 발생하는 정상적인 상황이므로 무시
            if error_type != "InvalidStateError":
                print(f"\n오류 발생: {str(e)}")
            # 오류 발생 시에도 정리 대기
            import time
            time.sleep(1.0)
            sys.exit(1)
        finally:
            # 이벤트 루프 정리
            try:
                # 대기 중인 모든 태스크 취소
                pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
                if pending:
                    for task in pending:
                        task.cancel()
                    # 취소된 태스크 완료 대기 (최대 1초)
                    loop.run_until_complete(asyncio.wait_for(
                        asyncio.gather(*pending, return_exceptions=True),
                        timeout=1.0
                    ))
            except Exception:
                pass  # 정리 중 오류는 무시
            finally:
                loop.close()
    except Exception as e:
        error_type = type(e).__name__
        if error_type != "InvalidStateError":
            print(f"\n오류 발생: {str(e)}")
        import time
        time.sleep(1.0)
        sys.exit(1)
