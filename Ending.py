import os
from PIL import Image, ImageDraw
from config import BASE_DIR, SCREEN, FPS, FONT_LARGE, FONT_NORMAL, FONT_SMALL

# 엔딩 종류 -> (제목, 설명, 제목 색, 엔딩 CG 파일). 새 엔딩은 여기에 한 줄씩 추가
ENDINGS = {
    "caught": ("오늘은 이제 안녕", "아름이에게 잡혔다", (230, 60, 90), "ending_caught.png"),
    "ambush": ("오늘은 이제 안녕", "아름이가 먼저 숨어 있었다", (230, 60, 90), "ending_caught.png"),
    "found":  ("오늘은 이제 안녕", "숨은 곳을 들켰다", (230, 60, 90), "ending_caught.png"),
    "escape": ("굿바이 선언", "새벽, 학교를 빠져나왔다", (140, 220, 180), "ending_escape.png"),
    "zero":   ("연애재판", "아름이의 마음은 완전히 식었다", (140, 170, 255), "ending_zero.png"),
    "dream":  ("JANE DOE", "눈을 뜨니, 모든 것이 꿈이었다", (220, 220, 240), "ending_dream.png"),
}

FADE_FRAMES = FPS                     # 그림과 글자가 서서히 나타나는 시간 (1초)
LOCK_FRAMES = FPS                     # 엔딩이 뜬 직후 버튼을 막는 시간 (실수로 넘기기 방지)
SHADE_TOP = 112                       # 글자 뒤 어두운 띠가 시작되는 y (위쪽 절반은 그림)
SHADE_HEIGHT = 36                     # 띠가 투명 -> 어둡게 바뀌는 구간 높이


def make_shade():
    # 아래로 갈수록 어두워지는 띠: 그림 위에 글자를 올려도 잘 읽히게
    shade = Image.new("RGBA", (SCREEN, SCREEN), (0, 0, 0, 0))
    draw = ImageDraw.Draw(shade)
    for y in range(SHADE_TOP, SCREEN):
        alpha = min(210, (y - SHADE_TOP) * 210 // SHADE_HEIGHT)
        draw.line((0, y, SCREEN, y), fill=(8, 4, 10, alpha))
    return shade


class Ending:
    def __init__(self, joystick, kind, seconds=None, new_best=False):
        # seconds: 술래잡기에서 버틴 시간 (대화 중에 끝난 엔딩이면 None)
        self.joystick = joystick
        self.title, self.message, self.color, cg_file = ENDINGS[kind]
        self.seconds = seconds
        self.new_best = new_best            # 최고 기록을 새로 세웠는지
        self.frames = 0

        # 배경 = 엔딩 CG + 어두운 띠 (매 프레임 같으니 미리 한 장 만들어 둠)
        path = f"{BASE_DIR}/assets/cg/{cg_file}"
        if os.path.exists(path):
            self.background = Image.open(path).convert("RGBA")
        else:                               # CG가 아직 없으면 검은 배경
            self.background = Image.new("RGBA", (SCREEN, SCREEN), (8, 6, 12, 255))
        self.background.alpha_composite(make_shade())
        self.black = Image.new("RGBA", (SCREEN, SCREEN), (0, 0, 0, 255))

    def update(self):
        self.frames += 1
        if self.frames > LOCK_FRAMES and self.joystick.pressed["A"]:
            return "title"
        return None

    def rate(self):
        # 0 -> 1: 처음 1초 동안 커짐
        return min(1, self.frames / FADE_FRAMES)

    def fade(self, color):
        # 검은색에서 color로 서서히 밝아짐
        r = self.rate()
        return (int(color[0] * r), int(color[1] * r), int(color[2] * r))

    def draw(self):
        if self.rate() < 1:
            image = Image.blend(self.black, self.background, self.rate())   # 그림이 검은 화면에서 떠오름
        else:
            image = self.background.copy()
        draw = ImageDraw.Draw(image)

        draw.text((120, 150), self.title, font=FONT_LARGE, fill=self.fade(self.color), anchor="mm")
        draw.text((120, 174), self.message, font=FONT_NORMAL, fill=self.fade((220, 200, 210)), anchor="mm")
        if self.seconds is not None:        # 술래잡기 엔딩만 버틴 시간 표시
            s = self.seconds
            draw.text((120, 196), f"버틴 시간  {s // 60:02d}:{s % 60:02d}", font=FONT_NORMAL, fill=self.fade((235, 235, 245)), anchor="mm")
        if self.new_best:
            draw.text((120, 213), "최고 기록!", font=FONT_SMALL, fill=self.fade((255, 210, 90)), anchor="mm")
        if self.frames > LOCK_FRAMES:
            draw.text((120, 230), "A: 타이틀로", font=FONT_SMALL, fill=(170, 170, 190), anchor="mm")
        return image
