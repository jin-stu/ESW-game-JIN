import json
import random
from PIL import Image, ImageDraw
from config import BASE_DIR, SCREEN, FPS, FONT_NORMAL, FONT_BOLD, FONT_SMALL

BOX_TOP = 168                 # 대화창 위쪽 y
TEXT_WIDTH = 218              # 대화창 한 줄에 들어가는 글자 폭 (px)
LINES_PER_PAGE = 3            # 한 페이지에 보이는 줄 수
TEXT_SPEED = 2                # 한 프레임에 새로 나타나는 글자 수
CHOICE_BOX_TOP = 146          # 선택지일 때 대화창 위쪽 y (얼굴을 가리지 않게 아래쪽에 모음)
CHOICE_GAP = 20               # 선택지 사이 간격


def face_name(love):
    # 호감도 구간별 표정 (그림 파일 이름 areum_○○.png)
    if love >= 100:
        return "yandere"
    if love >= 70:
        return "obsess"
    if love >= 20:
        return "normal"
    return "cold"


class Dialogue:
    def __init__(self, joystick):
        self.joystick = joystick
        with open(f"{BASE_DIR}/data/dialogue.json", encoding="utf-8") as f:
            data = json.load(f)
        self.love = data["start"]           # 호감도 (0 ~ 100)
        # 장면 목록에서 count개를 무작위로 뽑음: 순서도 섞이고, 한 판 안에서 같은 장면은 다시 안 나옴
        count = min(data.get("count", len(data["scenes"])), len(data["scenes"]))
        self.scenes = random.sample(data["scenes"], count)
        self.max_lines = data.get("max_lines", [])     # 호감도 100이 됐을 때 대사 (술래잡기 직전)
        self.zero_lines = data.get("zero_lines", [])   # 호감도 0이 됐을 때 대사 (「연애재판」 직전)

        self.cg = {}                        # 표정별 그림
        for name in ["cold", "normal", "obsess", "yandere"]:
            self.cg[name] = Image.open(f"{BASE_DIR}/assets/cg/areum_{name}.png").convert("RGBA")
        self.box = self.make_box(BOX_TOP)               # 대화창 (반투명이라 미리 만들어 둠)
        self.choice_box = self.make_box(CHOICE_BOX_TOP) # 선택지용 큰 대화창
        self.frames = 0                     # ▼ 깜빡임용
        self.change_text = ""               # 호감도 변화 표시 ("+10" 등)
        self.change_frames = 0              # 호감도 변화 표시가 남은 프레임

        # part: 지금 보여 주는 부분
        #   intro : 맨 처음 한 번 나오는 도입 대사 (선택지 없음)
        #   lines : 장면 대사
        #   choice: 질문과 선택지
        #   reply : 고른 선택지에 대한 반응 대사
        #   max   : 호감도 100 대사 -> 끝나면 "chase"
        #   zero  : 호감도 0 대사   -> 끝나면 "zero"
        self.scene_index = -1               # 아직 첫 장면 시작 전
        intro = data.get("intro", [])
        if len(intro) > 0:
            self.part = "intro"
            self.start_lines(intro)
        else:
            self.next_scene()

    def make_box(self, top):
        box = Image.new("RGBA", (SCREEN, SCREEN))
        draw = ImageDraw.Draw(box)
        draw.rounded_rectangle((4, top, SCREEN - 5, SCREEN - 5), 6, fill=(16, 12, 28, 215), outline=(200, 190, 230, 255))
        return box

    # ---------------- 장면 진행 ----------------
    def start_scene(self):
        self.part = "lines"
        self.start_lines(self.scenes[self.scene_index]["lines"])

    def start_lines(self, lines):
        # 대사 묶음(장면의 lines 또는 선택지 반응 reply)을 처음부터 보여 주기
        self.lines = lines
        self.line_index = 0
        self.show_line()

    def show_line(self):
        line = self.lines[self.line_index]
        self.show_text(line["who"], line["text"])

    def show_text(self, who, text):
        self.who = who
        self.pages = self.make_pages(text)
        self.page_index = 0
        self.shown = 0                      # 지금 페이지에서 보이는 글자 수 (한 글자씩 나타남)

    def start_choice(self):
        scene = self.scenes[self.scene_index]
        self.part = "choice"
        self.choices = scene["choices"]
        self.cursor = 0
        self.show_text("", scene.get("question", ""))

    def choose(self):
        # 고른 선택지의 호감도 변화를 적용하고 반응 대사로
        choice = self.choices[self.cursor]
        self.love = max(0, min(100, self.love + choice["love"]))   # 0 ~ 100 안으로
        if choice["love"] > 0:
            self.change_text = f"+{choice['love']}"
        else:
            self.change_text = str(choice["love"])
        self.change_frames = FPS                                  # 1초 동안 표시

        reply = choice.get("reply", [])
        if len(reply) > 0:
            self.part = "reply"
            self.start_lines(reply)
            return None
        return self.after_reply()

    def after_reply(self):
        # 반응 대사까지 끝난 뒤: 호감도가 끝(0 또는 100)에 닿았는지 확인
        if self.love >= 100:
            return self.start_special("max", self.max_lines, "chase")
        if self.love <= 0:
            return self.start_special("zero", self.zero_lines, "zero")
        return self.next_scene()

    def start_special(self, part, lines, result):
        # 호감도 100/0 특별 대사. 대사가 없으면 바로 결과를 돌려줌
        if len(lines) == 0:
            return result
        self.part = part
        self.start_lines(lines)
        return None

    def next_scene(self):
        self.scene_index += 1
        if self.scene_index >= len(self.scenes):
            return "dream"                  # 대화가 다 끝났는데 0도 100도 아님 -> 「JANE DOE」
        self.start_scene()
        return None

    # ---------------- 줄바꿈 ----------------
    def wrap(self, text):
        # 대화창 폭을 넘지 않게 띄어쓰기(어절) 단위로 줄 나누기
        rows = []
        row = ""
        for word in text.split(" "):
            if row == "":
                test = word
            else:
                test = row + " " + word
            if FONT_NORMAL.getlength(test) <= TEXT_WIDTH:
                row = test
                continue
            if row != "":
                rows.append(row)
            row = word
            # 단어 하나가 한 줄보다 길면 글자 단위로 자름
            while FONT_NORMAL.getlength(row) > TEXT_WIDTH:
                cut = len(row)
                while FONT_NORMAL.getlength(row[:cut]) > TEXT_WIDTH:
                    cut -= 1
                rows.append(row[:cut])
                row = row[cut:]
        if row != "":
            rows.append(row)
        return rows

    def make_pages(self, text):
        # 줄들을 LINES_PER_PAGE줄씩 묶어 페이지로
        rows = self.wrap(text)
        if len(rows) == 0:                  # 빈 대사("")도 빈 페이지 하나로 보여 줌
            rows = [""]
        pages = []
        for i in range(0, len(rows), LINES_PER_PAGE):
            pages.append(rows[i:i + LINES_PER_PAGE])
        return pages

    def page_length(self):
        return len("".join(self.pages[self.page_index]))

    # ---------------- 매 프레임 ----------------
    def update(self):
        # 반환: "chase"(호감도 100) / "zero"(호감도 0) / "dream"(대화 끝) / None(계속)
        self.frames += 1
        if self.change_frames > 0:
            self.change_frames -= 1
        if self.shown < self.page_length():
            self.shown += TEXT_SPEED

        if self.part == "choice":
            # 위/아래로 고르고 A로 확정
            if self.joystick.pressed["up"]:
                self.cursor = (self.cursor - 1) % len(self.choices)
            if self.joystick.pressed["down"]:
                self.cursor = (self.cursor + 1) % len(self.choices)
            if self.joystick.pressed["A"]:
                return self.choose()
            return None

        if self.joystick.pressed["A"]:
            if self.shown < self.page_length():
                self.shown = self.page_length()     # 나오는 중이면 한 번에 다 보여 주기
            else:
                return self.next()
        return None

    def next(self):
        # 다음 페이지 -> 다음 대사 -> (선택지 또는 다음 장면) 순서로 넘어감
        if self.page_index + 1 < len(self.pages):
            self.page_index += 1
            self.shown = 0
            return None
        if self.line_index + 1 < len(self.lines):
            self.line_index += 1
            self.show_line()
            return None
        # 대사 묶음이 끝남
        if self.part == "lines" and "choices" in self.scenes[self.scene_index]:
            self.start_choice()
            return None
        if self.part == "reply":
            return self.after_reply()
        if self.part == "max":
            return "chase"
        if self.part == "zero":
            return "zero"
        return self.next_scene()

    # ---------------- 그리기 ----------------
    def draw(self):
        image = self.cg[face_name(self.love)].copy()
        if self.part == "choice":
            top = CHOICE_BOX_TOP            # 질문 + 선택지 3개가 들어가는 큰 창
            image.alpha_composite(self.choice_box)
        else:
            top = BOX_TOP
            image.alpha_composite(self.box)
        draw = ImageDraw.Draw(image)

        # 왼쪽 위 호감도 (+ 방금 바뀐 값)
        draw.rounded_rectangle((4, 4, 78, 22), 4, fill=(16, 12, 28))
        draw.text((10, 13), f"♥ {self.love}%", font=FONT_BOLD, fill=(255, 120, 150), anchor="lm")
        if self.change_frames > 0:
            if self.change_text.startswith("+"):
                color = (255, 150, 180)
            else:
                color = (140, 170, 255)
            draw.rounded_rectangle((82, 4, 118, 22), 4, fill=(16, 12, 28))
            draw.text((88, 13), self.change_text, font=FONT_BOLD, fill=color, anchor="lm")

        # 이름표 (내레이션이면 없음)
        if self.who != "":
            w = int(FONT_BOLD.getlength(self.who)) + 14
            draw.rounded_rectangle((10, top - 18, 10 + w, top + 2), 4, fill=(60, 40, 90), outline=(200, 190, 230))
            draw.text((17, top - 16), self.who, font=FONT_BOLD, fill=(255, 255, 255))

        # 대사 (선택지일 때는 질문): 앞에서부터 shown 글자만큼만
        if self.part == "choice":
            color = (255, 220, 140)
        elif self.who != "":
            color = (255, 255, 255)
        else:
            color = (190, 200, 230)
        left = self.shown
        for i, row in enumerate(self.pages[self.page_index]):
            draw.text((12, top + 8 + i * 19), row[:max(0, left)], font=FONT_NORMAL, fill=color)
            left -= len(row)

        if self.part == "choice":
            self.draw_choices(draw)
        elif self.shown >= self.page_length() and self.frames // 10 % 2 == 0:
            draw.text((SCREEN - 18, SCREEN - 20), "▼", font=FONT_SMALL, fill=(200, 190, 230))   # 다 나왔으면 깜빡임
        return image

    def draw_choices(self, draw):
        # 질문(첫 줄) 아래에 선택지 3개를 대화창 안에 세로로
        for i, choice in enumerate(self.choices):
            top = CHOICE_BOX_TOP + 28 + i * CHOICE_GAP
            if i == self.cursor:
                draw.rounded_rectangle((10, top, SCREEN - 11, top + 18), 4, fill=(60, 40, 90), outline=(255, 210, 90))
                draw.text((18, top + 9), "▶ " + choice["text"], font=FONT_BOLD, fill=(255, 230, 160), anchor="lm")
            else:
                draw.text((18, top + 9), "  " + choice["text"], font=FONT_NORMAL, fill=(220, 220, 235), anchor="lm")
