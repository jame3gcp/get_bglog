"""
테스트 실행 스크립트
실제 SonarQube 페이지에서 테스트 실행
"""

import asyncio
import logging
from pathlib import Path
import yaml
from src.scraper import SonarQubeScraper

# 로그 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/test.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

async def test():
    """테스트 실행"""
    
    # 설정 로드
    with open('config/config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 디렉토리 생성
    Path('logs').mkdir(exist_ok=True)
    Path('data').mkdir(exist_ok=True)
    
    # headless를 False로 설정하여 디버깅 가능하게
    config['scraper']['headless'] = False
    
    # 스크래퍼 생성
    scraper = SonarQubeScraper(config)
    
    try:
        print("\n" + "="*80)
        print("SonarQube Background Tasks Collector 테스트")
        print("="*80 + "\n")
        
        # 오늘 날짜로 테스트 실행
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        
        print(f"테스트 날짜: {today}")
        print("브라우저가 열립니다. 수동으로 로그인 후 계속 진행하세요.\n")
        
        await scraper.collect_data(today, today)
        
        print("\n" + "="*80)
        print("테스트 완료!")
        print("="*80)
        
    except Exception as e:
        logging.error(f"테스트 중 오류 발생: {str(e)}")
        raise

if __name__ == '__main__':
    asyncio.run(test())
