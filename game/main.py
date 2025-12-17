import os, random, pygame, sys, math
from collections import deque

import threading
import cv2

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from AI.predict import predict_gesture, close_pipeline

class GestureController:
    def __init__(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index)
        if not self.cap.isOpened():
            raise RuntimeError("Hand camera not available")
        self._direction = (0, 0)
        self._label = "none"
        self._frame = None
        self._pause_active = False
        self._pause_toggle_pending = False
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    @property
    def direction(self):
        return self._direction

    @property
    def label(self):
        return self._label

    def get_frame(self):
        with self._lock:
            if self._frame is None:
                return None
            return self._frame.copy()

    @property
    def is_pause_active(self):
        return self._pause_active

    def consume_pause_toggle(self):
        with self._lock:
            if self._pause_toggle_pending:
                self._pause_toggle_pending = False
                return True
        return False

    def _loop(self):
        while self._running:
            ok, frame = self.cap.read()
            if not ok:
                continue
            frame = cv2.flip(frame, 1)
            pred = predict_gesture(frame)
            with self._lock:
                self._frame = frame.copy()
            self._direction = pred.vector
            self._label = pred.label.lower()
            pause_now = bool(pred.is_pause)
            if pause_now and not self._pause_active:
                with self._lock:
                    self._pause_toggle_pending = True
            self._pause_active = pause_now

    def stop(self):
        self._running = False
        self._thread.join(timeout=1.0)
        self.cap.release()
        close_pipeline()

def draw_score(screen, score):
    """Draw the score outside the maze area"""
    score_text = font.render(f"Score: {score}", True, (255, 255, 255))
    # Position score at top-right of screen
    screen.blit(score_text, (WIDTH*TILE_SIZE*SCALE - 150, 10))

def draw_game_info(screen, score, pellets_remaining):
    """Draw game information outside the maze"""
    # Score
    score_text = font.render(f"Score: {score}", True, (255, 255, 255))
    screen.blit(score_text, (WIDTH*TILE_SIZE*SCALE - 150, 10))
    
    # Pellets remaining
    pellets_text = font.render(f"Pellets: {pellets_remaining}", True, (255, 255, 0))
    screen.blit(pellets_text, (10, 10))
    
    # Instructions
    small_font = pygame.font.Font(None, 24)
    instructions = [
        "Arrow Keys: Move",
        "Space: Test Weaken Mode",
        "Pellets: 100 pts",
        "Ghosts: 400 pts"
    ]
    
    for i, instruction in enumerate(instructions):
        inst_text = small_font.render(instruction, True, (200, 200, 200))
        screen.blit(inst_text, (10, HEIGHT*TILE_SIZE*SCALE - 100 + i * 20))

