"""One sunflower at golden hour, with "I love you" in 222 languages drifting like pollen.

Built from real sunflower anatomy: ~1,400 disk florets on the golden-angle (Vogel) spiral,
dark at the heart and opening orange from the rim inward; two whorls of uneven, grooved,
twisted ray petals that glow when backlit; green bracts behind; heart-shaped serrated leaves
with pinnate veins. Everything is drawn in "love you" letters.

CLI:  py sunflower.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from love_common import (Camera, LetterGrid, Stage, TAU, contact_shade, mix, normalize, run, shade,
                         smoothstep)

SEED = 34
GOLDEN = math.pi * (3 - math.sqrt(5))
RADIUS = 1.0                 # seed head radius
FLORETS = 1400
RAY_WHORLS = ((34, 1.00, 0.0), (21, 0.95, 0.5))       # petals, radius, angular offset (in petal spacings)
BRACTS = 40
CAMERA_DISTANCE = 9.0
CHAR_SIZE = 7
BRIGHTNESS = 1.65
POLLEN = 34

DISK_HEART, DISK_DARK, DISK_OPEN = (96, 86, 30), (46, 24, 12), (214, 122, 18)
POLLEN_SPECK = (255, 206, 60)
RAY_BASE, RAY_MID, RAY_TIP = (232, 140, 8), (255, 192, 24), (255, 216, 78)
BRACT_DARK, BRACT_LIGHT = (40, 78, 28), (112, 146, 52)
LEAF_DARK, LEAF_LIGHT, VEIN = (26, 62, 22), (82, 132, 44), (150, 178, 92)
STEM = (86, 122, 48)
SKY_TOP, SKY_LOW, SUN = (34, 58, 92), (255, 168, 84), (255, 226, 170)
HIGHLIGHT = (255, 240, 190)
LIGHT = normalize([0.45, 0.55, -0.70])          # warm fill from the front right
SUN_DIR = normalize([-0.55, 0.45, 0.70])        # low sun behind, left: petals glow through


def rotation(yaw, pitch, roll=0.0):
    cy, sy, cp, sp, cr, sr = (math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch),
                              math.cos(roll), math.sin(roll))
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return ry @ rx @ rz


class Sunflower(Stage):
    INTRO_SECONDS = 9.0
    LOOP_SECONDS = 16.0       # intro + loop = the 25 s reel
    TITLE = "I love you"
    BACKGROUND = (20, 16, 12)

    def __init__(self, width, height, portrait=False):
        super().__init__(width, height, portrait)
        rng = np.random.default_rng(SEED)
        view = 4.3 if portrait else 6.4
        self.camera = Camera((width / 2, height * (0.40 if portrait else 0.46)),
                             width * CAMERA_DISTANCE / view, CAMERA_DISTANCE, (0.0, 0.0, 0.0))
        self.camera.set(0.0, 0.04)
        self.grid = LetterGrid(width, height, self.k, {"flower": "loveyou"}, fill=0.40, char_size=CHAR_SIZE)
        self.text_k = self.k * (1.2 if portrait else 1.0)
        self._build_disk(rng)
        self._build_petal_params(rng)
        self._build_back(rng)
        self._build_plant(rng)
        self._build_background(rng)
        self._build_pollen(rng)
        self.cached = None

    # ---- the seed head (local frame: face toward -z, up +y)
    def _build_disk(self, rng):
        n = np.arange(1, FLORETS + 1)
        c = RADIUS * 0.97 / math.sqrt(FLORETS)
        r = c * np.sqrt(n)
        th = n * GOLDEN
        centers = np.stack([r * np.cos(th), r * np.sin(th)], axis=1)
        s = 0.62 * c
        g = np.linspace(-1, 1, 5)
        gx, gy = np.meshgrid(g, g)
        keep = gx ** 2 + gy ** 2 <= 1.0
        gx, gy = gx[keep], gy[keep]
        dome = np.sqrt(np.maximum(1 - gx ** 2 - gy ** 2, 0))
        px = centers[:, None, 0] + s * gx[None]
        py = centers[:, None, 1] + s * gy[None]
        rr = np.hypot(px, py) / RADIUS
        face = -0.16 * (1 - rr ** 2) + 0.05 * rr ** 4            # the head bulges toward the viewer
        pz = face - 0.55 * s * dome[None]
        nrm = normalize(np.stack([np.broadcast_to(gx, px.shape), np.broadcast_to(gy, px.shape),
                                  -np.broadcast_to(dome + 0.35, px.shape)], axis=-1))
        self.floret_r = np.repeat(r / RADIUS, len(gx))
        jitter = rng.uniform(0.75, 1.15, (FLORETS, 1)) * np.ones((1, len(gx)))
        self.floret_jitter = jitter.reshape(-1)
        self.floret_top = np.broadcast_to(dome[None], px.shape).reshape(-1)
        self.floret_speck = (rng.random(px.shape) < 0.10).reshape(-1)
        self.disk_pos = np.stack([px, py, pz], axis=-1).reshape(-1, 3)
        self.disk_nrm = nrm.reshape(-1, 3)
        # dark bed between the florets
        g = np.arange(-RADIUS, RADIUS + 1e-9, 0.012)
        bx, by = np.meshgrid(g, g)
        keep = np.hypot(bx, by) <= RADIUS * 0.99
        bx, by = bx[keep], by[keep]
        rr = np.hypot(bx, by) / RADIUS
        bed = np.stack([bx, by, -0.16 * (1 - rr ** 2) + 0.05 * rr ** 4 + 0.004], axis=1)
        self.bed = (bed, np.tile([0, 0, -1.0], (len(bed), 1)), np.tile([20, 12, 6], (len(bed), 1)).astype(np.float64))

    def _disk_colors(self, t):
        """Disk florets open from the rim inward, as on a real head."""
        opened = 1.0 - 0.36 * float(smoothstep(0.1, 0.9, t))
        r = self.floret_r
        dark = mix(DISK_HEART, DISK_DARK, smoothstep(0.08, 0.30, r))
        ring = smoothstep(opened - 0.06, opened + 0.02, r)
        color = mix(dark, DISK_OPEN, ring) * (0.55 + 0.45 * self.floret_top)[:, None] * self.floret_jitter[:, None]
        speck = self.floret_speck & (ring > 0.3)
        color[speck] = POLLEN_SPECK
        return color

    def _build_petal_params(self, rng):
        self.petals = []
        for count, radius, offset in RAY_WHORLS:
            for j in range(count):
                self.petals.append(dict(
                    angle=TAU * (j + offset) / count + rng.normal(0, 0.03), radius=radius * RADIUS,
                    length=rng.uniform(0.78, 1.08) * RADIUS * (0.92 if radius < 1 else 1.0),
                    width=rng.uniform(0.15, 0.21) * RADIUS, bend=rng.uniform(0.05, 0.55),
                    twist=rng.normal(0, 0.30), curl=rng.uniform(0, 0.25) if rng.random() < 0.3 else 0.0,
                    tint=rng.uniform(0.80, 1.06), front=radius < 1,
                    opens=rng.uniform(0.15, 0.55)))
        nu, nv = 40, 15
        self.pu, self.pv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
        u, v = self.pu, self.pv
        base = mix(RAY_BASE, RAY_MID, smoothstep(0.0, 0.35, u))
        base = mix(base, RAY_TIP, smoothstep(0.55, 1.0, u))
        groove = 0.86 + 0.14 * np.abs(np.cos(v * np.pi * 2.5))
        self.petal_color = base * groove[..., None] * (1 - 0.30 * np.abs(v) ** 4)[..., None]
        self.petal_profile = np.sin(np.pi * np.clip(u, 0, 1) ** 0.75) ** 1.15 * (1 - 0.25 * u)

    def ray_petals(self, t):
        if self.cached is not None and t >= 1.0:
            return self.cached
        u, v = self.pu, self.pv
        pos, nrm, col = [], [], []
        back = np.array([0.0, 0.0, 1.0])
        for p in self.petals:
            b = float(smoothstep(p["opens"], p["opens"] + 0.40, t))
            lift = 1.35 * (1 - b) - 0.12 * b                  # folded over the disk -> spread open
            d = np.array([math.cos(p["angle"]), math.sin(p["angle"]), 0.0])
            side = np.array([-math.sin(p["angle"]), math.cos(p["angle"]), 0.0])
            axis = math.cos(lift) * d - math.sin(lift) * back
            out_back = math.sin(lift) * d + math.cos(lift) * back
            tw = p["twist"] * u
            across = np.cos(tw)[..., None] * side + np.sin(tw)[..., None] * out_back
            w = p["width"] * self.petal_profile
            sag = (p["bend"] * u ** 2 + p["curl"] * smoothstep(0.75, 1.0, u)) * b
            groove = 0.010 * np.cos(v * np.pi * 2.5) + 0.06 * p["width"] * v ** 2
            pt = (p["radius"] * 0.93 * d + (u * p["length"])[..., None] * axis + (v * w)[..., None] * across
                  + (sag + groove)[..., None] * out_back + np.array([0, 0, -0.06 if p["front"] else 0.02]))
            n = normalize(np.cross(np.gradient(pt, axis=0), np.gradient(pt, axis=1)))
            pos.append(pt.reshape(-1, 3))
            nrm.append(n.reshape(-1, 3))
            col.append((self.petal_color * p["tint"]).reshape(-1, 3))
        result = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col),
                  np.repeat(np.arange(len(self.petals)) + 10, self.pu.size))
        if t >= 1.0:
            self.cached = result
        return result

    def _build_back(self, rng):
        pos, nrm, col = [], [], []
        # bracts: pointed green phyllaries in rings behind the petals
        u, v = np.meshgrid(np.linspace(0, 1, 18), np.linspace(-1, 1, 7), indexing="ij")
        for j in range(BRACTS):
            a = j * GOLDEN * 3
            d = np.array([math.cos(a), math.sin(a), 0.0])
            side = np.array([-math.sin(a), math.cos(a), 0.0])
            length = rng.uniform(0.25, 0.42) * RADIUS
            w = 0.09 * RADIUS * np.sin(np.pi * u ** 0.5) * (1 - u)
            pt = (RADIUS * 0.86 * d + (u * length)[..., None] * d + (v * w)[..., None] * side
                  + (0.10 + 0.22 * u ** 1.5)[..., None] * np.array([0, 0, 1.0]))
            pos.append(pt.reshape(-1, 3)), nrm.append(np.tile([0, 0, -1.0], (pt.size // 3, 1)))
            col.append(mix(BRACT_DARK, BRACT_LIGHT, u).reshape(-1, 3))
        # the green back of the head
        a, e = np.meshgrid(np.linspace(0, TAU, 120, endpoint=False), np.linspace(0, 1, 26))
        rr = RADIUS * 0.92 * np.sqrt(1 - e ** 2) + 0.02
        pt = np.stack([rr * np.cos(a), rr * np.sin(a), 0.08 + 0.32 * e], axis=-1)
        n = normalize(pt * np.array([1, 1, 2.5]))
        pos.append(pt.reshape(-1, 3)), nrm.append(n.reshape(-1, 3))
        col.append(np.tile(BRACT_DARK, (pt.size // 3, 1)))
        self.back = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col).astype(np.float64))

    def _build_plant(self, rng):
        pos, nrm, col = [], [], []
        # stem: from the back of the head, curving down and away
        s = np.linspace(0, 1, 220)
        centre = np.stack([0.10 * s + 0.25 * s ** 2, -0.15 - 6.5 * s, 0.42 + 0.9 * s - 0.5 * s ** 2], axis=1)
        ring_a = np.linspace(0, TAU, 20, endpoint=False)
        tangent = normalize(np.gradient(centre, axis=0))
        side = normalize(np.cross(tangent, [0, 0, 1.0]))
        other = np.cross(tangent, side)
        radius = 0.085 + 0.03 * s
        ring = np.cos(ring_a)[None, :, None] * side[:, None] + np.sin(ring_a)[None, :, None] * other[:, None]
        pt = centre[:, None] + radius[:, None, None] * ring
        hair = rng.random(pt.shape[:2]) < 0.08                     # bristly stem
        c = np.where(hair[..., None], np.asarray(STEM) * 1.5, STEM)
        pos.append(pt.reshape(-1, 3)), nrm.append(ring.reshape(-1, 3)), col.append(c.reshape(-1, 3))
        self.stem_centre = centre
        # big heart-shaped leaves with serrated edges and pinnate veins
        for at, a, length, lift in ((0.33, 2.6, 1.9, 0.15), (0.48, 0.35, 1.7, 0.05), (0.62, 4.2, 1.6, 0.0)):
            i = int(at * (len(s) - 1))
            base = centre[i]
            out = normalize(np.array([math.cos(a), lift, math.sin(a) * 0.6 - 0.35]))
            across = normalize(np.cross(out, [0, 1.0, 0]))
            up = np.cross(across, out)
            u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(-1, 1, 44), indexing="ij")
            petiole = 0.22
            blade = np.clip((u - petiole) / (1 - petiole), 0, 1)
            heart = np.sin(np.pi * blade ** 0.55) * (1 + 0.35 * (1 - blade) ** 3)
            serr = 1 + 0.05 * np.abs(np.sin(blade * 26 * np.pi))
            w = 0.42 * length * heart * serr * (u > petiole) + 0.02 * (u <= petiole)
            droop = -0.55 * u ** 2 * length
            cup = 0.12 * length * v ** 2 * heart
            ripple = 0.02 * np.sin(blade * 20 + v * 3) * np.abs(v)
            pt = (base + (u * length)[..., None] * out + (v * w)[..., None] * across
                  + (droop + cup + ripple)[..., None] * up)
            n = normalize(np.cross(np.gradient(pt, axis=0), np.gradient(pt, axis=1)))
            lateral = np.abs(((blade * 7 - np.abs(v) * 1.3) % 1.0) - 0.5) < 0.06
            midrib = np.abs(v) < 0.04
            vein = (lateral & (blade > 0.08) & (np.abs(v) < 0.92)) | midrib
            tone = np.clip(0.30 + 0.45 * blade * (1 - np.abs(v) * 0.4) + 0.1 * rng.random(u.shape), 0, 1)
            c = np.where(vein[..., None], np.asarray(VEIN) * (0.6 + 0.3 * tone[..., None]),
                         mix(LEAF_DARK, LEAF_LIGHT, tone))
            pos.append(pt.reshape(-1, 3)), nrm.append(n.reshape(-1, 3)), col.append(c.reshape(-1, 3))
        self.plant = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col).astype(np.float64))

    def _build_background(self, rng):
        """Golden hour behind the flower: soft sky, low sun, and an out-of-focus sunflower field."""
        w, h = self.size
        gw, gh = 216, max(2, round(216 * h / w))
        x, y = np.meshgrid(np.linspace(0, 1, gw), np.linspace(0, 1, gh), indexing="ij")
        horizon = 0.62
        sky = mix(SKY_TOP, SKY_LOW, smoothstep(0.0, horizon, y) ** 1.3)
        sunx, suny = 0.18, 0.30
        glow = np.exp(-((x - sunx) ** 2 * (w / h) ** 2 + (y - suny) ** 2) / 0.02)
        haze = np.exp(-((x - sunx) ** 2 * (w / h) ** 2 + (y - suny) ** 2) / 0.25)
        color = sky + glow[..., None] * np.asarray(SUN) * 0.9 + haze[..., None] * np.array([90, 50, 10])
        field = smoothstep(horizon - 0.02, horizon + 0.05, y)
        ground = mix([150, 110, 30], [40, 52, 18], smoothstep(horizon, 1.0, y))
        color = mix(color, ground, field)
        small = pygame.surfarray.make_surface(np.clip(color, 0, 255).astype(np.uint8))
        layer = pygame.transform.smoothscale(small, (w, h))
        bokeh = pygame.Surface((w, h))
        for _ in range(140):                                   # far sunflowers out of focus
            bx = rng.uniform(0, w)
            by = h * rng.uniform(horizon - 0.04, 1.0)
            r = (8 + 60 * ((by / h - horizon + 0.05) / (1 - horizon + 0.05)) ** 1.5) * self.k
            yellow = rng.random() < 0.7
            c = np.array([255, 178, 30] if yellow else [70, 100, 30]) * rng.uniform(0.25, 0.6)
            pygame.draw.circle(bokeh, [int(v) for v in c], (int(bx), int(by)), max(2, int(r)))
        for _ in range(26):                                    # sun-sparkle discs
            bx, by = rng.uniform(0, w * 0.6), rng.uniform(0, h * 0.6)
            pygame.draw.circle(bokeh, (60, 44, 22), (int(bx), int(by)), int(rng.uniform(10, 34) * self.k))
        blur = pygame.transform.smoothscale(bokeh, (max(1, w // 10), max(1, h // 10)))
        bokeh = pygame.transform.smoothscale(blur, (w, h))
        layer.blit(bokeh, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        shade_ = np.ones((1, gh))
        yy = np.linspace(0, 1, gh)
        shade_[0] = (0.58 * (1 - 0.55 * np.exp(-((yy - 0.02) / 0.10) ** 2) - 0.55 * smoothstep(0.80, 1.0, yy)))
        dim = pygame.surfarray.make_surface(np.repeat((np.repeat(shade_, 1, 0) * 255)[..., None], 3, 2).astype(np.uint8))
        layer.blit(pygame.transform.smoothscale(dim, (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        self.background = layer.convert()

    def _build_pollen(self, rng):
        order = rng.permutation(len(self.langs))
        self.pollen = []
        for i in range(POLLEN):
            depth = rng.uniform(0, 1)                          # 0 far .. 1 near
            color = mix((255, 214, 120), (255, 246, 220), rng.random()) * (0.45 + 0.55 * depth)
            size = round((10 + 12 * depth) * self.text_k)
            lang = int(order[i % len(order)])
            self.pollen.append(dict(lang=lang, size=size, surf=self.phrase(lang, size, color), depth=depth,
                                    x=rng.random(), y=rng.random(), speed=1 + int(rng.random() * 2),
                                    sway=rng.uniform(0, TAU), appear=rng.uniform(0.35, 0.9)))
        self.pollen.sort(key=lambda p: p["depth"])
        self.highlight: dict[int, pygame.Surface] = {}

    # ---- per frame
    def draw(self, seconds):
        phase, t = self.timing(seconds)
        cam = self.camera
        cam.set(0.20 * math.sin(phase), 0.04)
        g = self.grid
        self.canvas.blit(self.background, (0, 0))

        turn = rotation(0.38 + 0.05 * math.sin(phase), 0.16 + 0.03 * math.sin(2 * phase + 1.0),
                        0.03 * math.sin(phase + 0.4))
        lift = np.array([0.0, 0.30 * (1 - float(smoothstep(0.0, 0.6, t))), 0.0])
        rp, rn, rc, rid = self.ray_petals(t)
        head_pos = np.concatenate([self.disk_pos, self.bed[0], rp, self.back[0]])
        head_nrm = np.concatenate([self.disk_nrm, self.bed[1], rn, self.back[1]])
        head_col = np.concatenate([self._disk_colors(t), self.bed[2], rc, self.back[2]])
        pos = np.concatenate([head_pos @ turn.T - lift, self.plant[0]])
        nrm = np.concatenate([head_nrm @ turn.T, self.plant[1]])
        col = np.concatenate([head_col, self.plant[2]])
        piece = np.concatenate([np.zeros(len(self.disk_pos) + len(self.bed[0]), int), rid,
                                np.full(len(self.back[0]), 1), np.full(len(self.plant[0]), 2)])
        translucent = np.zeros(len(pos))
        start = len(self.disk_pos) + len(self.bed[0])
        translucent[start:start + len(rp)] = 1.0               # petals and leaves let the sun through
        translucent[-len(self.plant[0]):] = 0.4

        lit = shade(pos, nrm, col, cam.eye, LIGHT, ambient=0.34, shine=0.10, power=20)
        view = normalize(cam.eye - pos)
        facing = np.sign(np.einsum("ij,ij->i", nrm, view))[:, None]
        through = np.maximum(-(nrm * facing) @ SUN_DIR, 0.0) * translucent
        rim = np.maximum(1 - np.abs(np.einsum("ij,ij->i", nrm, view)), 0) ** 3 * 0.6
        lit = lit + col * (0.95 * through + rim * translucent)[:, None] + np.asarray(SUN) * (0.10 * through)[:, None]
        lit *= BRIGHTNESS
        lit *= 255.0 / np.maximum(lit.max(axis=1, keepdims=True), 255.0)

        sx, sy, depth = cam.project(pos)
        front = g.nearest(sx, sy, depth)
        solid = front >= 0
        idx = np.maximum(front, 0)
        near = np.where(solid, depth[idx], np.inf)
        color = np.where(solid[..., None], lit[idx], 0.0)
        color *= contact_shade(near, max(2, g.cols // 60), occlusion=0.55, outline=0.5, edge=(0.03, 0.18))[..., None]
        own = np.where(solid, piece[idx], -1)                  # a thin dark seam where two petals overlap
        pad = np.pad(own, 1, mode="edge")
        npad = np.pad(near, 1, mode="edge")
        seam = np.zeros(own.shape, bool)
        for dr, dc in ((0, 1), (2, 1), (1, 0), (1, 2)):
            other = pad[dr:dr + own.shape[0], dc:dc + own.shape[1]]
            farther = npad[dr:dr + own.shape[0], dc:dc + own.shape[1]] < near - 0.0015
            seam |= (other != own) & (other >= 10) & (own >= 10) & farther
        color *= np.where(seam, 0.55, 1.0)[..., None]
        color *= 0.25 + 0.75 * float(smoothstep(0.0, 0.2, t))
        chars = np.where(solid, g.patterns["flower"], g.blank)

        cap_idx, cap_alpha = self.caption_state(seconds, t)
        half = len(self.pollen) // 2
        self._draw_pollen(self.pollen[:half], phase, t, cap_idx, cap_alpha)
        g.paint(self.canvas, chars, color, hole=solid)
        self._draw_pollen(self.pollen[half:], phase, t, cap_idx, cap_alpha)
        self.draw_glow(70)
        self.draw_dust(phase, t)
        self.draw_caption(cap_idx, cap_alpha)
        self.draw_hud([f"bloom {float(smoothstep(0.15, 0.95, t)):4.0%}",
                       f"florets {FLORETS:,}   petals {sum(w[0] for w in RAY_WHORLS)}"])
        return self.canvas

    def _draw_pollen(self, items, phase, t, cap_idx, cap_alpha):
        w, h = self.size
        turn = phase / TAU
        for p in items:
            a = float(smoothstep(p["appear"], p["appear"] + 0.15, t))
            if a <= 0.01:
                continue
            at = (p["y"] + p["speed"] * turn * (0.4 + 0.6 * p["depth"])) % 1.0
            px = (p["x"] + 0.05 * math.sin(phase + p["sway"]) + 0.15 * at) % 1.0 * w
            py = (1 - at) * h * 0.72
            fade = math.sin(math.pi * at) * a
            surf = p["surf"]
            surf.set_alpha(int(230 * fade))
            self.canvas.blit(surf, surf.get_rect(center=(px, py)))
            if p["lang"] == cap_idx and cap_alpha > 0.01:
                key = id(p)
                if key not in self.highlight:
                    self.highlight[key] = self.phrase(p["lang"], round(p["size"] * 1.3) + 2, HIGHLIGHT)
                hl = self.highlight[key]
                hl.set_alpha(int(255 * cap_alpha * fade))
                self.canvas.blit(hl, hl.get_rect(center=(px, py)))


if __name__ == "__main__":
    run(Sunflower, "sunflower", "A sunflower at golden hour, with 'I love you' in 222 languages")
