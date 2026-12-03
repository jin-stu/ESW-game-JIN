import os
from PIL import ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE_DIR, "assets", "fonts", "D2Coding.ttc")

FONT_SMALL  = ImageFont.truetype(FONT_PATH, 12, index=0)   # Regular
FONT_NORMAL = ImageFont.truetype(FONT_PATH, 14, index=0)   # Regular
FONT_BOLD   = ImageFont.truetype(FONT_PATH, 14, index=1)   # Bold (강조, 선택된 버튼)
FONT_LARGE  = ImageFont.truetype(FONT_PATH, 24, index=1)   # Bold (타이틀 제목)

FPS = 20
FRAME_TIME = 1 / FPS
SCREEN = 240
TILE = 16
SPEED = 5                   # 플레이어 이동 속도
CHASER_SPEED = 5            # 술래 이동 속도 (플레이어와 같음)
SEARCH_MIN, SEARCH_MAX = 10, 20   # 숨은 플레이어를 찾아다니는 시간 (초, 이 사이에서 무작위)
PICKUP_TIME = 3             # 술래가 떨어진 소지품을 줍는 데 걸리는 시간 (초)
TRAP_MAX = 3                # 한 방에 놓일 수 있는 올가미 수
TRAP_LENGTH = 4             # 올가미를 풀 때 눌러야 하는 키 개수
TRAP_KEYS = ["up", "down", "left", "right", "A", "B"]   # 올가미 풀기에 나오는 키
LOCK_LENGTH = 4             # 잠긴 문을 열 때 눌러야 하는 키 개수
LOCK_KEYS = ["A", "B"]      # 잠긴 문 열기에 나오는 키
SMELL_MIN, SMELL_MAX = 30, 60   # 항내가 퍼지는 간격 (초, 이 사이에서 무작위)
SMELL_TIME = 5              # 항내가 남아 있는 시간 (초): 이동이 상하좌우 반대로
DASH_LOOK = 5               # 쫓는 중 플레이어를 이만큼 계속 보면 질주 (초)
DASH_READY = 0.5            # 질주 전에 멈춰서 예고하는 시간 (초)
DASH_SPEED = 12             # 질주 속도 (한 프레임에 움직이는 픽셀, 16보다 작아야 칸을 건너뛰지 않음)
DASH_REST = 1               # 질주가 끝난 뒤 숨 고르는 시간 (초)

# 밤 화면 / 손전등
NIGHT = (0.10, 0.11, 0.20)  # 밤에는 R, G, B를 이만큼 곱함 (파란빛이 조금 남게)
LIGHT_RADIUS = 64           # 항붕이 주변 손전등 빛의 반지름 (px)

# 탈출: 복도 맨 위 잠긴 유리문에서 암호를 맞게 누르면 탈출 엔딩
ESCAPE_ROOM = "hallway"
ESCAPE_DOOR = [(10, 1), (11, 1), (10, 2), (11, 2)]   # 유리문 칸
ESCAPE_DOT = (11 * TILE, 2 * TILE)                   # 유리문 가운데에 노란 점 (맵 픽셀 좌표)
CODE_LENGTH = 3             # 암호 키 개수 (힌트 장소 수와 같아야 함)
CODE_KEYS = ["up", "down", "left", "right", "A", "B"]  # 암호에 나오는 키
# 힌트 장소: 이름 -> (방, 물건 칸들, 흰 점을 그릴 칸, 힌트를 봤을 때 문구)
# 플레이어가 바라보는 앞 2칸 안에 물건 칸이 있으면 A로 볼 수 있음
HINTS = {
    "computer": ("computerroom", [(7, 11), (8, 11), (9, 11)], (8, 11), "모니터에 남은 메모"),
    "board":    ("classroomA", [(12, 1), (13, 1), (14, 1), (15, 1)], (13, 1), "칠판 구석의 희미한 글씨"),
    "mirror":   ("toilet", [(1, 2), (2, 2), (3, 2)], (2, 1), "김 서린 거울의 글씨"),
}

# 난이도: 버틴 시간(time초)이 지나면 그 줄의 값으로 바뀜
#   enter   : 플레이어가 방을 옮긴 뒤 술래가 따라 들어오기까지 (초)
#   reenter : 술래가 포기하고 나간 뒤 다시 들어오기까지 (초)
#   trap    : 술래가 올가미를 놓는 간격 (초)
#   lock    : 술래가 문을 지나갈 때 잠글 확률 (감금)
#   ambush  : 숨으려 할 때 술래가 먼저 숨어 있을 확률 (매복)
DIFFICULTY = [
    {"time": 0,   "enter": 7, "reenter": 10, "trap": 15, "lock": 0.3, "ambush": 0.10},
    {"time": 60,  "enter": 5, "reenter": 8,  "trap": 10, "lock": 0.4, "ambush": 0.15},
    {"time": 120, "enter": 4, "reenter": 6,  "trap": 7,  "lock": 0.5, "ambush": 0.20},
]

