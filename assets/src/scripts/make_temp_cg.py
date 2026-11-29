# 임시 미연시 그림 4장 만들기 (진짜 일러스트가 생기면 같은 이름으로 덮어쓰기)
from PIL import Image, ImageDraw

SKIN, BLUSH, MOUTH = (252, 228, 210), (244, 180, 180), (200, 118, 128)
EYE = (84, 70, 208)
normal = Image.open("assets/sprites/character_areum.png").convert("RGBA").crop((16, 0, 32, 24))
yandere = Image.open("assets/sprites/character_areum_yandere.png").convert("RGBA").crop((16, 0, 32, 24))


def recolor(im, changes):
    im = im.copy()
    for (x, y), color in changes.items():
        im.putpixel((x, y), color + (255,))
    return im


# 차가움: 볼터치 없애고, 눈을 반쯤 감고, 입은 일자
cold = recolor(normal, {(5, 10): SKIN, (10, 10): SKIN, (5, 8): (166, 160, 222), (10, 8): (166, 160, 222),
                        (7, 10): (150, 120, 130), (8, 10): (150, 120, 130)})
# 집착: 눈가에 그늘, 볼터치 진하게
obsess = recolor(normal, {(6, 8): (200, 176, 196), (7, 8): (200, 176, 196), (8, 8): (200, 176, 196), (9, 8): (200, 176, 196),
                          (5, 10): (236, 120, 140), (10, 10): (236, 120, 140)})


def make_cg(sprite, top, bottom):
    image = Image.new("RGBA", (240, 240))
    draw = ImageDraw.Draw(image)
    for y in range(240):                                  # 위에서 아래로 색이 바뀌는 배경
        t = y / 239
        color = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        draw.line((0, y, 239, y), fill=color)
    window = Image.new("RGBA", (240, 240))               # 창문 (반투명이라 따로 그려서 겹침)
    wd = ImageDraw.Draw(window)
    wd.rectangle((150, 24, 222, 96), fill=(255, 255, 255, 50))
    wd.line((186, 24, 186, 96), fill=(255, 255, 255, 90)); wd.line((150, 60, 222, 60), fill=(255, 255, 255, 90))
    image.alpha_composite(window)
    big = sprite.resize((128, 192), Image.NEAREST)       # 16x24 -> 8배
    image.alpha_composite(big, (56, -6))
    return image.convert("RGB")


make_cg(cold, (70, 86, 110), (30, 36, 52)).save("assets/cg/areum_cold.png")
make_cg(normal, (250, 214, 190), (196, 150, 150)).save("assets/cg/areum_normal.png")
make_cg(obsess, (200, 150, 170), (90, 50, 80)).save("assets/cg/areum_obsess.png")
make_cg(yandere, (60, 10, 30), (10, 0, 6)).save("assets/cg/areum_yandere.png")
print("임시 그림 4장 저장")
