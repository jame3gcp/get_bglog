"""
Storage Manager - 데이터 저장 및 중복 관리
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict


class StorageManager:
    """데이터 저장 및 중복 관리 담당"""
    
    def __init__(self, config: dict):
        self.config = config
        self.data_dir = Path(config['data']['save_directory'])
        self.log_dir = Path(config['data']['log_directory'])
        self.format = config['storage']['format']
        self.duplicate_check = config['storage']['duplicate_check']
        
        # 디렉토리 생성
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def save_table_data(self, data: List[Dict], date: str):
        """테이블 데이터 저장"""
        if not data:
            self.logger.warning("저장할 테이블 데이터 없음")
            return
        
        filename = self.data_dir / f"background_tasks_{date}.csv"
        
        # CSV 형식만 사용 (테이블 데이터는 CSV가 가장 적합)
        self._save_as_csv(data, filename)
        
        self.logger.info(f"테이블 데이터 저장 완료: {filename} ({len(data)}개 행)")
    
    def save_context_data(self, data: List[Dict], date: str):
        """Scanner Context 데이터 저장"""
        if not data:
            self.logger.warning("저장할 컨텍스트 데이터 없음")
            return
        
        filename = self.data_dir / f"scanner_contexts_{date}.json"
        
        self._save_as_json(data, filename)
        
        self.logger.info(f"Scanner Context 데이터 저장 완료: {filename}")
    
    def _save_as_csv(self, data: List[Dict], filename: Path):
        """CSV 형식으로 저장"""
        if not data:
            return
        
        # 기존 파일이 있고 중복 체크가 활성화된 경우
        if filename.exists() and self.duplicate_check:
            existing_ids = self._get_existing_ids(filename)
            original_count = len(data)
            data = [row for row in data if row.get('id', '') not in existing_ids]
            
            if not data:
                self.logger.info("모든 데이터가 이미 존재함 (중복 건너뜀)")
                return
            
            new_count = len(data)
            if new_count < original_count:
                self.logger.info(f"중복 제거: {original_count}개 중 {new_count}개 신규 데이터만 저장")
        
        # 헤더 추출
        headers = list(data[0].keys())
        
        # 파일이 있는 경우 append, 없는 경우 write
        file_exists = filename.exists()
        
        with open(filename, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerows(data)
        
        self.logger.info(f"CSV 파일 저장: {len(data)}개 행 추가됨")
    
    def _save_as_json(self, data: List[Dict], filename: Path):
        """JSON 형식으로 저장"""
        # 기존 데이터 로드
        existing_data = []
        if filename.exists():
            with open(filename, 'r', encoding='utf-8') as f:
                existing_data = json.load(f)
        
        # 중복 제거
        if self.duplicate_check and existing_data:
            existing_ids = {item.get('id', item.get('task_id', '')) for item in existing_data}
            data = [row for row in data if row.get('id', row.get('task_id', '')) not in existing_ids]
            
            if not data:
                self.logger.info("모든 데이터가 이미 존재함 (중복 건너뜀)")
                return
        
        # 기존 데이터에 추가
        existing_data.extend(data)
        
        # 저장
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, ensure_ascii=False, indent=2)
    
    def _save_as_text(self, data: List[Dict], filename: Path):
        """텍스트 형식으로 저장"""
        with open(filename, 'a', encoding='utf-8') as f:
            for row in data:
                f.write(f"{json.dumps(row, ensure_ascii=False)}\n")
    
    def _get_existing_ids(self, filename: Path) -> set:
        """기존 CSV 파일에서 ID 목록 추출"""
        ids = set()
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    ids.add(row.get('id', ''))
        except Exception as e:
            self.logger.warning(f"기존 ID 추출 실패: {str(e)}")
        
        return ids
