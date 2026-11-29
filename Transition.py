from PIL import Image, ImageDraw
from config import BASE_DIR, SCREEN, FPS, FONT_LARGE

DARK_FRAMES = 2 * FPS         # 아름이 그림이 점점 어두워지는 시간
TEXT_FRAMES = 3 * FPS         # 검은 화면에 대사가 떠 있는 시간
TEXT_LINES = ["내가 영원히", "사랑해 줄게"]   # 화면 가운데 두 줄


class Transition:
    # 호감도 100 -> 술래잡기로 넘어가는 연출
    def __init__(self):
        self.cg = Image.open(f"{BASE_DIR}/assets/cg/areum_yandere.png").convert("RGBA")
        self.frames = 0

    def update(self):
        # 반환: 연출이 끝나면 "done"
        self.frames += 1
        if self.frames >= DARK_FRAMES + TEXT_FRAMES:
            return "done"
        return None

    def draw(self):
        if self.frames < DARK_FRAMES:
            # 1) 아름이 그림 위에 검은 막이 점점 진해짐
            image = self.cg.copy()
            alpha = int(255 * self.frames / DARK_FRAMES)
            image.alpha_composite(Image.new("RGBA", (SCREEN, SCREEN), (0, 0, 0, alpha)))
            return image

        # 2) 검은 화면에 붉은 글씨가 1초 동안 서서히 나타남
        rate = min(1, (self.frames - DARK_FRAMES) / FPS)
        color = (int(220 * rate), int(30 * rate), int(60 * rate))
        image = Image.new("RGBA", (SCREEN, SCREEN), (0, 0, 0, 255))
        draw = ImageDraw.Draw(image)
        draw.text((120, 104), TEXT_LINES[0], font=FONT_LARGE, fill=color, anchor="mm")
        draw.text((120, 136), TEXT_LINES[1], font=FONT_LARGE, fill=color, anchor="mm")
        return image
