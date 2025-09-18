import os
import random
import pygame
import sys

WALL_TILE_SIZE = 8 
GHOST_TILE = 15 
PACMANLIFE_SIZE = 30

TILE_SIZE = 8
SCALE = 5
WIDTH = 21
HEIGHT = 15

pygame.init()
screen = pygame.display.set_mode((WIDTH*TILE_SIZE*SCALE, HEIGHT*TILE_SIZE*SCALE))
pygame.display.set_caption("Pac-Vision Maze")
clock = pygame.time.Clock()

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

    # Top-left
    # Top-right
    # Bottom-left
    # Bottom-right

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
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            px, py = x*TILE_SIZE*SCALE, y*TILE_SIZE*SCALE
            if cell == '#':
                parts = get_wall_sprite_parts(maze, x, y, sprites)
                for img, pos in parts:
                    screen.blit(img, pos)
            elif cell == '.':
                if "pellets" in sprites:
                    screen.blit(sprites["pellets"], (px, py))
                else:
                    center_x = px + TILE_SIZE*SCALE//2
                    center_y = py + TILE_SIZE*SCALE//2
                    pygame.draw.circle(screen, (255, 255, 0), (center_x, center_y), 3)

gen = MazeGenerator(WIDTH, HEIGHT, loop_chance=0.2)
maze = gen.generate()

sprites = load_wall_sprites("assets/walls/theme1", scale=SCALE)


import math
import pygame, sys, os

class PacMan:
    def __init__(self, maze, sprites, tile_size, scale):
        self.maze = maze
        self.sprites = sprites
        self.tile_size = tile_size
        self.scale = scale
        self.pixel_size = tile_size * scale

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

        self.grid_x, self.grid_y = spawn
        self.x = self.grid_x * self.pixel_size
        self.y = self.grid_y * self.pixel_size

        # movement state
        self.dir = (0, 0)
        self.pending_dir = (0, 0)
        self.move_cooldown = 0
        self.move_delay = 6

        # animation state
        self.mouth_timer = 0
        self.mouth_phase = 0.0

    def try_move(self, dx, dy):
        nx, ny = self.grid_x + dx, self.grid_y + dy
        rows, cols = len(self.maze), len(self.maze[0])
        if 0 <= ny < rows and 0 <= nx < cols and self.maze[ny][nx] != "#":
            return True
        return False

    def handle_input_event(self):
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
                self.move_cooldown = self.move_delay
            else:
                self.move_cooldown -= 1
        self.mouth_timer += 1
        self.mouth_phase = (math.sin(self.mouth_timer * 0.2) + 1) / 2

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




pacman = PacMan(maze, sprites, TILE_SIZE, SCALE)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    pacman.handle_input_event()
    pacman.update()

    screen.fill((0, 0, 0))
    draw_maze(screen, maze, sprites)
    pacman.draw(screen)
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
