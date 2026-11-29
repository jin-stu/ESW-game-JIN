import json
from PIL import Image, ImageDraw
from config import BASE_DIR, SCREEN, FONT_NORMAL, FONT_BOLD, FONT_SMALL

BOX_TOP = 168                 # 대화창 위쪽 y
TEXT_WIDTH = 218              # 대화창 한 줄에 들어가는 글자 폭 (px)
LINES_PER_PAGE = 3            # 한 페이지에 보이는 줄 수
TEXT_SPEED = 2                # 한 프레임에 새로 나타나는 글자 수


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
        self.scenes = data["scenes"]

        self.cg = {}                        # 표정별 그림
        for name in ["cold", "normal", "obsess", "yandere"]:
            self.cg[name] = Image.open(f"{BASE_DIR}/assets/cg/areum_{name}.png").convert("RGBA")
        self.box = self.make_box()          # 대화창 (반투명이라 미리 한 장 만들어 둠)
        self.frames = 0                     # ▼ 깜빡임용

        self.scene_index = 0
        self.start_lines(self.scenes[0]["lines"])

    def make_box(self):
        box = Image.new("RGBA", (SCREEN, SCREEN))
        draw = ImageDraw.Draw(box)
        draw.rounded_rectangle((4, BOX_TOP, SCREEN - 5, SCREEN - 5), 6, fill=(16, 12, 28, 215), outline=(200, 190, 230, 255))
        return box

    # ---------------- 대사 진행 ----------------
    def start_lines(self, lines):
        # 대사 묶음(장면의 lines 또는 선택지 반응 reply)을 처음부터 보여 주기
        self.lines = lines
        self.line_index = 0
        self.show_line()

    def show_line(self):
        line = self.lines[self.line_index]
        self.who = line["who"]
        self.pages = self.make_pages(line["text"])
        self.page_index = 0
        self.shown = 0                      # 지금 페이지에서 보이는 글자 수 (한 글자씩 나타남)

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

    def update(self):
        # 반환: 대화가 모두 끝나면 "end", 아니면 None
        self.frames += 1
        if self.shown < self.page_length():
            self.shown += TEXT_SPEED

        if self.joystick.pressed["A"]:
            if self.shown < self.page_length():
                self.shown = self.page_length()     # 나오는 중이면 한 번에 다 보여 주기
            else:
                return self.next()
        return None

    def next(self):
        # 다음 페이지 -> 다음 대사 -> 다음 장면 순서로 넘어감
        if self.page_index + 1 < len(self.pages):
            self.page_index += 1
            self.shown = 0
            return None
        if self.line_index + 1 < len(self.lines):
            self.line_index += 1
            self.show_line()
            return None
        # 대사 묶음이 끝남 (2단계에서 여기에 선택지가 들어감)
        self.scene_index += 1
        if self.scene_index >= len(self.scenes):
            return "end"
        self.start_lines(self.scenes[self.scene_index]["lines"])
        return None

    # ---------------- 그리기 ----------------
    def draw(self):
        image = self.cg[face_name(self.love)].copy()
        image.alpha_composite(self.box)
        draw = ImageDraw.Draw(image)

        # 왼쪽 위 호감도
        draw.rounded_rectangle((4, 4, 78, 22), 4, fill=(16, 12, 28))
        draw.text((10, 13), f"♥ {self.love}%", font=FONT_BOLD, fill=(255, 120, 150), anchor="lm")

        # 이름표 (내레이션이면 없음)
        if self.who != "":
            w = int(FONT_BOLD.getlength(self.who)) + 14
            draw.rounded_rectangle((10, BOX_TOP - 18, 10 + w, BOX_TOP + 2), 4, fill=(60, 40, 90), outline=(200, 190, 230))
            draw.text((17, BOX_TOP - 16), self.who, font=FONT_BOLD, fill=(255, 255, 255))

        # 대사: 앞에서부터 shown 글자만큼만
        color = (255, 255, 255) if self.who != "" else (190, 200, 230)
        left = self.shown
        for i, row in enumerate(self.pages[self.page_index]):
            draw.text((12, BOX_TOP + 8 + i * 19), row[:max(0, left)], font=FONT_NORMAL, fill=color)
            left -= len(row)

        # 다 나왔으면 오른쪽 아래 ▼ 깜빡임
        if self.shown >= self.page_length() and self.frames // 10 % 2 == 0:
            draw.text((SCREEN - 18, SCREEN - 20), "▼", font=FONT_SMALL, fill=(200, 190, 230))
        return image
