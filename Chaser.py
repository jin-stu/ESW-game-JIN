import random
from collections import deque
from PIL import Image, ImageFilter
from config import BASE_DIR, TILE, FPS, CHASER_SPEED, SEARCH_MIN, SEARCH_MAX, PICKUP_TIME
from config import DASH_LOOK, DASH_READY, DASH_SPEED, DASH_REST

HIT_W, HIT_H = 10, 6                  # 발밑 충돌 박스 (플레이어와 같은 크기)
DOWN, UP, RIGHT, LEFT = 0, 1, 2, 3    # 스프라이트 시트 줄 순서
# BFS에서 갈 수 있는 8방향
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]

LOOK_FRAMES = 40                      # 한 자리에서 두리번거리는 시간 (20fps -> 2초)
SEARCH_RADIUS = 4                     # 마지막으로 본 곳에서 몇 칸 안쪽을 찾아다닐지


class Chaser:
    def __init__(self, room, tx, ty):
        self.room = room                    # 술래가 지금 있는 방 (None이면 방 밖)
        self.sheet = Image.open(f"{BASE_DIR}/assets/sprites/character_areum_yandere.png").convert("RGBA")
        # 어둠 속에서 빛나는 눈: 눈만 있는 시트 + 번진 빛 (시트 배치는 몸 시트와 같음, 뒷모습 줄은 비어 있음)
        self.eyes = Image.open(f"{BASE_DIR}/assets/sprites/character_areum_yandere_eyes.png").convert("RGBA")
        self.glow = self.eyes.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))   # 눈을 키워서 흐리게
        self.speed = CHASER_SPEED           # 나중에 난이도·질주 능력에서 바꿀 값
        self.facing = DOWN
        self.step = 0                       # 걸은 프레임 수 (애니메이션용)
        # 상태
        #   chase : 보이는 플레이어를 쫓는 중
        #   search: 놓쳐서 마지막으로 본 곳 주변을 찾는 중
        #   leave : 찾다가 포기하고 방에서 나가는 중
        #   follow: 플레이어가 나간 문 쪽으로 가는 중
        #   pickup: 떨어진 소지품을 주우러 가는 중 (줍고 나면 하던 일로 돌아감)
        #   ready / dash / rest: 질주 예고(멈춤) -> 직선으로 질주 -> 숨 고르기
        #   seek  : 숨은 곳을 알아챔 -> 그 칸으로 곧장 감 (도착하면 잡힘)
        self.state = "chase"
        self.before_pickup = None           # 줍기 전에 하던 일 (상태, 목적지)
        self.pickup_frames = 0              # 소지품 앞에서 줍고 있는 프레임 수
        self.see_frames = 0                 # 쫓으면서 플레이어를 계속 본 프레임 수 (질주 조건)
        self.dash_dir = (0, 0)              # 질주 방향 (상하좌우 중 하나)
        self.dash_frames = 0                # 예고·숨 고르기 프레임 수
        self.last_seen = (tx, ty)           # 플레이어를 마지막으로 본 칸
        self.look = 0                       # 두리번거린 프레임 수 (0이면 걷는 중)
        self.search_frames = 0              # 앞으로 더 찾아다닐 프레임 수
        self.bubble_text = ""               # 말풍선 내용
        self.bubble_frames = 0              # 말풍선이 떠 있을 남은 프레임 수
        self.set_tile(tx, ty)

    def set_tile(self, tx, ty):
        # 발이 (tx, ty) 칸에 오도록 위치 맞추기 (Player와 같은 방식)
        self.x, self.y = tx * TILE, ty * TILE - 8
        self.target = (tx, ty)              # 지금 걸어가는 다음 칸
        self.goal = (tx, ty)                # 최종 목적지 칸

    def hitbox(self, x, y):
        left = x + (16 - HIT_W) // 2
        top = y + 24 - HIT_H
        return left, top, left + HIT_W - 1, top + HIT_H - 1

    def foot_tile(self):
        left, top, right, bottom = self.hitbox(self.x, self.y)
        return (left + right) // 2 // TILE, (top + bottom) // 2 // TILE

    def say(self, text, seconds):
        self.bubble_text = text
        self.bubble_frames = int(seconds * FPS)

    def bfs(self, game_map, start):
        # start에서 갈 수 있는 모든 칸을 가까운 순서로 방문
        # 반환: {칸: 어디서 왔는지} -> 경로 찾기, 근처 칸 고르기, 가까운 문 찾기에 같이 사용
        queue = deque([start])
        came_from = {start: None}
        while queue:
            cur = queue.popleft()
            for dx, dy in DIRS:
                nx, ny = cur[0] + dx, cur[1] + dy
                if (nx, ny) in came_from:   # 이미 방문한 칸
                    continue
                if game_map.is_blocked(nx, ny):
                    continue
                # 대각선은 양옆 두 칸이 모두 비어 있을 때만 (책상 모서리 끼기 방지)
                if dx != 0 and dy != 0:
                    if game_map.is_blocked(cur[0] + dx, cur[1]) or game_map.is_blocked(cur[0], cur[1] + dy):
                        continue
                came_from[(nx, ny)] = cur
                queue.append((nx, ny))
        return came_from

    def next_tile(self, game_map, start, goal):
        # start에서 goal까지 가장 짧은 길의 첫 칸
        if start == goal:
            return start
        came_from = self.bfs(game_map, start)
        if goal not in came_from:           # 갈 수 없으면 제자리
            return start
        tile = goal                         # goal에서 거꾸로 따라가서 start 바로 다음 칸 찾기
        while came_from[tile] != start:
            tile = came_from[tile]
        return tile

    def random_tile_near(self, game_map, center):
        # center에서 SEARCH_RADIUS칸 안쪽, 걸어서 갈 수 있는 바닥 칸 하나를 무작위로
        came_from = self.bfs(game_map, self.target)
        candidates = []
        for (tx, ty) in came_from:
            near = abs(tx - center[0]) <= SEARCH_RADIUS and abs(ty - center[1]) <= SEARCH_RADIUS
            if near and game_map.get(tx, ty) == "." and (tx, ty) != self.target:
                candidates.append((tx, ty))
        if len(candidates) == 0:
            return self.target
        return random.choice(candidates)

    def nearest(self, game_map, tiles):
        # BFS는 가까운 칸부터 방문하므로, tiles 중 처음 만나는 칸이 가장 가까운 칸
        # 걸어서 갈 수 있는 칸이 없으면 None
        for tile in self.bfs(game_map, self.target):
            if tile in tiles:
                return tile
        return None

    def nearest_door(self, game_map):
        door = self.nearest(game_map, game_map.doors())
        if door is None:
            return self.target
        return door

    def start_search(self, spot):
        self.state = "search"
        self.goal = spot
        self.look = 0
        self.search_frames = random.randint(SEARCH_MIN * FPS, SEARCH_MAX * FPS)

    def update(self, game_map, player_tile, player_visible, item_tiles):
        # player_visible: 같은 방에 있고 숨지 않았으면 True
        # item_tiles: 이 방에 떨어진 소지품 칸 목록
        # 반환: 방에서 나갔으면 "left", 소지품을 다 주웠으면 "picked",
        #       숨은 플레이어에게 도착했으면 "found", 아니면 None
        if self.bubble_frames > 0:
            self.bubble_frames -= 1

        # 질주 중이면 질주만 함
        if self.state in ("ready", "dash", "rest"):
            return self.update_dash(game_map)

        # 소지품이 보이면 하던 일보다 먼저 주우러 감
        if self.state != "pickup" and len(item_tiles) > 0:
            item = self.nearest(game_map, item_tiles)
            if item is not None:
                self.start_pickup(item)
        if self.state == "pickup":
            return self.update_pickup(game_map)

        if player_visible:
            if (self.state == "search" or self.state == "leave") and self.bubble_frames == 0:
                self.say("찾았다!", 1.5)        # 다른 말을 하고 있으면 그 말을 먼저 보여 줌
            self.state = "chase"            # 보이면 쫓아감
            self.last_seen = player_tile
            self.goal = player_tile
            self.look = 0
            self.see_frames += 1
            if self.see_frames >= DASH_LOOK * FPS and self.at_target():
                if self.start_ready(player_tile):
                    return None             # 5초 동안 계속 봄 -> 질주 예고
        else:
            self.see_frames = 0             # 한 번이라도 놓치면 처음부터 다시 셈
            if self.state == "chase":
                self.start_search(self.last_seen)   # 방금 놓침 -> 마지막으로 본 곳으로
            elif self.state == "search":
                self.search_frames -= 1
                if self.search_frames <= 0:         # 오래 찾아도 없음 -> 포기하고 나감
                    self.state = "leave"
                    self.goal = self.nearest_door(game_map)
                    self.look = 0
                    self.say("여기 없나...", 1.5)

        if self.at_target():
            if self.target == self.goal:
                if self.state == "search":
                    self.look_around(game_map)  # 목적지에 도착: 두리번
                    return None
                if self.state == "follow":
                    self.step = 0               # 문 앞에 도착: 따라 들어갈 때까지 대기
                    return None
                if self.state == "leave":
                    return "left"               # 문에 도착: 방에서 나감
                if self.state == "seek":
                    self.step = 0
                    return "found"              # 숨은 곳 앞에 도착
            self.target = self.next_tile(game_map, self.target, self.goal)
        self.move_to_target()
        return None

    def start_ready(self, player_tile):
        # 질주 예고: 플레이어 쪽(상하좌우 중 더 먼 축)을 보고 멈춤
        dx = player_tile[0] - self.target[0]
        dy = player_tile[1] - self.target[1]
        if dx == 0 and dy == 0:
            return False
        if abs(dx) >= abs(dy):
            self.dash_dir = (1 if dx > 0 else -1, 0)
            self.facing = RIGHT if dx > 0 else LEFT
        else:
            self.dash_dir = (0, 1 if dy > 0 else -1)
            self.facing = DOWN if dy > 0 else UP
        self.state = "ready"
        self.dash_frames = 0
        self.step = 0
        self.say("놓치지 않아♥", DASH_READY + 1)
        return True

    def dash_end(self, game_map):
        # 질주 방향으로 막힐 때까지 간 마지막 칸
        x, y = self.target
        while not game_map.is_blocked(x + self.dash_dir[0], y + self.dash_dir[1]):
            x += self.dash_dir[0]
            y += self.dash_dir[1]
        return (x, y)

    def update_dash(self, game_map):
        if self.state == "ready":
            self.dash_frames += 1
            if self.dash_frames >= DASH_READY * FPS:
                end = self.dash_end(game_map)
                if end == self.target:          # 바로 앞이 막혀 있으면 질주 안 함
                    self.state = "chase"
                    self.see_frames = 0
                    return None
                self.state = "dash"
                self.target = end
                self.goal = end
            return None
        if self.state == "dash":
            self.move_to_target()
            if self.at_target():                # 끝까지 달림 -> 숨 고르기
                self.state = "rest"
                self.dash_frames = 0
                self.step = 0
            return None
        # rest
        self.dash_frames += 1
        if self.dash_frames >= DASH_REST * FPS:
            self.state = "chase"
            self.see_frames = 0
        return None

    def start_pickup(self, item):
        self.before_pickup = (self.state, self.goal)
        self.state = "pickup"
        self.goal = item
        self.pickup_frames = 0
        self.look = 0

    def update_pickup(self, game_map):
        if self.at_target() and self.target == self.goal:
            # 소지품 앞에 도착: PICKUP_TIME초 동안 멈춰서 줍기
            self.step = 0
            self.pickup_frames += 1
            if self.pickup_frames == 1:
                self.say("항붕이 거다♥", PICKUP_TIME)
            if self.pickup_frames >= PICKUP_TIME * FPS:
                self.state, self.goal = self.before_pickup     # 하던 일로 돌아감
                return "picked"
            return None
        if self.at_target():
            self.target = self.next_tile(game_map, self.target, self.goal)
        self.move_to_target()
        return None

    def follow(self, door):
        # 플레이어가 이 방에서 나감 -> 나간 문 쪽으로 걸어감
        self.state = "follow"
        self.goal = door
        self.look = 0

    def enter(self, room, door, spot):
        # 다른 방의 문(door)으로 들어와서, spot부터 찾기 시작
        self.room = room
        self.set_tile(door[0], door[1])
        self.last_seen = spot
        self.start_search(spot)

    def seek(self, tile):
        # 숨은 곳을 이미 알고 있음: 찾지 않고 그 칸으로 곧장 감
        self.state = "seek"
        self.goal = tile
        self.look = 0
        self.say("숨바꼭질은 끝이야♥", 2)

    def look_around(self, game_map):
        # 제자리에서 방향을 바꿔 가며 두리번, 시간이 지나면 근처 다른 칸으로
        self.step = 0
        self.look += 1
        if self.look == 1:
            self.say("어디 있어?", LOOK_FRAMES / FPS)
        if self.look % 10 == 1:                 # 0.5초마다 고개 돌리기
            self.facing = random.choice([DOWN, UP, RIGHT, LEFT])
        if self.look >= LOOK_FRAMES:
            self.look = 0
            self.goal = self.random_tile_near(game_map, self.last_seen)

    def at_target(self):
        return self.x == self.target[0] * TILE and self.y == self.target[1] * TILE - 8

    def move_to_target(self):
        # 목표 칸 쪽으로 speed만큼 이동 (남은 거리가 더 짧으면 딱 그만큼만)
        speed = self.speed
        if self.state == "dash":
            speed = DASH_SPEED
        target_x, target_y = self.target[0] * TILE, self.target[1] * TILE - 8
        dx = max(-speed, min(speed, target_x - self.x))
        dy = max(-speed, min(speed, target_y - self.y))
        self.x += dx
        self.y += dy

        # 바라보는 방향 (대각선이면 좌우 우선)
        if dx < 0:   self.facing = LEFT
        elif dx > 0: self.facing = RIGHT
        elif dy < 0: self.facing = UP
        elif dy > 0: self.facing = DOWN

        if dx != 0 or dy != 0:
            self.step += 1
        else:
            self.step = 0

    def frame_box(self):
        # 시트에서 지금 그릴 칸 (걷는 중이면 걸음 칸, 서 있으면 1번 칸)
        if self.step > 0:
            col = self.step // 4 % 4
        else:
            col = 1
        return (col * 16, self.facing * 24, col * 16 + 16, self.facing * 24 + 24)

    def draw(self, image, camera_x, camera_y):
        frame = self.sheet.crop(self.frame_box())
        image.alpha_composite(frame, (self.x - camera_x, self.y - camera_y))

    def draw_eyes(self, image, camera_x, camera_y):
        # 밤 처리가 끝난 화면 위에 눈만 다시 그림 -> 어두운 곳에서도 붉은 눈이 보임
        box = self.frame_box()
        pos = (self.x - camera_x, self.y - camera_y)
        glow = self.glow.crop(box)
        image.alpha_composite(glow, pos)
        image.alpha_composite(glow, pos)            # 두 번 겹쳐서 빛을 진하게
        image.alpha_composite(self.eyes.crop(box), pos)
