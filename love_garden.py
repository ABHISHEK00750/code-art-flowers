"""A blossom garden that says "I love you" in 200+ languages.

Cherry trees whose blossoms are "I love you" in 222 languages, a flower garden on the bank,
and a pond with lotuses, lily pads, ripples and reflections. Bark, grass, flowers, lotuses
and water are drawn in "love you" letters, like tulip_bouquet.py.

Keys: Space pause · R restart · F fullscreen · S record (Shift+S = social mp4) · Esc quit
CLI:  py blossom_tree.py [--portrait] [--scale 1.5] [--export social]
"""
from __future__ import annotations

import argparse
import ctypes
import math
import os
import unicodedata
from pathlib import Path

import numpy as np
import pygame


# ---------------------------------------------------------------- settings
WIDTH, HEIGHT = 1920, 1080
PORTRAIT_SIZE = (1080, 1920)
VIDEO_SCALE = 1.0
FPS = 30
INTRO_SECONDS = 9.0
LOOP_SECONDS = 14.0
CAPTION_SECONDS = 1.6
VIDEO_FOLDER = "video"
SEED = 21

# trees: (x as a share of the half view width, scale, nearness 0..1, growth delay)
TREES = ((-0.08, 1.00, 1.00, 0.00), (0.60, 0.76, 0.86, 0.07), (-0.66, 0.70, 0.84, 0.10),
         (0.30, 0.46, 0.55, 0.16), (-0.36, 0.42, 0.50, 0.20), (0.93, 0.52, 0.62, 0.18),
         (-0.95, 0.50, 0.60, 0.22))
PORTRAIT_TREES = ((0.00, 1.00, 1.00, 0.00), (0.72, 0.58, 0.75, 0.10), (-0.72, 0.55, 0.72, 0.14),
                  (0.30, 0.38, 0.50, 0.20), (-0.34, 0.36, 0.48, 0.22))
MAX_DEPTH = 7
TREE_HEIGHT = 2.10          # world units for a tree of scale 1
TREE_HALF_WIDTH = 1.25
GROW_SHARE = 0.60           # share of the intro the main tree spends growing
SWAY = 0.035

BLOSSOM_TOTAL = 1150
BLOSSOM_SIZES = (10, 12, 15, 19)          # px at 1080p, far -> near
BLOSSOM_SIZE_ODDS = (0.30, 0.34, 0.24, 0.12)
CLUSTER_SPREAD = 0.11
FALLING_PHRASES = 54
FALLING_PETALS = 130
DUST_COUNT = 70
GLOW = 100                  # 0..255 bloom strength

WATER_TOP = -0.16           # world y where the pond begins
GARDEN_FLOWERS = 150
LOTUS_COUNT = 6
LONE_PADS = 6
AMBIENT_RIPPLES = 9
REFLECTION_TINT = (120, 112, 160)

CHAR_SIZE = 8
LINE_HEIGHT = 0.95
CELL_FILL = 0.36
SOLID_TEXT = "loveyou"
GROUND_TEXT = "i love you "

BACKGROUND = (7, 5, 9)
SKY_TOP, SKY_HORIZON = (9, 6, 16), (58, 26, 44)
BARK_DARK, BARK_LIGHT, TWIG = (46, 30, 30), (150, 104, 86), (168, 118, 116)
MOSS_TOP, MOSS_DEEP = (84, 110, 58), (30, 30, 24)
STEM = (70, 128, 58)
FLOWER_COLORS = ((255, 84, 116), (255, 196, 70), (186, 124, 255), (255, 248, 240),
                 (255, 140, 66), (120, 170, 255), (255, 120, 190))
PAD_DARK, PAD_LIGHT = (24, 70, 34), (96, 160, 76)
WATER_NEAR, WATER_FAR = (10, 18, 40), (22, 32, 66)
RIPPLE_COLOR = (150, 180, 235)
PETAL_PALE, PETAL_PINK, PETAL_DEEP = (255, 238, 243), (255, 172, 198), (238, 104, 146)
LOTUS_HEART = (255, 214, 90)
HIGHLIGHT = (255, 232, 176)
CAPTION_COLOR, CAPTION_DIM = (255, 214, 226), (178, 160, 172)
DUST_COLOR = (255, 206, 140)
HUD_COLOR, HUD_DIM = (190, 190, 190), (130, 130, 130)
USERNAME = "abhi"

TAU = math.tau
LIGHT = np.array([-0.55, 0.45, 0.70]) / np.linalg.norm([-0.55, 0.45, 0.70])

