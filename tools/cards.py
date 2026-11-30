# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==13.0.0", "numpy==2.3.5", "cheerlights-pixel-font==1.0.0"]
# ///
"""Draw the four featured-project cards as square animated GIFs (400 x 400) for the profile README.

uv run tools/cards.py

- images/card-cheerlights.gif: an LED board spelling CheerLights in CheerLights Pixel, sweeping the eleven colors.
- images/card-cable-82.gif: a TV flipping between CABLE 82's real channel screens, with static between them.
- images/card-abode101.gif: the Abode 101 house drawing itself, then its knowledge graph.
- images/card-skills-playground.gif: the playground's Lorenz and Boids demos, drawn from their math.
"""
import io
import math
import pathlib
import random
import urllib.request

import cheerlights_pixel as pixel
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / "images"
S = 400          # card size
SS = 2           # drawn at 2x, then scaled down, for smooth edges
PALETTE = ["#ff0000", "#ffa500", "#ffff00", "#008000", "#00ffff", "#0000ff", "#800080", "#ff00ff", "#ffc0cb", "#ffffff", "#fdf5e6"]
# LED versions: the pure palette values read too dark or too blue as lit dots on black.
LED = {"#ff0000": (255, 40, 30), "#ffa500": (255, 150, 20), "#ffff00": (255, 225, 40), "#008000": (40, 220, 70),
       "#00ffff": (40, 230, 230), "#0000ff": (60, 120, 255), "#800080": (170, 70, 255), "#ff00ff": (255, 50, 220),
       "#ffc0cb": (255, 130, 190), "#ffffff": (245, 245, 235), "#fdf5e6": (255, 222, 170)}


