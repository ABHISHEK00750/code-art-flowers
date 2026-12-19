"""One cherry blossom tree whose blossoms say "I love you" in 222 languages.

The bark and the grass are "love you" letters; the blossoms are the phrases themselves.
Keys: Space pause · R restart · F fullscreen · S record (Shift+S social mp4) · Esc quit
CLI:  py blossom_tree.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from love_common import LetterGrid, Stage, TAU, bokeh_layer, mix, run, smoothstep

SEED = 21
MAX_DEPTH = 7
TREE_HEIGHT = 2.15
TREE_HALF_WIDTH = 1.55
GROW_SHARE = 0.62
SWAY = 0.035
BLOSSOM_COUNT = 560          # phrases among the flowers
FLOWERS = 2200               # real five-petalled sakura flowers
BLOSSOM_SIZES = (10, 12, 15, 19)
BLOSSOM_SIZE_ODDS = (0.30, 0.34, 0.24, 0.12)
CLUSTER_SPREAD = 0.11
FALLING_PHRASES = 46
FALLING_PETALS = 110

BARK_DARK, BARK_LIGHT, TWIG = (60, 40, 38), (196, 140, 116), (190, 136, 132)
MOSS_TOP, MOSS_DEEP = (82, 104, 56), (30, 26, 24)
PETAL_PALE, PETAL_PINK, PETAL_DEEP = (255, 238, 243), (255, 172, 198), (238, 104, 146)
HIGHLIGHT = (255, 232, 176)
LIGHT = np.array([-0.55, 0.45, 0.70]) / np.linalg.norm([-0.55, 0.45, 0.70])


def sway(x, y, phase):
    h = np.clip(y / TREE_HEIGHT, 0.0, 1.0) ** 1.6
    dx = SWAY * h * (np.sin(phase + 0.9 * x) + 0.35 * np.sin(2 * phase + 1.7 * y + 0.5))
    dy = -0.30 * SWAY * h * np.sin(phase + 0.9 * x + 0.8)
    return dx, dy


class Tree:
    def __init__(self, rng):
        self.rng = rng
        self.branches: list[dict] = []
        self._grow(np.array([0.0, 0.0]), 0.03, 0.80, 0.26, 0, 0.0)
        pts = np.array([b[k] for b in self.branches for k in ("p0", "p1", "c")])
        fit = min(TREE_HEIGHT / pts[:, 1].max(), TREE_HALF_WIDTH / np.abs(pts[:, 0]).max())
        end = max(b["t1"] for b in self.branches)
        for b in self.branches:
            for key in ("p0", "c", "p1"):
                b[key] = b[key] * fit
            b["w0"] *= fit
            b["w1"] *= fit
            b["t0"] *= GROW_SHARE / end
            b["t1"] *= GROW_SHARE / end

    def _grow(self, p0, angle, length, width, depth, t0):
        rng = self.rng
        direction = np.array([math.sin(angle), math.cos(angle)])
        p1 = p0 + length * direction
        ctrl = (p0 + p1) / 2 + np.array([-direction[1], direction[0]]) * rng.normal(0.0, 0.10) * length
        leaf = depth >= MAX_DEPTH
        w1 = width * (0.40 if leaf else 0.74)
        t1 = t0 + length
        self.branches.append(dict(p0=p0, c=ctrl, p1=p1, w0=width, w1=w1, depth=depth, t0=t0, t1=t1))
        if leaf:
            return
        if depth == 0:
            angles = [angle - 0.62, angle + 0.04, angle + 0.58]
        else:
            n = 3 if (depth < 4 and rng.random() < 0.28) else 2
            spread = rng.uniform(0.36, 0.58)
            angles = list(angle + np.linspace(-spread, spread, n) + rng.normal(0, 0.10, n))
        for a in angles:
            if 1 <= depth <= 3:
                a += 0.08 * math.copysign(1.0, a)
            a = float(np.clip(a, -1.55, 1.55))
            ratio = rng.uniform(0.70, 0.84) * (0.88 if depth == 0 and abs(a) < 0.3 else 1.0)
            self._grow(p1, a, length * ratio, w1 * (0.78 if len(angles) == 2 else 0.70), depth + 1, t1)

    @staticmethod
    def point(b, s):
        s = np.asarray(s)[..., None]
        return (1 - s) ** 2 * b["p0"] + 2 * (1 - s) * s * b["c"] + s ** 2 * b["p1"]

    @staticmethod
    def tangent(b, s):
        s = np.asarray(s)[..., None]
        d = 2 * (1 - s) * (b["c"] - b["p0"]) + 2 * s * (b["p1"] - b["c"])
        return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)


class BlossomTree(Stage):
    INTRO_SECONDS = 9.0
    LOOP_SECONDS = 16.0       # intro + loop = the 25 s reel
    TITLE = "I love you"

    def __init__(self, width, height, portrait=False):
        super().__init__(width, height, portrait)
        if portrait:
            self.unit, self.base = width * 0.30, (width / 2, height * 0.70)
        else:
            self.unit, self.base = height * 0.31, (width / 2, height * 0.80)
        self.text_k = self.unit / 324.0
        rng = np.random.default_rng(SEED)
        self.grid = LetterGrid(width, height, self.k, {"wood": "love you ", "ground": "i love you "}, fill=0.32,
                               char_size=7)
        self.tree = Tree(rng)
        self._build_wood()
        self._build_ground(rng)
        self._build_blossoms(rng)
        self._build_flowers(rng)
        self._build_falling(rng)
        self._build_background()

    def to_screen(self, x, y):
        return self.base[0] + np.asarray(x) * self.unit, self.base[1] - np.asarray(y) * self.unit

    def _build_wood(self):
        g = self.grid
        step = 0.45 * min(g.cell_w, g.cell_h) / self.unit
        min_r = 0.55 * g.cell_w / self.unit
        pos, owner, along, color = [], [], [], []
        for i, b in enumerate(self.tree.branches):
            length = np.linalg.norm(b["p1"] - b["p0"]) * 1.05
            s = np.linspace(0, 1, max(2, math.ceil(length / step)))
            centre, tangent = Tree.point(b, s), Tree.tangent(b, s)
            normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
            radius = np.maximum((b["w0"] + (b["w1"] - b["w0"]) * s) / 2, min_r)
            across = max(1, math.ceil(2 * radius.max() / step))
            v = np.linspace(-1, 1, across) if across > 1 else np.zeros(1)
            vv, ss = np.meshgrid(v, s)
            p = centre[:, None, :] + normal[:, None, :] * (radius[:, None, None] * vv[..., None])
            n3 = np.concatenate([normal[:, None, :] * vv[..., None],
                                 np.sqrt(np.maximum(1 - vv ** 2, 0))[..., None]], axis=2)
            diffuse = np.maximum(n3 @ LIGHT, 0.0)
            bark = mix(BARK_DARK, BARK_LIGHT, np.clip(0.22 + 0.95 * diffuse, 0, 1))
            fissure = 0.72 + 0.28 * np.abs(np.sin(vv * 7.0 + np.sin(ss * length * 40 + i) * 1.5))
            lenticel = 1 + 0.25 * (np.sin(ss * length * 160 + vv * 2) > 0.97)    # cherry bark's horizontal marks
            bark = bark * (fissure * lenticel)[..., None] if b["depth"] < 5 else bark
            bark = mix(bark, np.asarray(TWIG) * (0.35 + 0.75 * diffuse[..., None]),
                       smoothstep(3, MAX_DEPTH, b["depth"]) * 0.6)
            pos.append(p.reshape(-1, 2))
            owner.append(np.full(p.shape[0] * p.shape[1], i))
            along.append(ss.reshape(-1))
            color.append(bark.reshape(-1, 3))
        self.wood_pos = np.concatenate(pos)
        self.wood_owner = np.concatenate(owner)
        self.wood_along = np.concatenate(along)
        self.wood_color = np.concatenate(color).astype(np.float32)
        self.branch_t0 = np.array([b["t0"] for b in self.tree.branches])
        self.branch_t1 = np.array([b["t1"] for b in self.tree.branches])

    def _build_ground(self, rng):
        g = self.grid
        x = (g.px - self.base[0]) / self.unit
        y = (self.base[1] - g.py) / self.unit
        top = 0.06 * np.exp(-(x / 1.5) ** 2) - 0.015
        fade = np.exp(-(np.abs(x) / (2.2 if self.portrait else 2.9)) ** 4) * smoothstep(-0.40, -0.05, y)
        inside = (y <= top) & (fade > 0.06)
        moss = mix(MOSS_TOP, MOSS_DEEP, np.clip((top - y) / 0.30, 0, 1))
        moss *= (0.55 + 0.45 * smoothstep(-0.4, 0.4, -x * 0.4 + 0.2))[..., None]
        self.ground_color = (moss * (fade * inside)[..., None]).astype(np.float32)
        self.ground_inside = inside
        chance = 0.38 * np.exp(-(x / 1.9) ** 2) * smoothstep(-0.22, 0.02, y)
        self.ground_petal = inside & (rng.random(inside.shape) < chance)
        self.ground_petal_time = rng.uniform(0.70, 1.0, inside.shape)
        self.ground_petal_color = (mix(PETAL_DEEP, PETAL_PALE, rng.random(inside.shape))
                                   * (rng.uniform(0.55, 1.0, inside.shape) * fade)[..., None]).astype(np.float32)

    def _build_blossoms(self, rng):
        anchors = [b for b in self.tree.branches if b["depth"] >= MAX_DEPTH - 2]
        w = np.array([(1.0, 1.6, 2.4)[b["depth"] - (MAX_DEPTH - 2)] for b in anchors])
        picks = rng.choice(len(anchors), BLOSSOM_COUNT, p=w / w.sum())
        order = rng.permutation(BLOSSOM_COUNT)
        self.blossoms = []
        for n, pick in enumerate(picks):
            b = anchors[pick]
            sc = int(rng.choice(4, p=BLOSSOM_SIZE_ODDS))
            s = rng.uniform(0.35, 1.0) if b["depth"] < MAX_DEPTH else rng.uniform(0.2, 1.0)
            p = Tree.point(b, s) + rng.normal(0, CLUSTER_SPREAD, 2) * (0.6 + 0.4 * sc / 3)
            z = float(np.clip(sc / 3 * 0.7 + rng.uniform(0, 0.3), 0, 1))
            base = (PETAL_PALE, PETAL_PINK, PETAL_DEEP)[rng.choice(3, p=(0.36, 0.42, 0.22))]
            light = 0.62 + 0.38 * float(np.clip((-p[0] * 0.35 + p[1] * 0.45) / 1.4 + 0.35, 0, 1))
            size = max(7, round(BLOSSOM_SIZES[sc] * self.text_k))
            lang = order[n] % len(self.langs)
            self.blossoms.append(dict(x=p[0], y=p[1], z=z, lang=lang, size=size,
                                      surf=self.phrase(lang, size, np.asarray(base) * light * (0.5 + 0.5 * z)),
                                      bloom=min(0.97, b["t0"] + s * (b["t1"] - b["t0"]) + rng.uniform(0.03, 0.30)),
                                      flicker=rng.uniform(0, TAU)))
        self.blossoms.sort(key=lambda d: d["z"])
        self.blossom_xy = np.array([[d["x"], d["y"]] for d in self.blossoms])
        self.blossom_bloom = np.array([d["bloom"] for d in self.blossoms])
        self.blossom_flicker = np.array([d["flicker"] for d in self.blossoms])
        self.highlight: dict[int, pygame.Surface] = {}

    def _flower_sprite(self, size, petal, eye, angle):
        """A sakura flower: five rounded petals with a notch at the tip, a deep pink eye and stamens."""
        ss = 4
        d = max(4, int(size * ss))
        surf = pygame.Surface((d, d), pygame.SRCALPHA)
        c = d / 2
        for k in range(5):
            a = angle + k * TAU / 5
            pts = []
            for j in range(19):
                q = j / 18 * 2 - 1                                       # across the petal
                r = c * (0.95 - 0.22 * max(0.0, 1 - abs(q) * 5.5)) * (1 - 0.25 * q * q)   # notched tip
                w = 0.62 * q
                pts.append((c + r * math.cos(a + w), c + r * math.sin(a + w)))
            pts.append((c, c))
            pygame.draw.polygon(surf, petal, pts)
        pygame.draw.circle(surf, eye, (c, c), d * 0.16)
        for k in range(12):                                               # stamens
            a = angle + k * TAU / 12
            tip = (c + d * 0.24 * math.cos(a), c + d * 0.24 * math.sin(a))
            pygame.draw.line(surf, (250, 210, 220), (c, c), tip, max(1, ss // 2))
            pygame.draw.circle(surf, (236, 190, 90), tip, max(1, ss * 0.6))
        return pygame.transform.smoothscale(surf, (max(2, int(size)), max(2, int(size))))

    def _build_flowers(self, rng):
        anchors = [b for b in self.tree.branches if b["depth"] >= MAX_DEPTH - 2]
        w = np.array([(1.0, 1.6, 2.4)[b["depth"] - (MAX_DEPTH - 2)] for b in anchors])
        picks = rng.choice(len(anchors), FLOWERS // 3, p=w / w.sum())
        sprites = {}
        flowers = []
        for pick in picks:
            b = anchors[pick]
            s = rng.uniform(0.3, 1.0)
            centre = Tree.point(b, s) + rng.normal(0, CLUSTER_SPREAD * 0.9, 2)
            bloom = min(0.97, b["t0"] + s * (b["t1"] - b["t0"]) + rng.uniform(0.05, 0.30))
            for _ in range(rng.integers(2, 5)):                                 # flowers come in clusters
                p = centre + rng.normal(0, 0.025, 2)
                z = rng.random()
                size_class = int(np.clip(z * 4, 0, 3))
                tone = int(rng.integers(3))
                key = (size_class, tone, int(rng.integers(6)))
                if key not in sprites:
                    size = (7, 9, 11, 14)[size_class] * self.text_k
                    petal = ((255, 236, 242), (255, 206, 222), (248, 176, 200))[tone]
                    eye = ((236, 96, 132), (214, 70, 112), (200, 56, 96))[tone]
                    sprites[key] = self._flower_sprite(size, petal, eye, key[2] * TAU / 30)
                light = 0.62 + 0.38 * float(np.clip((-p[0] * 0.35 + p[1] * 0.45) / 1.4 + 0.35, 0, 1))
                flowers.append((z, p[0], p[1], key, bloom + rng.uniform(0, 0.05), light * (0.55 + 0.45 * z)))
        flowers.sort()
        self.flower_sprites = sprites
        self.flowers = flowers
        self.flower_xy = np.array([[f[1], f[2]] for f in flowers])
        self.flower_bloom = np.array([f[4] for f in flowers])
        self.flower_split = int(np.searchsorted([f[0] for f in flowers], 0.55))
        self.dimmed: dict = {}

    def _draw_flowers(self, phase, t, far):
        lo, hi = (0, self.flower_split) if far else (self.flower_split, len(self.flowers))
        if hi <= lo:
            return
        grow = smoothstep(self.flower_bloom[lo:hi], self.flower_bloom[lo:hi] + 0.08, t)
        xy = self.flower_xy[lo:hi]
        dx, dy = sway(xy[:, 0], xy[:, 1], phase)
        sx, sy = self.to_screen(xy[:, 0] + dx, xy[:, 1] + dy)
        for i in range(hi - lo):
            g = grow[i]
            if g <= 0.02:
                continue
            _, _, _, key, _, light = self.flowers[lo + i]
            level = int(light * 8)
            surf = self.dimmed.get((key, level))
            if surf is None:
                surf = self.flower_sprites[key].copy()
                v = int(255 * level / 8)
                surf.fill((v, v, v, 255), special_flags=pygame.BLEND_RGBA_MULT)
                self.dimmed[(key, level)] = surf
            if g < 0.98:
                surf = pygame.transform.rotozoom(surf, 0, 0.3 + 0.7 * g)
            self.canvas.blit(surf, surf.get_rect(center=(sx[i], sy[i])))

    def _build_falling(self, rng):
        self.falling = []
        for _ in range(FALLING_PHRASES):
            src = self.blossoms[rng.integers(len(self.blossoms))]
            color = mix(PETAL_PINK, PETAL_PALE, rng.uniform(0.2, 1.0))
            self.falling.append(dict(x=src["x"], y=src["y"], offset=rng.random(), life=rng.uniform(0.38, 0.70),
                                     surf=self.phrase(src["lang"], rng.choice((11, 13, 15)) * self.text_k, color),
                                     drift=rng.uniform(0.25, 0.9), wobble=rng.random(),
                                     spin=rng.uniform(12, 32), land=rng.uniform(-0.12, 0.03)))
        self.petal_sprites = []
        for size in (5, 7, 9):
            w, h = max(2, round(size * self.text_k)), max(2, round(size * 0.62 * self.text_k))
            for color in (PETAL_PALE, PETAL_PINK, PETAL_DEEP):
                base = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(base, color, base.get_rect())
                self.petal_sprites.append([pygame.transform.rotate(base, a) for a in range(0, 180, 15)])
        self.petals = np.random.default_rng(SEED + 3).random((FALLING_PETALS, 7))

    def _build_background(self):
        w, h = self.size
        gw, gh = 192, max(2, round(192 * h / w))
        x, y = np.meshgrid(np.linspace(0, 1, gw), np.linspace(0, h / w, gh), indexing="ij")
        cx, cy = self.to_screen(0, 1.3)
        halo = np.exp(-((x - cx / w) ** 2 + (y - cy / w) ** 2) / (2 * (0.95 * self.unit / w) ** 2))
        sun = np.exp(-((x - 0.12) ** 2 + (y - 0.05) ** 2) / 0.06)
        color = np.asarray(self.BACKGROUND) + halo[..., None] * [54, 20, 36] + sun[..., None] * [40, 24, 12]
        small = pygame.surfarray.make_surface(np.clip(color, 0, 255).astype(np.uint8))
        self.background = pygame.transform.smoothscale(small, self.size).convert()
        lights = bokeh_layer(self.size, np.random.default_rng(SEED + 9), 30,
                             ((255, 150, 190), (255, 200, 220), (255, 190, 140)), area=(0, 0, 1, 0.7),
                             radius=(6, 24), k=self.k)
        lights.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_MULT)
        self.background.blit(lights, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    # ---- per frame
    def draw(self, seconds):
        phase, t = self.timing(seconds)
        self.canvas.blit(self.background, (0, 0))
        self._draw_letters(phase, t)
        idx, alpha = self.caption_state(seconds, t)
        self._draw_flowers(phase, t, far=True)
        bloomed = self._draw_blossoms(phase, t, idx, alpha)
        self._draw_flowers(phase, t, far=False)
        self._draw_falling(phase, t)
        self.draw_glow(105)
        self.draw_dust(phase, t)
        self.draw_caption(idx, alpha)
        self.draw_hud([f"bloom {bloomed / len(self.blossoms):4.0%}",
                       f"blossoms {bloomed:,}"])
        return self.canvas

    def _draw_letters(self, phase, t):
        g = self.grid
        progress = np.clip((t - self.branch_t0) / np.maximum(self.branch_t1 - self.branch_t0, 1e-6), 0, 1)
        visible = self.wood_along <= progress[self.wood_owner] + 1e-6
        pos = self.wood_pos[visible]
        dx, dy = sway(pos[:, 0], pos[:, 1], phase)
        cell, inside = g.cells(*self.to_screen(pos[:, 0] + dx, pos[:, 1] + dy))
        cell = cell[inside]
        total = g.rows * g.cols
        count = np.bincount(cell, minlength=total)
        wood = self.wood_color[visible][inside]
        color = np.stack([np.bincount(cell, wood[:, c], minlength=total) for c in range(3)], axis=1)
        color = (color / np.maximum(count, 1)[:, None]).reshape(g.rows, g.cols, 3)
        has_wood = (count > 0).reshape(g.rows, g.cols)
        ground = self.ground_color * float(smoothstep(0.0, 0.18, t))
        fallen = self.ground_petal & (self.ground_petal_time <= t)
        ground = np.where(fallen[..., None], self.ground_petal_color, ground)
        color = np.where(has_wood[..., None], color, ground)
        chars = np.where(has_wood, g.patterns["wood"], g.patterns["ground"])
        chars = np.where(has_wood | self.ground_inside, chars, g.blank)
        g.paint(self.canvas, chars, color)

    def _draw_blossoms(self, phase, t, caption_idx, caption_alpha):
        grow = smoothstep(self.blossom_bloom, self.blossom_bloom + 0.10, t)
        dx, dy = sway(self.blossom_xy[:, 0], self.blossom_xy[:, 1], phase)
        sx, sy = self.to_screen(self.blossom_xy[:, 0] + dx, self.blossom_xy[:, 1] + dy)
        twinkle = 0.84 + 0.16 * np.sin(2 * phase + self.blossom_flicker)
        bloomed = 0
        for i, d in enumerate(self.blossoms):
            g = grow[i]
            if g <= 0.01:
                continue
            bloomed += 1
            surf = d["surf"] if g >= 0.999 else pygame.transform.rotozoom(d["surf"], 0, 0.35 + 0.65 * g)
            surf.set_alpha(int(255 * g * twinkle[i]))
            self.canvas.blit(surf, surf.get_rect(center=(sx[i], sy[i])))
            if d["lang"] == caption_idx and caption_alpha > 0.01 and g > 0.99:
                if i not in self.highlight:
                    self.highlight[i] = self.phrase(d["lang"], round(d["size"] * 1.35) + 2, HIGHLIGHT)
                hl = self.highlight[i]
                hl.set_alpha(int(255 * caption_alpha))
                self.canvas.blit(hl, hl.get_rect(center=(sx[i], sy[i])))
        return bloomed

    def _draw_falling(self, phase, t):
        gate = float(smoothstep(0.72, 1.0, t))
        if gate <= 0:
            return
        turn = phase / TAU
        for f in self.falling:
            u = (turn + f["offset"]) % 1.0
            if u >= f["life"]:
                continue
            p = u / f["life"]
            x = f["x"] + f["drift"] * p + 0.10 * math.sin(TAU * (1.5 * p + f["wobble"]))
            y = f["y"] + (f["land"] - f["y"]) * p ** 1.15
            alpha = float(smoothstep(0, 0.08, p) * (1 - smoothstep(0.80, 1.0, p))) * gate
            if alpha > 0.01:
                surf = pygame.transform.rotozoom(f["surf"], f["spin"] * math.sin(TAU * (1.2 * p + f["wobble"])), 1.0)
                surf.set_alpha(int(235 * alpha))
                self.canvas.blit(surf, surf.get_rect(center=self.to_screen(x, y)))
        for px, py, offset, life, kind, wob, drift in self.petals:
            u = (turn * (1 + int(kind * 2)) + offset) % 1.0
            life = 0.35 + 0.5 * life
            if u >= life:
                continue
            p = u / life
            x0, y0 = (px - 0.5) * 2 * TREE_HALF_WIDTH * 0.9, 0.9 + py * (TREE_HEIGHT - 0.9)
            x = x0 + (0.3 + drift) * p * 1.2 + 0.12 * math.sin(TAU * (2 * p + wob))
            y = y0 + (-0.05 - y0) * p
            frames = self.petal_sprites[int(kind * len(self.petal_sprites)) % len(self.petal_sprites)]
            sprite = frames[int((p * 3 + wob) * len(frames)) % len(frames)]
            sprite.set_alpha(int(230 * float(smoothstep(0, 0.1, p) * (1 - smoothstep(0.85, 1.0, p))) * gate))
            self.canvas.blit(sprite, sprite.get_rect(center=self.to_screen(x, y)))


if __name__ == "__main__":
    run(BlossomTree, "blossom_tree", "A cherry blossom tree of 'I love you' in 222 languages")
