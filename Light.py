from PIL import Image, ImageDraw, ImageFilter
from config import SCREEN, NIGHT, LIGHT_RADIUS

SIZE = SCREEN * 2             # 빛 마스크 크기: 플레이어가 화면 어디에 있어도 화면 전체를 덮도록 2배
STEPS = 6                     # 빛을 몇 겹으로 그릴지 (가운데일수록 밝게)


class Light:
    # 밤 화면 + 항붕이 주변을 둥글게 밝히는 손전등
    def __init__(self):
        # 밤: 채널별로 곱하는 표 (point()에 넘기면 한 번에 바뀜). A(투명도)는 그대로
        r, g, b = NIGHT
        self.night_table = ([int(v * r) for v in range(256)] +
                            [int(v * g) for v in range(256)] +
                            [int(v * b) for v in range(256)] +
                            list(range(256)))
        self.mask = self.make_mask()        # 빛 모양은 미리 한 번만 만들어 둠

    def make_mask(self):
        # 흰색(255) = 밝음, 검은색(0) = 밤. 가운데가 플레이어 위치
        mask = Image.new("L", (SIZE, SIZE), 0)
        draw = ImageDraw.Draw(mask)
        c = SIZE // 2
        for i in range(STEPS):
            # 바깥 원부터 그림: 멀수록 어둡고, 가까울수록 밝게 덮어씀
            r = LIGHT_RADIUS * (STEPS - i) // STEPS
            fill = 255 * (i + 1) // STEPS
            draw.ellipse((c - r, c - r, c + r, c + r), fill=fill)
        return mask.filter(ImageFilter.GaussianBlur(6))   # 빛 가장자리를 부드럽게

    def night(self, image):
        # 화면 전체를 밤으로
        return image.point(self.night_table)

    def apply(self, image, x, y):
        # (x, y): 빛의 중심 (화면 좌표). 빛이 닿는 곳만 원래 색, 나머지는 밤
        c = SIZE // 2
        mask = self.mask.crop((c - x, c - y, c - x + SCREEN, c - y + SCREEN))
        return Image.composite(image, self.night(image), mask)
