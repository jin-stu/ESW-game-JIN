import random
from PIL import ImageDraw
from config import SCREEN, TILE, FPS, FONT_SMALL, FONT_BOLD
from config import ESCAPE_ROOM, ESCAPE_DOOR, ESCAPE_DOT, CODE_LENGTH, CODE_KEYS, HINTS

SYMBOLS = {"up": "↑", "down": "↓", "left": "←", "right": "→", "A": "A", "B": "B"}
MESSAGE_TIME = 3 * FPS        # 힌트 문구가 떠 있는 시간
WRONG_TIME = FPS              # 암호가 틀렸을 때 보여 주는 시간


class Escape:
    # 탈출: 힌트 3곳에서 암호를 하나씩 알아내고, 복도 맨 위 유리문에서 암호를 입력
    def __init__(self):
        self.code = [random.choice(CODE_KEYS) for _ in range(CODE_LENGTH)]   # 이번 판 암호
        order = random.sample(range(CODE_LENGTH), CODE_LENGTH)            # 어느 힌트가 몇 번째 키인지도 매번 섞음
        self.hint_index = dict(zip(HINTS, order))                          # 예: {"computer": 2, "board": 0, "mirror": 1}
        self.found = set()                  # 이미 본 힌트 이름
        self.message = ("", "")             # 화면 아래 알림 (설명, 내용)
        self.message_frames = 0
        self.typing = False                 # 유리문 앞에서 암호 입력 중인지
        self.typed = []                     # 지금까지 누른 암호 키
        self.wrong_frames = 0               # 틀렸다는 표시가 남은 프레임
        self.frames = 0                     # 흰 점 깜빡임용

    def update(self):
        self.frames += 1
        if self.message_frames > 0:
            self.message_frames -= 1
        if self.wrong_frames > 0:
            self.wrong_frames -= 1
            if self.wrong_frames == 0:
                self.typing = False         # 틀림 표시가 끝나면 입력창 닫힘 (다시 A로 열 수 있음)

    def interact(self, room, tiles):
        # tiles: 플레이어가 바라보는 앞 칸들. 유리문이나 힌트 물건이면 True
        if room == ESCAPE_ROOM and any(t in ESCAPE_DOOR for t in tiles):
            self.typing = True
            self.typed = []
            return True
        for name, (hint_room, hint_tiles, dot, text) in HINTS.items():
            if room == hint_room and any(t in hint_tiles for t in tiles):
                i = self.hint_index[name]
                self.found.add(name)
                self.message = (text, f"암호 {i + 1}번째 :  {SYMBOLS[self.code[i]]}")
                self.message_frames = MESSAGE_TIME
                return True
        return False

    def type_key(self, joystick):
        # 입력창이 열려 있을 때 한 프레임. 암호를 다 맞혔으면 True
        if self.wrong_frames > 0:
            return False
        for key in CODE_KEYS:
            if joystick.pressed[key]:
                self.typed.append(key)
                break
        if len(self.typed) < CODE_LENGTH:
            return False
        if self.typed == self.code:
            return True
        self.wrong_frames = WRONG_TIME      # 하나라도 틀리면 처음부터 다시
        return False

    def known_hints(self):
        # 지금까지 알아낸 힌트를 "1.←  3.A" 처럼 번호 순서대로
        known = sorted(self.hint_index[name] for name in self.found)
        return "  ".join(f"{i + 1}.{SYMBOLS[self.code[i]]}" for i in known)

    # ---------------- 그리기 ----------------
    def draw_dots(self, image, room, camera_x, camera_y):
        # 힌트 자리에 점 (밤 처리 뒤에 그려서 어두워도 보임)
        #   안 본 힌트: 반짝이는 흰 점 / 본 힌트: 회색 점 / 유리문: 노란 점
        dots = []                           # (맵 x, 맵 y, 색, 반짝임 여부)
        for name, (hint_room, tiles, dot, text) in HINTS.items():
            if hint_room == room:
                x, y = dot[0] * TILE + TILE // 2, dot[1] * TILE + TILE // 2
                if name in self.found:
                    dots.append((x, y, (130, 130, 145), False))
                else:
                    dots.append((x, y, (255, 255, 255), True))
        if room == ESCAPE_ROOM:
            dots.append((ESCAPE_DOT[0], ESCAPE_DOT[1], (255, 210, 90), True))

        draw = ImageDraw.Draw(image)
        for x, y, color, blink in dots:
            x -= camera_x
            y -= camera_y
            r = 2
            if blink and self.frames // 8 % 2 == 1:
                r = 1
            draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def draw_ui(self, image):
        draw = ImageDraw.Draw(image)
        if self.typing:
            self.draw_code_box(draw)
        elif self.message_frames > 0:
            draw.rounded_rectangle((20, 194, SCREEN - 21, 234), 6, fill=(16, 12, 28), outline=(220, 220, 235))
            draw.text((120, 205), self.message[0], font=FONT_SMALL, fill=(200, 200, 215), anchor="mm")
            draw.text((120, 223), self.message[1], font=FONT_BOLD, fill=(255, 255, 255), anchor="mm")

    def draw_code_box(self, draw):
        # 유리문 암호 입력창: 제목, 칸 3개, 알아낸 힌트
        wrong = self.wrong_frames > 0
        draw.rounded_rectangle((20, 152, SCREEN - 21, 234), 6, fill=(16, 12, 28), outline=(255, 210, 90))
        if wrong:
            draw.text((120, 164), "틀렸다...", font=FONT_BOLD, fill=(255, 120, 140), anchor="mm")
        else:
            draw.text((120, 164), "유리문 암호를 입력하자", font=FONT_BOLD, fill=(255, 230, 160), anchor="mm")
        left = 120 - (CODE_LENGTH * 30 - 6) // 2
        for i in range(CODE_LENGTH):
            x = left + i * 30
            if wrong:
                fill, outline = (110, 20, 40), (255, 80, 100)
            elif i == len(self.typed):
                fill, outline = (60, 40, 90), (255, 210, 90)     # 다음에 누를 칸
            else:
                fill, outline = (30, 26, 44), (130, 120, 160)
            draw.rounded_rectangle((x, 176, x + 24, 200), 4, fill=fill, outline=outline, width=2)
            if i < len(self.typed):
                draw.text((x + 12, 188), SYMBOLS[self.typed[i]], font=FONT_BOLD, fill=(255, 255, 255), anchor="mm")
        hints = self.known_hints()
        if hints == "":
            hints = "아직 모름"
        draw.text((120, 220), "찾은 힌트  " + hints, font=FONT_SMALL, fill=(190, 200, 230), anchor="mm")
