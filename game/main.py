import os, random, pygame, sys, math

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


WALL_TILE_SIZE = 8 
GHOST_TILE = 15 
PACMANLIFE_SIZE = 30

TILE_SIZE = 8
SCALE = 5
WIDTH = 21
HEIGHT = 15

pygame.init()
font = pygame.font.Font(None, 36) 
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

class PacMan:
    def __init__(self, maze, sprites, tile_size, scale):
        self.maze = maze
        self.sprites = sprites
        self.tile_size = tile_size
        self.scale = scale
        self.pixel_size = tile_size * scale
        self.score = 0  # Add score tracking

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
                    # Check if pacman ate a pellet
                    self.eat_pellet()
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
        self.move_delay = 8

        # AI state
        self.state = "patrol"  # "patrol", "chase", "weakened", "eaten", "respawning"
        self.target_x = None
        self.target_y = None
        self.last_seen_pacman_x = None
        self.last_seen_pacman_y = None
        
        # patrol behavior
        self.patrol_timer = 0
        self.patrol_direction_change = 60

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
        """Choose direction to flee from pacman when weakened"""
        valid_moves = self.get_valid_moves()
        if not valid_moves:
            return (0, 0)

        best_move = None
        best_distance = 0
        
        for dx, dy in valid_moves:
            new_x = self.grid_x + dx
            new_y = self.grid_y + dy
            distance = math.sqrt((pacman_x - new_x)**2 + (pacman_y - new_y)**2)
            if distance > best_distance:
                best_distance = distance
                best_move = (dx, dy)
        
        return best_move if best_move else (0, 0)

    def choose_patrol_direction(self):
        """Choose direction for patrol behavior"""
        valid_moves = self.get_valid_moves()
        if not valid_moves:
            return (0, 0)

        # Prefer to continue in current direction if possible
        if self.dir in valid_moves and random.random() < 0.7:
            return self.dir

        return random.choice(valid_moves)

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

    def make_weakened(self):
        """Make the ghost weakened (vulnerable to pacman)"""
        if self.state != "eaten":
            self.state = "weakened"
            self.weakened_timer = self.weakened_duration
            self.blink_timer = 0

    def get_eaten(self):
        """Ghost gets eaten by pacman - starts falling in weakened state"""
        if self.state == "weakened":
            self.state = "eaten"
            self.respawn_timer = self.respawn_delay
            self.fall_y_offset = 0
            # Keep using weakened sprites while falling
            return True
        return False

    def update(self, pacman):
        """Update ghost AI and movement"""
        # Update timers
        self.anim_timer += 1
        if self.anim_timer >= 15:  # Change frame every 15 ticks
            self.anim_timer = 0
            self.anim_frame = (self.anim_frame + 1) % 2

        # Handle different states
        if self.state == "eaten":
            # Ghost is falling and will respawn
            self.fall_y_offset += 3  # Fall speed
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
                self.get_eaten()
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

        # Don't draw if completely off screen (respawning)
        if self.state == "eaten" and self.fall_y_offset > HEIGHT * TILE_SIZE * SCALE:
            return

        current_sprite = None
        
        if self.state == "eaten":
            # Show weakened sprite while falling (no separate eaten sprites)
            weakened_sprites = self.ghost_sprites[self.color]["weakened"]
            if weakened_sprites:
                current_sprite = weakened_sprites[self.anim_frame % len(weakened_sprites)]
        elif self.state == "weakened":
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

# Initialize game
gen = MazeGenerator(WIDTH, HEIGHT, loop_chance=0.2)
maze = gen.generate()
sprites = load_wall_sprites("assets/walls/theme1", scale=SCALE)

# Load ghost sprites from folder structure
ghost_sprites = load_ghost_sprites("assets/ghost", scale=SCALE / 2)

ghost_colors = ["blue", "pink", "orange", "red"]
ghosts = []
detection_ranges = [6, 5, 7, 6]


pacman = PacMan(maze, sprites, TILE_SIZE, SCALE)

for i in range(4):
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
        spawn_idx = min(len(spawn_positions) - 1, (i + 1) * max(1, len(spawn_positions) // (len(ghosts) + 1)))
        ghost.grid_x, ghost.grid_y = spawn_positions[spawn_idx]
        ghost.x = ghost.grid_x * ghost.pixel_size
        ghost.y = ghost.grid_y * ghost.pixel_size
        ghost.original_spawn_x = ghost.grid_x
        ghost.original_spawn_y = ghost.grid_y

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            # Test weakened mode with SPACE key
            if event.key == pygame.K_SPACE:
                for ghost in ghosts:
                    ghost.make_weakened()

    pacman.handle_input_event()
    pacman.update()
    
    # Update all ghosts
    for ghost in ghosts:
        ghost.update(pacman)

    screen.fill((0, 0, 0))
    pellets_remaining = draw_maze(screen, maze, sprites)
    pacman.draw(screen)
    
    # Draw all ghosts
    for ghost in ghosts:
        ghost.draw(screen)
    
    # Draw score and game info
    draw_game_info(screen, pacman.score, pellets_remaining)
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()