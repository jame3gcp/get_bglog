"""
Scheduler - 스케줄링 기능
APScheduler를 사용하여 일정 시간에 자동으로 데이터 수집
"""

import logging
import os
from datetime import datetime, time
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
import asyncio

from src.main import main as collect_main


class SchedulerManager:
    """스케줄링 관리자"""
    
    def __init__(self, config: dict):
        self.config = config
        self.scheduler = BlockingScheduler()
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/scheduler.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def start(self):
        """스케줄러 시작"""
        scheduler_config = self.config.get('scheduler', {})
        
        if not scheduler_config.get('enabled', False):
            self.logger.info("스케줄링 비활성화됨")
            return
        
        # 실행 시간 파싱
        daily_time = scheduler_config.get('daily_time', '00:00')
        hour, minute = map(int, daily_time.split(':'))
        
        timezone = scheduler_config.get('timezone', 'Asia/Seoul')
        
        # 스케줄 추가
        self.scheduler.add_job(
            self._run_collection,
            CronTrigger(hour=hour, minute=minute, timezone=timezone),
            id='daily_collection',
            name='Daily Background Tasks Collection'
        )
        
        self.logger.info(f"스케줄러 시작: 매일 {daily_time} ({timezone})")
        
        try:
            self.scheduler.start()
        except KeyboardInterrupt:
            self.logger.info("스케줄러 종료")
            self.scheduler.shutdown()
    
    def _run_collection(self):
        """수집 작업 실행"""
        self.logger.info("스케줄된 데이터 수집 시작")
        
        # 스케줄러는 환경 변수에서만 자격증명을 가져옴 (보안)
        username = os.getenv('SONARQUBE_USERNAME')
        password = os.getenv('SONARQUBE_PASSWORD')
        
        if not username or not password:
            self.logger.error("스케줄러 실행을 위해 환경 변수 SONARQUBE_USERNAME과 SONARQUBE_PASSWORD가 필요합니다.")
            self.logger.error("환경 변수를 설정한 후 스케줄러를 다시 시작하세요.")
            return
        
        try:
            # 스케줄러 실행 시에는 sys.argv를 조작하여 --no-prompt 옵션 추가
            import sys
            original_argv = sys.argv.copy()
            try:
                # --no-prompt 옵션 추가 (환경 변수만 사용)
                if '--no-prompt' not in sys.argv:
                    sys.argv.append('--no-prompt')
                asyncio.run(collect_main())
            finally:
                # sys.argv 복원
                sys.argv = original_argv
        except Exception as e:
            self.logger.error(f"스케줄된 수집 작업 실패: {str(e)}")
    
    def add_custom_schedule(self, date: str):
        """특정 날짜에 수집 스케줄 추가"""
        target_date = datetime.strptime(date, "%Y-%m-%d")
        
        self.scheduler.add_job(
            self._run_collection,
            'date',
            run_date=target_date.replace(hour=0, minute=0),
            id=f'custom_{date}'
        )
        
        self.logger.info(f"커스텀 스케줄 추가: {date}")
