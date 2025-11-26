import pygame
import math
import time
import random


# importing numpy is optional for sound generation
try:
    import numpy as np # importing numpy
    HAS_NUMPY = True
except Exception:
    HAS_NUMPY = False

pygame.init()
# make audio mixer optional
try:
    pygame.mixer.init()
    MIXER_OK = True
except Exception:
    MIXER_OK = False

# output lookup for assets
WIDTH, HEIGHT = 600, 600
FPS = 60

PIZZA_DISPLAY_SIZE = 500 # the size of the pizza on screen
PIZZA_POS = ((WIDTH - PIZZA_DISPLAY_SIZE) // 2, (HEIGHT - PIZZA_DISPLAY_SIZE) // 2)
CENTER = (WIDTH // 2, HEIGHT // 2)
RADIUS = PIZZA_DISPLAY_SIZE // 2  # Radius of the pizza
TOTAL_SLICES = 8  # 8 slices

HOVER_BRIGHTEN = 40
POP_SCALE = 1.15
POP_DURATION = 0.12
FADE_DURATION = 0.28
SOUND_ENABLED = HAS_NUMPY

# window setup
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Real Pizza Fraction Game")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 40)

# backup pizza surface generator
# if the image fail to load we use this
def generate_pizza_surface(size, seed=None):
    if seed is not None:
        random.seed(seed)
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    outer_r = size // 2
    crust_color = (200, 135, 60)
    sauce_color = (170, 40, 40)
    cheese_color = (246, 217, 108)
    
    # Simple drawing of pizza layers
    pygame.draw.circle(surf, crust_color, (cx, cy), outer_r)
    pygame.draw.circle(surf, sauce_color, (cx, cy), int(outer_r * 0.9))
    pygame.draw.circle(surf, cheese_color, (cx, cy), int(outer_r * 0.85))
    return surf

# real pizza image loading
pizza_img = None
loaded_real_image = False

# path to your pizza image
image_filename = "pizza.webp"



try:
    # Load the image
    raw_img = pygame.image.load(image_filename).convert_alpha()
    
    # Scale to fit display size
    pizza_img = pygame.transform.smoothscale(raw_img, (PIZZA_DISPLAY_SIZE, PIZZA_DISPLAY_SIZE))
    loaded_real_image = True
    print(f"Successfully loaded {image_filename}!")
    
except Exception as e:
    print(f"Could not load {image_filename}. Error: {e}")
    print("Using procedural backup instead. Make sure pizza.webp is in the same folder!")
    pizza_img = generate_pizza_surface(PIZZA_DISPLAY_SIZE)

# pop sound generation
click_sound = None
if SOUND_ENABLED and MIXER_OK:
    try:
        sr = 44100
        dur = 0.12
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        noise = np.random.normal(0, 0.4, t.shape)
        tone = 0.6 * np.sin(2 * np.pi * 1000 * t) * np.exp(-25 * t)
        wave = (noise * 0.4 + tone).astype(np.float32)
        maxv = np.max(np.abs(wave)) or 1.0
        wave = (wave / maxv * 0.9)
        stereo = np.vstack([wave, wave]).T
        sound = np.int16(stereo * 32767)
        click_sound = pygame.sndarray.make_sound(sound)
    except Exception:
        click_sound = None

# slice surfaces generation
# cutting the pizza image into wedge-shaped slices
angle_step = 2 * math.pi / TOTAL_SLICES
slice_surfaces = []

for i in range(TOTAL_SLICES):
    start_angle = i * angle_step
    end_angle = (i + 1) * angle_step

    # transparent mask surface
    mask = pygame.Surface((PIZZA_DISPLAY_SIZE, PIZZA_DISPLAY_SIZE), pygame.SRCALPHA)
    cx = cy = PIZZA_DISPLAY_SIZE / 2
    
    # draw wedge shape
    points = [(cx, cy)]
    segments = 48
    for s in range(segments + 1):
        t = start_angle + (end_angle - start_angle) * (s / segments)
        x = cx + RADIUS * math.cos(t)
        y = cy - RADIUS * math.sin(t)
        points.append((x, y))
    
    # draw the polygon on the mask
    pygame.draw.polygon(mask, (255, 255, 255, 255), points)

    # pizza slice surface
    slice_surf = pizza_img.copy()
    
    # this will keep only the wedge area
    slice_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    
    slice_surfaces.append(slice_surf)

# slice state tracking
slices = []
for i in range(TOTAL_SLICES):
    slices.append({
        "visible": True,
        "pop_start": None,
        "alpha": 255,
        "scale": 1.0,
    })

# utility functions
def pos_to_slice_index(mx, my):
    dx = mx - CENTER[0]
    dy = my - CENTER[1]
    dist = math.hypot(dx, dy)
    
    # click outside pizza
    if dist > RADIUS:
        return None
        
    angle_deg = (math.degrees(math.atan2(-dy, dx)) + 360) % 360
    slice_index = int(angle_deg / (360 / TOTAL_SLICES))
    return slice_index

def brighten_surface(surf, amount):
    tmp = surf.copy()
    overlay = pygame.Surface(tmp.get_size(), pygame.SRCALPHA)
    amt = max(0, min(255, amount))
    overlay.fill((amt, amt, amt, amt // 2))
    tmp.blit(overlay, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return tmp

# main loop
running = True
while running:
    dt = clock.tick(FPS) / 1000.0
    now = time.time()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()

            removed_count = sum(not s["visible"] for s in slices)
            if removed_count == TOTAL_SLICES:
                # reset all slices if all removed
                for s in slices:
                    s["visible"] = True
                    s["alpha"] = 255
                    s["scale"] = 1.0
                    s["pop_start"] = None
                continue

            idx = pos_to_slice_index(mx, my)
            if idx is not None and slices[idx]["visible"] and slices[idx]["pop_start"] is None:
                slices[idx]["pop_start"] = now
                if click_sound:
                    try:
                        click_sound.play()
                    except Exception:
                        pass

    # background color
    screen.fill((255, 245, 230))

    mx, my = pygame.mouse.get_pos()
    hover_idx = pos_to_slice_index(mx, my)

    # draw pizza slices
    for i in range(TOTAL_SLICES):
        s = slices[i]
        if not s["visible"] and s["alpha"] <= 0:
            continue

        base_surf = slice_surfaces[i]

        if hover_idx == i and s["visible"] and s["pop_start"] is None:
            draw_surf = brighten_surface(base_surf, HOVER_BRIGHTEN)
        else:
            draw_surf = base_surf.copy()

        # pop and fade animation
        if s["pop_start"] is not None:
            t_elapsed = now - s["pop_start"]
            if t_elapsed <= POP_DURATION:
                prog = t_elapsed / POP_DURATION
                s["scale"] = 1.0 + (POP_SCALE - 1.0) * prog
                s["alpha"] = 255
            else:
                fade_elapsed = t_elapsed - POP_DURATION
                prog = min(1.0, fade_elapsed / FADE_DURATION)
                s["scale"] = POP_SCALE
                s["alpha"] = int(255 * (1.0 - prog))
                if prog >= 1.0:
                    s["visible"] = False
                    s["pop_start"] = None
                    s["scale"] = 1.0
                    s["alpha"] = 0

            tmp = draw_surf.copy()
            tmp.set_alpha(max(0, min(255, int(s["alpha"]))))

            scaled_w = max(1, int(PIZZA_DISPLAY_SIZE * s["scale"]))
            scaled_h = scaled_w
            tmp = pygame.transform.smoothscale(tmp, (scaled_w, scaled_h))

            pos_x = PIZZA_POS[0] + (PIZZA_DISPLAY_SIZE // 2) - (scaled_w // 2)
            pos_y = PIZZA_POS[1] + (PIZZA_DISPLAY_SIZE // 2) - (scaled_h // 2)
            screen.blit(tmp, (pos_x, pos_y))
        else:
            screen.blit(draw_surf, PIZZA_POS)

    # draw slice lines
    # If the lines look bad on the photo, comment out the next 5th lines
    for i in range(TOTAL_SLICES):
         theta = i * angle_step
         x = CENTER[0] + RADIUS * math.cos(theta)
         y = CENTER[1] - RADIUS * math.sin(theta)
         # Using a slightly transparent black line for the cut
         pygame.draw.line(screen, (0, 0, 0), CENTER, (x, y), 2)
    # draw outer circle
    pygame.draw.circle(screen, (0, 0, 0), CENTER, RADIUS, 2)

    # fraction text display
    removed = sum(not s["visible"] for s in slices)
    remaining = TOTAL_SLICES - removed

    if remaining == TOTAL_SLICES:
        text = f"{remaining}/{TOTAL_SLICES} = 1"
    elif remaining == 0:
        text = f"0/{TOTAL_SLICES} = 0   --   Click anywhere to reset"
    else:
        text = f"{remaining}/{TOTAL_SLICES}"

    text_surf = font.render(text, True, (30, 30, 30))
    screen.blit(text_surf, (WIDTH // 2 - text_surf.get_width() // 2, HEIGHT - 50))

    pygame.display.flip()

pygame.quit()
