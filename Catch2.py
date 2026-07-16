# floating_box_always_on_top.py
import pygame
import random
import math
import ctypes
from ctypes import wintypes
import time
import sys
import threading

if sys.platform != "win32":
    raise RuntimeError("This script is Windows-only (uses Win32 APIs).")

pygame.init()

# ---------- Config ----------
WIDTH, HEIGHT = pygame.display.Info().current_w, pygame.display.Info().current_h
BOX_SIZE = 30
DETECTION_RADIUS = 300
SPEED_PX_PER_SEC = 2500.0

# Choose a color to be treated as transparent (color-key).
COLORKEY = (0, 0, 0)   # black is transparent
WHITE = (255, 255, 255)

# ---------- Create a borderless window (color-key approach) ----------
display_flags = pygame.NOFRAME
screen = pygame.display.set_mode((WIDTH, HEIGHT), display_flags)
pygame.display.set_caption("")

# ---------- Win32 overlay tweaks ----------
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000   # do not activate when shown / clicked

hwnd = pygame.display.get_wm_info().get("window")
if not hwnd:
    raise RuntimeError("Could not get window handle.")

# Add layered + transparent (click-through) + toolwindow + noactivate
old_exstyle = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
new_exstyle = old_exstyle | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_exstyle)

# Constants for SetWindowPos flags
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

# Make window topmost and do NOT activate it (so it won't steal focus)
ctypes.windll.user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                                  SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)

# Set the color-key to be transparent (use LWA_COLORKEY = 0x1)
LWA_COLORKEY = 0x00000001
ctypes.windll.user32.SetLayeredWindowAttributes(hwnd, 0x000000, 0, LWA_COLORKEY)

# ---------- Background thread to keep overlay topmost ----------
# Some applications temporarily reorder windows when clicked.
# Re-assert topmost from a background thread so the overlay reliably returns on top.
def keep_window_topmost(interval=0.1):
    flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW
    while True:
        try:
            ctypes.windll.user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, flags)
        except Exception:
            pass
        time.sleep(interval)

# start the thread as a daemon so it doesn't block exit
top_thread = threading.Thread(target=keep_window_topmost, args=(0.1,), daemon=True)
top_thread.start()

# ---------- Helper: global mouse position via Win32 ----------
def get_global_mouse_position():
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

def clamp(v, a, b):
    return max(a, min(b, v))

# ---------- Box initial position ----------
box_x = random.uniform(0, WIDTH - BOX_SIZE)
box_y = random.uniform(0, HEIGHT - BOX_SIZE)

clock = pygame.time.Clock()
running = True
last_time = time.time()

# Main loop: draw only the box; background filled with COLORKEY each frame
while running:
    now = time.time()
    dt = now - last_time
    last_time = now

    # Fill entire surface with the color-key (becomes transparent)
    screen.fill(COLORKEY)

    # Global mouse
    mx, my = get_global_mouse_position()

    # Box center & distance to cursor
    center_x = box_x + BOX_SIZE / 2.0
    center_y = box_y + BOX_SIZE / 2.0
    dx = center_x - mx
    dy = center_y - my
    distance = math.hypot(dx, dy)

    # If cursor too close, move box away using delta-time
    if distance < DETECTION_RADIUS:
        angle = math.atan2(dy, dx)
        box_x += math.cos(angle) * SPEED_PX_PER_SEC * dt
        box_y += math.sin(angle) * SPEED_PX_PER_SEC * dt
        box_x = clamp(box_x, 0, WIDTH - BOX_SIZE)
        box_y = clamp(box_y, 0, HEIGHT - BOX_SIZE)

    # Draw hollow white box (only visible thing)
    rect = pygame.Rect(int(box_x), int(box_y), BOX_SIZE, BOX_SIZE)
    pygame.draw.rect(screen, WHITE, rect, 2)

    # Quit when cursor touches box (same as original)
    if rect.collidepoint(mx, my):
        running = False

    # Minimal event handling (allow Esc to quit)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    # Re-affirm topmost briefly on the main thread too (cheap)
    ctypes.windll.user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                                      SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    pygame.display.update()
    clock.tick(0)  # unlimited FPS

pygame.quit()
