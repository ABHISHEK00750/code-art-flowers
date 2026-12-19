"""One lotus on moonlit water: it blooms, the water ripples, and "I love you" floats on the
pond in 222 languages. Lotus, lily pads and water are drawn in "love you" letters.

Keys: Space pause · R restart · F fullscreen · S record (Shift+S social mp4) · Esc quit
CLI:  py lotus_pond.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from love_common import (Camera, LetterGrid, Stage, TAU, contact_shade, mix, normalize, piece_seams, run,
                         shade, smoothstep)

SEED = 8
CAMERA_DISTANCE = 8.0
CAMERA_TILT = 0.12          # radians, looking slightly down at the pond
CAMERA_SWAY = 0.32          # radians of slow left/right drift
TARGET = (0.0, 0.70, 0.0)
LOTUS_SCALE = 1.45
BRIGHTNESS = 1.55

# lotus petal rings: count, length, width, open elevation, closed elevation, base radius
LAYERS = ((10, 1.20, 0.50, 20, 72, 0.18), (9, 1.08, 0.46, 38, 80, 0.15),
          (8, 0.95, 0.40, 56, 85, 0.12), (6, 0.75, 0.33, 74, 88, 0.09))
PETAL_STEPS = (64, 26)
PADS = ((0.30, 0.45, 1.95, 2.6), (-3.1, 1.4, 1.05, 0.4), (3.0, 2.2, 1.15, 3.6),
        (3.6, -1.1, 0.75, 1.9), (-3.7, -0.9, 0.80, 5.0), (-5.6, 4.6, 1.1, 1.0), (5.8, 5.2, 1.2, 2.2))
BUD = (2.75, 0.85, 1.25)    # x, z, height of the closed bud on its stem
FLOATING = 80
DROPS = 7
AMBIENT_RIPPLES = 5

PETAL_PALE, PETAL_PINK, PETAL_DEEP = (255, 242, 242), (250, 152, 186), (230, 84, 136)
POD, STAMEN = (226, 206, 96), (255, 196, 76)
PAD_DARK, PAD_LIGHT = (14, 44, 26), (60, 112, 56)
STEM = (70, 120, 60)
WATER_DEEP = (6, 14, 30)
SKY_TOP, SKY_HORIZON = (8, 10, 26), (74, 40, 84)
REFLECT_TOP, REFLECT_HORIZON = (10, 14, 34), (46, 30, 64)
MOON = (255, 240, 222)
RING = (150, 182, 240)
HIGHLIGHT = (255, 232, 176)
LIGHT = normalize([-0.45, 0.80, -0.40])
MOON_DIR = normalize([-0.26, 0.11, 1.0])


class LotusPond(Stage):
    INTRO_SECONDS = 9.0
    LOOP_SECONDS = 16.0       # intro + loop = the 25 s reel
    TITLE = "I love you"
    BACKGROUND = SKY_TOP

    def __init__(self, width, height, portrait=False):
        super().__init__(width, height, portrait)
        rng = np.random.default_rng(SEED)
        view = 4.6 if portrait else 7.4
        self.camera = Camera((width / 2, height * (0.50 if portrait else 0.50)),
                             width * CAMERA_DISTANCE / view, CAMERA_DISTANCE, TARGET)
        self.camera.set(0.0, CAMERA_TILT)
        self.grid = LetterGrid(width, height, self.k, {"flower": "loveyou", "water": "love you "}, fill=0.38, char_size=7)
        self.text_k = self.k * (1.25 if portrait else 1.0)
        self._build_petal_shapes()
        self._build_static(rng)
        self._build_floating(rng)
        self._build_sky(rng)
        self.cached = None

    # ---- geometry
    def _build_petal_shapes(self):
        nu, nv = PETAL_STEPS
        self.u = np.linspace(0, 1, nu)
        self.v = np.linspace(-1, 1, nv)
        uu, vv = np.meshgrid(self.u, self.v, indexing="ij")
        tone = uu ** 1.4
        color = mix(PETAL_PALE, PETAL_PINK, tone)
        color = mix(color, PETAL_DEEP, smoothstep(0.78, 1.0, uu) * 0.8)
        vein = (np.cos(vv * np.pi * 5.5) > 0.86) & (uu > 0.10)
        self.petal_color = mix(color * np.where(vein, 0.86, 1.0)[..., None], PETAL_DEEP, vein * uu * 0.35)
        self.width_profile = np.sin(np.pi * np.clip(self.u, 0, 1) ** 0.70) ** 1.15 * (1 - 0.10 * self.u)   # pointed oval

    def _petals(self, count, length, width, elev, r0, y0, offset, center, curl=0.45):
        """Points, normals and colours for one ring of boat-shaped petals."""
        u, v = self.u, self.v
        e = np.clip(elev + curl * u ** 1.5, -0.2, 2.5)
        du = 1.0 / (len(u) - 1)
        radial = r0 + length * np.cumsum(np.cos(e)) * du
        height = y0 + length * np.cumsum(np.sin(e)) * du
        th = offset + TAU * np.arange(count) / count
        out = np.stack([np.sin(th), np.zeros(count), np.cos(th)], axis=1)[:, None, None, :]
        side = np.stack([np.cos(th), np.zeros(count), -np.sin(th)], axis=1)[:, None, None, :]
        up = np.array([0.0, 1.0, 0.0])
        n_in = -np.sin(e)[None, :, None, None] * out + np.cos(e)[None, :, None, None] * up
        w = (width * self.width_profile)[None, :, None, None]
        vv = v[None, None, :, None]
        pos = (radial[None, :, None, None] * out + height[None, :, None, None] * up
               + vv * w * side + 0.35 * width * vv ** 2 * n_in)
        nrm = normalize(n_in - 0.8 * vv * side)
        pos = pos + np.asarray(center)
        color = np.broadcast_to(self.petal_color, (count,) + self.petal_color.shape)
        return pos.reshape(-1, 3), nrm.reshape(-1, 3), color.reshape(-1, 3)

    def _disc(self, center, radius, step):
        g = np.arange(-radius, radius + 1e-9, step)
        gx, gz = np.meshgrid(g, g)
        keep = np.hypot(gx, gz) <= radius
        return gx[keep], gz[keep]

    def _build_static(self, rng):
        pos, nrm, col = [], [], []
        for x, z, radius, notch in PADS:
            gx, gz = self._disc((x, z), radius, 0.030)
            r = np.hypot(gx, gz) / radius
            a = np.arctan2(gz, gx)
            keep = ~((np.abs((a - notch + math.pi) % TAU - math.pi) < 0.20) & (r > 0.08))
            gx, gz, r, a = gx[keep], gz[keep], r[keep], a[keep]
            rim = 0.05 * smoothstep(0.85, 1.0, r)
            p = np.stack([x + gx, 0.015 + rim, z + gz], axis=1)
            n = normalize(np.stack([-gx * rim * 8, np.ones_like(gx), -gz * rim * 8], axis=1))
            vein = (np.cos(11 * (a - notch)) > 0.94) & (r > 0.15)
            tone = np.clip(0.25 + 0.5 * r + 0.08 * rng.random(len(r)) + 0.25 * vein, 0, 1)
            pos.append(p), nrm.append(n), col.append(mix(PAD_DARK, PAD_LIGHT, tone))
        # the bud on its stem
        bx, bz, bh = BUD
        s = np.linspace(0, bh, 90)
        ang = np.linspace(0, TAU, 14, endpoint=False)
        ss, aa = np.meshgrid(s, ang)
        bend = 0.08 * (ss / bh) ** 2
        p = np.stack([bx + 0.035 * np.cos(aa) + bend, ss, bz + 0.035 * np.sin(aa)], axis=-1).reshape(-1, 3)
        n = np.stack([np.cos(aa), 0 * aa, np.sin(aa)], axis=-1).reshape(-1, 3)
        pos.append(p), nrm.append(n), col.append(np.tile(STEM, (len(p), 1)))
        bp, bn, bc = self._petals(5, 0.50, 0.26, 1.10, 0.02, bh - 0.02, 0.3, (bx + 0.08, 0, bz), curl=1.15)
        pos.append(bp), nrm.append(bn), col.append(mix(bc, PETAL_DEEP, 0.25))
        self.static = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col).astype(np.float32))
        # seed pod and stamens of the big lotus (they never move apart from the bob)
        pos, nrm, col = [], [], []
        gx, gz = self._disc((0, 0), 0.21, 0.012)
        top = np.stack([gx, np.full_like(gx, 0.30), gz], axis=1)
        dots = (np.cos(gx * 60) * np.cos(gz * 60)) > 0.6
        pos.append(top), nrm.append(np.tile([0, 1.0, 0], (len(gx), 1)))
        col.append(np.where(dots[:, None], np.asarray(POD) * 0.6, POD))
        hs, ha = np.meshgrid(np.linspace(0.12, 0.30, 16), np.linspace(0, TAU, 60, endpoint=False))
        side = np.stack([0.21 * np.cos(ha), hs, 0.21 * np.sin(ha)], axis=-1).reshape(-1, 3)
        pos.append(side), nrm.append(normalize(side * [1, 0, 1])), col.append(np.tile([200, 196, 90], (len(side), 1)))
        a = rng.uniform(0, TAU, 900)
        r = rng.uniform(0.22, 0.33, 900)
        h = rng.uniform(0.12, 0.27, 900)
        st = np.stack([r * np.cos(a), h, r * np.sin(a)], axis=1)
        pos.append(st), nrm.append(normalize(st * [1, 0.2, 1])), col.append(np.tile(STAMEN, (900, 1)))
        self.pod = (np.concatenate(pos), np.concatenate(nrm), np.concatenate(col).astype(np.float32))

    def lotus(self, t):
        if self.cached is not None and t >= 1.0:
            return self.cached
        pos, nrm, col = [self.pod[0]], [self.pod[1]], [self.pod[2]]
        ids = [np.ones(len(self.pod[0]), int)]
        for layer, (count, length, width, open_e, closed_e, r0) in enumerate(LAYERS):
            b = float(smoothstep(0.22 + 0.10 * layer, 0.62 + 0.09 * layer, t))
            elev = math.radians(closed_e + (open_e - closed_e) * b)
            curl = 1.05 + (0.45 - 1.05) * b                   # closed petals fold in like a bud
            grow = 0.62 + 0.38 * float(smoothstep(0.0, 0.7, t))
            offset = 0.5 * layer + 0.17
            p, n, c = self._petals(count, length * grow, width * grow, elev, r0, 0.04 + 0.025 * layer,
                                   offset, (0, 0, 0), curl=curl)
            pos.append(p), nrm.append(n), col.append(c)
            ids.append(np.repeat(np.arange(count) + 10 + 20 * layer, len(p) // count))
        result = (np.concatenate(pos) * LOTUS_SCALE, np.concatenate(nrm), np.concatenate(col).astype(np.float32),
                  np.concatenate(ids))
        if t >= 1.0:
            self.cached = result
        return result

    def _build_floating(self, rng):
        self.floating = []
        order = rng.permutation(len(self.langs))
        tries = 0
        while len(self.floating) < FLOATING and tries < 5000:
            tries += 1
            r, a = rng.uniform(2.0, 10.0), rng.uniform(0, TAU)
            x, z = r * math.sin(a), r * math.cos(a) - 0.5
            if any(math.hypot(x - px, z - pz) < pr + 0.25 for px, pz, pr, _ in PADS):
                continue
            sx, sy, depth = self.camera.project(np.array([x, 0.0, z]))
            if not (0.03 * self.size[0] < sx < 0.97 * self.size[0] and sy < self.size[1] * 0.74):
                continue
            scale = CAMERA_DISTANCE / depth
            lang = int(order[len(self.floating) % len(order)])
            color = mix(PETAL_PINK, PETAL_PALE, rng.uniform(0.2, 1.0)) * (0.55 + 0.45 * min(1.0, scale))
            size = max(7, round(16 * self.text_k * min(scale, 1.15)))
            self.floating.append(dict(x=x, z=z, lang=lang, size=size, surf=self.phrase(lang, size, color),
                                      offset=rng.uniform(0, TAU), drift=rng.uniform(-0.25, 0.25),
                                      appear=rng.uniform(0.45, 0.95)))
        self.highlight: dict[int, pygame.Surface] = {}
        self.drops = []
        for i in range(DROPS):
            r, a = rng.uniform(1.6, 4.5), rng.uniform(0, TAU)
            lang = rng.integers(len(self.langs))
            self.drops.append(dict(x=r * math.sin(a), z=r * math.cos(a) - 0.5, offset=i / DROPS + rng.uniform(0, 0.08),
                                   surf=self.phrase(lang, 18 * self.text_k, HIGHLIGHT)))
        self.ambient = rng.random((AMBIENT_RIPPLES, 3))

    def _build_sky(self, rng):
        w, h = self.size
        gy = np.linspace(0, 1, 256)
        horizon = self.camera.project(np.array([0.0, 0.0, 400.0]))[1] / h
        sky = mix(SKY_TOP, SKY_HORIZON, smoothstep(0.0, max(horizon, 0.05), gy) ** 1.7)
        below = gy > horizon
        sky[below] = mix(np.asarray(SKY_HORIZON) * 0.35, WATER_DEEP, smoothstep(horizon, horizon + 0.07, gy[below]))
        column = pygame.surfarray.make_surface(np.clip(sky, 0, 255).astype(np.uint8)[None, :, :])
        self.sky = pygame.transform.smoothscale(column, self.size).convert()
        for _ in range(int(220 * self.k)):
            x, y = rng.uniform(0, w), rng.uniform(0, h * horizon * 0.95)
            c = int(rng.uniform(60, 200))
            self.sky.set_at((int(x), int(y)), (c, c, min(255, c + 30)))
        r = round(46 * self.k)
        self.moon = pygame.Surface((8 * r, 8 * r))
        for i in range(4 * r, 0, -1):
            f = i / (4 * r)
            level = 1.0 if i <= r else 0.55 * (1 - f) ** 2.2
            pygame.draw.circle(self.moon, [int(c * level) for c in MOON], (4 * r, 4 * r), i)

    # ---- ripples
    def ripple_sources(self, phase, t):
        turn = phase / TAU
        gate = float(smoothstep(0.35, 0.8, t))
        for k in range(3):                                    # the lotus breathes rings
            yield 0.0, 0.0, (3 * turn + k / 3) % 1.0, 0.055 * gate, 1.5
        for x, z, off in self.ambient:
            yield (x - 0.5) * 9, z * 6 - 1, (2 * turn + off) % 1.0, 0.030 * gate, 0.1
        for d in self.drops:
            age = ((turn + d["offset"]) % 1.0 - 0.18) / 0.82
            if age >= 0:
                yield d["x"], d["z"], age, 0.06 * gate, 0.05

    def heights(self, x, z, phase, t):
        """Ripple slope (dh/dx, dh/dz) and ring brightness on the water."""
        gx = np.zeros_like(x)
        gz = np.zeros_like(x)
        glow = np.zeros_like(x)
        for sx, sz, age, amp, r0 in self.ripple_sources(phase, t):
            env = amp * (1 - age) ** 2
            if env < 1e-3:
                continue
            front = r0 + 6.5 * age
            dx, dz = x - sx, z - sz
            r = np.hypot(dx, dz) + 1e-6
            a = (r - front) / 0.28
            near = np.abs(a) < 3.2
            if not near.any():
                continue
            an, rn = a[near], r[near]
            bump = np.exp(-an ** 2)
            slope = env * bump * (-2 * an / 0.28 * np.cos(an * 4.5) - np.sin(an * 4.5) * 4.5 / 0.28)
            gx[near] += slope * dx[near] / rn
            gz[near] += slope * dz[near] / rn
            glow[near] += env * 14 * bump * np.abs(np.cos(an * 4.5))
        gx += 0.020 * np.cos(3.1 * x + 2 * phase) * np.sin(1.7 * z)
        gz += 0.020 * np.cos(2.3 * z - 3 * phase + 0.6 * x)
        return gx, gz, glow

    # ---- per frame
    def draw(self, seconds):
        phase, t = self.timing(seconds)
        cam = self.camera
        cam.set(CAMERA_SWAY * math.sin(phase), CAMERA_TILT)
        g = self.grid
        self.canvas.blit(self.sky, (0, 0))
        mx, my, _ = cam.project(cam.eye + MOON_DIR * 300)
        self.canvas.blit(self.moon, self.moon.get_rect(center=(mx, my)), special_flags=pygame.BLEND_RGB_ADD)

        bob = 0.025 * math.sin(2 * phase)
        lp, ln, lc, lid = self.lotus(t)
        lp = lp + np.array([0.0, bob, 0.0])
        sp, sn, sc = self.static
        pos, nrm, col = np.concatenate([lp, sp]), np.concatenate([ln, sn]), np.concatenate([lc, sc])
        lit = shade(pos, nrm, col, cam.eye, LIGHT, ambient=0.42, shine=0.10, translucency=0.35)
        view = normalize(cam.eye - pos)
        rim = (1 - np.abs(np.einsum("ij,ij->i", nrm, view))) ** 3
        glow = np.maximum(-(nrm * np.sign(np.einsum("ij,ij->i", nrm, view))[:, None]) @ MOON_DIR, 0)
        lit = (lit + col * (0.35 * rim + 0.45 * glow)[:, None]) * BRIGHTNESS
        lit *= 255.0 / np.maximum(lit.max(axis=1, keepdims=True), 255.0)
        sx, sy, depth = cam.project(pos)
        front = g.nearest(sx, sy, depth)
        has_obj = front >= 0
        obj_depth = np.where(has_obj, depth[np.maximum(front, 0)], np.inf)
        obj_color = lit[np.maximum(front, 0)]

        # water: where each cell's ray meets the pond
        rays = cam.rays(g.px, g.py)
        down = rays[..., 1] < -1e-3
        hit_t = np.where(down, -cam.eye[1] / np.where(down, rays[..., 1], -1), np.inf)
        hit = cam.eye + rays * np.where(down, hit_t, 0)[..., None]
        water_depth = np.where(down, ((hit - cam.target) @ cam.rot.T)[..., 2] + cam.distance, np.inf)
        rows, cols = np.nonzero(down)
        wx, wz = hit[rows, cols, 0], hit[rows, cols, 2]
        dhx, dhz, glow = self.heights(wx, wz, phase, t)
        n = normalize(np.stack([-dhx, np.ones_like(dhx), -dhz], axis=1))
        d = rays[rows, cols]
        cos = -np.einsum("ij,ij->i", d, n)
        refl = d + 2 * cos[:, None] * n
        sky = mix(REFLECT_HORIZON, REFLECT_TOP, np.clip(refl[:, 1] * 2.4, 0, 1))
        moon = np.maximum(refl @ MOON_DIR, 0)
        sky = sky + np.asarray(MOON)[None] * (moon ** 2500 * 2.4 + moon ** 250 * 0.20)[:, None]
        fres = 0.08 + 0.92 * (1 - np.clip(cos, 0, 1)) ** 5
        water = np.asarray(WATER_DEEP) * (1 - fres)[:, None] + sky * (0.75 * fres)[:, None]
        water += np.asarray(RING)[None] * np.clip(glow, 0, 1.2)[:, None] * 0.55

        # the lotus mirrored in the water, wobbled by the ripples
        mirror = pos * np.array([1, -1, 1])
        mx_, my_, md = cam.project(mirror)
        mfront = g.nearest(mx_, my_, md)
        wobble_c = np.clip(cols + np.rint(n[:, 0] * 14).astype(int), 0, g.cols - 1)
        wobble_r = np.clip(rows + np.rint(n[:, 2] * 6).astype(int), 0, g.rows - 1)
        m = mfront[wobble_r, wobble_c]
        seen = m >= 0
        water[seen] = water[seen] * 0.45 + lit[m[seen]] * 0.38

        color = np.zeros((g.rows, g.cols, 3))
        color[rows, cols] = water
        use_obj = has_obj & (obj_depth <= water_depth + 0.03)
        color = np.where(use_obj[..., None], obj_color, color)
        piece = np.concatenate([lid, np.full(len(sp), 2)])
        own = np.where(use_obj, piece[np.maximum(front, 0)], -1)
        depth_grid = np.where(use_obj, obj_depth, np.where(down, water_depth, np.inf))
        shading = contact_shade(depth_grid, max(2, g.cols // 60), occlusion=0.5, outline=0.5, edge=(0.03, 0.2))
        shading = np.where(use_obj, shading * np.where(piece_seams(own, obj_depth, gap=0.01), 0.55, 1.0), 1.0)
        color = color * shading[..., None]
        chars = np.where(use_obj, g.patterns["flower"], np.where(down, g.patterns["water"], g.blank))
        g.paint(self.canvas, chars, color)

        idx, alpha = self.caption_state(seconds, t)
        self._draw_floating(phase, t, use_obj, obj_depth, idx, alpha)
        self._draw_drops(phase, t)
        self.draw_glow(110)
        self.draw_dust(phase, t)
        self.draw_caption(idx, alpha)
        self.draw_hud([f"bloom {float(smoothstep(0.22, 0.89, t)):4.0%}",
                       f"petals {sum(l[0] for l in LAYERS)}   lily pads {len(PADS)}"])
        return self.canvas

    def _draw_floating(self, phase, t, use_obj, obj_depth, caption_idx, caption_alpha):
        g = self.grid
        for i, f in enumerate(self.floating):
            a = float(smoothstep(f["appear"], f["appear"] + 0.12, t))
            if a <= 0.01:
                continue
            drift = f["drift"] * math.sin(phase + f["offset"])
            x = f["x"] * math.cos(drift) - f["z"] * math.sin(drift)
            z = f["x"] * math.sin(drift) + f["z"] * math.cos(drift)
            sx, sy, depth = self.camera.project(np.array([x, 0.02 + 0.03 * math.sin(2 * phase + f["offset"]), z]))
            col, row = int(sx // g.cell_w), int(sy // g.cell_h)
            if not (0 <= row < g.rows and 0 <= col < g.cols):
                continue
            if use_obj[row, col] and obj_depth[row, col] < depth - 0.1:
                continue
            surf = f["surf"]
            surf.set_alpha(int(225 * a))
            self.canvas.blit(surf, surf.get_rect(center=(sx, sy)))
            if f["lang"] == caption_idx and caption_alpha > 0.01:
                if i not in self.highlight:
                    self.highlight[i] = self.phrase(f["lang"], round(f["size"] * 1.3) + 2, HIGHLIGHT)
                hl = self.highlight[i]
                hl.set_alpha(int(255 * caption_alpha))
                self.canvas.blit(hl, hl.get_rect(center=(sx, sy)))

    def _draw_drops(self, phase, t):
        gate = float(smoothstep(0.55, 0.9, t))
        turn = phase / TAU
        for d in self.drops:
            u = (turn + d["offset"]) % 1.0
            if u < 0.18:                                       # falling
                p = u / 0.18
                y = 4.0 * (1 - p ** 1.6)
                alpha = float(smoothstep(0, 0.15, p))
            elif u < 0.30:                                     # just landed, sinking in
                y, alpha = 0.0, 1 - float(smoothstep(0.18, 0.30, u))
            else:
                continue
            sx, sy, _ = self.camera.project(np.array([d["x"], y, d["z"]]))
            surf = d["surf"]
            surf.set_alpha(int(240 * alpha * gate))
            self.canvas.blit(surf, surf.get_rect(center=(sx, sy)))


if __name__ == "__main__":
    run(LotusPond, "lotus_pond", "A lotus on rippling water, with 'I love you' in 222 languages")