# ---------------------------------------------------------------- languages
LANGUAGES = (
    ("English", "I love you"), ("Spanish", "Te amo"), ("French", "Je t'aime"),
    ("German", "Ich liebe dich"), ("Italian", "Ti amo"), ("Portuguese", "Eu te amo"),
    ("Dutch", "Ik hou van jou"), ("Swedish", "Jag älskar dig"), ("Norwegian", "Jeg elsker deg"),
    ("Danish", "Jeg elsker dig"), ("Icelandic", "Ég elska þig"), ("Faroese", "Eg elski teg"),
    ("Finnish", "Minä rakastan sinua"), ("Estonian", "Ma armastan sind"), ("Hungarian", "Szeretlek"),
    ("Polish", "Kocham cię"), ("Czech", "Miluji tě"), ("Slovak", "Ľúbim ťa"),
    ("Slovenian", "Ljubim te"), ("Croatian", "Volim te"), ("Serbian", "Волим те"),
    ("Bosnian", "Volim te"), ("Macedonian", "Те сакам"), ("Bulgarian", "Обичам те"),
    ("Russian", "Я тебя люблю"), ("Ukrainian", "Я тебе кохаю"), ("Belarusian", "Я цябе кахаю"),
    ("Lithuanian", "Aš tave myliu"), ("Latvian", "Es tevi mīlu"), ("Romanian", "Te iubesc"),
    ("Albanian", "Të dua"), ("Greek", "Σ' αγαπώ"), ("Turkish", "Seni seviyorum"),
    ("Azerbaijani", "Səni sevirəm"), ("Kazakh", "Мен сені сүйемін"), ("Uzbek", "Men seni sevaman"),
    ("Kyrgyz", "Мен сени сүйөм"), ("Turkmen", "Men seni söýýärin"), ("Tatar", "Мин сине яратам"),
    ("Bashkir", "Мин һине яратам"), ("Chuvash", "Эпĕ сана юрататăп"), ("Mongolian", "Би чамд хайртай"),
    ("Georgian", "მიყვარხარ"), ("Armenian", "Ես քեզ սիրում եմ"), ("Arabic", "أحبك"),
    ("Persian", "دوستت دارم"), ("Urdu", "میں تم سے محبت کرتا ہوں"), ("Pashto", "زه تا سره مینه لرم"),
    ("Kurdish (Sorani)", "خۆشم دەوێیت"), ("Kurdish (Kurmanji)", "Ez ji te hez dikim"),
    ("Hebrew", "אני אוהב אותך"), ("Yiddish", "איך האב דיך ליב"),
    ("Hindi", "मैं तुमसे प्यार करता हूँ"), ("Bengali", "আমি তোমাকে ভালোবাসি"),
    ("Punjabi", "ਮੈਂ ਤੈਨੂੰ ਪਿਆਰ ਕਰਦਾ ਹਾਂ"), ("Gujarati", "હું તને પ્રેમ કરું છું"),
    ("Marathi", "मी तुझ्यावर प्रेम करतो"), ("Tamil", "நான் உன்னை காதலிக்கிறேன்"),
    ("Telugu", "నేను నిన్ను ప్రేమిస్తున్నాను"), ("Kannada", "ನಾನು ನಿನ್ನನ್ನು ಪ್ರೀತಿಸುತ್ತೇನೆ"),
    ("Malayalam", "ഞാൻ നിന്നെ സ്നേഹിക്കുന്നു"), ("Odia", "ମୁଁ ତୁମକୁ ଭଲ ପାଏ"),
    ("Assamese", "মই তোমাক ভাল পাওঁ"), ("Nepali", "म तिमीलाई माया गर्छु"), ("Sinhala", "මම ඔයාට ආදරෙයි"),
    ("Sanskrit", "त्वयि स्निह्यामि"), ("Konkani", "हांव तुजेर मोग करता"),
    ("Maithili", "हम अहाँसँ प्रेम करैत छी"), ("Bhojpuri", "हम तोहसे प्यार करेलीं"),
    ("Manipuri", "ঐ নংবু নুংশি"), ("Sindhi", "مان توسان پيار ڪريان ٿو"),
    ("Chinese (Mandarin)", "我爱你"), ("Cantonese", "我愛你"), ("Japanese", "愛してる"),
    ("Korean", "사랑해"), ("Vietnamese", "Anh yêu em"), ("Thai", "ฉันรักคุณ"),
    ("Lao", "ຂ້ອຍຮັກເຈົ້າ"), ("Khmer", "ខ្ញុំស្រលាញ់អ្នក"), ("Burmese", "ချစ်တယ်"),
    ("Tibetan", "ང་ཁྱེད་རང་ལ་དགའ་པོ་ཡོད།"), ("Indonesian", "Aku cinta kamu"),
    ("Malay", "Saya cintakan awak"), ("Tagalog", "Mahal kita"), ("Cebuano", "Gihigugma tika"),
    ("Ilocano", "Ay-ayaten ka"), ("Hiligaynon", "Palangga ta ka"), ("Javanese", "Aku tresna marang kowe"),
    ("Sundanese", "Abdi bogoh ka anjeun"), ("Waray", "Hinigugma ta ikaw"),
    ("Kapampangan", "Kaluguran daka"), ("Bikol", "Namumutan ta ka"), ("Pangasinan", "Inaro taka"),
    ("Tetum", "Hau hadomi o"), ("Malagasy", "Tiako ianao"), ("Hawaiian", "Aloha au iā ʻoe"),
    ("Māori", "Kei te aroha au ki a koe"), ("Samoan", "Ou te alofa ia te oe"), ("Tongan", "ʻOfa atu"),
    ("Fijian", "Au domoni iko"), ("Tahitian", "Ua here au ia oe"), ("Chamorro", "Hu guaiya hao"),
    ("Kiribati", "I tangiriko"), ("Swahili", "Nakupenda"), ("Amharic", "እወድሃለሁ"),
    ("Somali", "Waan ku jeclahay"), ("Oromo", "Sin jaalladha"), ("Yoruba", "Mo nífẹ̀ẹ́ rẹ"),
    ("Igbo", "A hụrụ m gị n'anya"), ("Hausa", "Ina son ki"), ("Zulu", "Ngiyakuthanda"),
    ("Xhosa", "Ndiyakuthanda"), ("Afrikaans", "Ek is lief vir jou"), ("Sesotho", "Ke a o rata"),
    ("Setswana", "Ke a go rata"), ("Shona", "Ndinokuda"), ("Kinyarwanda", "Ndagukunda"),
    ("Kirundi", "Ndagukunda"), ("Luganda", "Nkwagala"), ("Lingala", "Nalingi yo"),
    ("Wolof", "Dama la nob"), ("Twi", "Me dɔ wo"), ("Ewe", "Melɔ̃ wò"), ("Fula", "Mi yidi ma"),
    ("Chichewa", "Ndimakukonda"), ("Bemba", "Ndakutemwa"), ("Tsonga", "Ndza ku rhandza"),
    ("Venda", "Ndi a ni funa"), ("Swati", "Ngiyakutsandza"), ("Ndebele", "Ngiyakuthanda"),
    ("Kikuyu", "Nĩngwendete"), ("Luo", "Aheri"), ("Sango", "Mbi yé mo"), ("Kongo", "Mono ke zola nge"),
    ("Bambara", "N b'i fɛ"), ("Fon", "Un yí wan nú we"), ("Northern Sotho", "Ke a go rata"),
    ("Haitian Creole", "Mwen renmen ou"), ("Jamaican Patois", "Mi love yuh"),
    ("Tok Pisin", "Mi laikim yu"), ("Bislama", "Mi lavem yu"), ("Esperanto", "Mi amas vin"),
    ("Latin", "Te amo"), ("Irish", "Tá grá agam duit"), ("Scottish Gaelic", "Tha gaol agam ort"),
    ("Welsh", "Rwy'n dy garu di"), ("Breton", "Da garout a ran"), ("Cornish", "My a'th kar"),
    ("Manx", "Ta graih aym ort"), ("Basque", "Maite zaitut"), ("Catalan", "T'estimo"),
    ("Galician", "Quérote"), ("Occitan", "T'aimi"), ("Corsican", "Ti tengu caru"),
    ("Sardinian", "Deo t'amo"), ("Sicilian", "Ti vogghiu beni"), ("Neapolitan", "Te voglio bene"),
    ("Venetian", "Te vojo ben"), ("Friulian", "Ti vuei ben"), ("Romansh", "Jau t'amel"),
    ("Luxembourgish", "Ech hunn dech gär"), ("West Frisian", "Ik hâld fan dy"),
    ("Alsatian", "Ich hab di gära"), ("Swiss German", "Ich liebä di"), ("Bavarian", "I mog di"),
    ("Low German", "Ik heff di leev"), ("Limburgish", "Ich hoa dich leef"), ("Walloon", "Dji t'inme"),
    ("Asturian", "Quiérote"), ("Aragonese", "T'aimo"), ("Ladino", "Te kero"), ("Maltese", "Inħobbok"),
    ("Upper Sorbian", "Lubuju će"), ("Kashubian", "Kòchóm cë"), ("Rusyn", "Я тя люблю"),
    ("Northern Sámi", "Mun ráhkistan du"), ("Greenlandic", "Asavakkit"), ("Inuktitut", "ᓇᒡᓕᒋᕙᒋᑦ"),
    ("Cherokee", "ᎬᎨᏳᎢ"), ("Navajo", "Ayóó ánííníshní"), ("Lakota", "Tečhíȟila"),
    ("Ojibwe", "Gizaagi'in"), ("Cree", "Kisâkihitin"), ("Mohawk", "Konnorónhkwa"),
    ("Quechua", "Munakuyki"), ("Aymara", "Munsmawa"), ("Guaraní", "Rohayhu"),
    ("Nahuatl", "Nimitztlazohtla"), ("Yucatec Maya", "In k'áat ech"), ("Papiamento", "Mi ta stimabo"),
    ("Sranan Tongo", "Mi lobi yu"), ("Cape Verdean Creole", "N ta amabu"),
    ("Mauritian Creole", "Mo kontan twa"), ("Seychellois Creole", "Mon kontan ou"),
    ("Hmong", "Kuv hlub koj"), ("Uyghur", "مەن سىزنى ياخشى كۆرىمەن"), ("Tajik", "Ман туро дӯст медорам"),
    ("Ossetian", "Æз дæ уарзын"), ("Chechen", "Со хьо еза"), ("Sakha", "Мин эйигин таптыыбын"),
    ("Buryat", "Би шамда дуратайб"), ("Karakalpak", "Men seni súyemen"),
    ("Crimean Tatar", "Men seni sevem"), ("Gagauz", "Seni severim"), ("Udmurt", "Мон тонэ яратӥсько"),
    ("Mari", "Мый тыйым йӧратем"), ("Komi", "Ме радейта тэнӧ"), ("Erzya", "Мон вечкан тонь"),
    ("Karelian", "Minä suvaičen sinuu"), ("Scots", "A loue ye"), ("Old English", "Ic lufie þē"),
    ("Taiwanese Hokkien", "Guá ài lí"), ("Zhuang", "Gou gyaez mwngz"), ("Romani", "Me kamav tut"),
    ("Mizo", "Ka hmangaih che"), ("Khasi", "Nga ieit ia phi"), ("Interlingua", "Io te ama"),
    ("Ido", "Me amas tu"), ("Lojban", "mi do prami"), ("Toki Pona", "mi olin e sina"),
    ("Sindarin (Elvish)", "Gerich veleth nín"), ("Klingon", "qamuSHa'"),
)


