"""A Dutch tulip field at sunrise, with "I love you" in 222 languages drifting over it.

Near tulips are real goblet flowers (three outer and three inner tepals, waxy highlights, a dark
basal blotch, blue-green leaves) that sway in the wind; the rows run on as coloured stripes to a
tree line and a windmill on the horizon. Everything on the ground is "love you" letters.

CLI:  py tulip_field.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from love_common import (Camera, LetterGrid, Stage, TAU, contact_shade, mix, normalize, run, shade,
                         smoothstep)

SEED = 11
ROW_SPACING = 0.30           # metres between rows
PLANT_SPACING = 0.11         # metres between plants in a row
ROWS_PER_BAND = 5
NEAR_ROWS = 7                # detailed rows each side of the camera
NEAR_DEPTH = (0.55, 4.6)     # detailed plants live in this range of z
CAMERA_HEIGHT = 0.85
CAMERA_X = 0.15              # walk between two rows
CAMERA_TILT = 0.30
DOLLY = 0.55                 # metres the camera moves forward over the reel
CHAR_SIZE = 7
BRIGHTNESS = 1.55
BUTTERFLIES = 40

BANDS = ((206, 18, 34), (252, 196, 22), (240, 104, 158), (246, 240, 228), (122, 40, 146), (246, 112, 22))
LEAF, LEAF_BLOOM, STEM = (58, 102, 76), (120, 150, 120), (82, 126, 70)
SOIL, FOLIAGE = (70, 50, 36), (52, 92, 46)
SKY_TOP, SKY_LOW, SUN = (52, 96, 156), (236, 186, 150), (255, 236, 200)
HAZE = (214, 196, 186)
HIGHLIGHT = (255, 244, 200)
LIGHT = normalize([0.5, 0.65, -0.55])
SUN_DIR = normalize([0.45, 0.25, 1.0])        # low sun ahead and to the right: tulips glow


def band_color(x):
    row = np.floor(np.asarray(x) / ROW_SPACING + 0.5).astype(int)
    return np.asarray(BANDS, float)[(row // ROWS_PER_BAND + 2) % len(BANDS)]


class TulipField(Stage):
    INTRO_SECONDS = 9.0
    LOOP_SECONDS = 16.0       # intro + loop = the 25 s reel
    TITLE = "I love you"
    BACKGROUND = (60, 90, 130)

    def __init__(self, width, height, portrait=False):
        super().__init__(width, height, portrait)
        rng = np.random.default_rng(SEED)
        fov = 1.25 if portrait else 1.45                       # horizontal field of view, radians
        focal = (width / 2) / math.tan(fov / 2)
        self.camera = Camera((width / 2, height * (0.40 if portrait else 0.42)), focal, 1.0,
                             (CAMERA_X, CAMERA_HEIGHT, 1.0))
        self.camera.set(0.0, CAMERA_TILT)
        self.grid = LetterGrid(width, height, self.k, {"tulip": "loveyou", "field": "i love you "},
                               fill=0.40, char_size=CHAR_SIZE)
        self.text_k = self.k * (1.2 if portrait else 1.0)
        self._build_plants(rng)
        self._build_background(rng)
        self._build_butterflies(rng)
        self.cell_noise = rng.random((self.grid.rows, self.grid.cols))

    def place(self, z_cam):
        """Camera standing at depth z_cam, looking along the rows."""
        self.camera.target = np.array([CAMERA_X, CAMERA_HEIGHT, z_cam + 1.0])
        self.camera.set(0.0, CAMERA_TILT)

    # ---- one tulip
    def _tulip(self, rng, base, color, step):
        pos, nrm, col, lever, kind = [], [], [], [], []
        stem_h = rng.uniform(0.28, 0.40)
        lean = rng.normal(0, 0.06, 2)
        s = np.linspace(0, 1, max(4, math.ceil(stem_h / step)))
        centre = base + np.stack([lean[0] * s ** 2 * stem_h, s * stem_h, lean[1] * s ** 2 * stem_h], axis=1)
        r = max(0.0035, 0.6 * step)
        ang = np.linspace(0, TAU, 6, endpoint=False)
        ring = np.stack([np.cos(ang), np.zeros(6), np.sin(ang)], axis=1)
        p = centre[:, None] + r * ring[None]
        pos.append(p.reshape(-1, 3)), nrm.append(np.broadcast_to(ring, p.shape).reshape(-1, 3))
        col.append(np.tile(STEM, (p.size // 3, 1))), lever.append(np.repeat(s ** 2, 6)), kind.append(np.zeros(p.size // 3))
        top = centre[-1]
        # the flower: six tepals around the axis, a goblet that is widest below the middle
        height = rng.uniform(0.060, 0.075)
        radius = height * rng.uniform(0.30, 0.35)
        flare = rng.uniform(0.0, 0.25)
        nu = max(5, math.ceil(height / step) + 2)
        nv = max(5, math.ceil(radius * 2.2 / step) + 2)
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
        spin = rng.uniform(0, TAU)
        blotch = np.array([250, 210, 40]) if color[0] > 200 and color[1] < 60 else np.array([30, 30, 34])
        for k in range(6):
            inner = k % 2 == 1
            th = spin + k * TAU / 6
            span = (TAU / 6) * 0.62 * (1 - 0.45 * u ** 3)
            uu = u * (1 - 0.10 * v ** 2)
            prof = np.sin(np.pi * np.clip(0.08 + 0.62 * uu, 0, 1)) ** 0.45 + flare * uu ** 4
            rr = radius * prof * (0.92 if inner else 1.0) * (1 + 0.05 * (1 - v ** 2))
            a = th + v * span
            pt = top + np.stack([rr * np.cos(a), height * uu, rr * np.sin(a)], axis=-1)
            n = normalize(np.cross(np.gradient(pt, axis=0), np.gradient(pt, axis=1)))
            tone = (0.55 + 0.45 * smoothstep(0.0, 0.35, uu)) * (0.93 + 0.07 * np.cos(v * 12))
            edge = 1 - 0.35 * smoothstep(0.75, 1.0, np.abs(v)) * (0.4 if inner else 1.0)
            c = np.asarray(color) * (tone * edge)[..., None] * (0.78 if inner else 1.0)
            c = mix(c, blotch, smoothstep(0.18, 0.0, uu) * 0.85)
            c = mix(c, np.minimum(np.asarray(color) * 1.25 + 20, 255), smoothstep(0.85, 1.0, uu) * 0.4)
            pos.append(pt.reshape(-1, 3)), nrm.append(n.reshape(-1, 3)), col.append(c.reshape(-1, 3))
            lever.append(np.ones(pt.size // 3)), kind.append(np.ones(pt.size // 3))
        # two broad, arching, wavy leaves
        for k in range(2):
            a = rng.uniform(0, TAU)
            length = rng.uniform(0.17, 0.26)
            width = rng.uniform(0.035, 0.05)
            out = np.array([math.cos(a), 0, math.sin(a)])
            across = np.array([-math.sin(a), 0, math.cos(a)])
            lu, lv = np.meshgrid(np.linspace(0, 1, max(4, math.ceil(length / step) + 1)),
                                 np.linspace(-1, 1, max(3, math.ceil(width * 2 / step) + 1)), indexing="ij")
            w = width * np.sin(np.pi * np.clip(lu, 0, 1) ** 0.6) * (1 - 0.3 * lu)
            rise = 0.9 * length * np.sin(lu * 1.6) - 0.35 * length * lu ** 2
            spread = 0.25 * length * lu ** 1.5
            wave = 0.004 * np.sin(lu * 30) * np.abs(lv)
            pt = (base + (spread[..., None] * out) + (lv * w)[..., None] * across
                  + (rise + 0.25 * width * lv ** 2 + wave)[..., None] * np.array([0, 1.0, 0]))
            n = normalize(np.cross(np.gradient(pt, axis=0), np.gradient(pt, axis=1)))
            c = mix(LEAF, LEAF_BLOOM, np.clip(0.25 + 0.5 * np.abs(lv) + 0.2 * lu, 0, 1))
            pos.append(pt.reshape(-1, 3)), nrm.append(n.reshape(-1, 3)), col.append(c.reshape(-1, 3))
            lever.append((lu ** 2 * 0.4).reshape(-1)), kind.append(np.full(pt.size // 3, 2.0))
        return pos, nrm, col, lever, kind

    def _build_plants(self, rng):
        cam_z = np.array([CAMERA_X, CAMERA_HEIGHT, 0.0])
        rows = np.arange(-NEAR_ROWS, NEAR_ROWS + 1)
        pos, nrm, col, lever, kind, plant, grow = [], [], [], [], [], [], []
        plant_xz = []
        cell = self.grid.cell_w
        for row in rows:
            x0 = row * ROW_SPACING
            color = band_color(x0)
            for z0 in np.arange(NEAR_DEPTH[0], NEAR_DEPTH[1], PLANT_SPACING):
                base = np.array([x0 + rng.normal(0, 0.02), 0.0, z0 + rng.normal(0, 0.02)])
                depth = max(0.45, np.linalg.norm(base - cam_z) - DOLLY)
                if abs(base[0] - CAMERA_X) / max(depth, 0.2) > 1.2:   # well outside the view
                    continue
                step = max(0.0035, 0.75 * cell * depth / self.camera.focal)
                tint = np.clip(np.asarray(color) * rng.uniform(0.85, 1.08), 0, 255)
                parts = self._tulip(rng, base, tint, step)
                n = sum(len(p) for p in parts[0])
                for dst, src in zip((pos, nrm, col, lever, kind), parts):
                    dst.extend(src)
                plant.append(np.full(n, len(plant_xz)))
                grow.append(np.full(n, 0.10 + 0.45 * (z0 - NEAR_DEPTH[0]) / (NEAR_DEPTH[1] - NEAR_DEPTH[0])
                                    + rng.uniform(0, 0.08)))
                plant_xz.append((base[0], base[2], rng.uniform(0, TAU)))
        self.p_pos = np.concatenate(pos)
        self.p_nrm = np.concatenate(nrm)
        self.p_col = np.concatenate(col).astype(np.float32)
        self.p_lever = np.concatenate(lever)
        self.p_kind = np.concatenate(kind)
        self.p_plant = np.concatenate(plant)
        self.p_grow = np.concatenate(grow)
        self.plant_xz = np.array(plant_xz)
        self.plant_count = len(plant_xz)

    def _build_background(self, rng):
        """Sunrise sky, a tree line and a windmill on the horizon (out of the letter grid: far away)."""
        w, h = self.size
        cam = self.camera
        horizon = cam.project(np.array([CAMERA_X, 0.0, 4000.0]))[1]
        gw, gh = 200, max(2, round(200 * h / w))
        x, y = np.meshgrid(np.linspace(0, 1, gw), np.linspace(0, 1, gh), indexing="ij")
        hy = horizon / h
        sky = mix(SKY_TOP, SKY_LOW, smoothstep(0.0, hy, y) ** 1.5)
        sx, sy = 0.74, hy - 0.06
        glow = np.exp(-(((x - sx) * w / h) ** 2 + (y - sy) ** 2) / 0.004)
        halo = np.exp(-(((x - sx) * w / h) ** 2 + (y - sy) ** 2) / 0.08)
        clouds = np.zeros_like(x)
        for _ in range(9):
            cx, cy, r = rng.uniform(0, 1), rng.uniform(0.05, hy - 0.08), rng.uniform(0.05, 0.14)
            clouds += np.exp(-(((x - cx) * w / h / 2.4) ** 2 + ((y - cy) / 0.35) ** 2) / r ** 2) * 0.3
        color = sky * 0.82 + glow[..., None] * np.asarray(SUN) * 0.8 + halo[..., None] * np.array([60, 34, 8])
        color = mix(color, np.array([240, 222, 214]), np.clip(clouds, 0, 0.35))
        color = mix(color, HAZE, smoothstep(hy - 0.01, hy + 0.06, y))
        color *= (1 - 0.45 * np.exp(-((y - 0.09) / 0.07) ** 2))[..., None]      # keep the title readable
        small = pygame.surfarray.make_surface(np.clip(color, 0, 255).astype(np.uint8))
        layer = pygame.transform.smoothscale(small, (w, h))
        # tree line and windmill silhouettes
        tree = (96, 112, 104)
        pts = [(0, horizon)]
        for i in range(0, w + 20, max(4, round(10 * self.k))):
            pts.append((i, horizon - (6 + 10 * abs(math.sin(i * 0.013) * math.sin(i * 0.051 + 1))) * self.k))
        pts.append((w, horizon))
        pygame.draw.polygon(layer, tree, pts)
        mx, base = w * 0.22, horizon - 4 * self.k
        tw, th = 14 * self.k, 50 * self.k
        pygame.draw.polygon(layer, (84, 84, 92), [(mx - tw, base), (mx + tw, base), (mx + tw * 0.5, base - th),
                                                  (mx - tw * 0.5, base - th)])
        hub = (mx, base - th)
        for k in range(4):
            a = 0.4 + k * math.pi / 2
            tip = (hub[0] + 46 * self.k * math.cos(a), hub[1] + 46 * self.k * math.sin(a))
            pygame.draw.line(layer, (84, 84, 92), hub, tip, max(2, round(5 * self.k)))
        self.background = layer.convert()
        self.horizon = horizon

    def _build_butterflies(self, rng):
        order = rng.permutation(len(self.langs))
        self.butterflies = []
        for i in range(BUTTERFLIES):
            lang = int(order[i % len(order)])
            color = mix((255, 255, 255), (255, 226, 236), rng.random())
            self.butterflies.append(dict(lang=lang, x=rng.uniform(-2.5, 2.5), y=rng.uniform(0.45, 1.3),
                                         z=rng.uniform(1.2, 9.0), speed=rng.uniform(0.04, 0.12) * rng.choice((-1, 1)),
                                         flutter=rng.uniform(0, TAU), appear=rng.uniform(0.4, 0.95),
                                         surf=self.phrase(lang, 26 * self.text_k, color)))
        self.highlight: dict[int, pygame.Surface] = {}

    # ---- per frame
    def draw(self, seconds):
        phase, t = self.timing(seconds)
        total = self.INTRO_SECONDS + self.LOOP_SECONDS
        z_cam = DOLLY * float(smoothstep(0.0, 1.0, seconds / total))
        self.place(z_cam)
        cam = self.camera
        g = self.grid
        self.canvas.blit(self.background, (0, 0))

        # near tulips, growing in a wave away from the camera, swaying in the breeze
        visible = self.p_grow <= t
        pos = self.p_pos[visible].copy()
        plant = self.p_plant[visible]
        px, pz, off = self.plant_xz[plant].T
        gust = 0.022 * np.sin(1.9 * seconds + 0.9 * pz + 0.6 * px + off) + 0.010 * np.sin(3.7 * seconds + off)
        pos[:, 0] += gust * self.p_lever[visible]
        pos[:, 2] += 0.4 * gust * self.p_lever[visible]
        nrm, col, kind = self.p_nrm[visible], self.p_col[visible], self.p_kind[visible]
        sx, sy, depth = cam.project(pos)
        ahead = depth > 0.06
        lit = shade(pos[ahead], nrm[ahead], col[ahead], cam.eye, LIGHT, ambient=0.40, shine=0.30, power=40)
        view = normalize(cam.eye - pos[ahead])
        facing = np.sign(np.einsum("ij,ij->i", nrm[ahead], view))[:, None]
        through = np.maximum(-(nrm[ahead] * facing) @ SUN_DIR, 0) * (kind[ahead] == 1)
        lit = lit + col[ahead] * (0.8 * through)[:, None]
        sx, sy, depth = sx[ahead], sy[ahead], depth[ahead]
        if len(depth) == 0:                                    # nothing has sprouted yet
            sx, sy, depth = np.array([-1.0]), np.array([-1.0]), np.array([np.inf])
            lit = np.zeros((1, 3))
        front = g.nearest(sx, sy, depth)
        solid = front >= 0
        idx = np.maximum(front, 0)
        near = np.where(solid, depth[idx], np.inf)
        obj = lit[idx]

        # the rest of the field: every cell's ray meets the ground
        rays = cam.rays(g.px, g.py)
        down = rays[..., 1] < -1e-4
        hit_t = np.where(down, -cam.eye[1] / np.where(down, rays[..., 1], -1.0), np.inf)
        hx = cam.eye[0] + rays[..., 0] * np.where(down, hit_t, 0)
        hz = cam.eye[2] + rays[..., 2] * np.where(down, hit_t, 0)
        ground_depth = np.where(down, ((np.stack([hx, np.zeros_like(hx), hz], -1) - cam.target) @ cam.rot.T)[..., 2]
                                + cam.distance, np.inf)
        footprint = np.maximum(hit_t * g.cell_w / cam.focal, 1e-4)
        across = np.abs(((hx / ROW_SPACING) + 0.5) % 1.0 - 0.5) * ROW_SPACING
        fill = 0.05 + 0.10 * smoothstep(2.0, 30.0, hz)                 # flowers close the gaps far away
        cover = np.clip((fill - across) / footprint + 0.5, 0, 1)
        bloom = smoothstep(0.10 + 0.5 * smoothstep(2, 40, hz), 0.25 + 0.6 * smoothstep(2, 40, hz), t)
        flower = band_color(hx) * (0.70 + 0.30 * self.cell_noise[..., None])
        between = mix(SOIL, FOLIAGE, smoothstep(0.5, 6.0, hz))
        far = smoothstep(NEAR_DEPTH[1] - 0.8, NEAR_DEPTH[1] + 0.6, hz)
        field = mix(between, mix(FOLIAGE, flower, bloom), cover * far)
        light = 0.75 + 0.25 * self.cell_noise
        field = field * light[..., None]
        field = mix(field, HAZE, smoothstep(8.0, 160.0, hz) * 0.85)
        use_obj = solid & (near <= ground_depth)
        color = np.where(use_obj[..., None], obj, np.where(down[..., None], field, 0.0))
        depth_grid = np.where(use_obj, near, ground_depth)
        color *= contact_shade(depth_grid, max(2, g.cols // 70), occlusion=0.45, outline=0.45,
                               edge=(0.02, 0.12), relative=True)[..., None]
        color *= BRIGHTNESS
        color *= 255.0 / np.maximum(color.max(axis=2, keepdims=True), 255.0)
        color *= 0.35 + 0.65 * float(smoothstep(0.0, 0.2, t))
        chars = np.where(use_obj, g.patterns["tulip"], np.where(down, g.patterns["field"], g.blank))
        hole = down | use_obj
        g.paint(self.canvas, chars, color, hole=hole)

        cap_idx, cap_alpha = self.caption_state(seconds, t)
        self._draw_butterflies(seconds, phase, t, use_obj, depth_grid, cap_idx, cap_alpha)
        self.draw_glow(70)
        self.draw_caption(cap_idx, cap_alpha)
        self.draw_hud([f"bloom {float(smoothstep(0.1, 0.95, t)):4.0%}",
                       f"tulips {self.plant_count:,} near   rows to the horizon"])
        return self.canvas

    def _draw_butterflies(self, seconds, phase, t, use_obj, depth_grid, cap_idx, cap_alpha):
        g = self.grid
        items = []
        for i, b in enumerate(self.butterflies):
            a = float(smoothstep(b["appear"], b["appear"] + 0.12, t))
            if a <= 0.01:
                continue
            x = (b["x"] + b["speed"] * seconds + 3.0) % 6.0 - 3.0
            y = b["y"] + 0.05 * math.sin(2.3 * seconds + b["flutter"])
            sx, sy, depth = self.camera.project(np.array([x, y, b["z"]]))
            if depth < 0.3:
                continue
            items.append((depth, i, sx, sy, a))
        for depth, i, sx, sy, a in sorted(items, reverse=True):
            b = self.butterflies[i]
            col, row = int(sx // g.cell_w), int(sy // g.cell_h)
            if 0 <= row < g.rows and 0 <= col < g.cols and use_obj[row, col] and depth_grid[row, col] < depth:
                continue
            scale = float(np.clip(1.6 / depth, 0.28, 1.0))
            flap = 0.75 + 0.25 * abs(math.sin(9 * phase + b["flutter"]))   # a wing-beat squash
            surf = pygame.transform.rotozoom(b["surf"], 6 * math.sin(2 * phase + b["flutter"]), scale)
            surf = pygame.transform.smoothscale(surf, (surf.get_width(), max(1, int(surf.get_height() * flap))))
            surf.set_alpha(int(235 * a * (0.5 + 0.5 * scale)))
            self.canvas.blit(surf, surf.get_rect(center=(sx, sy)))
            if b["lang"] == cap_idx and cap_alpha > 0.01:
                if i not in self.highlight:
                    self.highlight[i] = self.phrase(b["lang"], 30 * self.text_k, HIGHLIGHT)
                hl = pygame.transform.rotozoom(self.highlight[i], 0, scale)
                hl.set_alpha(int(255 * cap_alpha * a))
                self.canvas.blit(hl, hl.get_rect(center=(sx, sy)))


if __name__ == "__main__":
    run(TulipField, "tulip_field", "A Dutch tulip field with 'I love you' in 222 languages")
