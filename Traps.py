from PIL import Image
from config import BASE_DIR, TILE, TRAP_MAX


class Traps:
    # 술래가 놓은 올가미 목록
    def __init__(self):
        self.traps = []                     # (방, 칸)
        self.image = Image.open(f"{BASE_DIR}/assets/sprites/trap_snare.png").convert("RGBA")

    def tiles_in(self, room):
        tiles = []
        for trap_room, tile in self.traps:
            if trap_room == room:
                tiles.append(tile)
        return tiles

    def place(self, room, tile):
        # 한 방에 TRAP_MAX개까지, 같은 칸에는 하나만
        tiles = self.tiles_in(room)
        if len(tiles) >= TRAP_MAX or tile in tiles:
            return False
        self.traps.append((room, tile))
        return True

    def remove(self, room, tile):
        if (room, tile) in self.traps:
            self.traps.remove((room, tile))

    def draw(self, image, room, camera_x, camera_y):
        for tx, ty in self.tiles_in(room):
            image.alpha_composite(self.image, (tx * TILE - camera_x, ty * TILE - camera_y))
