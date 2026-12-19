"""One red rose that opens and turns, circled by "I love you" in 222 languages.
The rose, its stem and leaves are drawn in "love you" letters.

Keys: Space pause · R restart · F fullscreen · S record (Shift+S social mp4) · Esc quit
CLI:  py rose.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from love_common import (Camera, LetterGrid, Stage, TAU, bokeh_layer, contact_shade, mix, normalize,
                         piece_seams, run, shade, smoothstep)

SEED = 5
PETALS = 26                  # about 3.6 petals per turn of the spiral
PETAL_STEPS = (34, 4600)
GOLDEN = math.pi * (3 - math.sqrt(5))
CAMERA_DISTANCE = 7.5
CAMERA_TILT = 0.38
TARGET = (0.0, -0.75, 0.0)
BRIGHTNESS = 1.7

RINGS = ((1.85, 0.42, 0.0, 1, 16), (2.35, -0.30, 1.9, -1, 20), (1.55, 0.10, 3.6, 1, 10))   # radius, tilt, spin, turns/loop, count
FALLING_PETALS = 7

ROSE_DEEP, ROSE_RED, ROSE_EDGE = (110, 6, 22), (214, 28, 52), (246, 84, 104)
STEM, LEAF_DARK, LEAF_LIGHT = (52, 96, 44), (22, 58, 28), (84, 140, 62)
PHRASE_COLORS = ((255, 214, 222), (255, 168, 184), (255, 236, 200))
HIGHLIGHT = (255, 232, 176)
LIGHT = normalize([-0.5, 0.75, -0.45])
BACKLIGHT = normalize([0.6, 0.35, 0.8])        # warm light behind: thin petal edges glow
CHAR_SIZE = 7


class Rose(Stage):
    INTRO_SECONDS = 9.0
    LOOP_SECONDS = 16.0       # intro + loop = the 25 s reel
    TITLE = "I love you"
    BACKGROUND = (8, 4, 7)

    def __init__(self, width, height, portrait=False):
        super().__init__(width, height, portrait)
        view = 3.6 if portrait else 4.5            # world units visible vertically / horizontally
        focal = (width if portrait else height) * CAMERA_DISTANCE / view
        self.camera = Camera((width / 2, height * (0.50 if portrait else 0.44)), focal, CAMERA_DISTANCE, TARGET)
        self.camera.set(0.0, CAMERA_TILT)
        self.grid = LetterGrid(width, height, self.k, {"rose": "loveyou"}, fill=0.40, char_size=CHAR_SIZE)
        rng = np.random.default_rng(SEED)
        self.text_k = self.k * (1.3 if portrait else 1.0)
        nx, nt = PETAL_STEPS
        self.rx, self.rth = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 24 * np.pi, nt), indexing="ij")
        self._build_plant(rng)
        self._build_phrases(rng)
        self._build_background()
        self.cached = None

    # ---- geometry
    def head(self, bloom):
        """The rose head as one spiral surface (the classic parametric "3D rose"): the spiral angle
        runs from the tight heart outward, and each turn of 3.6 petals unrolls a little more.
        `bloom` 0..1 takes it from a closed bud to an open rose. Returns points, normals, colours, petal ids."""
        if self.cached is not None and bloom >= 1.0:
            return self.cached
        x, th = self.rx, self.rth
        opening = 40.0 + (10.5 - 40.0) * bloom                    # how fast petals lean out along the spiral
        phi = (np.pi / 2) * np.exp(-th / (opening * np.pi))
        lobe = 1 - np.mod(3.6 * th, TAU) / np.pi                   # where we are across one petal
        X = 1 - 0.5 * ((1.25 * lobe ** 2 - 0.25) ** 2)             # petal outline: wide middle, notched joins
        curl = 1.95653 * x ** 2 * (1.27689 * x - 1) ** 2 * np.sin(phi)   # the edge rolls back
        r = X * (x * np.sin(phi) + curl * np.cos(phi))
        h = X * (x * np.cos(phi) - curl * np.sin(phi))
        size = 0.62 + 0.38 * bloom
        pos = np.stack([r * np.sin(th), h - 0.30 / size, r * np.cos(th)], axis=-1) * size * 1.05
        pos[..., 1] += 0.0
        d_x = np.gradient(pos, axis=0)
        d_t = np.gradient(pos, axis=1)
        nrm = normalize(np.cross(d_x, d_t))
        outer = th / th.max()
        tone = np.clip(0.25 + 0.75 * x ** 1.3, 0, 1)
        color = mix(ROSE_DEEP, ROSE_RED, tone)
        color = mix(color, ROSE_EDGE, smoothstep(0.88, 1.0, x) * 0.45)
        color = color * (0.55 + 0.45 * outer[..., None] ** 0.5)
        ids = (np.floor(3.6 * th / TAU)).astype(int) + 10
        result = (pos.reshape(-1, 3), nrm.reshape(-1, 3), color.reshape(-1, 3).astype(np.float32), ids.reshape(-1))
        if bloom >= 1.0:
            self.cached = result
        return result

    def _build_plant(self, rng):
        pos, nrm, col = [], [], []
        # stem: a gently curved tube
        s = np.linspace(0, 1, 260)
        centre = np.stack([0.10 * np.sin(s * 2.2), -0.28 - 3.1 * s, 0.06 * np.sin(s * 3.1)], axis=1)
        ang = np.linspace(0, TAU, 18, endpoint=False)
        ring = np.stack([np.cos(ang), np.zeros_like(ang), np.sin(ang)], axis=1)
        radius = 0.055 + 0.012 * s
        p = centre[:, None, :] + radius[:, None, None] * ring[None]
        pos.append(p.reshape(-1, 3)), nrm.append(np.broadcast_to(ring, p.shape).reshape(-1, 3))
        col.append(np.tile(STEM, (p.shape[0] * p.shape[1], 1)))
        # thorns
        for k in range(6):
            sk = rng.uniform(0.2, 0.95)
            c = np.array([0.10 * math.sin(sk * 2.2), -0.28 - 3.1 * sk, 0.06 * math.sin(sk * 3.1)])
            a = rng.uniform(0, TAU)
            out = np.array([math.cos(a), -0.4, math.sin(a)])
            t = np.linspace(0, 1, 14)[:, None]
            p = c + out * 0.13 * t + np.array([0, -0.03, 0]) * t ** 2
            pos.append(p), nrm.append(np.tile(normalize(out), (14, 1))), col.append(np.tile([120, 70, 40], (14, 1)))
        # sepals under the head
        for k in range(5):
            a = k * TAU / 5 + 0.3
            u, v = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, 9), indexing="ij")
            w = 0.07 * np.sin(np.pi * u ** 0.7) * (1 - u)
            r = 0.08 + 0.42 * u
            h = -0.28 - 0.22 * u ** 1.5
            p = np.stack([r * math.sin(a) + v * w * math.cos(a), h, r * math.cos(a) - v * w * math.sin(a)], axis=-1)
            pos.append(p.reshape(-1, 3)), nrm.append(np.tile([0, 1.0, 0], (p.size // 3, 1)))
            col.append(np.tile(LEAF_DARK, (p.size // 3, 1)))
        # two compound rose leaves: a rachis with five serrated, veined leaflets
        for side, sy, length in ((1, -1.55, 0.95), (-1, -2.35, 0.85)):
            base = np.array([0.10 * math.sin((-sy - 0.28) / 3.1 * 2.2), sy, 0.0])
            out = normalize(np.array([side * 0.9, 0.30, 0.3]))
            up = np.array([0.0, 1.0, 0.0])
            ru = np.linspace(0, 1, 60)[:, None]
            rachis = base + ru * length * out + (-0.15 * ru ** 2 * length) * up
            pos.append(rachis), nrm.append(np.tile(up, (60, 1))), col.append(np.tile(STEM, (60, 1)))
            for at, lean, scale in ((0.45, 1, 0.75), (0.45, -1, 0.75), (0.72, 1, 0.85), (0.72, -1, 0.85), (1.0, 0, 1.0)):
                i = min(59, int(at * 59))
                stem_dir = normalize(rachis[min(59, i + 1)] - rachis[max(0, i - 1)])
                across = normalize(np.cross(stem_dir, up))
                d = normalize(stem_dir * (1.0 if lean == 0 else 0.55) + across * lean * 0.85)
                w_dir = normalize(np.cross(d, up))
                L = 0.34 * length * scale
                u, v = np.meshgrid(np.linspace(0, 1, 40), np.linspace(-1, 1, 24), indexing="ij")
                teeth = 1 + 0.10 * np.abs(np.sin(u * 9 * np.pi))          # serrated margin
                w = 0.42 * L * np.sin(np.pi * u ** 0.8) ** 0.9 * teeth
                fold = 0.18 * w * np.abs(v)                                # folded along the midrib
                p = (rachis[i] + (u * L)[..., None] * d + (v * w)[..., None] * w_dir
                     + (fold - 0.06 * L * u ** 2)[..., None] * up)
                n = normalize(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
                vein = (np.abs(v) < 0.05) | (np.abs(((u * 6 - np.abs(v) * 1.1) % 1.0) - 0.5) < 0.05)
                tone = np.clip(0.30 + 0.45 * u * (1 - 0.3 * np.abs(v)) + 0.12 * rng.random(u.shape), 0, 1)
                c = mix(LEAF_DARK, LEAF_LIGHT, tone)
                c = np.where(vein[..., None], c * 1.35, c)
                c = mix(c, [120, 40, 40], smoothstep(0.9, 1.0, np.abs(v)) * 0.35)   # reddish leaf edges
                pos.append(p.reshape(-1, 3)), nrm.append(n.reshape(-1, 3)), col.append(c.reshape(-1, 3))
        self.plant = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col).astype(np.float32))

    def _build_phrases(self, rng):
        order = rng.permutation(len(self.langs))
        self.phrases = []
        n = 0
        for ring, (radius, tilt, spin, turns, count) in enumerate(RINGS):
            for j in range(count):
                lang = int(order[n % len(order)])
                n += 1
                color = PHRASE_COLORS[rng.integers(len(PHRASE_COLORS))]
                size = round(rng.uniform(15, 21) * self.text_k)
                self.phrases.append(dict(ring=ring, angle=TAU * j / count + rng.uniform(-0.06, 0.06),
                                         lang=lang, size=size, surf=self.phrase(lang, size, color),
                                         wobble=rng.uniform(0, TAU), appear=rng.uniform(0.45, 0.95)))
        self.highlight: dict[int, pygame.Surface] = {}
        self.petal_sprites = []
        for k in range(FALLING_PETALS):
            w, h = round(rng.uniform(20, 30) * self.text_k), round(rng.uniform(14, 20) * self.text_k)
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            for i in range(8):                                  # a cupped petal: dark base, lighter lip
                f = i / 7
                c = [int(v) for v in mix(ROSE_DEEP, ROSE_RED, f) * 0.85]
                pygame.draw.ellipse(s, c, (w * f * 0.12, h * f * 0.30, w * (1 - f * 0.18), h * (1 - f * 0.45)))
            self.petal_sprites.append(dict(surf=s, offset=k / FALLING_PETALS + rng.uniform(0, 0.05),
                                           angle=rng.uniform(0, TAU), drift=rng.uniform(0.6, 1.4)))

    def _build_background(self):
        w, h = self.size
        gw, gh = 160, max(2, round(160 * h / w))
        x, y = np.meshgrid(np.linspace(0, 1, gw), np.linspace(0, h / w, gh), indexing="ij")
        cx, cy, _ = self.camera.project(np.array([0.0, 0.1, 0.0]))
        halo = np.exp(-((x - cx / w) ** 2 + (y - cy / w) ** 2) / (2 * 0.16 ** 2))
        color = np.asarray(self.BACKGROUND) + halo[..., None] * np.array([70, 14, 26])
        small = pygame.surfarray.make_surface(np.clip(color, 0, 255).astype(np.uint8))
        self.background = pygame.transform.smoothscale(small, self.size).convert()
        lights = bokeh_layer(self.size, np.random.default_rng(SEED + 1), 30,
                             ((255, 170, 90), (255, 120, 110), (255, 210, 150)), radius=(8, 34), k=self.k)
        lights.fill((120, 120, 120), special_flags=pygame.BLEND_RGB_MULT)
        self.background.blit(lights, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    # ---- per frame
    def ring_point(self, p, phase):
        radius, tilt, spin, turns, _ = RINGS[p["ring"]]
        a = p["angle"] + turns * phase
        local = np.array([radius * math.cos(a), 0.12 * math.sin(3 * a + p["wobble"]), radius * math.sin(a)])
        ct, st = math.cos(tilt), math.sin(tilt)
        cs, ss = math.cos(spin), math.sin(spin)
        local = np.array([local[0], local[1] * ct - local[2] * st, local[1] * st + local[2] * ct])
        local = np.array([local[0] * cs + local[2] * ss, local[1], -local[0] * ss + local[2] * cs])
        return local + np.array([0.0, 0.05, 0.0])

    def draw(self, seconds):
        phase, t = self.timing(seconds)
        cam = self.camera
        cam.set(phase, CAMERA_TILT)                          # one full turn around the rose per loop
        g = self.grid
        self.canvas.blit(self.background, (0, 0))

        bloom = float(smoothstep(0.08, 0.85, t))
        hp, hn, hc, hid = self.head(bloom)
        pp, pn, pc = self.plant
        pos, nrm, col = np.concatenate([hp, pp]), np.concatenate([hn, pn]), np.concatenate([hc, pc])
        lit = shade(pos, nrm, col, cam.eye, LIGHT, ambient=0.30, shine=0.12, power=30, translucency=0.25)
        view = normalize(cam.eye - pos)
        facing = np.sign(np.einsum("ij,ij->i", nrm, view))[:, None]
        petal = np.arange(len(pos)) < len(hp)
        through = np.maximum(-(nrm * facing) @ BACKLIGHT, 0) * petal
        rim = (1 - np.abs(np.einsum("ij,ij->i", nrm, view))) ** 3
        lit = lit + col * (0.9 * through + 0.5 * rim)[:, None]
        lit = lit * BRIGHTNESS
        lit *= 255.0 / np.maximum(lit.max(axis=1, keepdims=True), 255.0)
        sx, sy, depth = cam.project(pos)
        front = g.nearest(sx, sy, depth)
        solid = front >= 0
        color = np.where(solid[..., None], lit[np.maximum(front, 0)], 0.0)
        near = np.where(solid, depth[np.maximum(front, 0)], np.inf)
        piece = np.concatenate([hid, np.ones(len(pp), int)])
        own = np.where(solid, piece[np.maximum(front, 0)], -1)
        color *= contact_shade(near, max(2, g.cols // 60), occlusion=0.6, outline=0.5, edge=(0.03, 0.2))[..., None]
        color *= np.where(piece_seams(own, near, gap=0.02), 0.6, 1.0)[..., None]
        color *= 0.35 + 0.65 * float(smoothstep(0.0, 0.25, t))
        chars = np.where(solid, g.patterns["rose"], g.blank)
        rose_depth = np.where(solid, depth[np.maximum(front, 0)], np.inf)

        idx, alpha = self.caption_state(seconds, t)
        behind, ahead = self._place_phrases(phase, t, rose_depth)
        self._blit_phrases(behind, idx, alpha)
        g.paint(self.canvas, chars, color, hole=solid)
        self._blit_phrases(ahead, idx, alpha)
        self._draw_petals(phase, t)
        self.draw_glow(90)
        self.draw_dust(phase, t)
        self.draw_caption(idx, alpha)
        self.draw_hud([f"bloom {bloom:4.0%}",
                       f"petals {PETALS}   orbits {len(RINGS)}"])
        return self.canvas

    def _place_phrases(self, phase, t, rose_depth):
        centre_depth = self.camera.project(np.array([0.0, 0.0, 0.0]))[2]
        behind, ahead = [], []
        for i, p in enumerate(self.phrases):
            a = float(smoothstep(p["appear"], p["appear"] + 0.12, t))
            if a <= 0.01:
                continue
            sx, sy, depth = self.camera.project(self.ring_point(p, phase))
            near = float(np.clip((centre_depth + 2.3 - depth) / 4.6, 0, 1))
            item = (depth, i, sx, sy, a * (0.35 + 0.65 * near), 0.70 + 0.45 * near)
            (behind if depth > centre_depth else ahead).append(item)
        behind.sort(reverse=True)
        ahead.sort(reverse=True)
        return behind, ahead

    def _blit_phrases(self, items, caption_idx, caption_alpha):
        for depth, i, sx, sy, alpha, scale in items:
            p = self.phrases[i]
            surf = p["surf"] if abs(scale - 1) < 0.05 else pygame.transform.rotozoom(p["surf"], 0, scale)
            surf.set_alpha(int(240 * alpha))
            self.canvas.blit(surf, surf.get_rect(center=(sx, sy)))
            if p["lang"] == caption_idx and caption_alpha > 0.01:
                if i not in self.highlight:
                    self.highlight[i] = self.phrase(p["lang"], round(p["size"] * 1.25) + 2, HIGHLIGHT)
                hl = self.highlight[i]
                hl.set_alpha(int(255 * caption_alpha * alpha))
                self.canvas.blit(hl, hl.get_rect(center=(sx, sy)))

    def _draw_petals(self, phase, t):
        gate = float(smoothstep(0.85, 1.0, t))
        if gate <= 0:
            return
        turn = phase / TAU
        for p in self.petal_sprites:
            u = (turn + p["offset"]) % 1.0
            if u > 0.55:
                continue
            q = u / 0.55
            a = p["angle"] + 0.8 * q
            world = np.array([0.75 * math.cos(a) * (1 + q * p["drift"]), 0.15 - 3.6 * q ** 1.3,
                              0.75 * math.sin(a) * (1 + q * p["drift"])])
            sx, sy, _ = self.camera.project(world)
            surf = pygame.transform.rotozoom(p["surf"], 180 * q + 40 * math.sin(TAU * 2 * q), 1.0)
            surf.set_alpha(int(220 * gate * float(smoothstep(0, 0.1, q) * (1 - smoothstep(0.8, 1.0, q)))))
            self.canvas.blit(surf, surf.get_rect(center=(sx, sy)))


if __name__ == "__main__":
    run(Rose, "rose", "A red rose circled by 'I love you' in 222 languages")
