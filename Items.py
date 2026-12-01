from PIL import Image, ImageDraw
from config import BASE_DIR, TILE, SCREEN

ITEM_KINDS = ["phone", "wallet", "card"]      # 떨어뜨리는 순서: 핸드폰, 지갑, 학생증


class Items:
    # 플레이어 소지품: 가지고 있는 것과 바닥에 떨어진 것
    def __init__(self):
        self.left = list(ITEM_KINDS)          # 아직 가지고 있는 소지품
        self.dropped = []                     # 바닥에 떨어진 소지품: (방, 칸, 종류)
        self.images = {}
        self.dark = {}                        # 다 쓴 소지품 아이콘 (어둡게)
        for kind in ITEM_KINDS:
            image = Image.open(f"{BASE_DIR}/assets/sprites/item_{kind}.png").convert("RGBA")
            self.images[kind] = image
            self.dark[kind] = Image.blend(Image.new("RGBA", image.size), image, 0.3)   # 투명과 섞어 흐리게
        # 아이콘 뒤 반투명 바탕 (밝은 벽 위에서도 잘 보이게)
        width = len(ITEM_KINDS) * 18 + 2
        self.hud_box = Image.new("RGBA", (width, 20))
        ImageDraw.Draw(self.hud_box).rounded_rectangle((0, 0, width - 1, 19), 4, fill=(16, 12, 28, 170))

    def drop(self, room, tile):
        # 남은 소지품이 있고, 그 칸에 이미 떨어진 게 없으면 하나 떨어뜨림
        if len(self.left) == 0 or tile in self.tiles_in(room):
            return False
        kind = self.left.pop(0)
        self.dropped.append((room, tile, kind))
        return True

    def tiles_in(self, room):
        # room에 떨어져 있는 소지품 칸 목록
        tiles = []
        for item_room, tile, kind in self.dropped:
            if item_room == room:
                tiles.append(tile)
        return tiles

    def pick(self, room, tile):
        # 술래가 주운 소지품을 바닥에서 없앰
        for item in self.dropped:
            if item[0] == room and item[1] == tile:
                self.dropped.remove(item)
                return

    def draw(self, image, room, camera_x, camera_y):
        # 바닥에 떨어진 소지품 (캐릭터보다 먼저 그림)
        for item_room, (tx, ty), kind in self.dropped:
            if item_room == room:
                image.alpha_composite(self.images[kind], (tx * TILE - camera_x, ty * TILE - camera_y))

    def draw_hud(self, image):
        # 오른쪽 위: 가지고 있는 소지품은 밝게, 떨어뜨린 건 어둡게
        image.alpha_composite(self.hud_box, (SCREEN - 4 - self.hud_box.width + 1, 1))
        for i, kind in enumerate(ITEM_KINDS):
            x = SCREEN - 4 - (len(ITEM_KINDS) - i) * 18
            if kind in self.left:
                image.alpha_composite(self.images[kind], (x, 2))
            else:
                image.alpha_composite(self.dark[kind], (x, 2))
