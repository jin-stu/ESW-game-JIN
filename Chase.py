import random
from PIL import Image, ImageDraw
from Map import Map
from Player import Player
from Chaser import Chaser
from Items import Items
from Traps import Traps
from Doors import Doors
from Light import Light
from Escape import Escape
from config import SCREEN, TILE, FPS, EXITS, DIFFICULTY, FONT_SMALL
from config import START_ROOM, PLAYER_START, CHASER_START

FRONT = {0: (0, 1), 1: (0, -1), 2: (1, 0), 3: (-1, 0)}   # 보는 방향(아래, 위, 오른쪽, 왼쪽) -> 한 칸 앞
from config import TRAP_LENGTH, TRAP_KEYS, LOCK_LENGTH, LOCK_KEYS, SMELL_MIN, SMELL_MAX, SMELL_TIME, FONT_BOLD


class Chase:
    def __init__(self, joystick):
        self.joystick = joystick
        self.maps = {}                      # 한 번 만든 방은 저장해 두고 다시 씀
        self.player = Player(0, 0)
        self.items = Items()                # 소지품 (B로 떨어뜨리기)
        self.traps = Traps()                # 술래가 놓은 올가미
        self.trap_timer = 0                 # 다음 올가미까지 센 프레임
        self.snare_tile = None              # 플레이어를 붙잡은 칸 (올가미 또는 잠긴 문)
        self.snare_kind = None              # "trap"(올가미) / "door"(잠긴 문)
        self.doors = Doors()                # 아름이가 잠근 문
        self.smell_wait = self.random_smell_wait()   # 다음 항내까지 남은 프레임
        self.smell_frames = 0               # 항내가 남아 있는 프레임 (0이면 없음)
        self.level_index = 0                # 지금 난이도 단계 (DIFFICULTY 표의 줄 번호)
        self.notice_frames = 0              # 난이도가 올랐다는 알림이 남은 프레임
        self.yellow = Image.new("RGBA", (SCREEN, SCREEN), (255, 215, 80, 36))   # 항내: 아주 살짝 누런 화면
        self.change_room(START_ROOM, PLAYER_START[0], PLAYER_START[1])
        self.chaser = Chaser(START_ROOM, CHASER_START[0], CHASER_START[1])   # 술래도 같은 방에서 시작
        self.frames = 0                     # 버틴 프레임 수 (FPS로 나누면 초)
        self.enter_timer = 0                # 술래가 따라 들어오기까지 남은 프레임 (0이면 따라오는 중 아님)
        self.enter_room = None              # 술래가 들어올 방
        self.enter_door = None              # 술래가 들어올 문 칸 (E)
        self.enter_spot = None              # 플레이어가 그 방에 들어온 칸
        self.left_while_hidden = False      # 숨어 있는 동안 술래가 이 방을 찾다가 나간 적이 있는지
        self.ambush_frames = 0              # 매복 장면이 남은 프레임 (0이면 매복 아님)
        self.red = Image.new("RGBA", (SCREEN, SCREEN), (120, 0, 20, 70))  # 매복 장면 붉은 화면
        self.light = Light()                # 밤 화면 + 손전등
        self.escape = Escape()              # 탈출 암호와 힌트

    def change_room(self, room, tx, ty):
        if room not in self.maps:
            self.maps[room] = Map(room)
        self.room = room
        self.map = self.maps[room]
        self.player.set_tile(tx, ty)

    def update(self):
        # 반환값: 게임이 끝났으면 엔딩 종류("caught", "ambush", "found", "escape"), 아니면 None
        if self.ambush_frames > 0:          # 매복 장면 재생 중: 입력 받지 않고 기다렸다가 엔딩
            self.ambush_frames -= 1
            if self.ambush_frames == 0:
                return "ambush"
            return None

        self.frames += 1
        self.update_level()
        self.update_smell()
        self.escape.update()
        if self.escape.typing:
            # 유리문 앞에서 암호 입력 중: 움직이지 않고 누른 키를 암호로 받음 (아름이는 계속 움직임)
            if self.escape.type_key(self.joystick):
                return "escape"
        elif self.update_player():
            return None                     # 매복 장면 시작

        self.update_enter_timer()

        if self.chaser.room is None:        # 술래가 방 밖에 있음 (다시 들어올 때까지 대기)
            return None

        # 술래는 자기가 있는 방의 맵에서 움직임 (다른 방에 있어도 문 쪽으로 걸어감)
        visible = self.chaser.room == self.room and not self.player.hidden
        self.place_trap()
        item_tiles = self.items.tiles_in(self.chaser.room)
        result = self.chaser.update(self.maps[self.chaser.room], self.player.foot_tile(), visible, item_tiles)
        if result == "left":
            self.lock_door(self.chaser.room, self.chaser.foot_tile())   # 나가는 문을 잠글 수도 있음
            self.chaser_left()
        elif result == "picked":
            self.items.pick(self.chaser.room, self.chaser.foot_tile())
        elif result == "found":
            return "found"                  # 계속 숨어 있다가 들킴
        elif visible and self.is_caught():
            return "caught"
        return None

    def update_player(self):
        # 플레이어 입력 처리. 매복 장면이 시작됐으면 True
        free = not self.player.hidden and not self.player.is_trapped()
        if self.joystick.pressed["B"] and free:
            self.items.drop(self.room, self.player.foot_tile())   # 발밑에 소지품 떨어뜨리기
        if self.joystick.pressed["A"] and free:
            if self.escape.interact(self.room, self.looking_at()):
                return False                # 힌트를 봤거나 유리문 입력창을 열었으면 이번엔 숨기/이동 없음

        was_hidden = self.player.hidden
        was_trapped = self.player.is_trapped()
        self.player.update(self.joystick, self.map, self.smell_frames > 0)
        if not was_hidden and self.player.hidden:
            if self.check_ambush():
                return True
        if not self.player.hidden:
            self.left_while_hidden = False  # 숨은 곳에서 나오면 처음부터 다시
        if was_trapped and not self.player.is_trapped():
            self.released()
        self.check_trap()
        self.check_locked_door()
        if not self.player.is_trapped():
            self.check_exit()
        return False

    def looking_at(self):
        # 플레이어가 바라보는 앞 2칸 (칠판처럼 벽에 붙어 있어 한 칸 떨어진 물건도 닿게)
        tx, ty = self.player.foot_tile()
        dx, dy = FRONT[self.player.facing]
        return [(tx + dx, ty + dy), (tx + 2 * dx, ty + 2 * dy)]

    def level(self):
        # 지금 난이도 값 (DIFFICULTY 표의 한 줄)
        return DIFFICULTY[self.level_index]

    def update_level(self):
        # 버틴 시간이 다음 줄의 time을 넘으면 난이도 한 단계 올림
        if self.notice_frames > 0:
            self.notice_frames -= 1
        next_index = self.level_index + 1
        if next_index < len(DIFFICULTY) and self.seconds() >= DIFFICULTY[next_index]["time"]:
            self.level_index = next_index
            self.notice_frames = 2 * FPS        # 2초 동안 알림

    def check_trap(self):
        # 발이 올가미 칸에 닿으면 걸림
        tile = self.player.foot_tile()
        if not self.player.is_trapped() and tile in self.traps.tiles_in(self.room):
            self.player.snared(TRAP_LENGTH, TRAP_KEYS)
            self.snare_tile = tile
            self.snare_kind = "trap"

    def check_locked_door(self):
        # 발이 잠긴 문 칸에 닿으면 멈춰서 문 열기
        tile = self.player.foot_tile()
        if not self.player.is_trapped() and self.doors.is_locked(self.room, tile):
            self.player.snared(LOCK_LENGTH, LOCK_KEYS)
            self.snare_tile = tile
            self.snare_kind = "door"

    def released(self):
        # 키를 다 눌러서 풀려남: 올가미는 없어지고, 잠긴 문은 열림
        if self.snare_kind == "trap":
            self.traps.remove(self.room, self.snare_tile)
        else:
            self.doors.unlock(self.room, self.snare_tile)

    def lock_door(self, room, tile):
        # 아름이가 문을 지나감 -> 확률로 잠금. 플레이어와 같은 방이면 한마디
        if self.doors.try_lock(room, tile, self.level()["lock"]) and room == self.room:
            self.chaser.say("이제 못 나가♥", 1.5)

    def random_smell_wait(self):
        return random.randint(SMELL_MIN * FPS, SMELL_MAX * FPS)

    def update_smell(self):
        # 30초~1분마다 항내가 맵 전체에 5초 동안 퍼짐
        if self.smell_frames > 0:
            self.smell_frames -= 1
            return
        self.smell_wait -= 1
        if self.smell_wait <= 0:
            self.smell_frames = SMELL_TIME * FPS
            self.smell_wait = self.random_smell_wait()

    def place_trap(self):
        # 난이도의 trap초마다 술래 발밑에 올가미 (바닥 칸이고, 소지품·플레이어와 겹치지 않을 때)
        self.trap_timer += 1
        if self.trap_timer < self.level()["trap"] * FPS:
            return
        room = self.chaser.room
        tile = self.chaser.foot_tile()
        if self.maps[room].get(tile[0], tile[1]) != ".":
            return
        if tile in self.items.tiles_in(room):
            return
        if room == self.room and tile == self.player.foot_tile():
            return
        if self.traps.place(room, tile):
            self.trap_timer = 0

    def check_ambush(self):
        # 방금 숨었을 때: 술래가 이 방에 없으면 난이도의 ambush 확률로 그 안에 먼저 숨어 있음
        if self.chaser.room == self.room:
            return False
        if random.random() >= self.level()["ambush"]:
            return False
        self.player.hidden = False
        self.chaser.room = self.room
        self.chaser.set_tile(self.player.hide_spot[0], self.player.hide_spot[1])
        opposite = {0: 1, 1: 0, 2: 3, 3: 2}             # 아래<->위, 오른쪽<->왼쪽
        self.chaser.facing = opposite[self.player.facing]  # 플레이어를 마주 봄
        self.chaser.step = 0
        self.chaser.say("여기 있었네?", 2)
        self.enter_timer = 0                             # 따라 들어오기는 취소
        self.ambush_frames = 2 * FPS                     # 2초 보여 주고 엔딩
        return True

    def chaser_left(self):
        # 술래가 찾다가 포기하고 나감 -> 난이도의 reenter초 뒤 이 방의 아무 문으로 다시 들어옴
        if self.player.hidden and self.chaser.room == self.room:
            self.left_while_hidden = True   # 숨은 방을 찾다가 나감 -> 다시 들어올 때까지 계속 숨어 있으면 들킴
        self.chaser.room = None
        self.enter_room = self.room
        self.enter_door = random.choice(self.map.doors())
        self.enter_spot = self.chaser.last_seen    # 다시 들어오면 마지막으로 본 곳부터 확인
        self.enter_timer = self.level()["reenter"] * FPS

    def is_caught(self):
        # 같은 칸에 들어오거나 두 발밑 박스가 겹치면 잡힘
        # (술래는 칸 한가운데로만 걸어서, 플레이어가 칸 가장자리에 멈춰 있으면 박스가 안 겹칠 수 있음)
        if self.player.foot_tile() == self.chaser.foot_tile():
            return True
        pl, pt, pr, pb = self.player.hitbox(self.player.x, self.player.y)
        cl, ct, cr, cb = self.chaser.hitbox(self.chaser.x, self.chaser.y)
        return pl <= cr and cl <= pr and pt <= cb and ct <= pb

    def check_exit(self):
        # 발이 통로 칸에 닿으면 연결된 방으로 이동
        tx, ty = self.player.foot_tile()
        key = (self.room, tx, ty)
        if key in EXITS:
            next_room, nx, ny = EXITS[key]
            if self.chaser.room == self.room:
                self.chaser.follow((tx, ty))        # 같은 방에 있던 술래는 나간 문 쪽으로
            self.change_room(next_room, nx, ny)
            self.player_entered(next_room, nx, ny)

    def player_entered(self, room, tx, ty):
        # 플레이어가 room의 (tx, ty)로 들어옴 -> 술래가 따라 들어올 준비
        if self.chaser.room == room:
            self.enter_timer = 0                    # 술래가 있는 방으로 돌아옴: 따라오기 취소
            return
        self.enter_room = room
        self.enter_door = self.door_next_to(tx, ty)
        self.enter_spot = (tx, ty)
        if self.enter_timer == 0:                   # 이미 세고 있으면 시간은 그대로, 들어올 곳만 바꿈
            self.enter_timer = self.level()["enter"] * FPS

    def door_next_to(self, tx, ty):
        # 도착 칸 바로 옆의 통로(E) 칸 (문은 모두 방의 왼쪽/오른쪽 벽에 있음)
        for dx in (-1, 1):
            if self.map.get(tx + dx, ty) == "E":
                return (tx + dx, ty)
        return (tx, ty)

    def update_enter_timer(self):
        if self.enter_timer > 0:
            self.enter_timer -= 1
            if self.enter_timer == 0:
                self.chaser.enter(self.enter_room, self.enter_door, self.enter_spot)
                self.lock_door(self.enter_room, self.enter_door)     # 들어온 문을 잠글 수도 있음
                # 한 번 나갔다 왔는데도 같은 곳에 계속 숨어 있음 -> 이번엔 숨은 곳으로 곧장 감
                if self.left_while_hidden and self.player.hidden and self.enter_room == self.room:
                    self.chaser.seek(self.player.foot_tile())

    def draw_bubble(self, image, x, y, text):
        # (x, y): 말풍선 꼬리 끝 위치 (화면 좌표)
        draw = ImageDraw.Draw(image)
        w = int(draw.textlength(text, font=FONT_SMALL)) + 8
        left = min(max(x - w // 2, 2), SCREEN - w - 2)        # 화면 밖으로 안 나가게
        top = max(y - 20, 2)
        draw.rounded_rectangle((left, top, left + w, top + 16), 4, fill=(245, 240, 245), outline=(40, 20, 40))
        draw.polygon([(x - 3, top + 16), (x + 3, top + 16), (x, top + 20)], fill=(245, 240, 245))
        draw.text((left + 4, top + 2), text, font=FONT_SMALL, fill=(150, 20, 50))

    def draw_trap_keys(self, image):
        # 화면 아래: "올가미에 걸렸다!" 또는 "문이 잠겼다!" + 눌러야 할 키 순서
        symbols = {"up": "↑", "down": "↓", "left": "←", "right": "→", "A": "A", "B": "B"}
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((20, 176, SCREEN - 21, 234), 6, fill=(16, 12, 28), outline=(200, 70, 90))
        if self.snare_kind == "door":
            title = "문이 잠겼다!"
        else:
            title = "올가미에 걸렸다!"
        draw.text((120, 188), title, font=FONT_BOLD, fill=(255, 120, 140), anchor="mm")
        keys = self.player.trap_keys
        left = 120 - (len(keys) * 26 - 4) // 2      # 키 개수에 맞춰 가운데 정렬
        for i, key in enumerate(keys):
            x = left + i * 26
            if self.player.trap_wrong > 0:
                fill, outline, color = (110, 20, 40), (255, 80, 100), (255, 200, 200)     # 틀림: 빨갛게
            elif i < self.player.trap_index:
                fill, outline, color = (30, 60, 40), (90, 160, 110), (120, 200, 140)      # 이미 누른 키
            elif i == self.player.trap_index:
                fill, outline, color = (60, 40, 90), (255, 210, 90), (255, 230, 160)      # 지금 눌러야 할 키
            else:
                fill, outline, color = (30, 26, 44), (130, 120, 160), (220, 220, 235)
            draw.rounded_rectangle((x, 200, x + 22, 222), 4, fill=fill, outline=outline, width=2)
            draw.text((x + 11, 211), symbols[key], font=FONT_BOLD, fill=color, anchor="mm")

    def seconds(self):
        return self.frames // FPS

    def camera(self, center, map_size):
        if map_size <= SCREEN:
            return (map_size - SCREEN) // 2                  # 맵이 화면보다 작으면 가운데 정렬
        return min(max(center - SCREEN // 2, 0), map_size - SCREEN)

    def draw(self):
        # 카메라: 플레이어를 가운데에 두되 맵 밖은 안 보이게
        cx = self.camera(self.player.x + 8, self.map.width * TILE)
        cy = self.camera(self.player.y + 12, self.map.height * TILE)
        image = self.map.draw(cx, cy)
        self.traps.draw(image, self.room, cx, cy)             # 바닥의 올가미 (캐릭터보다 먼저)
        self.items.draw(image, self.room, cx, cy)             # 바닥의 소지품 (캐릭터보다 먼저)
        self.doors.draw(image, self.room, cx, cy)             # 잠긴 문 자물쇠

        # 화면 아래쪽(y가 큰) 캐릭터를 나중에 그려야 앞에 서 있는 것처럼 보임
        if self.chaser.room == self.room and self.chaser.y < self.player.y:
            self.chaser.draw(image, cx, cy)
            self.player.draw(image, cx, cy)
        elif self.chaser.room == self.room:
            self.player.draw(image, cx, cy)
            self.chaser.draw(image, cx, cy)
        else:
            self.player.draw(image, cx, cy)

        # 밤: 항붕이 주변만 둥글게 밝게. 숨어 있으면 손전등도 꺼져서 화면 전체가 어두움
        if self.player.hidden:
            image = self.light.night(image)
        else:
            image = self.light.apply(image, self.player.x - cx + 8, self.player.y - cy + 14)
        # 아름이 눈은 어둠 속에서도 빛남
        if self.chaser.room == self.room:
            self.chaser.draw_eyes(image, cx, cy)
        self.escape.draw_dots(image, self.room, cx, cy)       # 힌트·유리문 위치 점

        if self.smell_frames > 0:
            image.alpha_composite(self.yellow)                  # 항내가 퍼져 있음

        if self.ambush_frames > 0:
            image.alpha_composite(self.red)

        # 술래 말풍선 (밤 처리 뒤에 그려서 어두운 곳에서도 보임)
        if self.chaser.room == self.room and self.chaser.bubble_frames > 0:
            self.draw_bubble(image, self.chaser.x - cx + 8, self.chaser.y - cy - 4, self.chaser.bubble_text)

        # 올가미에 걸렸으면 풀기 키 표시, 아니면 힌트 문구나 암호 입력창
        if self.player.is_trapped():
            self.draw_trap_keys(image)
        else:
            self.escape.draw_ui(image)

        # 난이도가 올랐을 때 알림 (화면 위쪽 가운데)
        if self.notice_frames > 0:
            draw = ImageDraw.Draw(image)
            draw.rounded_rectangle((34, 26, SCREEN - 35, 46), 5, fill=(40, 8, 20), outline=(220, 60, 90))
            draw.text((120, 36), "아름이가 더 집요해졌다", font=FONT_SMALL, fill=(255, 150, 170), anchor="mm")

        # 남은 소지품 (오른쪽 위)
        self.items.draw_hud(image)

        # 버틴 시간 (화면 좌표에 바로 그림 -> 카메라와 상관없이 항상 왼쪽 위)
        s = self.seconds()
        ImageDraw.Draw(image).text((6, 4), f"{s // 60:02d}:{s % 60:02d}", font=FONT_SMALL, fill=(255, 255, 255))
        return image
