import pygame
import sys
import os

# Plus 1
WALL_TILE_SIZE = 8 
GHOST_TILE = 15 
PACMANLIFE_SIZE = 30

# Not Plus 1 
PACMAN_SIZE = 32

# sprite tile size
TILE_SIZE = 15
SCALE = 3       # scale up to see better
MARGIN = 8

pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Sprite Sheet Viewer")

# Load sprite sheet
sprite_sheet = pygame.image.load("assets/Sprites.png").convert_alpha()

# Function to slice
def get_sprite(x, y, size):
    sprite = pygame.Surface((size, size), pygame.SRCALPHA)
    sprite.blit(sprite_sheet, (0, 0), (x, y, size, size))
    return sprite

# Prepare folder to save sprites
output_dir = "output_sprites"
os.makedirs(output_dir, exist_ok=True)

# Extract all tiles & save
sprites = []
sheet_width, sheet_height = sprite_sheet.get_size()
index = 1

for y in range(0, sheet_height, TILE_SIZE + 1):
    for x in range(0, sheet_width, TILE_SIZE + 1):
        tile = get_sprite(x, y, TILE_SIZE)
        sprites.append(tile)
        filename = os.path.join(output_dir, f"sprite_{index}.png")
        pygame.image.save(tile, filename)
        print(f"Saved {filename}")
        index += 1

pygame.quit()
sys.exit()