def save_gif(frames, name, ms):
    """One shared palette across frames keeps colors steady and the file small."""
    sheet = Image.new("RGB", (S, S * min(len(frames), 6)))
    for i, f in enumerate(frames[:: max(1, len(frames) // 6)][:6]):
        sheet.paste(f, (0, S * i))
    pal = sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    path = OUT / name
    q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=True, disposal=1)
    print(f"{name}: {len(q)} frames, {path.stat().st_size // 1024} KB")


def down(img):
    return img.resize((S, S), Image.Resampling.LANCZOS)


# ---------- CheerLights: an LED board ----------

def cheerlights():
    lines = ["Cheer", "Lights"]
    cols = [pixel.columns(t) for t in lines]
    pitch, r = 12 * SS, 4 * SS
    grid_w = S * SS // pitch
    frames = []
    n = 44
    for f in range(n):
        img = Image.new("RGB", (S * SS, S * SS), (17, 21, 29))
        d = ImageDraw.Draw(img)
        lit = {}
        # a string of lights along the top, each bulb one CheerLights color, shifting by one every few frames
        for gx in range(1, grid_w - 1, 3):
            c = PALETTE[(gx // 3 + f // 4) % len(PALETTE)]
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1)):
                lit[(gx + dx, 3 + dy)] = LED[c]
        # the words, centered, each letter column in the color of the sweep
        for li, cs in enumerate(cols):
            x0 = (grid_w - len(cs)) // 2
            y0 = 10 + li * 10
            for x, col in enumerate(cs):
                color = LED[PALETTE[(x // 6 + f // 4 + li * 3) % len(PALETTE)]]
                for y in range(8):
                    if col >> y & 1:
                        lit[(x0 + x, y0 + y)] = color
        for gx in range(grid_w):
            for gy in range(grid_w):
                cx, cy = gx * pitch + pitch // 2, gy * pitch + pitch // 2
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=lit.get((gx, gy), (37, 42, 54)))
        frames.append(down(img))
    save_gif(frames, "card-cheerlights.gif", 90)


# ---------- CABLE 82: a TV flipping channels ----------

def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def cable_82():
    base = "https://raw.githubusercontent.com/nothans/cable-82/main/images/"
    screens = [fetch(base + n) for n in ("first-open.png", "guide.png", "jarvis.png")]
    sw, sh = 344, 258                      # the picture, 4:3
    sx, sy = (S - sw) // 2, 46
    rng = random.Random(82)

    def tv(picture):
        img = Image.new("RGB", (S, S), (37, 37, 37))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([sx - 18, sy - 18, sx + sw + 18, sy + sh + 18], radius=28, fill=(20, 20, 20))
        pic = picture.resize((sw, sh), Image.Resampling.LANCZOS)
        mask = Image.new("L", (sw, sh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=18, fill=255)
        img.paste(pic, (sx, sy), mask)
        # the TV's dial, knobs, and the name plate
        d.rectangle([sx - 18, sy + sh + 32, sx + sw + 18, sy + sh + 74], fill=(20, 20, 20))
        for i in range(3):
            cx = sx + sw - 30 - i * 36
            d.ellipse([cx - 11, sy + sh + 42, cx + 11, sy + sh + 64], fill=(60, 60, 60))
        d.rectangle([sx, sy + sh + 46, sx + 120, sy + sh + 60], fill=(21, 133, 181))
        return img

    def static():
        noise = (np.random.default_rng(rng.randrange(1 << 30)).random((sh // 2, sw // 2)) * 255).astype("uint8")
        return Image.fromarray(noise, "L").resize((sw, sh), Image.Resampling.NEAREST).convert("RGB")

    frames = []
    for s in screens:  # each channel first, then the static of turning to the next, so the card opens on a picture
        frames += [tv(s)] * 14
        frames += [tv(static()) for _ in range(3)]
    save_gif(frames, "card-cable-82.gif", 110)


# ---------- Abode 101: the house draws itself, then its knowledge graph ----------

def abode101():
    ground, green, grey = (34, 38, 46), (58, 125, 79), (150, 156, 164)
    # house outline (in 400-unit coordinates), traced in order
    house = [(70, 330), (70, 190), (40, 190), (200, 60), (262, 111), (262, 72), (300, 72), (300, 142), (360, 190), (330, 190), (330, 330), (70, 330)]
    nodes = [(200, 140), (150, 190), (250, 175), (125, 255), (200, 225), (275, 250), (170, 295), (235, 300)]
    edges = [(0, 1), (0, 2), (1, 4), (2, 4), (1, 3), (4, 5), (3, 6), (4, 6), (5, 7), (6, 7), (2, 5)]
    seg_len = [math.dist(house[i], house[i + 1]) for i in range(len(house) - 1)]
    total = sum(seg_len)
    frames, n_house, n_graph, n_hold = [], 18, 22, 14

    def draw(progress_house, n_nodes, n_edges):
        img = Image.new("RGB", (S * SS, S * SS), ground)
        d = ImageDraw.Draw(img)
        for gx in range(0, S, 20):          # the brand's faint dot grid
            for gy in range(0, S, 20):
                d.point((gx * SS, gy * SS), fill=(52, 57, 66))
        remaining = progress_house * total
        for i, L in enumerate(seg_len):
            if remaining <= 0:
                break
            a, b = house[i], house[i + 1]
            t = min(1.0, remaining / L)
            end = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            d.line([(a[0] * SS, a[1] * SS), (end[0] * SS, end[1] * SS)], fill=green, width=7 * SS)
            remaining -= L
        for i, j in edges[:n_edges]:
            d.line([(nodes[i][0] * SS, nodes[i][1] * SS), (nodes[j][0] * SS, nodes[j][1] * SS)], fill=grey, width=4 * SS)
        for k, (x, y) in enumerate(nodes[:n_nodes]):
            c = green if k % 2 == 0 else grey
            d.ellipse([(x - 13) * SS, (y - 13) * SS, (x + 13) * SS, (y + 13) * SS], fill=ground, outline=c, width=5 * SS)
        return down(img)

    for f in range(n_house):
        frames.append(draw((f + 1) / n_house, 0, 0))
    for f in range(n_graph):
        k = f + 1
        frames.append(draw(1, min(len(nodes), k // 2 + 1), max(0, k - 8)))
    # Open on the finished drawing: a still or the first frame (no autoplay, link previews) shows the whole picture.
    frames = [draw(1, len(nodes), len(edges))] * n_hold + frames
    save_gif(frames, "card-abode101.gif", 80)


# ---------- Agent Skills Playground: Lorenz, then Boids ----------

def lorenz_points(n=9000, dt=0.004):
    x, y, z = 0.0, 1.0, 0.0
    pts = []
    for _ in range(n):
        dx, dy, dz = 10 * (y - x), x * (28 - z) - y, x * y - 8 / 3 * z
        x, y, z = x + dx * dt, y + dy * dt, z + dz * dt
        pts.append((x, y, z))
    return np.array(pts)


def playground():
    frames = []
    # Lorenz: the dark style of the demo, the trace colored from violet to magenta as it runs
    p = lorenz_points()
    xs = (p[:, 0] - p[:, 0].min()) / np.ptp(p[:, 0])
    zs = (p[:, 2] - p[:, 2].min()) / np.ptp(p[:, 2])
    px = (40 + xs * 320) * SS
    py = (360 - zs * 300) * SS
    steps = 30
    for f in range(1, steps + 1):
        img = Image.new("RGB", (S * SS, S * SS), (13, 11, 24))
        d = ImageDraw.Draw(img)
        end = int(len(p) * f / steps)
        for i in range(1, end, 3):
            t = i / len(p)
            c = (int(110 + 120 * t), int(80 - 30 * t), int(240 - 40 * t))
            d.line([(px[i - 3 if i >= 3 else 0], py[i - 3 if i >= 3 else 0]), (px[i], py[i])], fill=c, width=2 * SS)
        d.ellipse([px[end - 1] - 6 * SS, py[end - 1] - 6 * SS, px[end - 1] + 6 * SS, py[end - 1] + 6 * SS], fill=(245, 240, 255))
        frames.append(down(img))
    lorenz = frames
    frames = []
    # Boids: orange arrowheads on the demo's light canvas, flocking by separation, alignment, and cohesion
    rng = np.random.default_rng(7)
    n = 60
    pos = rng.random((n, 2)) * S
    vel = (rng.random((n, 2)) - 0.5) * 6

    def step(pos, vel):
        # distances across the wrap-around edges, so flocks hold together as they cross
        diff = pos[:, None, :] - pos[None, :, :]
        diff = (diff + S / 2) % S - S / 2
        dist = np.linalg.norm(diff, axis=2) + np.eye(n) * 1e6
        near = dist < 45
        cnt = near.sum(1, keepdims=True).clip(min=1)
        align = (near[..., None] * vel[None, :, :]).sum(1) / cnt - vel
        cohere = -(near[..., None] * diff).sum(1) / cnt
        sep = (((dist < 24)[..., None]) * diff / dist[..., None] ** 2).sum(1)
        vel = vel + 0.06 * align + 0.003 * cohere + 30 * sep
        speed = np.linalg.norm(vel, axis=1, keepdims=True).clip(min=1e-6)
        vel = vel / speed * np.clip(speed, 3, 4.5)
        return (pos + vel) % S, vel

    for _ in range(250):  # let the flocks form before the first frame
        pos, vel = step(pos, vel)
    for f in range(40):
        pos, vel = step(pos, vel)
        img = Image.new("RGB", (S * SS, S * SS), (250, 249, 246))
        d = ImageDraw.Draw(img)
        for (x, y), (vx, vy) in zip(pos, vel):
            a = math.atan2(vy, vx)
            tip = (x + 12 * math.cos(a), y + 12 * math.sin(a))
            l = (x + 8 * math.cos(a + 2.5), y + 8 * math.sin(a + 2.5))
            r = (x + 8 * math.cos(a - 2.5), y + 8 * math.sin(a - 2.5))
            shade = (200, 70, 15) if (x + y) % 2 < 1 else (225, 120, 20)
            d.polygon([(tip[0] * SS, tip[1] * SS), (l[0] * SS, l[1] * SS), (r[0] * SS, r[1] * SS)], fill=shade)
        frames.append(down(img))
    # Open on the whole attractor, then the flock, then the attractor tracing itself back to whole.
    frames = [lorenz[-1]] * 10 + frames + lorenz
    save_gif(frames, "card-skills-playground.gif", 80)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    cheerlights()
    cable_82()
    abode101()
    playground()
