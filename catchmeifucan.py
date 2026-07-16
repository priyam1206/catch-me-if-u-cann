import pygame
import random
import math
import ctypes
from ctypes import wintypes

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = pygame.display.Info().current_w, pygame.display.Info().current_h
BOX_SIZE = 25
BOX_SPEED = 60  # Moves as fast as the cursor
DETECTION_RADIUS = 300  # Distance at which the box starts running away
FPS = 30

# Colors
WHITE = (255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)

# Create a borderless transparent window overlay
display_flags = pygame.NOFRAME | pygame.SRCALPHA
screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
pygame.display.set_caption("Chase the Box!")

# Make window transparent and always on top (Windows OS)
hwnd = pygame.display.get_wm_info()["window"]
ctypes.windll.user32.SetWindowLongW(
    hwnd, -20,
    ctypes.windll.user32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20
)
ctypes.windll.user32.SetLayeredWindowAttributes(hwnd, 0, 255, 1)
ctypes.windll.user32.SetWindowPos(
    hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002
)

# Remove mouse grabbing and let the cursor be visible
# pygame.event.set_grab(True)
# pygame.mouse.set_visible(False)

# Function to get the global mouse position using Windows API
def get_global_mouse_position():
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

# Box starting position
box_x = random.randint(0, WIDTH - BOX_SIZE)
box_y = random.randint(0, HEIGHT - BOX_SIZE)

# Main loop
running = True
clock = pygame.time.Clock()

while running:
    clock.tick(FPS)
    screen.fill(TRANSPARENT)
    
    # Get the global mouse position (works even if the window is unfocused)
    mouse_x, mouse_y = get_global_mouse_position()
    
    # Calculate the distance between the mouse and the center of the box
    box_center_x = box_x + BOX_SIZE // 2
    box_center_y = box_y + BOX_SIZE // 2
    distance = math.hypot(mouse_x - box_center_x, mouse_y - box_center_y)
    
    # If the mouse is within the detection radius, move the box away
    if distance < DETECTION_RADIUS:
        angle = math.atan2(box_center_y - mouse_y, box_center_x - mouse_x)
        new_x = box_x + math.cos(angle) * BOX_SPEED
        new_y = box_y + math.sin(angle) * BOX_SPEED
        
        # Constrain the box within the screen bounds
        box_x = max(0, min(WIDTH - BOX_SIZE, new_x))
        box_y = max(0, min(HEIGHT - BOX_SIZE, new_y))
    
    # Draw the box (a hollow white square)
    box_rect = pygame.Rect(box_x, box_y, BOX_SIZE, BOX_SIZE)
    pygame.draw.rect(screen, WHITE, box_rect, 2)
    
    # Check for collision (win if cursor touches any part of the box)
    if box_rect.collidepoint(mouse_x, mouse_y):
        print("You Win!")
        running = False
    
    # Event handling
    for event in pygame.event.get():
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            running = False
    
    pygame.display.update()

pygame.quit()