# ---------------------------------------------------------------- helpers
def smoothstep(lo, hi, x):
    x = np.clip((np.asarray(x, dtype=np.float64) - lo) / (hi - lo), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def mix(a, b, t):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    return a + (b - a) * np.asarray(t)[..., None]


def sway(x, y, lever, phase):
    """Wind offset in world units; periodic in phase so the loop is seamless."""
    dx = SWAY * lever * (np.sin(phase + 0.9 * x) + 0.35 * np.sin(2 * phase + 1.7 * y + 0.5))
    dy = -0.30 * SWAY * lever * np.sin(phase + 0.9 * x + 0.8)
    return dx, dy


def hill(x):
    """Top edge of the grassy bank behind the pond."""
    return 0.07 + 0.06 * np.sin(0.9 * x + 1.0) + 0.035 * np.sin(2.3 * x + 0.4)


# ---------------------------------------------------------------- multilingual text
SCRIPT_PREFIXES = (
    ("DEVANAGARI", "Deva"), ("BENGALI", "Beng"), ("GURMUKHI", "Guru"), ("GUJARATI", "Gujr"),
    ("ORIYA", "Orya"), ("TAMIL", "Taml"), ("TELUGU", "Telu"), ("KANNADA", "Knda"),
    ("MALAYALAM", "Mlym"), ("SINHALA", "Sinh"), ("THAI", "Thai"), ("LAO", "Laoo"),
    ("KHMER", "Khmr"), ("MYANMAR", "Mymr"), ("TIBETAN", "Tibt"), ("HIRAGANA", "Hira"),
    ("KATAKANA", "Hira"), ("CJK", "Hani"), ("HANGUL", "Hang"), ("GEORGIAN", "Geor"),
    ("ARMENIAN", "Armn"), ("ETHIOPIC", "Ethi"), ("CHEROKEE", "Cher"), ("CANADIAN", "Cans"),
    ("ARABIC", "Arab"), ("HEBREW", "Hebr"), ("CYRILLIC", "Cyrl"), ("GREEK", "Grek"),
)
LATIN_FONTS = ("seguisb.ttf", "segoeui.ttf", "arial.ttf")
SCRIPT_FONTS = {
    "Deva": ("Nirmala.ttc",), "Beng": ("Nirmala.ttc",), "Guru": ("Nirmala.ttc",),
    "Gujr": ("Nirmala.ttc",), "Orya": ("Nirmala.ttc",), "Taml": ("Nirmala.ttc",),
    "Telu": ("Nirmala.ttc",), "Knda": ("Nirmala.ttc",), "Mlym": ("Nirmala.ttc",),
    "Sinh": ("Nirmala.ttc",), "Thai": ("LeelawUI.ttf",), "Laoo": ("LeelawUI.ttf",),
    "Khmr": ("LeelawUI.ttf",), "Mymr": ("mmrtext.ttf",), "Tibt": ("himalaya.ttf",),
    "Hira": ("YuGothM.ttc", "msgothic.ttc"), "Hani": ("msyh.ttc", "simsun.ttc"),
    "Hang": ("malgun.ttf",), "Geor": ("seguisb.ttf", "sylfaen.ttf"), "Armn": ("seguisb.ttf", "sylfaen.ttf"),
    "Ethi": ("ebrima.ttf",), "Cher": ("gadugi.ttf",), "Cans": ("gadugi.ttf",),
    "Arab": ("segoeui.ttf", "arial.ttf"), "Hebr": ("seguisb.ttf", "segoeui.ttf", "arial.ttf"),
}
RTL_SCRIPTS = {"Arab", "Hebr"}
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


def detect_script(text: str) -> str:
    found = "Latn"
    for ch in text:
        if not unicodedata.category(ch).startswith("L"):
            continue
        name = unicodedata.name(ch, "")
        for prefix, tag in SCRIPT_PREFIXES:
            if name.startswith(prefix):
                if tag == "Hira":
                    return tag              # kana decides Japanese even with kanji around
                found = tag
                break
    return found


class TextMaker:
    """Renders any of the phrases with a font that has its glyphs, shaped and in the right direction."""

    def __init__(self):
        self.fonts: dict = {}
        self.ttf = None
        try:
            lib = ctypes.CDLL(str(Path(pygame.__file__).parent / "SDL2_ttf.dll"))
            lib.TTF_SetDirection.argtypes = [ctypes.c_int]
            self.ttf = lib
        except (OSError, AttributeError):
            pass

    def _direction(self, rtl: bool) -> None:
        if self.ttf is not None:
            self.ttf.TTF_SetDirection(5 if rtl else 4)   # HB_DIRECTION_RTL / LTR

    def font(self, file: str, size: int, script: str) -> pygame.font.Font | None:
        key = (file, size, script)
        if key not in self.fonts:
            path = FONT_DIR / file
            if path.exists():
                self._direction(script in RTL_SCRIPTS)
                f = pygame.font.Font(str(path), size)
                if hasattr(f, "set_script"):
                    f.set_script(script if script != "Hira" else "Hira")
                self._direction(False)
            else:
                f = None
            self.fonts[key] = f
        return self.fonts[key]

    def pick(self, text: str) -> tuple[str, str] | None:
        """(font file, script) that covers every letter of text, or None."""
        script = detect_script(text)
        if script in RTL_SCRIPTS and self.ttf is None:
            return None
        letters = "".join(ch for ch in text if unicodedata.category(ch)[0] in "LN")
        for file in SCRIPT_FONTS.get(script, LATIN_FONTS):
            f = self.font(file, 24, script)
            if f is not None and all(m is not None for m in f.metrics(letters)):
                return file, script
        return None

    def render(self, text: str, spec: tuple[str, str], size: int, color) -> pygame.Surface:
        file, script = spec
        f = self.font(file, max(6, size), script)
        self._direction(script in RTL_SCRIPTS)
        surf = f.render(text, True, color)
        self._direction(False)
        return surf.convert_alpha()

    def latin(self, size: int, file: str = "seguisb.ttf") -> pygame.font.Font:
        f = self.font(file, size, "Latn")
        return f if f is not None else pygame.font.Font(None, size)


# ---------------------------------------------------------------- tree
class Tree:
    def __init__(self, rng: np.random.Generator, base: tuple[float, float], scale: float,
                 delay: float, share: float):
        self.rng = rng
        self.base = np.array(base, float)
        self.scale = scale
        self.branches: list[dict] = []
        self._grow(np.array([0.0, 0.0]), rng.normal(0.0, 0.05), 0.80, 0.16, 0, 0.0)
        self._normalize(delay, share)

    def _grow(self, p0, angle, length, width, depth, t0):
        rng = self.rng
        direction = np.array([math.sin(angle), math.cos(angle)])
        p1 = p0 + length * direction
        bend = rng.normal(0.0, 0.10) * length
        ctrl = (p0 + p1) / 2 + np.array([-direction[1], direction[0]]) * bend
        leaf = depth >= MAX_DEPTH
        w1 = width * (0.40 if leaf else 0.74)
        t1 = t0 + length
        self.branches.append(dict(p0=p0, c=ctrl, p1=p1, w0=width, w1=w1, depth=depth, t0=t0, t1=t1))
        if leaf:
            return
        if depth == 0:
            angles = [angle - 0.55 + rng.normal(0, 0.08), angle + rng.normal(0, 0.06), angle + 0.52 + rng.normal(0, 0.08)]
        else:
            n = 3 if (depth < 4 and rng.random() < 0.28) else 2
            spread = rng.uniform(0.36, 0.58)
            angles = list(angle + np.linspace(-spread, spread, n) + rng.normal(0, 0.10, n))
        for a in angles:
            if 1 <= depth <= 3:
                a += 0.05 * math.copysign(1.0, a)
            a = float(np.clip(a, -1.55, 1.55))
            ratio = rng.uniform(0.70, 0.84) * (0.88 if depth == 0 and abs(a) < 0.3 else 1.0)
            self._grow(p1, a, length * ratio, w1 * (0.78 if len(angles) == 2 else 0.70), depth + 1, t1)

    def _normalize(self, delay, share):
        pts = np.array([b[k] for b in self.branches for k in ("p0", "p1", "c")])
        fit = self.scale * min(TREE_HEIGHT / pts[:, 1].max(), TREE_HALF_WIDTH / np.abs(pts[:, 0]).max())
        end = max(b["t1"] for b in self.branches)
        for b in self.branches:
            for k in ("p0", "c", "p1"):
                b[k] = b[k] * fit + self.base
            b["w0"] *= fit
            b["w1"] *= fit
            b["t0"] = delay + b["t0"] / end * share
            b["t1"] = delay + b["t1"] / end * share

    def lever(self, y):
        """How strongly a point at height y moves in the wind."""
        return np.clip((np.asarray(y) - self.base[1]) / (TREE_HEIGHT * self.scale), 0, 1) ** 1.6 * self.scale

    @staticmethod
    def point(b: dict, s):
        s = np.asarray(s)[..., None]
        return (1 - s) ** 2 * b["p0"] + 2 * (1 - s) * s * b["c"] + s ** 2 * b["p1"]

    @staticmethod
    def tangent(b: dict, s):
        s = np.asarray(s)[..., None]
        d = 2 * (1 - s) * (b["c"] - b["p0"]) + 2 * s * (b["p1"] - b["c"])
        return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- painter
class Painter:
    def __init__(self, width: int, height: int, portrait: bool = False):
        self.size = (width, height)
        self.portrait = portrait
        self.k = min(width, height) / 1080
        self.canvas = pygame.Surface(self.size, 0, 32)
        if portrait:
            self.unit = width * 0.25
            self.base = (width / 2, height * 0.50)
        else:
            self.unit = height * 0.25
            self.base = (width / 2, height * 0.62)
        self.half = width / 2 / self.unit
        self.bottom = (self.base[1] - height) / self.unit
        self.text_k = self.unit / 270.0
        rng = np.random.default_rng(SEED)

        self.text = TextMaker()
        self.langs = []
        for name, phrase in LANGUAGES:
            spec = self.text.pick(phrase)
            if spec is None:
                print(f"skipped (no font): {name}")
            else:
                self.langs.append((name, phrase, spec))

        self._points: list[tuple] = []
        self._build_grid()
        self._build_trees(rng)
        self._build_garden(rng)
        self._build_pond(rng)
        self._finish_points()
        self._build_bank(rng)
        self._build_water(rng)
        self._build_falling(rng)
        self._build_background()
        self._build_dust(rng)
        self.hud_font = pygame.font.Font(pygame.font.match_font("consolas,couriernew,monospace"),
                                         max(11, round(21 * self.k)))
        self.captions: dict[int, tuple] = {}
        title_size = round((40 if portrait else 24) * self.k)
        self.title = self.text.latin(title_size, "segoeuil.ttf").render(
            f"I love you  ·  in {len(self.langs)} languages", True, (214, 182, 194)).convert_alpha()

    # ---- coordinates
    def to_screen(self, x, y):
        return self.base[0] + np.asarray(x) * self.unit, self.base[1] - np.asarray(y) * self.unit

    # ---- the letter grid
    def _build_grid(self):
        size = max(5, round(CHAR_SIZE * self.k))
        font = pygame.font.Font(pygame.font.match_font("consolas,couriernew,monospace", bold=True), size)
        self.cell_w = font.size("0")[0]
        self.cell_h = max(1, round(size * LINE_HEIGHT))
        self.cols = math.ceil(self.size[0] / self.cell_w)
        self.rows = math.ceil(self.size[1] / self.cell_h)
        self.step = 0.55 * min(self.cell_w, self.cell_h) / self.unit
        chars = sorted(set(SOLID_TEXT + GROUND_TEXT))
        self.blank = chars.index(" ")
        self.atlas = np.zeros((len(chars), self.cell_w, self.cell_h), np.uint32)
        for i, ch in enumerate(chars):
            cell = pygame.Surface((self.cell_w, self.cell_h), 0, 32)
            glyph = font.render(ch, True, (255, 255, 255))
            cell.blit(glyph, (0, (self.cell_h - glyph.get_height()) // 2))
            ink = pygame.surfarray.array3d(cell)[:, :, 0] / 255.0
            self.atlas[i] = np.rint(255 * (CELL_FILL + (1 - CELL_FILL) * ink)).astype(np.uint32) * 0x010101
        rows, cols = np.indices((self.rows, self.cols))
        solid = np.array([chars.index(c) for c in SOLID_TEXT])
        ground = np.array([chars.index(c) for c in GROUND_TEXT])
        self.solid_chars = solid[(cols + 5 * rows) % len(solid)]
        self.ground_chars = ground[(cols + 3 * rows) % len(ground)]
        self.cx = ((cols + 0.5) * self.cell_w - self.base[0]) / self.unit
        self.cy = (self.base[1] - (rows + 0.5) * self.cell_h) / self.unit
        self.water_row = int(np.argmax(self.cy[:, 0] < WATER_TOP)) if (self.cy[:, 0] < WATER_TOP).any() else self.rows
        self.water_px = self.water_row * self.cell_h
        self.masks = {}

    def _add(self, pos, color, prio, appear, lever, bob=0.0):
        n = len(pos)
        self._points.append((np.asarray(pos, np.float64).reshape(n, 2),
                             np.asarray(color, np.float64).reshape(n, 3),
                             np.broadcast_to(np.asarray(prio, np.float64), (n,)).copy(),
                             np.broadcast_to(np.asarray(appear, np.float64), (n,)).copy(),
                             np.broadcast_to(np.asarray(lever, np.float64), (n,)).copy(),
                             np.broadcast_to(np.asarray(bob, np.float64), (n,)).copy()))

    def _finish_points(self):
        pos, color, prio, appear, lever, bob = (np.concatenate(part) for part in zip(*self._points))
        order = np.argsort(prio, kind="stable")          # later points win a shared cell
        self.p_pos, self.p_color = pos[order], color[order].astype(np.float32)
        self.p_prio, self.p_appear = prio[order], appear[order]
        self.p_lever, self.p_bob = lever[order], bob[order]
        del self._points

    # ---- trees and their blossoms
    def _build_trees(self, rng):
        specs = PORTRAIT_TREES if self.portrait else TREES
        self.trees = []
        haze = np.asarray(SKY_HORIZON) * 0.8
        min_r = 0.55 * self.cell_w / self.unit
        for xf, scale, near, delay in specs:
            x = xf * self.half * 0.92
            y = float(hill(x)) - 0.03 + (1 - near) * 0.10
            share = GROW_SHARE * (0.75 + 0.25 * near)
            tree = Tree(rng, (x, y), scale, delay, share)
            tree.near = near
            self.trees.append(tree)
            for b in tree.branches:
                length = np.linalg.norm(b["p1"] - b["p0"]) * 1.05
                s = np.linspace(0, 1, max(2, math.ceil(length / self.step)))
                centre, tangent = Tree.point(b, s), Tree.tangent(b, s)
                normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
                radius = np.maximum((b["w0"] + (b["w1"] - b["w0"]) * s) / 2, min_r)
                across = max(1, math.ceil(2 * radius.max() / self.step))
                v = np.linspace(-1, 1, across) if across > 1 else np.zeros(1)
                vv, ss = np.meshgrid(v, s)
                p = centre[:, None, :] + normal[:, None, :] * (radius[:, None, None] * vv[..., None])
                n3 = np.concatenate([normal[:, None, :] * vv[..., None],
                                     np.sqrt(np.maximum(1 - vv ** 2, 0))[..., None]], axis=2)
                diffuse = np.maximum(n3 @ LIGHT, 0.0)
                bark = mix(BARK_DARK, BARK_LIGHT, np.clip(0.22 + 0.95 * diffuse, 0, 1))
                twig = smoothstep(3, MAX_DEPTH, b["depth"])
                bark = mix(bark, np.asarray(TWIG) * (0.35 + 0.75 * diffuse[..., None]), twig * 0.6)
                bark = mix(haze, bark, 0.45 + 0.55 * near) * (0.5 + 0.5 * near)
                p = p.reshape(-1, 2)
                self._add(p, bark.reshape(-1, 3), near, (b["t0"] + ss * (b["t1"] - b["t0"])).reshape(-1),
                          tree.lever(p[:, 1]))
        self._build_blossoms(rng)

    def _build_blossoms(self, rng):
        weights = np.array([t.scale ** 2 for t in self.trees])
        counts = np.round(BLOSSOM_TOTAL * weights / weights.sum()).astype(int)
        order = rng.permutation(counts.sum())
        haze = np.asarray(SKY_HORIZON)
        self.blossoms = []
        n = 0
        for tree, count in zip(self.trees, counts):
            anchors = [b for b in tree.branches if b["depth"] >= MAX_DEPTH - 2]
            w = np.array([(1.0, 1.6, 2.4)[b["depth"] - (MAX_DEPTH - 2)] for b in anchors])
            picks = rng.choice(len(anchors), count, p=w / w.sum())
            for pick in picks:
                b = anchors[pick]
                sc = int(rng.choice(4, p=BLOSSOM_SIZE_ODDS))
                s = rng.uniform(0.35, 1.0) if b["depth"] < MAX_DEPTH else rng.uniform(0.2, 1.0)
                spread = CLUSTER_SPREAD * tree.scale * (0.6 + 0.4 * sc / 3)
                p = Tree.point(b, s) + rng.normal(0, spread, 2)
                bloom_at = min(0.97, b["t0"] + s * (b["t1"] - b["t0"]) + rng.uniform(0.03, 0.28))
                z = float(np.clip(sc / 3 * 0.7 + rng.uniform(0, 0.3), 0, 1))
                lang = order[n] % len(self.langs)
                n += 1
                base = (PETAL_PALE, PETAL_PINK, PETAL_DEEP)[rng.choice(3, p=(0.36, 0.42, 0.22))]
                local = (p - tree.base) / tree.scale
                light = 0.62 + 0.38 * float(np.clip((-local[0] * 0.35 + local[1] * 0.45) / 1.4 + 0.35, 0, 1))
                color = np.asarray(base) * light * (0.50 + 0.50 * z)
                color = mix(haze, color, 0.4 + 0.6 * tree.near) * (0.55 + 0.45 * tree.near)
                size = max(7, round(BLOSSOM_SIZES[sc] * self.text_k * (0.55 + 0.45 * tree.scale)))
                _, phrase, spec = self.langs[lang]
                surf = self.text.render(phrase, spec, size, tuple(int(c) for c in np.clip(color, 0, 255)))
                self.blossoms.append(dict(x=p[0], y=p[1], z=tree.near + 0.05 * z, lang=lang, surf=surf,
                                          size=size, bloom=bloom_at, flicker=rng.uniform(0, TAU),
                                          lever=float(tree.lever(p[1])), near=tree.near))
        self.blossoms.sort(key=lambda d: d["z"])
        self.blossom_xy = np.array([[d["x"], d["y"]] for d in self.blossoms])
        self.blossom_bloom = np.array([d["bloom"] for d in self.blossoms])
        self.blossom_flicker = np.array([d["flicker"] for d in self.blossoms])
        self.blossom_lever = np.array([d["lever"] for d in self.blossoms])
        self.highlight: dict[int, pygame.Surface] = {}

    # ---- the flower garden on the bank
    def _build_garden(self, rng):
        self.flower_count = GARDEN_FLOWERS
        for _ in range(GARDEN_FLOWERS):
            x = rng.uniform(-self.half, self.half)
            top = float(hill(x))
            y = rng.uniform(WATER_TOP + 0.03, top - 0.01)
            near = float(np.clip((top - y) / (top - WATER_TOP), 0, 1))
            height = rng.uniform(0.07, 0.15) * (0.7 + 0.6 * near)
            radius = rng.uniform(0.030, 0.048) * (0.7 + 0.6 * near)
            start = rng.uniform(0.30, 0.72)
            sway_k = height / 0.09
            prio = 2.0 + 0.1 * near
            dim = 0.65 + 0.35 * near
            s = np.linspace(0, 1, max(2, math.ceil(height / self.step)))
            stem = np.stack([x + 0.01 * np.sin(s * 2.5) * rng.normal(), y + s * height], axis=1)
            self._add(stem, np.tile(np.asarray(STEM) * dim, (len(s), 1)), prio, start + 0.08 * s, s * sway_k)
            kind = rng.integers(3)
            color = np.asarray(FLOWER_COLORS[rng.integers(len(FLOWER_COLORS))], float)
            g = np.arange(-radius, radius + 1e-9, self.step)
            gx, gy = np.meshgrid(g, g)
            r = np.hypot(gx, gy) / radius
            if kind == 1:                                   # tulip cup
                inside = (r <= 1) & (gy <= radius * 0.55)
            else:                                            # daisy / round bloom
                petals = 0.78 + 0.22 * np.cos(6 * np.arctan2(gy, gx))
                inside = r <= (petals if kind == 0 else 1.0)
            gx, gy, r = gx[inside], gy[inside], r[inside]
            shade = 0.70 + 0.45 * np.clip(-gx / radius * 0.5 + gy / radius * 0.5 + 0.5, 0, 1)
            head = color * shade[:, None] * dim
            if kind == 0:
                head[r < 0.32] = np.asarray(LOTUS_HEART) * dim
            pos = np.stack([x + gx, y + height + gy * 0.9], axis=1)
            self._add(pos, np.clip(head, 0, 255), prio + 0.01, start + 0.10, sway_k)

    # ---- the pond: lily pads, lotuses and ripples
    def _build_pond(self, rng):
        low = self.bottom + (0.30 if self.portrait else 0.22)
        spots = []
        tries = 0
        while len(spots) < LOTUS_COUNT + LONE_PADS and tries < 4000:
            tries += 1
            x = rng.uniform(-self.half * 0.92, self.half * 0.92)
            y = rng.uniform(low, WATER_TOP - 0.10)
            caption_zone = abs(x) < 1.25 and y < self.bottom + 0.55
            if caption_zone or any(math.hypot(x - a, (y - b) * 2.2) < 0.85 for a, b in spots):
                continue
            spots.append((x, y))
        self.lotus_spots = spots[:LOTUS_COUNT]
        span = max(WATER_TOP - low, 1e-6)
        for i, (x, y) in enumerate(spots):
            near = float(np.clip((WATER_TOP - y) / span, 0, 1))
            s = 1.05 + 0.95 * near
            prio = 3.0 + 0.1 * near
            start = rng.uniform(0.38, 0.62)
            self._pad(rng, x, y, s, prio, start)
            if i < LOTUS_COUNT:
                self._lotus(rng, x, y + 0.012 * s, s, prio + 0.02, start + 0.12)
        self.ripples = rng.random((AMBIENT_RIPPLES, 4))
        self.lotus_count = len(self.lotus_spots)

    def _pad(self, rng, x, y, s, prio, start):
        rx, ry = 0.17 * s, 0.045 * s
        gx, gy = np.meshgrid(np.arange(-rx, rx + 1e-9, self.step), np.arange(-ry, ry + 1e-9, self.step * 0.6))
        r = np.hypot(gx / rx, gy / ry)
        angle = np.arctan2(gy / ry, gx / rx)
        notch = rng.uniform(-math.pi, math.pi)
        gap = np.abs((angle - notch + math.pi) % TAU - math.pi) < 0.28
        inside = (r <= 1) & ~(gap & (r > 0.12))
        gx, gy, r, angle = gx[inside], gy[inside], r[inside], angle[inside]
        vein = (np.cos(9 * (angle - notch)) > 0.93) & (r > 0.2)
        tone = np.clip(0.25 + 0.55 * r + 0.10 * rng.random(len(r)) + 0.25 * vein, 0, 1)
        color = mix(PAD_DARK, PAD_LIGHT, tone) * (0.75 + 0.25 * (gx < 0))[:, None]
        self._add(np.stack([x + gx, y + gy], axis=1), color, prio, start, 0.0, 0.006)

    def _lotus(self, rng, x, y, s, prio, start):
        layers = ((8, 20, 0.105, 0.040), (6, 46, 0.095, 0.037), (5, 70, 0.080, 0.031))
        view = np.array([-0.35, 0.55, -0.75]) / np.linalg.norm([-0.35, 0.55, -0.75])
        for layer, (count, elev, length, width) in enumerate(layers):
            e = math.radians(elev)
            offset = rng.uniform(0, TAU)
            for j in range(count):
                th = offset + TAU * j / count
                d3 = np.array([math.cos(e) * math.sin(th), math.sin(e), math.cos(e) * math.cos(th)])
                side = np.array([math.cos(th), 0.0, -math.sin(th)])
                nu = max(3, math.ceil(length * s / self.step))
                nv = max(3, math.ceil(2 * width * s / self.step))
                u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
                w = width * np.sin(np.pi * np.clip(u * 0.95 + 0.05, 0, 1)) ** 0.75
                cup = 0.25 * width * v ** 2
                p3 = s * (u[..., None] * length * d3 + (v * w)[..., None] * side
                          + cup[..., None] * np.array([0, 1, 0]))
                normal = np.cross(side, d3)
                if normal[2] > 0:
                    normal = -normal
                light = 0.55 + 0.55 * max(float(normal @ view), 0.0)
                tone = np.clip(u ** 1.6 * 0.85 + 0.10 * np.abs(v), 0, 1)
                color = mix(PETAL_PALE, PETAL_DEEP, tone) * light * (0.85 if d3[2] > 0 else 1.0)
                pos = np.stack([x + p3[..., 0], y + p3[..., 1] + 0.32 * p3[..., 2]], axis=-1)
                self._add(pos.reshape(-1, 2), color.reshape(-1, 3),
                          (prio + 0.03 - 0.1 * p3[..., 2] + 0.002 * layer).reshape(-1),
                          (start + 0.05 * layer + 0.10 * u).reshape(-1), 0.0, 0.006)
        r = 0.022 * s
        g = np.arange(-r, r + 1e-9, self.step)
        gx, gy = np.meshgrid(g, g)
        keep = np.hypot(gx, gy) <= r
        heart = np.stack([x + gx[keep], y + 0.035 * s + gy[keep] * 0.6], axis=1)
        self._add(heart, np.tile(LOTUS_HEART, (len(heart), 1)), prio + 0.08, start + 0.22, 0.0, 0.006)

    # ---- static parts of the grid
    def _build_bank(self, rng):
        top = hill(self.cx)
        inside = (self.cy <= top) & (self.cy >= WATER_TOP)
        depth = np.clip((top - self.cy) / np.maximum(top - WATER_TOP, 1e-6), 0, 1)
        moss = mix(MOSS_DEEP, MOSS_TOP, 0.30 + 0.55 * depth) * (0.75 + 0.25 * rng.random(inside.shape))[..., None]
        self.bank_color = (moss * inside[..., None]).astype(np.float32)
        self.bank_inside = inside
        chance = 0.30 * np.exp(-(self.cx / (self.half * 0.9)) ** 2)
        self.bank_petal = inside & (rng.random(inside.shape) < chance)
        self.bank_petal_time = rng.uniform(0.70, 1.0, inside.shape)
        self.bank_petal_color = (mix(PETAL_DEEP, PETAL_PALE, rng.random(inside.shape))
                                 * rng.uniform(0.55, 0.95, inside.shape)[..., None]).astype(np.float32)

    def _build_water(self, rng):
        r0 = self.water_row
        self.wx, self.wy = self.cx[r0:], self.cy[r0:]
        self.wave_a, self.wave_b = self.wx * 9 + self.wy * 26, self.wx * 3.1 + self.wy * 7
        depth = np.clip((WATER_TOP - self.wy) / max(WATER_TOP - self.bottom, 1e-6), 0, 1)
        self.water_base = mix(WATER_FAR, WATER_NEAR, depth).astype(np.float32)
        self.glint_phase = rng.uniform(0, TAU, self.wx.shape)
        halo = np.exp(-(self.wx / 1.6) ** 2) * (0.4 + 0.6 * (1 - depth))
        self.glint_mask = (rng.random(self.wx.shape) < 0.07) * halo
        w, h = self.size
        hw = h - self.water_px
        self.reflect = pygame.Surface((w, max(1, hw)), 0, 32)
        fade = np.linspace(1.0, 0.45, max(1, hw))[None, :, None] * np.asarray(REFLECTION_TINT)[None, None, :]
        self.reflect_fade = pygame.surfarray.make_surface(np.broadcast_to(fade, (w, max(1, hw), 3)).astype(np.uint8))

    def _build_falling(self, rng):
        self.falling = []
        for _ in range(FALLING_PHRASES):
            src = self.blossoms[rng.integers(len(self.blossoms))]
            if src["near"] < 0.7:
                src = self.blossoms[-1 - rng.integers(len(self.blossoms) // 2)]
            _, phrase, spec = self.langs[src["lang"]]
            color = tuple(int(c) for c in mix(PETAL_PINK, PETAL_PALE, rng.uniform(0.2, 1.0)))
            surf = self.text.render(phrase, spec, max(7, round(rng.choice((10, 12, 14)) * self.text_k)), color)
            on_water = rng.random() < 0.65
            x_land = src["x"] + rng.uniform(0.3, 1.0)
            land = (rng.uniform(self.bottom + 0.25, WATER_TOP - 0.06) if on_water
                    else rng.uniform(WATER_TOP + 0.02, float(hill(x_land)) - 0.02))
            self.falling.append(dict(x=src["x"], y=src["y"], surf=surf, offset=rng.random(),
                                     life=rng.uniform(0.30, 0.52), drift=x_land - src["x"], water=on_water,
                                     wobble=rng.random(), spin=rng.uniform(12, 32), land=land))
        self.petal_sprites = []
        for size in (5, 7, 9):
            w, h = max(2, round(size * self.text_k)), max(2, round(size * 0.62 * self.text_k))
            for color in (PETAL_PALE, PETAL_PINK, PETAL_DEEP):
                base = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(base, color, base.get_rect())
                self.petal_sprites.append([pygame.transform.rotate(base, a) for a in range(0, 180, 15)])
        self.petals = rng.random((FALLING_PETALS, 8))

    def _build_background(self):
        w, h = self.size
        gw, gh = 192, max(2, round(192 * h / w))
        x, y = np.meshgrid(np.linspace(0, 1, gw), np.linspace(0, h / w, gh), indexing="ij")
        horizon = self.base[1] / w
        sky = mix(SKY_TOP, SKY_HORIZON, smoothstep(0.0, horizon, y) ** 1.6)
        cx, cy = self.to_screen(self.trees[0].base[0], 1.2)
        cx, cy = cx / w, cy / w
        halo = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * (0.95 * self.unit / w) ** 2))
        sun = np.exp(-((x - 0.12) ** 2 + (y - 0.05) ** 2) / 0.06)
        color = sky + halo[..., None] * np.array([52, 20, 36]) + sun[..., None] * np.array([40, 24, 12])
        small = pygame.surfarray.make_surface(np.clip(color, 0, 255).astype(np.uint8))
        self.background = pygame.transform.smoothscale(small, self.size).convert()

    def _build_dust(self, rng):
        self.dust = rng.random((DUST_COUNT, 4))
        self.dust_sprites = []
        r = max(2, round(4 * self.k))
        for level in (0.35, 0.6, 1.0):
            s = pygame.Surface((2 * r + 1, 2 * r + 1))
            for i in range(r, 0, -1):
                c = [int(v * level * (1 - i / (r + 1)) ** 1.5) for v in DUST_COLOR]
                pygame.draw.circle(s, c, (r, r), i)
            self.dust_sprites.append(s)

    # ---- per frame
    def draw(self, seconds: float) -> pygame.Surface:
        phase = TAU * (seconds - INTRO_SECONDS) / LOOP_SECONDS
        t = min(1.0, seconds / INTRO_SECONDS) if INTRO_SECONDS > 0 else 1.0
        self.canvas.blit(self.background, (0, 0))
        color, chars, covered = self._grid(phase, t)
        self._paint(chars, color, 0, self.water_row)
        caption_idx, caption_alpha = self._caption_state(seconds, t)
        bloomed = self._draw_blossoms(phase, t, caption_idx, caption_alpha)
        self._draw_reflection(phase)
        self._paint(chars, color, self.water_row, self.rows, covered)
        self._draw_falling(phase, t)
        self._draw_glow()
        self._draw_dust(phase, t)
        self._draw_caption(caption_idx, caption_alpha)
        self._draw_hud(bloomed)
        return self.canvas

    def _grid(self, phase, t):
        visible = self.p_appear <= t
        pos, lever, bob = self.p_pos[visible], self.p_lever[visible], self.p_bob[visible]
        dx, dy = sway(pos[:, 0], pos[:, 1], lever, phase)
        dy = dy + bob * np.sin(2 * phase + 3.0 * pos[:, 0])
        sx, sy = self.to_screen(pos[:, 0] + dx, pos[:, 1] + dy)
        col = np.floor(sx / self.cell_w).astype(np.int64)
        row = np.floor(sy / self.cell_h).astype(np.int64)
        inside = (col >= 0) & (col < self.cols) & (row >= 0) & (row < self.rows)
        cell = (row * self.cols + col)[inside]
        prio = self.p_prio[visible][inside]
        total = self.rows * self.cols
        top = np.full(total, -1.0)
        top[cell] = prio                                   # sorted by priority: the last write wins
        front = prio >= top[cell] - 0.015
        cell = cell[front]
        paint = self.p_color[visible][inside][front]
        count = np.bincount(cell, minlength=total)
        color = np.stack([np.bincount(cell, paint[:, c], minlength=total) for c in range(3)], axis=1)
        color = (color / np.maximum(count, 1)[:, None]).reshape(self.rows, self.cols, 3)
        solid = (count > 0).reshape(self.rows, self.cols)

        bank = self.bank_color * float(smoothstep(0.0, 0.18, t))
        fallen = self.bank_petal & (self.bank_petal_time <= t)
        bank = np.where(fallen[..., None], self.bank_petal_color, bank)
        r0 = self.water_row
        ground = bank
        ground[r0:] = self._water(phase, t)
        color = np.where(solid[..., None], color, ground)
        filled = solid | self.bank_inside
        filled[r0:] = True
        chars = np.where(solid, self.solid_chars, np.where(filled, self.ground_chars, self.blank))
        return color, chars, solid[r0:]

    def _water(self, phase, t):
        wx, wy = self.wx, self.wy
        wave = 0.5 + 0.5 * np.sin(self.wave_a + 3 * phase) * np.sin(self.wave_b - 2 * phase)
        light = 0.75 + 0.35 * wave
        ring = np.zeros(wx.shape, np.float32)
        x0, dx = wx[0, 0], wx[0, 1] - wx[0, 0]
        y0, dy = wy[0, 0], wy[1, 0] - wy[0, 0] if wy.shape[0] > 1 else -1.0
        for x, y, age, strength in self._ripple_sources(phase, t):
            env = strength * (1 - age) ** 2
            if env < 0.01:
                continue
            front = 0.04 + 0.70 * age
            reach = front + 0.08
            c0, c1 = (int(np.clip((v - x0) / dx, 0, wx.shape[1])) for v in (x - reach, x + reach + dx))
            r0, r1 = (int(np.clip((v - y0) / dy, 0, wx.shape[0])) for v in (y + reach / 3.2, y - reach / 3.2 + dy))
            if c1 <= c0 or r1 <= r0:
                continue
            r = np.hypot(wx[r0:r1, c0:c1] - x, (wy[r0:r1, c0:c1] - y) * 3.2)
            for k, weight in ((0, 1.0), (1, 0.6), (2, 0.3)):
                ring[r0:r1, c0:c1] += env * weight * np.exp(-((r - front + 0.075 * k) / 0.022) ** 2)
        glint = self.glint_mask * np.maximum(np.sin(4 * phase + self.glint_phase), 0) ** 24
        color = (self.water_base * light[..., None] + np.clip(ring, 0, 1.3)[..., None] * np.asarray(RIPPLE_COLOR)
                 + (glint * smoothstep(0.4, 1.0, t))[..., None] * np.array([230, 190, 150]))
        return color.astype(np.float32)

    def _ripple_sources(self, phase, t):
        turn = phase / TAU
        gate = float(smoothstep(0.35, 0.8, t))
        low = self.bottom + 0.2
        for px, py, off, kind in self.ripples:
            age = (turn * (1 + int(kind * 2)) + off) % 1.0
            yield ((px - 0.5) * 2 * self.half * 0.9, low + py * (WATER_TOP - 0.05 - low), age, 0.55 * gate)
        for i, (x, y) in enumerate(self.lotus_spots):
            age = (turn + i / max(1, len(self.lotus_spots))) % 1.0
            yield (x, y, age, 0.35 * gate)
        fall_gate = float(smoothstep(0.72, 1.0, t))
        for f in self.falling:
            if not f["water"]:
                continue
            u = (turn + f["offset"]) % 1.0
            age = (u - f["life"]) / 0.45
            if 0 <= age < 1:
                yield (f["x"] + f["drift"], f["land"], age, 0.9 * fall_gate)

    def _paint(self, chars, color, r0, r1, covered=None):
        if r1 <= r0:
            return
        rows = r1 - r0
        key = (r0, r1)
        if key not in self.masks:
            self.masks[key] = pygame.Surface((self.cols * self.cell_w, rows * self.cell_h), 0, 32)
        mask = self.masks[key]
        pixels = self.atlas[chars[r0:r1].T].transpose(0, 2, 1, 3).reshape(mask.get_size())
        pygame.surfarray.blit_array(mask, pixels)
        tint = pygame.surfarray.make_surface(np.clip(color[r0:r1], 0, 255).astype(np.uint8).transpose(1, 0, 2))
        mask.blit(pygame.transform.scale(tint, mask.get_size()), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        y = r0 * self.cell_h
        if covered is not None:
            hole = np.where(covered, 0, 255).astype(np.uint8)
            hole = pygame.surfarray.make_surface(np.repeat(hole.T[..., None], 3, axis=2))
            self.canvas.blit(pygame.transform.scale(hole, mask.get_size()), (0, y), special_flags=pygame.BLEND_RGB_MULT)
        self.canvas.blit(mask, (0, y), special_flags=pygame.BLEND_RGB_MAX)

    def _draw_reflection(self, phase):
        w, h = self.size
        top = self.water_px
        hw = h - top
        if hw <= 0:
            return
        src_h = min(hw, top)
        mirror = pygame.transform.flip(self.canvas.subsurface((0, top - src_h, w, src_h)), False, True)
        self.reflect.fill((0, 0, 0))
        strip = max(2, round(3 * self.k))
        amp = 5 * self.k
        for d in range(0, min(hw, src_h), strip):
            shift = amp * (0.35 + d / hw) * math.sin(d * 0.11 / self.k - 3 * phase) \
                + 0.6 * amp * math.sin(d * 0.037 / self.k + 2 * phase)
            self.reflect.blit(mirror, (round(shift), d), (0, d, w, strip))
        self.reflect.blit(self.reflect_fade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        self.canvas.blit(self.reflect, (0, top))

    def _caption_state(self, seconds, t):
        slot = max(0.0, seconds - 0.55 * INTRO_SECONDS) / CAPTION_SECONDS
        idx = int(slot) % len(self.langs)
        f = slot % 1.0
        alpha = float(smoothstep(0.0, 0.14, f) * (1 - smoothstep(0.84, 1.0, f)))
        return idx, alpha * float(smoothstep(0.5, 0.7, t))

    def _draw_blossoms(self, phase, t, caption_idx, caption_alpha) -> int:
        grow = smoothstep(self.blossom_bloom, self.blossom_bloom + 0.10, t)
        dx, dy = sway(self.blossom_xy[:, 0], self.blossom_xy[:, 1], self.blossom_lever, phase)
        sx, sy = self.to_screen(self.blossom_xy[:, 0] + dx, self.blossom_xy[:, 1] + dy)
        twinkle = 0.84 + 0.16 * np.sin(2 * phase + self.blossom_flicker)
        blit = self.canvas.blit
        bloomed = 0
        for i, d in enumerate(self.blossoms):
            g = grow[i]
            if g <= 0.01:
                continue
            bloomed += 1
            surf = d["surf"]
            if g < 0.999:
                surf = pygame.transform.rotozoom(surf, 0, 0.35 + 0.65 * g)
            surf.set_alpha(int(255 * g * twinkle[i]))
            blit(surf, surf.get_rect(center=(sx[i], sy[i])))
            if d["lang"] == caption_idx and caption_alpha > 0.01 and g > 0.99 and d["near"] > 0.7:
                hl = self.highlight.get(i)
                if hl is None:
                    _, phrase, spec = self.langs[d["lang"]]
                    hl = self.text.render(phrase, spec, round(d["size"] * 1.35) + 2, HIGHLIGHT)
                    self.highlight[i] = hl
                hl.set_alpha(int(255 * caption_alpha))
                blit(hl, hl.get_rect(center=(sx[i], sy[i])))
        return bloomed

    def _draw_falling(self, phase, t):
        gate = float(smoothstep(0.72, 1.0, t))
        if gate <= 0:
            return
        turn = phase / TAU
        for f in self.falling:
            u = (turn + f["offset"]) % 1.0
            angle = 0.0
            if u < f["life"]:
                p = u / f["life"]
                x = f["x"] + f["drift"] * p + 0.10 * math.sin(TAU * (1.5 * p + f["wobble"]))
                y = f["y"] + (f["land"] - f["y"]) * p ** 1.15
                alpha = float(smoothstep(0, 0.08, p)) * (1.0 if f["water"] else 1 - float(smoothstep(0.85, 1.0, p)))
                angle = f["spin"] * math.sin(TAU * (1.2 * p + f["wobble"]))
            elif f["water"] and u < f["life"] + 0.25:
                q = (u - f["life"]) / 0.25
                x = f["x"] + f["drift"] + 0.05 * q
                y = f["land"] + 0.004 * math.sin(TAU * 2 * q)
                alpha = 0.85 * (1 - float(smoothstep(0.3, 1.0, q)))
                angle = f["spin"] * math.sin(TAU * (1.2 + f["wobble"])) * (1 - q)
            else:
                continue
            alpha *= gate
            if alpha <= 0.01:
                continue
            surf = pygame.transform.rotozoom(f["surf"], angle, 1.0) if abs(angle) > 0.5 else f["surf"]
            surf.set_alpha(int(235 * alpha))
            self.canvas.blit(surf, surf.get_rect(center=self.to_screen(x, y)))
        for px, py, offset, life, kind, wob, drift, land in self.petals:
            u = (turn * (1 + int(kind * 2)) + offset) % 1.0
            life = 0.35 + 0.5 * life
            if u >= life:
                continue
            p = u / life
            tree = self.trees[int(px * 997) % len(self.trees)]
            x0 = tree.base[0] + (px * 7 % 1 - 0.5) * 2 * TREE_HALF_WIDTH * tree.scale * 0.85
            y0 = tree.base[1] + (0.45 + 0.5 * py) * TREE_HEIGHT * tree.scale
            y1 = self.bottom + 0.15 + land * (WATER_TOP - self.bottom)
            x = x0 + (0.3 + drift) * p * 1.2 + 0.12 * math.sin(TAU * (2 * p + wob))
            y = y0 + (y1 - y0) * p
            alpha = float(smoothstep(0, 0.1, p) * (1 - smoothstep(0.85, 1.0, p))) * gate * (0.5 + 0.5 * tree.near)
            frames = self.petal_sprites[int(kind * len(self.petal_sprites)) % len(self.petal_sprites)]
            sprite = frames[int((p * 3 + wob) * len(frames)) % len(frames)]
            sprite.set_alpha(int(230 * alpha))
            self.canvas.blit(sprite, sprite.get_rect(center=self.to_screen(x, y)))

    def _draw_glow(self):
        w, h = self.size
        small = pygame.transform.smoothscale(self.canvas, (max(1, w // 6), max(1, h // 6)))
        small = pygame.transform.smoothscale(small, (max(1, w // 14), max(1, h // 14)))
        small.fill((GLOW, GLOW, GLOW), special_flags=pygame.BLEND_RGB_MULT)
        self.canvas.blit(pygame.transform.smoothscale(small, self.size), (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_dust(self, phase, t):
        turn = phase / TAU
        w, h = self.size
        for x, y, offset, glow in self.dust:
            at = (y + turn * (1 + int(glow * 2))) % 1.0
            px = (x + 0.02 * math.sin(phase + TAU * offset)) * w
            py = (1 - at) * h
            shine = (0.5 + 0.5 * math.sin(3 * phase + TAU * glow)) ** 2 * math.sin(math.pi * at)
            level = int(shine * smoothstep(0.3, 1.0, t) * 3.2)
            if level > 0:
                sprite = self.dust_sprites[min(level, 3) - 1]
                self.canvas.blit(sprite, sprite.get_rect(center=(px, py)), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_caption(self, idx, alpha):
        w, h = self.size
        title_y = h * (0.10 if self.portrait else 0.045)
        self.canvas.blit(self.title, self.title.get_rect(center=(w / 2, title_y)))
        if alpha <= 0.01:
            return
        if idx not in self.captions:
            name, phrase, spec = self.langs[idx]
            big = self.text.render(phrase, spec, round((54 if self.portrait else 44) * self.k), CAPTION_COLOR)
            small = self.text.latin(round((26 if self.portrait else 20) * self.k), "segoeui.ttf").render(
                f"{name}   ·   {idx + 1} / {len(self.langs)}", True, CAPTION_DIM).convert_alpha()
            self.captions[idx] = (big, small)
        big, small = self.captions[idx]
        y = h * (0.86 if self.portrait else 0.885)
        lift = (1 - alpha) * 8 * self.k
        big.set_alpha(int(255 * alpha))
        small.set_alpha(int(255 * alpha))
        self.canvas.blit(big, big.get_rect(center=(w / 2, y + lift)))
        self.canvas.blit(small, small.get_rect(center=(w / 2, y + big.get_height() * 0.5 + 22 * self.k + lift)))

    def _draw_hud(self, bloomed):
        font, margin = self.hud_font, round(44 * self.k)
        line = round(font.get_linesize() * 1.25)
        lines = ((USERNAME, HUD_COLOR),
                 (f"languages {len(self.langs)}   bloom {bloomed / len(self.blossoms):4.0%}", HUD_DIM),
                 (f"trees {len(self.trees)}   lotus {self.lotus_count}   flowers {self.flower_count}", HUD_DIM),
                 (f"blossoms {bloomed:,}", HUD_DIM))
        top = self.size[1] - margin - line * len(lines)
        for i, (s, color) in enumerate(lines):
            self.canvas.blit(font.render(s, True, color), (margin, top + i * line))


# ---------------------------------------------------------------- video export
class Exporter:
    MODES = {
        "lossless": ("libx264rgb", "rgb24", ["-qp", "0", "-preset", "veryfast"]),
        "social": ("libx264", "yuv420p",
                   ["-crf", "14", "-preset", "medium", "-tune", "animation", "-profile:v", "high",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart"]),
    }

    def __init__(self, mode: str, portrait: bool):
        import imageio.v2 as imageio
        codec, pixfmt, params = self.MODES[mode]
        self.total = round((INTRO_SECONDS + LOOP_SECONDS) * FPS)
        self.index = 0
        script = Path(__file__).resolve()
        folder = script.parent / VIDEO_FOLDER
        folder.mkdir(exist_ok=True)
        suffix = ("" if mode == "social" else f"_{mode}") + ("_reel" if portrait else "")
        self.path = folder / f"{script.stem}{suffix}.mp4"
        self.temp = self.path.with_suffix(".part.mp4")
        self.writer = imageio.get_writer(str(self.temp), fps=FPS, codec=codec, quality=None,
                                         pixelformat=pixfmt, macro_block_size=2, ffmpeg_params=params)

    def step(self, painter: Painter) -> bool:
        canvas = painter.draw(self.index / FPS)
        self.writer.append_data(pygame.surfarray.array3d(canvas).swapaxes(0, 1).copy())
        self.index += 1
        if self.index < self.total:
            return False
        self.writer.close()
        self.temp.replace(self.path)
        return True

    def cancel(self) -> None:
        self.writer.close()
        self.temp.unlink(missing_ok=True)


def start_export(mode: str, portrait: bool) -> Exporter | None:
    try:
        return Exporter(mode, portrait)
    except ImportError:
        print('For video export: py -m pip install "imageio[ffmpeg]"')
    except (OSError, RuntimeError) as err:
        print(f"Could not start recording: {err}")
    return None


# ---------------------------------------------------------------- window
def open_window(width: int, height: int, fullscreen: bool) -> pygame.Surface:
    if fullscreen:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
    fit = min(1.0, desk_w * 0.95 / width, desk_h * 0.88 / height)
    return pygame.display.set_mode((round(width * fit), round(height * fit)), pygame.RESIZABLE)


def fit_size(window: pygame.Surface, width: int, height: int) -> tuple[int, int]:
    w, h = window.get_size()
    fit = min(w / width, h / height)
    return max(240, round(width * fit)), max(240, round(height * fit))


def present(window: pygame.Surface, canvas: pygame.Surface, size: tuple[int, int]) -> None:
    if canvas.get_size() != size:
        canvas = pygame.transform.smoothscale(canvas, size)
    w, h = window.get_size()
    window.fill(BACKGROUND)
    window.blit(canvas, ((w - size[0]) // 2, (h - size[1]) // 2))
    pygame.display.flip()


def run_interactive(width: int, height: int, portrait: bool) -> None:
    fullscreen = False
    window = open_window(width, height, fullscreen)
    title = Path(__file__).name
    pygame.display.set_caption(title)
    painter = Painter(*fit_size(window, width, height), portrait)
    export_painter: Painter | None = None
    exporter: Exporter | None = None
    clock = pygame.time.Clock()
    seconds, paused = 0.0, False

    while True:
        for event in pygame.event.get():
            escape = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            if event.type == pygame.QUIT or (escape and exporter is None):
                if exporter:
                    exporter.cancel()
                return
            if event.type != pygame.KEYDOWN:
                continue
            if escape:
                exporter.cancel()
                exporter = None
                pygame.display.set_caption(f"{title} - recording cancelled")
            elif exporter is None:
                if event.key in (pygame.K_F11, pygame.K_f):
                    fullscreen = not fullscreen
                    window = open_window(width, height, fullscreen)
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    seconds = 0.0
                elif event.key == pygame.K_s:
                    exporter = start_export("social" if event.mod & pygame.KMOD_SHIFT else "lossless", portrait)

        size = fit_size(window, width, height)
        if exporter:
            export_painter = export_painter or Painter(width, height, portrait)
            done = exporter.step(export_painter)
            pygame.display.set_caption(f"{title} - recording {exporter.index}/{exporter.total}")
            if done:
                print(f"Saved: {exporter.path}")
                pygame.display.set_caption(f"{title} - saved {exporter.path.name}")
                exporter = None
            present(window, export_painter.canvas, size)
            clock.tick()
            continue

        dt = min(clock.tick(FPS) / 1000.0, 0.1)
        if not paused:
            seconds += dt
        if painter.size != size:
            painter = Painter(*size, portrait)
        present(window, painter.draw(seconds), size)


def run_export(width: int, height: int, mode: str, portrait: bool) -> None:
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    exporter = start_export(mode, portrait)
    if exporter is None:
        raise SystemExit(1)
    try:
        painter = Painter(width, height, portrait)
        while not exporter.step(painter):
            print(f"\rframe {exporter.index}/{exporter.total}", end="", flush=True)
    except BaseException:
        exporter.cancel()
        raise
    print(f"\nSaved: {exporter.path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cherry blossom tree of 'I love you' in 200+ languages")
    parser.add_argument("--scale", type=float, default=VIDEO_SCALE, help="canvas scale (2 = 4K)")
    parser.add_argument("--export", choices=tuple(Exporter.MODES), help="record intro + loop and exit")
    parser.add_argument("--portrait", action="store_true", help="9:16 vertical (Reels / Shorts)")
    args = parser.parse_args()
    if not 0.2 <= args.scale <= 4.0:
        parser.error("--scale must be between 0.2 and 4")
    base = PORTRAIT_SIZE if args.portrait else (WIDTH, HEIGHT)
    width, height = (2 * round(v * args.scale / 2) for v in base)
    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    pygame.init()
    try:
        if args.export:
            run_export(width, height, args.export, args.portrait)
        else:
            run_interactive(width, height, args.portrait)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
