from PIL import Image, ImageDraw
from config import BASE_DIR, SCREEN, FPS, FONT_LARGE, FONT_NORMAL, FONT_SMALL

# 엔딩 종류 -> (제목, 설명, 제목 색, 아름이 그림). 탈출 엔딩 등은 여기에 한 줄씩 추가
ENDINGS = {
    "caught": ("오늘은 이제 안녕", "아름이에게 잡혔다", (230, 60, 90), "character_areum_yandere.png"),
    "ambush": ("오늘은 이제 안녕", "아름이가 먼저 숨어 있었다", (230, 60, 90), "character_areum_yandere.png"),
    "zero":   ("연애재판", "아름이의 마음은 완전히 식었다", (140, 170, 255), "character_areum.png"),
    "dream":  ("JANE DOE", "눈을 뜨니, 모든 것이 꿈이었다", (220, 220, 240), "character_areum.png"),
}

FADE_FRAMES = FPS                     # 글자가 서서히 나타나는 시간 (1초)
LOCK_FRAMES = FPS                     # 엔딩이 뜬 직후 버튼을 막는 시간 (실수로 넘기기 방지)


class Ending:
    def __init__(self, joystick, kind, seconds=None, new_best=False):
        # seconds: 술래잡기에서 버틴 시간 (대화 중에 끝난 엔딩이면 None)
        self.joystick = joystick
        self.title, self.message, self.color, sprite = ENDINGS[kind]
        self.seconds = seconds
        self.new_best = new_best            # 최고 기록을 새로 세웠는지
        self.frames = 0

        # 아름이 정면 그림을 4배로 (64x96)
        sheet = Image.open(f"{BASE_DIR}/assets/sprites/{sprite}").convert("RGBA")
        self.areum = sheet.crop((16, 0, 32, 24)).resize((64, 96), Image.NEAREST)

    def update(self):
        self.frames += 1
        if self.frames > LOCK_FRAMES and self.joystick.pressed["A"]:
            return "title"
        return None

    def fade(self, color):
        # 처음 1초 동안 검은색에서 color로 서서히 밝아짐
        rate = min(1, self.frames / FADE_FRAMES)
        return (int(color[0] * rate), int(color[1] * rate), int(color[2] * rate))

    def draw(self):
        image = Image.new("RGBA", (SCREEN, SCREEN), (10, 0, 6, 255))
        image.alpha_composite(self.areum, (88, 14))
        draw = ImageDraw.Draw(image)

        draw.text((120, 132), self.title, font=FONT_LARGE, fill=self.fade(self.color), anchor="mm")
        draw.text((120, 158), self.message, font=FONT_NORMAL, fill=self.fade((200, 180, 190)), anchor="mm")
        if self.seconds is not None:        # 술래잡기 엔딩만 버틴 시간 표시
            s = self.seconds
            draw.text((120, 186), f"버틴 시간  {s // 60:02d}:{s % 60:02d}", font=FONT_NORMAL, fill=self.fade((230, 230, 240)), anchor="mm")
        if self.new_best:
            draw.text((120, 205), "최고 기록!", font=FONT_SMALL, fill=self.fade((255, 210, 90)), anchor="mm")
        if self.frames > LOCK_FRAMES:
            draw.text((120, 228), "A: 타이틀로", font=FONT_SMALL, fill=(150, 150, 170), anchor="mm")
        return image