# 술래잡기 시작 위치: 방 이름, (칸 x, 칸 y)
START_ROOM = "classroom1"
PLAYER_START = (13, 13)     # 교실 가운데 아래쪽
CHASER_START = (24, 4)      # 교실 앞쪽 오른편 (플레이어와 떨어진 곳)

# 지나갈 수 없는 칸 / 숨을 수 있는 칸
BLOCKED = {"X", "U", "L", "W", "B", "T", "D", "C", "K", "I", "G", "S", "s", "M", "P", "H"}
HIDE_SPOTS = {"T", "H"}

# 방 이름 : (맵 파일 이름, 타일 묶음)
# 기본교실은 같은 맵 파일을 쓰는 방이 2개
ROOMS = {
    "hallway":      ("hallway", "hallway"),
    "classroom1":   ("classroom", "classroom"),      # 복도 오른쪽 위
    "classroom2":   ("classroom", "classroom"),      # 복도 오른쪽 아래
    "classroomA":   ("classroomA", "classroom"),     # 복도 왼쪽 아래
    "computerroom": ("computerroom", "computerroom"),  # 복도 왼쪽 위
    "toilet":       ("toilet", "toilet"),
}

# (지금 방, 통로 칸 x, y) : (다음 방, 도착 칸 x, y)
# 도착 칸은 반드시 통로(E) 바로 안쪽 바닥
EXITS = {
    # 복도 오른쪽 (x=14) -> 기본교실1, 기본교실2, 화장실
    ("hallway", 14, 4):   ("classroom1", 1, 3),      # 기본교실1 앞문
    ("hallway", 14, 5):   ("classroom1", 1, 4),
    ("hallway", 14, 10):  ("classroom1", 1, 17),     # 기본교실1 뒷문
    ("hallway", 14, 11):  ("classroom1", 1, 18),
    ("hallway", 14, 22):  ("classroom2", 1, 3),      # 기본교실2 앞문
    ("hallway", 14, 23):  ("classroom2", 1, 4),
    ("hallway", 14, 34):  ("classroom2", 1, 17),     # 기본교실2 뒷문
    ("hallway", 14, 35):  ("classroom2", 1, 18),
    ("hallway", 14, 37):  ("toilet", 1, 3),          # 화장실
    ("hallway", 14, 38):  ("toilet", 1, 4),
    # 복도 왼쪽 (x=7) -> 컴퓨터실, 교실A
    ("hallway", 7, 4):    ("computerroom", 11, 3),   # 컴퓨터실 윗문
    ("hallway", 7, 5):    ("computerroom", 11, 4),
    ("hallway", 7, 10):   ("computerroom", 11, 13),  # 컴퓨터실 아랫문
    ("hallway", 7, 11):   ("computerroom", 11, 14),
    ("hallway", 7, 22):   ("classroomA", 26, 3),     # 교실A 윗문
    ("hallway", 7, 23):   ("classroomA", 26, 4),
    ("hallway", 7, 34):   ("classroomA", 26, 17),    # 교실A 아랫문
    ("hallway", 7, 35):   ("classroomA", 26, 18),

    # 각 방 -> 복도
    ("classroom1", 0, 3):    ("hallway", 13, 4),
    ("classroom1", 0, 4):    ("hallway", 13, 5),
    ("classroom1", 0, 17):   ("hallway", 13, 10),
    ("classroom1", 0, 18):   ("hallway", 13, 11),
    ("classroom2", 0, 3):    ("hallway", 13, 22),
    ("classroom2", 0, 4):    ("hallway", 13, 23),
    ("classroom2", 0, 17):   ("hallway", 13, 34),
    ("classroom2", 0, 18):   ("hallway", 13, 35),
    ("toilet", 0, 3):        ("hallway", 13, 37),
    ("toilet", 0, 4):        ("hallway", 13, 38),
    ("computerroom", 12, 3):  ("hallway", 8, 4),
    ("computerroom", 12, 4):  ("hallway", 8, 5),
    ("computerroom", 12, 13): ("hallway", 8, 10),
    ("computerroom", 12, 14): ("hallway", 8, 11),
    ("classroomA", 27, 3):   ("hallway", 8, 22),
    ("classroomA", 27, 4):   ("hallway", 8, 23),
    ("classroomA", 27, 17):  ("hallway", 8, 34),
    ("classroomA", 27, 18):  ("hallway", 8, 35),
}