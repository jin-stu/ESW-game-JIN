import json
import os
from config import BASE_DIR

RECORD_PATH = f"{BASE_DIR}/data/record.json"


class Record:
    # 최고 기록(버틴 시간, 초)을 파일에 저장하고 불러옴
    def __init__(self):
        self.best = self.load()

    def load(self):
        if not os.path.exists(RECORD_PATH):     # 처음 실행: 기록 없음
            return None
        try:
            with open(RECORD_PATH, encoding="utf-8") as f:
                return json.load(f)["best"]
        except (ValueError, KeyError, OSError):  # 파일이 깨졌으면 기록 없음으로 시작
            return None

    def update(self, seconds):
        # 최고 기록을 넘었으면 저장하고 True
        if self.best is not None and seconds <= self.best:
            return False
        self.best = seconds
        with open(RECORD_PATH, "w", encoding="utf-8") as f:
            json.dump({"best": seconds}, f)
        return True
