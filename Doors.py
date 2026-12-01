import random
from PIL import Image
from config import BASE_DIR, TILE, EXITS


class Doors:
    # 아름이가 잠근 문 관리 (문 = 위아래로 붙은 통로(E) 칸들 + 반대편 방의 통로 칸들)
    def __init__(self):
        self.locked = set()                 # 잠긴 통로 칸: (방, x, y)
        self.opened = set()                 # 한 번 열어서 다시는 안 잠기는 통로 칸
        self.image = Image.open(f"{BASE_DIR}/assets/sprites/door_lock.png").convert("RGBA")

    def door_tiles(self, room, tx, ty):
        # (room, tx, ty) 통로 칸이 속한 문의 칸 전부 (양쪽 방 모두)
        if (room, tx, ty) not in EXITS:
            return set()
        next_room = EXITS[(room, tx, ty)][0]
        tiles = {(room, tx, ty)}
        # 1) 같은 방에서 위아래로 붙어 있고 같은 방으로 이어진 통로 칸
        for dy in (-1, 1):
            y = ty + dy
            while (room, tx, y) in EXITS and EXITS[(room, tx, y)][0] == next_room:
                tiles.add((room, tx, y))
                y += dy
        # 2) 반대편 방에서 이 칸들 바로 옆으로 도착하는 통로 칸
        for key, (dest, nx, ny) in EXITS.items():
            if dest != room:
                continue
            for (r, x, y) in list(tiles):
                if r == room and ny == y and abs(nx - x) == 1:
                    tiles.add(key)
        return tiles

    def try_lock(self, room, tile, chance):
        # 아름이가 문을 지나갈 때 chance 확률로 잠금. 잠갔으면 True
        tiles = self.door_tiles(room, tile[0], tile[1])
        if len(tiles) == 0 or len(tiles & self.opened) > 0 or len(tiles & self.locked) > 0:
            return False
        if random.random() >= chance:
            return False
        self.locked |= tiles
        return True

    def is_locked(self, room, tile):
        return (room, tile[0], tile[1]) in self.locked

    def unlock(self, room, tile):
        # 잠긴 문을 열면 그 문은 다시 잠기지 않음
        tiles = self.door_tiles(room, tile[0], tile[1])
        self.locked -= tiles
        self.opened |= tiles

    def draw(self, image, room, camera_x, camera_y):
        for (r, x, y) in self.locked:
            if r == room:
                image.alpha_composite(self.image, (x * TILE - camera_x, y * TILE - camera_y))