def draw_ui_panel(surface, pacman, pellets_remaining, ghosts, fruits, clock, *, paused, camera_surface=None, gesture_label=None):
    panel_x = WIDTH*TILE_SIZE*SCALE
    panel_h = HEIGHT*TILE_SIZE*SCALE
    # Background panel
    bg = pygame.Surface((PANEL_WIDTH, panel_h), pygame.SRCALPHA)
    bg.fill((20, 20, 30, 220))
    surface.blit(bg, (panel_x, 0))
    pygame.draw.line(surface, (60, 60, 80), (panel_x, 0), (panel_x, panel_h), 2)

    small = pygame.font.Font(None, 24)
    medium = pygame.font.Font(None, 28)
    large = font

    # Camera preview pinned to top-right of the panel
    preview_bottom = 12
    cam_w, cam_h = CAMERA_PREVIEW_SIZE
    cam_x = panel_x + PANEL_WIDTH - cam_w - 12
    cam_y = 12
    if camera_surface:
        surface.blit(camera_surface, (cam_x, cam_y))
        pygame.draw.rect(surface, (255, 255, 255), (cam_x - 2, cam_y - 2, cam_w + 4, cam_h + 4), 1)
    else:
        # Placeholder to make it obvious when no frame is available
        placeholder = pygame.Surface((cam_w, cam_h))
        placeholder.fill((40, 40, 60))
        pygame.draw.line(placeholder, (120, 120, 120), (0, 0), (cam_w, cam_h), 2)
        pygame.draw.line(placeholder, (120, 120, 120), (0, cam_h), (cam_w, 0), 2)
        txt = small.render("No camera", True, (200, 200, 200))
        placeholder.blit(txt, ((cam_w - txt.get_width()) // 2, (cam_h - txt.get_height()) // 2))
        surface.blit(placeholder, (cam_x, cam_y))
        pygame.draw.rect(surface, (255, 100, 100), (cam_x - 2, cam_y - 2, cam_w + 4, cam_h + 4), 1)
    if gesture_label:
        gesture_txt = small.render(f"Gesture: {gesture_label}", True, (200, 200, 200))
        surface.blit(gesture_txt, (cam_x, cam_y + cam_h + 6))
        preview_bottom = cam_y + cam_h + gesture_txt.get_height() + 10
    else:
        preview_bottom = cam_y + cam_h + 8

    cursor_x = panel_x + 12
    y = preview_bottom

    title = large.render("PacVision", True, (255, 255, 255))
    surface.blit(title, (cursor_x, y)); y += 36

    score_txt = medium.render(f"Score: {pacman.score}", True, (255, 255, 255))
    surface.blit(score_txt, (cursor_x, y)); y += 28

    pellets_txt = medium.render(f"Pellets: {pellets_remaining}", True, (255, 255, 0))
    surface.blit(pellets_txt, (cursor_x, y)); y += 26

    lives_txt = medium.render("Lives:", True, (200, 200, 200))
    surface.blit(lives_txt, (cursor_x, y)); y += 4
    for i in range(getattr(pacman, 'lives', 3)):
        surface.blit(LIFE_ICON, (cursor_x + i*(LIFE_ICON_SIZE+6), y))
    y += LIFE_ICON_SIZE + 10

    active_fruits = sum(1 for f in fruits if f.active)
    fruits_txt = medium.render(f"Fruits: {active_fruits}", True, (255, 140, 140))
    surface.blit(fruits_txt, (cursor_x, y)); y += 24

    # Frightened timer (max among ghosts)
    max_timer = 0
    max_duration = 1
    for g in ghosts:
        if g.state == 'weakened' and g.weakened_timer > 0:
            if g.weakened_timer > max_timer:
                max_timer = g.weakened_timer
                max_duration = max(1, g.weakened_duration)
    if max_timer > 0:
        secs_left = max_timer / 60
        t_txt = medium.render(f"Frightened: {secs_left:.1f}s", True, (150, 200, 255))
        surface.blit(t_txt, (cursor_x, y)); y += 18
        bar_w = PANEL_WIDTH - 24
        bar_h = 10
        ratio = max(0.0, min(1.0, max_timer / max_duration))
        pygame.draw.rect(surface, (60, 60, 80), (cursor_x, y, bar_w, bar_h))
        pygame.draw.rect(surface, (80, 180, 255), (cursor_x, y, int(bar_w*ratio), bar_h))
        y += 16
    else:
        none_txt = small.render("Frightened: —", True, (120, 120, 120))
        surface.blit(none_txt, (cursor_x, y)); y += 18

    fps = clock.get_fps()
    fps_txt = medium.render(f"FPS: {fps:.0f}", True, (200, 200, 200))
    surface.blit(fps_txt, (cursor_x, y)); y += 26

    # Controls at bottom
    controls = ["Controls:", "Arrows: Move", "Space: Frighten test", "P: Pause"]
    base_y = panel_h - 18*len(controls) - 12
    for i, line in enumerate(controls):
        color = (220, 220, 220) if i == 0 else (180, 180, 180)
        txt = small.render(line, True, color)
        surface.blit(txt, (cursor_x, base_y + i*18))

    # Pause button near bottom-right of panel
    btn_w, btn_h = 120, 36
    btn_x = panel_x + PANEL_WIDTH - btn_w - 16
    btn_y = panel_h - btn_h - 16
    btn_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
    btn_color = (90, 150, 255) if not paused else (200, 120, 120)
    pygame.draw.rect(surface, btn_color, btn_rect, border_radius=6)
    pygame.draw.rect(surface, (255, 255, 255), btn_rect, 2, border_radius=6)
    label = "Pause" if not paused else "Resume"
    btn_text = medium.render(label, True, (0, 0, 0))
    surface.blit(btn_text, (btn_x + (btn_w - btn_text.get_width()) // 2,
                            btn_y + (btn_h - btn_text.get_height()) // 2))

    return btn_rect


def draw_pause_overlay(surface):
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))

    title_font = pygame.font.Font(None, 72)
    small_font = pygame.font.Font(None, 36)
    title = title_font.render("Paused", True, (255, 255, 255))
    resume = small_font.render("Press P / button / pause gesture", True, (200, 200, 200))
    quit_txt = small_font.render("Press Esc to quit", True, (200, 200, 200))

    center_x = surface.get_width() // 2
    center_y = surface.get_height() // 2
    surface.blit(title, (center_x - title.get_width() // 2, center_y - 60))
    surface.blit(resume, (center_x - resume.get_width() // 2, center_y))
    surface.blit(quit_txt, (center_x - quit_txt.get_width() // 2, center_y + 40))


def get_camera_surface(controller, size=None):
    """Return a scaled pygame surface of the latest camera frame."""
    if size is None:
        size = CAMERA_PREVIEW_SIZE
    if controller is None:
        return None
    frame = controller.get_frame()
    if frame is None:
        return None
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame_rgb = cv2.resize(frame_rgb, size, interpolation=cv2.INTER_AREA)
    return pygame.image.frombuffer(frame_rgb.tobytes(), size, "RGB")


WALL_TILE_SIZE = 8 
GHOST_TILE = 15 
PACMANLIFE_SIZE = 30

TILE_SIZE = 8
SCALE = 5
WIDTH = 21
HEIGHT = 15
PANEL_WIDTH = 200  # extra UI panel width in pixels
CAMERA_PREVIEW_SIZE = (160, 120)

# --- Tuning knobs for overall game speed (keep FPS at 60 to preserve real-time timers) ---
PACMAN_MOVE_DELAY = 12          # frames per tile step (was 6)
GHOST_MOVE_DELAY = 16           # frames per tile step (was 8)
GHOST_ANIM_FRAME_TICKS = 30     # frames per sprite frame (was 15)
GHOST_PATROL_DIR_CHANGE = 90    # frames between patrol direction reconsideration (was 60)
PACMAN_MOUTH_SPEED = 0.10       # radians/frame multiplier for mouth animation (was 0.20)
# Global pellet tracking to stabilize win detection
pellets_left = 0
initial_pellets = 0

# Power-up and spawn tuning
FRUITS_COUNT = 4
MIN_GHOST_SPAWN_DIST = 6  # tiles away from Pac-Man spawn
MIN_FRUIT_SPAWN_DIST = 6  # minimum Manhattan distance from Pac-Man spawn
MIN_FRUIT_SEPARATION = 6  # minimum Manhattan distance between fruits (ignore walls)
# Use cherry for all power-ups
FRUIT_IMAGE_PATHS = [
    "assets/ghost/power_up/cherry.png"
]

pygame.init()
font = pygame.font.Font(None, 36) 
screen = pygame.display.set_mode((WIDTH*TILE_SIZE*SCALE + PANEL_WIDTH, HEIGHT*TILE_SIZE*SCALE))
pygame.display.set_caption("Pac-Vision Maze")
clock = pygame.time.Clock()

# UI helpers
def load_life_icon(path, size):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, (size, size))
    except pygame.error:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (255, 204, 0), (size//2, size//2), size//2 - 2)
        return surf

LIFE_ICON_SIZE = 24
LIFE_ICON = load_life_icon("assets/pac_man/PacManLife.png", LIFE_ICON_SIZE)

class MazeGenerator:
    def __init__(self, width, height, loop_chance=0.1):
        self.width = width
        self.height = height
        self.loop_chance = loop_chance
        self.maze = [['#'] * width for _ in range(height)]

    def generate(self):
        def carve(x, y):
            directions = [(2,0), (-2,0), (0,2), (0,-2)]
            random.shuffle(directions)
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if 1 <= nx < self.width-1 and 1 <= ny < self.height-1:
                    if self.maze[ny][nx] == '#':
                        self.maze[ny][nx] = '.'
                        self.maze[y + dy//2][x + dx//2] = '.'
                        carve(nx, ny)

        self.maze[1][1] = '.'
        carve(1, 1)

        # add loops
        for y in range(1, self.height-1):
            for x in range(1, self.width-1):
                if self.maze[y][x] == '#':
                    if random.random() < self.loop_chance:
                        if (self.maze[y][x-1] == '.' and self.maze[y][x+1] == '.') or \
                           (self.maze[y-1][x] == '.' and self.maze[y+1][x] == '.'):
                            self.maze[y][x] = '.'
        return self.maze

def load_wall_sprites(theme_path, scale=1):
    names = [
        "vertical_left_half",
        "vertical_right_half", 
        "horizontal_top_half",
        "horizontal_bottom_half",
        "top_left_outer_corner",
        "top_right_outer_corner",
        "bottom_left_outer_corner", 
        "bottom_right_outer_corner",
        "top_left_corner",
        "top_right_corner",
        "bottom_left_corner", 
        "bottom_right_corner",
        "squared_top_left_corner",
        "squared_top_right_corner",
        "squared_bottom_left_corner", 
        "squared_bottom_right_corner",
        "alone",
        "pellets",
        "power_up",
    ]
    sprites = {}
    for name in names:
        path = os.path.join(theme_path, f"{name}.png")
        try:
            img = pygame.image.load(path).convert_alpha()
            if scale != 1:
                w, h = img.get_width(), img.get_height()
                img = pygame.transform.scale(img, (w*scale, h*scale))
            sprites[name] = img
        except pygame.error as e:
            print(f"Could not load {path}: {e}")
            # Create a fallback colored rectangle
            fallback = pygame.Surface((TILE_SIZE*scale//2, TILE_SIZE*scale//2))
            fallback.fill((0, 0, 255) if 'corner' in name else (255, 0, 0))
            sprites[name] = fallback
    return sprites

def load_ghost_sprites(ghost_folder, scale=1):
    """Load ghost sprites from folder structure: 
    ghost/color/direction_frame.png for normal sprites
    ghost/weakened/weakened_frame.png for weakened sprites"""
    ghost_colors = ["blue", "pink", "orange", "red"]
    directions = ["up", "down", "left", "right"]
    
    all_ghost_sprites = {}
    
    for color in ghost_colors:
        all_ghost_sprites[color] = {
            "normal": {},
            "weakened": []
        }
        
        # Load normal directional sprites from color folders
        for direction in directions:
            all_ghost_sprites[color]["normal"][direction] = []
            for frame in [1, 2]:
                sprite_path = os.path.join(ghost_folder, color, f"{direction}_{frame}.png")
                try:
                    img = pygame.image.load(sprite_path).convert_alpha()
                    if scale != 1:
                        w, h = img.get_size()
                        img = pygame.transform.scale(img, (w * scale, h * scale))
                    all_ghost_sprites[color]["normal"][direction].append(img)
                except pygame.error as e:
                    print(f"Could not load {sprite_path}: {e}")
                    # Create fallback sprite
                    fallback = create_fallback_ghost_sprite(color, direction, scale)
                    all_ghost_sprites[color]["normal"][direction].append(fallback)
        
        # No eaten sprites needed - ghosts fall in weakened state
    
    # Load weakened sprites from separate weakened folder (shared by all ghosts)
    for frame in [1, 2]:
        sprite_path = os.path.join(ghost_folder, "weakened", f"weakened_{frame}.png")
        try:
            img = pygame.image.load(sprite_path).convert_alpha()
            if scale != 1:
                w, h = img.get_size()
                img = pygame.transform.scale(img, (w * scale, h * scale))
            # Apply the same weakened sprite to all ghost colors
            for color in ghost_colors:
                all_ghost_sprites[color]["weakened"].append(img)
        except pygame.error as e:
            print(f"Could not load {sprite_path}: {e}")
            # Create fallback weakened sprite (blue tint)
            fallback = create_fallback_weakened_sprite(scale)
            for color in ghost_colors:
                all_ghost_sprites[color]["weakened"].append(fallback)
    
    return all_ghost_sprites

def create_fallback_ghost_sprite(color, direction, scale):
    """Create a fallback ghost sprite"""
    size = TILE_SIZE * scale
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    
    color_map = {
        "blue": (0, 0, 255),
        "pink": (255, 192, 203), 
        "orange": (255, 165, 0),
        "red": (255, 0, 0)
    }
    
    ghost_color = color_map.get(color, (255, 0, 0))
    center = size // 2
    radius = size // 2 - 2
    
    # Ghost body
    pygame.draw.circle(surface, ghost_color, (center, center), radius)
    rect_height = radius // 2
    pygame.draw.rect(surface, ghost_color, (center - radius, center, radius * 2, rect_height))
    
    # Eyes
    eye_size = 2
    eye_offset = radius // 3
    pygame.draw.circle(surface, (255, 255, 255), (center - eye_offset, center - eye_offset), eye_size)
    pygame.draw.circle(surface, (255, 255, 255), (center + eye_offset, center - eye_offset), eye_size)
    pygame.draw.circle(surface, (0, 0, 0), (center - eye_offset, center - eye_offset), eye_size // 2)
    pygame.draw.circle(surface, (0, 0, 0), (center + eye_offset, center - eye_offset), eye_size // 2)
    
    return surface

def create_fallback_weakened_sprite(scale):
    """Create a fallback weakened ghost sprite (blue)"""
    size = TILE_SIZE * scale
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    
    center = size // 2
    radius = size // 2 - 2
    
    # Weakened ghost is blue
    pygame.draw.circle(surface, (0, 0, 255), (center, center), radius)
    rect_height = radius // 2
    pygame.draw.rect(surface, (0, 0, 255), (center - radius, center, radius * 2, rect_height))
    
    # Different eyes (worried look)
    eye_size = 2
    eye_offset = radius // 3
    pygame.draw.circle(surface, (255, 255, 255), (center - eye_offset, center - eye_offset), eye_size)
    pygame.draw.circle(surface, (255, 255, 255), (center + eye_offset, center - eye_offset), eye_size)
    pygame.draw.circle(surface, (255, 0, 0), (center - eye_offset, center - eye_offset), eye_size // 2)
    pygame.draw.circle(surface, (255, 0, 0), (center + eye_offset, center - eye_offset), eye_size // 2)
    
    return surface

def create_fallback_eaten_sprite(scale):
    """Create a fallback eaten ghost sprite (just eyes)"""
    size = TILE_SIZE * scale
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    
    center = size // 2
    eye_size = 3
    eye_offset = size // 4
    
    # Just the eyes floating
    pygame.draw.circle(surface, (255, 255, 255), (center - eye_offset, center), eye_size)
    pygame.draw.circle(surface, (255, 255, 255), (center + eye_offset, center), eye_size)
    pygame.draw.circle(surface, (0, 0, 0), (center - eye_offset, center), eye_size // 2)
    pygame.draw.circle(surface, (0, 0, 0), (center + eye_offset, center), eye_size // 2)
    
    return surface

# --- Pathfinding helpers for AI ---
_CACHED_PACMAP = None
_CACHED_PACPOS = None

def compute_distance_map(maze, sx, sy):
    """Compute BFS distance map from (sx, sy) to all reachable tiles.
    Walls get -1, unreachable remain -1.
    """
    rows, cols = len(maze), len(maze[0])
    dist = [[-1 for _ in range(cols)] for _ in range(rows)]
    if not (0 <= sy < rows and 0 <= sx < cols) or maze[sy][sx] == '#':
        return dist
    q = deque()
    dist[sy][sx] = 0
    q.append((sx, sy))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx, ny = x + dx, y + dy
            if 0 <= ny < rows and 0 <= nx < cols and maze[ny][nx] != '#' and dist[ny][nx] == -1:
                dist[ny][nx] = dist[y][x] + 1
                q.append((nx, ny))
    return dist

def get_pacman_distance_map(maze, sx, sy):
    global _CACHED_PACMAP, _CACHED_PACPOS
    if _CACHED_PACPOS == (sx, sy) and _CACHED_PACMAP is not None:
        return _CACHED_PACMAP
    _CACHED_PACMAP = compute_distance_map(maze, sx, sy)
    _CACHED_PACPOS = (sx, sy)
    return _CACHED_PACMAP

def get_neighbors(maze, x, y):
    rows, cols = len(maze), len(maze[0])
    neighbors = {
        "up":    y > 0 and maze[y-1][x] == "#",
        "down":  y < rows-1 and maze[y+1][x] == "#",
        "left":  x > 0 and maze[y][x-1] == "#",
        "right": x < cols-1 and maze[y][x+1] == "#"
    }
    return neighbors

GRID_SCALE = 0.5  
def get_wall_sprite_parts(maze, x, y, sprites):
    rows, cols = len(maze), len(maze[0])
    def is_wall(nx, ny):
        return 0 <= ny < rows and 0 <= nx < cols and maze[ny][nx] == "#"

    left = is_wall(x-1, y)
    right = is_wall(x+1, y)
    up = is_wall(x, y-1)
    down = is_wall(x, y+1)

    parts = []
    tile_x = x * TILE_SIZE * SCALE
    tile_y = y * TILE_SIZE * SCALE

    quad_size = int(TILE_SIZE * SCALE * GRID_SCALE)

    if up:
        if right:
            parts.append((pygame.transform.scale(sprites["bottom_left_outer_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
            if left:
                parts.append((pygame.transform.scale(sprites["bottom_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down :
                    parts.append((pygame.transform.scale(sprites["top_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["top_left_outer_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down :
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
            elif not left :
                parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down:
                    parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["top_left_outer_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                    parts.append((pygame.transform.scale(sprites["bottom_left_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
        if not right:
            parts.append((pygame.transform.scale(sprites["vertical_right_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
            if left:
                parts.append((pygame.transform.scale(sprites["bottom_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down:
                    parts.append((pygame.transform.scale(sprites["top_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["vertical_right_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["bottom_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
            elif not left:
                parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down:
                    parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["vertical_right_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                    parts.append((pygame.transform.scale(sprites["bottom_left_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["bottom_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
    elif not up :
        if right:
            parts.append((pygame.transform.scale(sprites["horizontal_top_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
            if left:
                parts.append((pygame.transform.scale(sprites["horizontal_top_half"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down :
                    parts.append((pygame.transform.scale(sprites["top_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["top_left_outer_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down :
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
            elif not left :
                parts.append((pygame.transform.scale(sprites["top_left_corner"], (quad_size, quad_size)), (tile_x, tile_y)))
                if down:
                    parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["top_left_outer_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                    parts.append((pygame.transform.scale(sprites["bottom_left_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
        elif not right:
            if left:
                parts.append((pygame.transform.scale(sprites["horizontal_top_half"], (quad_size, quad_size)), (tile_x, tile_y)))
                parts.append((pygame.transform.scale(sprites["top_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
                if down:
                    parts.append((pygame.transform.scale(sprites["top_right_outer_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["vertical_right_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                   
                    parts.append((pygame.transform.scale(sprites["horizontal_bottom_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["bottom_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
            elif not left:
                if down:
                    parts.append((pygame.transform.scale(sprites["top_left_corner"], (quad_size, quad_size)), (tile_x, tile_y)))
                    parts.append((pygame.transform.scale(sprites["top_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
                    parts.append((pygame.transform.scale(sprites["vertical_left_half"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["vertical_right_half"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
                elif not down:
                    parts.append((pygame.transform.scale(sprites["squared_top_left_corner"], (quad_size, quad_size)), (tile_x, tile_y)))
                    parts.append((pygame.transform.scale(sprites["squared_top_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y)))
                    parts.append((pygame.transform.scale(sprites["squared_bottom_left_corner"], (quad_size, quad_size)), (tile_x, tile_y + quad_size)))
                    parts.append((pygame.transform.scale(sprites["squared_bottom_right_corner"], (quad_size, quad_size)), (tile_x + quad_size, tile_y + quad_size)))
    return parts

def draw_maze(screen, maze, sprites):
    pellets_remaining = 0
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            px, py = x*TILE_SIZE*SCALE, y*TILE_SIZE*SCALE
            if cell == '#':
                parts = get_wall_sprite_parts(maze, x, y, sprites)
                for img, pos in parts:
                    screen.blit(img, pos)
            elif cell == '.':
                pellets_remaining += 1
                if "pellets" in sprites:
                    screen.blit(sprites["pellets"], (px, py))
                else:
                    center_x = px + TILE_SIZE*SCALE//2
                    center_y = py + TILE_SIZE*SCALE//2
                    pygame.draw.circle(screen, (255, 255, 0), (center_x, center_y), 3)
    return pellets_remaining

class PacMan:
    def __init__(self, maze, sprites, tile_size, scale):
        self.maze = maze
        self.sprites = sprites
        self.tile_size = tile_size
        self.scale = scale
        self.pixel_size = tile_size * scale
        self.score = 0  # Add score tracking
        self.lives = 3  # Track lives for UI

        # find spawn
        spawn = None
        for y, row in enumerate(maze):
            for x, c in enumerate(row):
                if c == '.':
                    spawn = (x, y)
                    break
            if spawn: break
        if not spawn:
            spawn = (1, 1)

        # Remember spawn
        self.spawn_x, self.spawn_y = spawn
        self.grid_x, self.grid_y = spawn
        self.x = self.grid_x * self.pixel_size
        self.y = self.grid_y * self.pixel_size

        # movement state
        self.dir = (0, 0)
        self.pending_dir = (0, 0)
        self.move_cooldown = 0
        self.move_delay = PACMAN_MOVE_DELAY

        # animation state
        self.mouth_timer = 0
        self.mouth_phase = 0.0

    def reset_position(self):
        """Reset Pac-Man to spawn and stop movement."""
        self.grid_x, self.grid_y = self.spawn_x, self.spawn_y
        self.x = self.grid_x * self.pixel_size
        self.y = self.grid_y * self.pixel_size
        self.dir = (0, 0)
        self.pending_dir = (0, 0)
        self.move_cooldown = 0

    def eat_pellet(self):
        """Called when pacman eats a pellet"""
        if self.maze[self.grid_y][self.grid_x] == '.':
            self.maze[self.grid_y][self.grid_x] = ' '  # Remove pellet
            self.score += 100
            return True
        return False

    def eat_ghost(self):
        """Called when pacman eats a ghost"""
        self.score += 400

    def try_move(self, dx, dy):
        nx, ny = self.grid_x + dx, self.grid_y + dy
        rows, cols = len(self.maze), len(self.maze[0])
        if 0 <= ny < rows and 0 <= nx < cols and self.maze[ny][nx] != "#":
            return True
        return False

    def handle_input_event(self, gesture_direction=None):
        if gesture_direction and gesture_direction != (0, 0):
            self.pending_dir = gesture_direction
            return
    
        keys = pygame.key.get_pressed()
        if keys[pygame.K_RIGHT]:
            self.pending_dir = (1, 0)
        elif keys[pygame.K_LEFT]:
            self.pending_dir = (-1, 0)
        elif keys[pygame.K_UP]:
            self.pending_dir = (0, -1)
        elif keys[pygame.K_DOWN]:
            self.pending_dir = (0, 1)

    def update(self):
        # accept pending direction if possible
        if self.pending_dir != (0, 0) and self.try_move(*self.pending_dir):
            self.dir = self.pending_dir
            self.pending_dir = (0, 0)

        if self.dir != (0, 0):
            if self.move_cooldown == 0:
                if self.try_move(*self.dir):
                    self.grid_x += self.dir[0]
                    self.grid_y += self.dir[1]
                    self.x = self.grid_x * self.pixel_size
                    self.y = self.grid_y * self.pixel_size
                    # Check if pacman ate a pellet
                    self.eat_pellet()
                self.move_cooldown = self.move_delay
            else:
                self.move_cooldown -= 1
        self.mouth_timer += 1
        self.mouth_phase = (math.sin(self.mouth_timer * PACMAN_MOUTH_SPEED) + 1) / 2

    def draw(self, surface):
        px = int(self.x)
        py = int(self.y)
        radius = self.pixel_size // 2
        cx, cy = px + radius, py + radius

        pygame.draw.circle(surface, (255, 204, 0), (cx, cy), radius)

        max_angle = math.pi / 4 
        angle = self.mouth_phase * max_angle

        dx, dy = self.dir
        if dx == -1:      # left
            start_angle = math.pi - angle
            end_angle   = math.pi + angle
        elif dx == 1:     # right
            start_angle = -angle
            end_angle   = angle
        elif dy == -1:    # up
            start_angle = -math.pi/2 - angle
            end_angle   = -math.pi/2 + angle
        elif dy == 1:     # down
            start_angle = math.pi/2 - angle
            end_angle   = math.pi/2 + angle
        else:             # default right
            start_angle = -angle
            end_angle   = angle

        mouth_points = [(cx, cy)]
        steps = 30
        for i in range(steps + 1):
            theta = start_angle + (end_angle - start_angle) * i / steps
            x = cx + math.cos(theta) * radius
            y = cy + math.sin(theta) * radius
            mouth_points.append((x, y))

        pygame.draw.polygon(surface, (0, 0, 0), mouth_points)
        
class Cherry:
    def __init__(self, maze, tile_size, scale, image_path):
        self.maze = maze
        self.tile_size = tile_size
        self.scale = scale
        self.pixel_size = tile_size * scale
        self.active = False
        self.grid_x = 0
        self.grid_y = 0
        # Load sprite
        try:
            img = pygame.image.load(image_path).convert_alpha()
            w, h = img.get_size()
            # Scale to one tile
            self.image = pygame.transform.scale(img, (self.pixel_size, self.pixel_size))
        except pygame.error as e:
            # Fallback simple red cherry circle
            surf = pygame.Surface((self.pixel_size, self.pixel_size), pygame.SRCALPHA)
            center = self.pixel_size // 2
            pygame.draw.circle(surf, (220, 0, 0), (center, center), self.pixel_size // 3)
            pygame.draw.line(surf, (0, 160, 0), (center, center - self.pixel_size // 3), (center + self.pixel_size // 6, center - self.pixel_size // 2), 3)
            self.image = surf

    def spawn_random(self):
        floor_tiles = []
        for y, row in enumerate(self.maze):
            for x, c in enumerate(row):
                if c != '#':
                    floor_tiles.append((x, y))
        if floor_tiles:
            self.grid_x, self.grid_y = random.choice(floor_tiles)
            self.active = True

    def set_position(self, gx, gy):
        """Place fruit at a specific grid tile and activate it."""
        self.grid_x = gx
        self.grid_y = gy
        self.active = True

    def consume(self):
        self.active = False

    def draw(self, surface):
        if not self.active:
            return
        px = self.grid_x * self.pixel_size
        py = self.grid_y * self.pixel_size
        surface.blit(self.image, (px, py))

class Ghost:
    def __init__(self, maze, tile_size, scale, ghost_sprites, color, detection_range=6):
        self.maze = maze
        self.tile_size = tile_size
        self.scale = scale
        self.pixel_size = tile_size * scale
        self.ghost_sprites = ghost_sprites
        self.color = color
        self.detection_range = detection_range
        
        # Find spawn position
        spawn_positions = []
        for y, row in enumerate(maze):
            for x, c in enumerate(row):
                if c == '.':
                    spawn_positions.append((x, y))
        
        if spawn_positions:
            spawn_idx = min(len(spawn_positions) - 1, 3)
            self.grid_x, self.grid_y = spawn_positions[spawn_idx]
        else:
            self.grid_x, self.grid_y = 1, 1

        self.x = self.grid_x * self.pixel_size
        self.y = self.grid_y * self.pixel_size

        # movement state
        self.dir = (0, 0)
        self.move_cooldown = 0
        self.move_delay = GHOST_MOVE_DELAY

        # AI state
        self.state = "patrol"  # "patrol", "chase", "weakened", "eaten", "respawning"
        self.target_x = None
        self.target_y = None
        self.last_seen_pacman_x = None
        self.last_seen_pacman_y = None
        
        # patrol behavior
        self.patrol_timer = 0
        self.patrol_direction_change = GHOST_PATROL_DIR_CHANGE
        self.patrol_points = []
        self.patrol_index = 0

        # Animation state
        self.anim_timer = 0
        self.anim_frame = 0
        self.current_direction = "down"
        
        # Weakened state
        self.weakened_timer = 0
        self.weakened_duration = 600  # 10 seconds at 60fps
        self.weakened_warning_time = 180  # Start blinking 3 seconds before end
        self.blink_timer = 0
        
        # Eaten/Respawn state
        self.fall_y_offset = 0
        self.respawn_timer = 0
        self.respawn_delay = 600  # 10 seconds
        self.original_spawn_x = self.grid_x
        self.original_spawn_y = self.grid_y

        # Build patrol waypoints near corners to create varied routes
        self._build_patrol_points()
        # Distribute initial waypoint by color
        color_index_map = {"blue": 0, "pink": 1, "orange": 2, "red": 3}
        self.patrol_index = color_index_map.get(self.color, 0) % max(1, len(self.patrol_points))

    def _is_floor(self, x, y):
        rows, cols = len(self.maze), len(self.maze[0])
        return 0 <= y < rows and 0 <= x < cols and self.maze[y][x] != '#'

    def _find_nearest_floor(self, tx, ty, max_radius=5):
        """Find nearest non-wall tile around (tx, ty)."""
        if self._is_floor(tx, ty):
            return (tx, ty)
        rows, cols = len(self.maze), len(self.maze[0])
        for r in range(1, max_radius + 1):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    x, y = tx + dx, ty + dy
                    if 0 <= y < rows and 0 <= x < cols and self._is_floor(x, y):
                        return (x, y)
        # fallback to current position
        return (self.grid_x, self.grid_y)

    def _build_patrol_points(self):
        rows, cols = len(self.maze), len(self.maze[0])
        approx_points = [
            (int(cols * 0.1), int(rows * 0.1)),
            (int(cols * 0.9)-1, int(rows * 0.1)),
            (int(cols * 0.1), int(rows * 0.9)-1),
            (int(cols * 0.9)-1, int(rows * 0.9)-1),
        ]
        pts = []
        for (tx, ty) in approx_points:
            pts.append(self._find_nearest_floor(tx, ty, max_radius=8))
        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for p in pts:
            if p not in seen:
                unique.append(p)
                seen.add(p)
        self.patrol_points = unique if unique else [(self.grid_x, self.grid_y)]

    def try_move(self, dx, dy):
        nx, ny = self.grid_x + dx, self.grid_y + dy
        rows, cols = len(self.maze), len(self.maze[0])
        if 0 <= ny < rows and 0 <= nx < cols and self.maze[ny][nx] != "#":
            return True
        return False

    def can_see_pacman(self, pacman_x, pacman_y):
        """Check if ghost can see pacman (no walls blocking line of sight)"""
        if self.state in ["eaten", "respawning"]:
            return False
            
        distance = math.sqrt((pacman_x - self.grid_x)**2 + (pacman_y - self.grid_y)**2)
        if distance > self.detection_range:
            return False

        # Use Bresenham's line algorithm to check for walls
        x0, y0 = self.grid_x, self.grid_y
        x1, y1 = pacman_x, pacman_y
        
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy

        x, y = x0, y0
        while True:
            if x == x1 and y == y1:
                return True
            
            if (x != x0 or y != y0) and self.maze[y][x] == '#':
                return False
                
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def get_valid_moves(self):
        """Get list of valid directions the ghost can move"""
        moves = []
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        for dx, dy in directions:
            if self.try_move(dx, dy):
                moves.append((dx, dy))
        return moves

    def is_walkable(self, x, y):
        rows, cols = len(self.maze), len(self.maze[0])
        return 0 <= y < rows and 0 <= x < cols and self.maze[y][x] != '#'

    def moves_from(self, x, y, exclude=None):
        dirs = []
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            if exclude is not None and (dx, dy) == exclude:
                continue
            nx, ny = x + dx, y + dy
            if self.is_walkable(nx, ny):
                dirs.append((dx, dy))
        return dirs

    def choose_chase_direction(self, pacman_x, pacman_y):
        """Choose best direction to chase pacman"""
        valid_moves = self.get_valid_moves()
        if not valid_moves:
            return (0, 0)

        best_move = None
        best_distance = float('inf')
        
        for dx, dy in valid_moves:
            new_x = self.grid_x + dx
            new_y = self.grid_y + dy
            distance = math.sqrt((pacman_x - new_x)**2 + (pacman_y - new_y)**2)
            if distance < best_distance:
                best_distance = distance
                best_move = (dx, dy)
        
        return best_move if best_move else (0, 0)

    def choose_flee_direction(self, pacman_x, pacman_y):
        """Choose a flee direction using BFS distances away from Pac-Man, avoiding dead-ends.
        Prefers moves that increase maze-distance from Pac-Man and that don't lead into corners.
        """
        valid_moves = self.get_valid_moves()
        if not valid_moves:
            return (0, 0)

        # Avoid reversing if possible
        reverse = (-self.dir[0], -self.dir[1])
        candidates = [m for m in valid_moves if m != reverse] or valid_moves

        dist_map = get_pacman_distance_map(self.maze, pacman_x, pacman_y)

        best_move = None
        best_score = -1e9

        for dx, dy in candidates:
            nx, ny = self.grid_x + dx, self.grid_y + dy
            base = dist_map[ny][nx] if 0 <= ny < len(dist_map) and 0 <= nx < len(dist_map[0]) else -1
            if base < 0:
                continue

            # Penalize moving into dead-ends (degree <=1 when excluding going back)
            back = (-dx, -dy)
            degree = len(self.moves_from(nx, ny, exclude=back))
            penalty = 2 if degree <= 1 else 0

            # One-step lookahead: prefer tiles whose next moves keep increasing distance
            lookahead_best = base
            for ndx, ndy in self.moves_from(nx, ny, exclude=back):
                nnx, nny = nx + ndx, ny + ndy
                val = dist_map[nny][nnx] if 0 <= nny < len(dist_map) and 0 <= nnx < len(dist_map[0]) else -1
                if val > lookahead_best:
                    lookahead_best = val

            score = base - penalty + 0.1 * lookahead_best
            # Small noise to break ties
            score += random.uniform(-0.05, 0.05)

            if score > best_score:
                best_score = score
                best_move = (dx, dy)

        return best_move if best_move else random.choice(candidates)

    def choose_patrol_direction(self):
        """Smarter patrol: steer toward patrol waypoints, avoid immediate reversals, add randomness."""
        valid_moves = self.get_valid_moves()
        if not valid_moves:
            return (0, 0)

        # Avoid reversing unless forced
        reverse = (-self.dir[0], -self.dir[1])
        candidates = [m for m in valid_moves if m != reverse]
        if not candidates:
            candidates = valid_moves

        # Occasionally keep going straight to reduce jitter
        if self.dir in candidates and random.random() < 0.6:
            return self.dir

        # If we have patrol targets, bias toward current target
        target = None
        if self.patrol_points:
            target = self.patrol_points[self.patrol_index % len(self.patrol_points)]

        if target is not None:
            tx, ty = target
            best = None
            best_dist = float('inf')
            # Small chance to explore
            explore = random.random() < 0.15
            for dx, dy in candidates:
                nx = self.grid_x + dx
                ny = self.grid_y + dy
                dist = (tx - nx)**2 + (ty - ny)**2
                # choose the move that minimizes distance, with light random tie-breaking
                if explore:
                    # Randomly perturb distance to explore
                    dist *= random.uniform(0.9, 1.2)
                if dist < best_dist - 1e-6:
                    best_dist = dist
                    best = (dx, dy)
                elif abs(dist - best_dist) <= 1e-6 and random.random() < 0.5:
                    best = (dx, dy)
            if best:
                return best

        # Fallback random choice
        return random.choice(candidates)

    def get_direction_name(self, dx, dy):
        """Convert direction tuple to direction name"""
        if dx == 1:
            return "right"
        elif dx == -1:
            return "left"
        elif dy == 1:
            return "down"
        elif dy == -1:
            return "up"
        return "down"  # default

    def make_weakened(self, duration_ticks=None):
        """Make the ghost weakened (vulnerable to pacman)"""
        if self.state != "eaten":
            self.state = "weakened"
            # Allow custom duration (e.g., from cherry power-up)
            if duration_ticks is not None:
                self.weakened_duration = duration_ticks
            self.weakened_timer = self.weakened_duration
            self.blink_timer = 0

    def get_eaten(self):
        """Ghost gets eaten by pacman - starts falling in weakened state"""
        if self.state == "weakened":
            self.state = "eaten"
            self.respawn_timer = self.respawn_delay
            self.fall_y_offset = 0
            # No drawing while eaten
            return True
        return False

    def update(self, pacman):
        """Update ghost AI and movement"""
        # Update timers
        self.anim_timer += 1
        if self.anim_timer >= GHOST_ANIM_FRAME_TICKS:  # Change frame based on tuning
            self.anim_timer = 0
            self.anim_frame = (self.anim_frame + 1) % 2

        # Handle different states
        if self.state == "eaten":
            # Eaten ghosts are invisible; just countdown to respawn
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                # Respawn ghost
                self.state = "patrol"
                self.grid_x = self.original_spawn_x
                self.grid_y = self.original_spawn_y
                self.x = self.grid_x * self.pixel_size
                self.y = self.grid_y * self.pixel_size
                self.fall_y_offset = 0
                self.dir = (0, 0)
            return

        elif self.state == "weakened":
            self.weakened_timer -= 1
            self.blink_timer += 1
            
            if self.weakened_timer <= 0:
                self.state = "patrol"
            
            # Check if pacman caught the ghost
            if (abs(pacman.grid_x - self.grid_x) <= 1 and 
                abs(pacman.grid_y - self.grid_y) <= 1):
                if self.get_eaten():
                    pacman.eat_ghost()
                return

        # Normal AI behavior (patrol/chase)
        if self.state in ["patrol", "chase"]:
            can_see = self.can_see_pacman(pacman.grid_x, pacman.grid_y)
            
            if can_see and self.state != "weakened":
                self.state = "chase"
                self.last_seen_pacman_x = pacman.grid_x
                self.last_seen_pacman_y = pacman.grid_y
                self.target_x = pacman.grid_x
                self.target_y = pacman.grid_y
            elif self.state == "chase" and self.last_seen_pacman_x is not None:
                if self.grid_x == self.last_seen_pacman_x and self.grid_y == self.last_seen_pacman_y:
                    self.state = "patrol"
                    self.last_seen_pacman_x = None
                    self.last_seen_pacman_y = None
            else:
                self.state = "patrol"

        # Choose direction based on state
        if self.state == "chase" and self.target_x is not None:
            new_dir = self.choose_chase_direction(self.target_x, self.target_y)
        elif self.state == "weakened":
            new_dir = self.choose_flee_direction(pacman.grid_x, pacman.grid_y)
        else:
            # Patrol behavior
            self.patrol_timer += 1
            if self.patrol_timer >= self.patrol_direction_change or self.dir == (0, 0):
                new_dir = self.choose_patrol_direction()
                self.patrol_timer = 0
            else:
                new_dir = self.dir

        # Update direction and animation
        if new_dir != (0, 0) and self.try_move(*new_dir):
            self.dir = new_dir
            self.current_direction = self.get_direction_name(*new_dir)
        elif not self.try_move(*self.dir):
            self.dir = self.choose_patrol_direction()
            if self.dir != (0, 0):
                self.current_direction = self.get_direction_name(*self.dir)

        # Move the ghost
        if self.dir != (0, 0) and self.state != "eaten":
            if self.move_cooldown == 0:
                if self.try_move(*self.dir):
                    self.grid_x += self.dir[0]
                    self.grid_y += self.dir[1]
                    self.x = self.grid_x * self.pixel_size
                    self.y = self.grid_y * self.pixel_size
                self.move_cooldown = self.move_delay
            else:
                self.move_cooldown -= 1

    def draw(self, surface):
        """Draw the ghost with appropriate sprite and animation"""
        px = int(self.x)
        py = int(self.y) + self.fall_y_offset

        # When eaten, ghost should vanish immediately (no animation/sprite)
        if self.state == "eaten":
            return

        current_sprite = None
        
        if self.state == "weakened":
            # Show weakened sprite with blinking effect
            time_left = self.weakened_timer
            should_blink = (time_left <= self.weakened_warning_time and 
                           (self.blink_timer // 10) % 2 == 0)  # Blink every 10 frames
            
            if should_blink and len(self.ghost_sprites[self.color]["normal"][self.current_direction]) > 0:
                # Blink back to normal color
                current_sprite = self.ghost_sprites[self.color]["normal"][self.current_direction][self.anim_frame]
            else:
                # Show weakened sprite
                weakened_sprites = self.ghost_sprites[self.color]["weakened"]
                if weakened_sprites:
                    current_sprite = weakened_sprites[self.anim_frame % len(weakened_sprites)]
        else:
            # Normal state - show directional animation
            direction_sprites = self.ghost_sprites[self.color]["normal"][self.current_direction]
            if direction_sprites:
                current_sprite = direction_sprites[self.anim_frame]

        # Draw the sprite
        if current_sprite:
            surface.blit(current_sprite, (px, py))

        # Visual indicators
        if self.state == "chase":
            center_x = px + self.pixel_size // 2
            center_y = py - 5
            pygame.draw.circle(surface, (255, 255, 255), (center_x, center_y), 3)
        elif self.state == "weakened":
            # Show timer indicator
            center_x = px + self.pixel_size // 2
            center_y = py - 8
            time_ratio = self.weakened_timer / self.weakened_duration
            bar_width = 20
            bar_height = 4
            pygame.draw.rect(surface, (255, 0, 0), 
                           (center_x - bar_width//2, center_y, bar_width * time_ratio, bar_height))

# --- Level management and win screen ---
def show_win_screen(surface, score, level, duration_ms=2000):
    start_ticks = pygame.time.get_ticks()
    panel_w = WIDTH * TILE_SIZE * SCALE + PANEL_WIDTH
    panel_h = HEIGHT * TILE_SIZE * SCALE

    title_font = pygame.font.Font(None, 64)
    small_font = pygame.font.Font(None, 32)

    overlay = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))

    text1 = title_font.render("Level Complete!", True, (255, 255, 255))
    text2 = small_font.render(f"Score: {score}", True, (255, 215, 0))
    text3 = small_font.render("Starting next level...", True, (200, 200, 200))

    while pygame.time.get_ticks() - start_ticks < duration_ms:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        surface.blit(overlay, (0, 0))
        cx = panel_w // 2
        cy = panel_h // 2
        surface.blit(text1, (cx - text1.get_width()//2, cy - 60))
        surface.blit(text2, (cx - text2.get_width()//2, cy))
        surface.blit(text3, (cx - text3.get_width()//2, cy + 40))
        pygame.display.flip()
        pygame.time.delay(16)

def start_new_level(keep_score=0, keep_lives=3):
    """Generate a new maze and rebuild entities; preserve score/lives."""
    global maze, pacman, ghosts, fruits, _CACHED_PACMAP, _CACHED_PACPOS
    _CACHED_PACMAP = None
    _CACHED_PACPOS = None

    gen = MazeGenerator(WIDTH, HEIGHT, loop_chance=0.2)
    maze = gen.generate()

    # Recreate Pac-Man and carry over score/lives
    pacman = PacMan(maze, sprites, TILE_SIZE, SCALE)
    pacman.score = keep_score
    pacman.lives = keep_lives

    # Recreate ghosts
    ghosts.clear()
    for i in range(len(ghost_colors)):
        color = ghost_colors[i]
        ghost = Ghost(maze, TILE_SIZE, SCALE, ghost_sprites, color, detection_range=detection_ranges[i])
        ghosts.append(ghost)

    # Spread out ghost spawn positions
    spawn_positions = []
    for y, row in enumerate(maze):
        for x, c in enumerate(row):
            if c == '.':
                spawn_positions.append((x, y))

    if len(spawn_positions) >= len(ghosts) + 1:  # +1 for pacman
        for i, ghost in enumerate(ghosts):
            idx = min(len(spawn_positions) - 1, (i + 1) * max(1, len(spawn_positions) // (len(ghosts) + 1)))
            ghost.grid_x, ghost.grid_y = spawn_positions[idx]
            ghost.x = ghost.grid_x * ghost.pixel_size
            ghost.y = ghost.grid_y * ghost.pixel_size
            ghost.original_spawn_x = ghost.grid_x
            ghost.original_spawn_y = ghost.grid_y

    # Create multiple fruits on tiles a minimum distance away from Pac-Man's spawn
    floor_tiles = [(x, y) for y, row in enumerate(maze) for x, c in enumerate(row) if c != '#']
    pac_spawn = (pacman.spawn_x, pacman.spawn_y)

    def manhattan(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    far_tiles = [t for t in floor_tiles if manhattan(t, pac_spawn) >= MIN_FRUIT_SPAWN_DIST]

    # Fallback: if not enough far tiles, pick the farthest available tiles
    if len(far_tiles) < FRUITS_COUNT:
        candidate_tiles = sorted(floor_tiles, key=lambda t: manhattan(t, pac_spawn), reverse=True)
    else:
        candidate_tiles = far_tiles[:]

    # Select fruit positions with minimum separation from each other
    random.shuffle(candidate_tiles)
    target = min(FRUITS_COUNT, len(candidate_tiles))
    selected_tiles = []

    # First pass: enforce strict separation
    for t in candidate_tiles:
        if len(selected_tiles) >= target:
            break
        if all(manhattan(t, s) >= MIN_FRUIT_SEPARATION for s in selected_tiles):
            selected_tiles.append(t)

    # Second pass (fallback): greedily maximize distance to already selected to fill remaining
    if len(selected_tiles) < target:
        remaining = [t for t in candidate_tiles if t not in selected_tiles]
        while len(selected_tiles) < target and remaining:
            # Choose the tile that maximizes the min distance to any selected tile
            def min_dist_to_selected(tile):
                return min((manhattan(tile, s) for s in selected_tiles), default=9999)
            best_tile = max(remaining, key=min_dist_to_selected)
            selected_tiles.append(best_tile)
            remaining.remove(best_tile)

    fruits = []
    for i, (fx, fy) in enumerate(selected_tiles[:target]):
        img_path = FRUIT_IMAGE_PATHS[i % len(FRUIT_IMAGE_PATHS)]
        fruit = Cherry(maze, TILE_SIZE, SCALE, img_path)
        fruit.set_position(fx, fy)
        fruits.append(fruit)

    return pacman, ghosts, maze, fruits

def show_game_over_screen(surface, score, duration_ms=2000):
    panel_w = WIDTH * TILE_SIZE * SCALE + PANEL_WIDTH
    panel_h = HEIGHT * TILE_SIZE * SCALE
    title_font = pygame.font.Font(None, 64)
    small_font = pygame.font.Font(None, 32)
    overlay = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    text1 = title_font.render("Game Over", True, (255, 80, 80))
    text2 = small_font.render(f"Score: {score}", True, (255, 215, 0))
    text3 = small_font.render("Restarting...", True, (200, 200, 200))
    start = pygame.time.get_ticks()
    while pygame.time.get_ticks() - start < duration_ms:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
        surface.blit(overlay, (0, 0))
        cx = panel_w // 2
        cy = panel_h // 2
        surface.blit(text1, (cx - text1.get_width()//2, cy - 60))
        surface.blit(text2, (cx - text2.get_width()//2, cy))
        surface.blit(text3, (cx - text3.get_width()//2, cy + 40))
        pygame.display.flip()
        pygame.time.delay(16)

def reset_ghosts_to_spawn(ghosts):
    for g in ghosts:
        g.state = "patrol"
        g.grid_x = g.original_spawn_x
        g.grid_y = g.original_spawn_y
        g.x = g.grid_x * g.pixel_size
        g.y = g.grid_y * g.pixel_size
        g.dir = (0, 0)
        g.move_cooldown = 0

# Initialize game
gen = MazeGenerator(WIDTH, HEIGHT, loop_chance=0.2)
maze = gen.generate()
sprites = load_wall_sprites("assets/walls/theme1", scale=SCALE)

# Load ghost sprites from folder structure
ghost_sprites = load_ghost_sprites("assets/ghost", scale=SCALE / 2)

ghost_colors = ["blue", "pink", "orange", "red"]
ghosts = []
detection_ranges = [6, 5, 7, 6]

# Start first level
level = 1
pacman, ghosts, maze, fruits = start_new_level(keep_score=0, keep_lives=3)
gesture_controller = GestureController()
paused = False
pause_button_rect = None

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                paused = not paused
            elif event.key == pygame.K_ESCAPE and paused:
                running = False
            elif event.key == pygame.K_SPACE and not paused:
                for ghost in ghosts:
                    ghost.make_weakened()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if pause_button_rect and pause_button_rect.collidepoint(event.pos):
                paused = not paused

    if gesture_controller.consume_pause_toggle():
        paused = not paused

    pacman.handle_input_event(gesture_controller.direction)
    if not paused:
        pacman.update()
    
    if not paused:
        frightened_duration = 10 * 60
        for fruit in fruits:
            if fruit.active and pacman.grid_x == fruit.grid_x and pacman.grid_y == fruit.grid_y:
                fruit.consume()
                for ghost in ghosts:
                    ghost.make_weakened(frightened_duration)

        for ghost in ghosts:
            ghost.update(pacman)

    screen.fill((0, 0, 0))
    camera_surface = get_camera_surface(gesture_controller)
    pellets_remaining = draw_maze(screen, maze, sprites)
    
    # Draw fruits (if active)
    for fruit in fruits:
        fruit.draw(screen)
    pacman.draw(screen)
    
    for ghost in ghosts:
        ghost.draw(screen)

    if not paused:
        pac_dead = False
        for ghost in ghosts:
            if ghost.state not in ("weakened", "eaten"):
                if pacman.grid_x == ghost.grid_x and pacman.grid_y == ghost.grid_y:
                    pac_dead = True
                    break
        if pac_dead:
            pacman.lives -= 1
            if pacman.lives <= 0:
                show_game_over_screen(screen, pacman.score)
                level = 1
                pacman, ghosts, maze, fruits = start_new_level(keep_score=0, keep_lives=3)
            else:
                pacman.reset_position()
                reset_ghosts_to_spawn(ghosts)

    pause_button_rect = draw_ui_panel(
        screen,
        pacman,
        pellets_remaining,
        ghosts,
        fruits,
        clock,
        paused=paused,
        camera_surface=camera_surface,
        gesture_label=gesture_controller.label,
    )

    if not paused and pellets_remaining == 0:
        show_win_screen(screen, pacman.score, level)
        level += 1
        pacman, ghosts, maze, fruits = start_new_level(keep_score=pacman.score, keep_lives=pacman.lives)

    if paused:
        draw_pause_overlay(screen)
    
    pygame.display.flip()
    clock.tick(60)

gesture_controller.stop()
pygame.quit()
sys.exit()