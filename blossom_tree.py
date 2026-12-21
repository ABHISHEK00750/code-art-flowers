"""One cherry blossom tree whose blossoms say "I love you" in 222 languages.

The bark and the grass are "love you" letters; the blossoms are the phrases themselves.
Keys: Space pause · R restart · F fullscreen · S record (Shift+S social mp4) · Esc quit
CLI:  py blossom_tree.py [--export social] [--landscape] [--scale 1.5]   (default: 9:16 reel, 25 s, code below)
"""

# Single-file version: everything this scene needs is in this one file.
# Needs: pip install pygame numpy   (imageio + imageio-ffmpeg only for --export)
from __future__ import annotations


# ======================================================================
# love_common (shared helpers)
# ======================================================================

import argparse
import keyword
import re
import sys
import ctypes
import math
import os
import unicodedata
from pathlib import Path

import numpy as np
import pygame


FPS = 60
CAPTION_SECONDS = 1.6
VIDEO_FOLDER = "video"
USERNAME = "abhi"
CHAR_SIZE = 8
LINE_HEIGHT = 0.95
CAPTION_COLOR, CAPTION_DIM = (255, 214, 226), (178, 160, 172)
HUD_COLOR, HUD_DIM = (190, 190, 190), (130, 130, 130)
DUST_COLOR = (255, 206, 140)
TAU = math.tau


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


# ---------------------------------------------------------------- math helpers
def smoothstep(lo, hi, x):
    x = np.clip((np.asarray(x, dtype=np.float64) - lo) / (hi - lo), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def mix(a, b, t):
    a, b, t = np.asarray(a, np.float64), np.asarray(b, np.float64), np.asarray(t)
    if a.ndim == 0 and b.ndim == 0 and t.ndim == 0:      # plain numbers stay a scalar (float() works)
        return a + (b - a) * t
    return a + (b - a) * t[..., None]


# ---------------------------------------------------------------- letter grid
class LetterGrid:
    """Screen split into character cells; paints a colour per cell as letters of `text`."""

    def __init__(self, width: int, height: int, k: float, texts: dict[str, str], fill: float = 0.38,
                 char_size: float = CHAR_SIZE):
        size = max(5, round(char_size * k))
        font = pygame.font.Font(pygame.font.match_font("consolas,couriernew,monospace", bold=True), size)
        self.cell_w = font.size("0")[0]
        self.cell_h = max(1, round(size * LINE_HEIGHT))
        self.cols = math.ceil(width / self.cell_w)
        self.rows = math.ceil(height / self.cell_h)
        chars = sorted(set("".join(texts.values()) + " "))
        self.blank = chars.index(" ")
        self.atlas = np.zeros((len(chars), self.cell_w, self.cell_h), np.uint32)
        for i, ch in enumerate(chars):
            cell = pygame.Surface((self.cell_w, self.cell_h), 0, 32)
            glyph = font.render(ch, True, (255, 255, 255))
            cell.blit(glyph, (0, (self.cell_h - glyph.get_height()) // 2))
            ink = pygame.surfarray.array3d(cell)[:, :, 0] / 255.0
            self.atlas[i] = np.rint(255 * (fill + (1 - fill) * ink)).astype(np.uint32) * 0x010101
        rows, cols = np.indices((self.rows, self.cols))
        self.patterns = {}
        for i, (name, text) in enumerate(texts.items()):
            ids = np.array([chars.index(c) for c in text])
            self.patterns[name] = ids[(cols + (5 + 2 * i) * rows) % len(ids)]
        self.surfaces: dict = {}
        # pixel centre of every cell
        self.px = (cols + 0.5) * self.cell_w
        self.py = (rows + 0.5) * self.cell_h

    def cells(self, sx, sy):
        col = np.floor(sx / self.cell_w).astype(np.int64)
        row = np.floor(sy / self.cell_h).astype(np.int64)
        inside = (col >= 0) & (col < self.cols) & (row >= 0) & (row < self.rows)
        return np.where(inside, row * self.cols + col, 0), inside

    def nearest(self, sx, sy, depth):
        """Index of the nearest point in every cell (-1 where none)."""
        cell, inside = self.cells(sx, sy)
        ids = np.flatnonzero(inside)
        ids = ids[np.argsort(-depth[ids], kind="stable")]       # far first, near written last
        front = np.full(self.rows * self.cols, -1, np.int64)
        front[cell[ids]] = ids
        return front.reshape(self.rows, self.cols)

    def paint(self, canvas: pygame.Surface, chars, color, r0: int = 0, r1: int | None = None,
              hole=None, blend=pygame.BLEND_RGB_MAX) -> None:
        r1 = self.rows if r1 is None else r1
        if r1 <= r0:
            return
        size = (self.cols * self.cell_w, (r1 - r0) * self.cell_h)
        if size not in self.surfaces:
            self.surfaces[size] = pygame.Surface(size, 0, 32)
        mask = self.surfaces[size]
        pixels = self.atlas[chars[r0:r1].T].transpose(0, 2, 1, 3).reshape(size)
        pygame.surfarray.blit_array(mask, pixels)
        tint = pygame.surfarray.make_surface(np.clip(color[r0:r1], 0, 255).astype(np.uint8).transpose(1, 0, 2))
        mask.blit(pygame.transform.scale(tint, size), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        y = r0 * self.cell_h
        if hole is not None:
            cover = np.where(hole[r0:r1], 0, 255).astype(np.uint8)
            cover = pygame.surfarray.make_surface(np.repeat(cover.T[..., None], 3, axis=2))
            canvas.blit(pygame.transform.scale(cover, size), (0, y), special_flags=pygame.BLEND_RGB_MULT)
        canvas.blit(mask, (0, y), special_flags=blend)


def bokeh_layer(size: tuple[int, int], rng, count: int, colors, area=(0.0, 0.0, 1.0, 1.0),
                radius=(10, 50), k: float = 1.0, blur: int = 10) -> pygame.Surface:
    """Soft out-of-focus light discs, as a camera with a wide aperture sees background lights."""
    w, h = size
    layer = pygame.Surface(size)
    for _ in range(count):
        x = rng.uniform(area[0], area[2]) * w
        y = rng.uniform(area[1], area[3]) * h
        c = np.asarray(colors[rng.integers(len(colors))]) * rng.uniform(0.25, 0.7)
        r = rng.uniform(*radius) * k
        pygame.draw.circle(layer, [int(v) for v in c], (int(x), int(y)), max(2, int(r)))
        pygame.draw.circle(layer, [int(v * 1.25) for v in np.minimum(c, 200)], (int(x), int(y)), max(2, int(r)), max(1, int(r * 0.12)))
    small = pygame.transform.smoothscale(layer, (max(1, w // blur), max(1, h // blur)))
    return pygame.transform.smoothscale(small, size)


# ---------------------------------------------------------------- camera


# ---------------------------------------------------------------- stage
class Stage:
    """Base for a scene: canvas, multilingual text, caption, HUD, glow and drifting dust."""

    INTRO_SECONDS = 8.0
    LOOP_SECONDS = 14.0
    TITLE = "I love you"
    BACKGROUND = (7, 5, 9)

    def __init__(self, width: int, height: int, portrait: bool = False):
        self.size = (width, height)
        self.portrait = portrait
        self.k = min(width, height) / 1080
        self.canvas = pygame.Surface(self.size, 0, 32)
        self.text = TextMaker()
        self.langs = []
        for name, phrase in LANGUAGES:
            spec = self.text.pick(phrase)
            if spec is None:
                print(f"skipped (no font): {name}")
            else:
                self.langs.append((name, phrase, spec))
        self.hud_font = pygame.font.Font(pygame.font.match_font("consolas,couriernew,monospace"),
                                         max(11, round(21 * self.k)))
        self.captions: dict[int, tuple] = {}
        title_size = round((40 if portrait else 24) * self.k)
        self.title = self.text.latin(title_size, "segoeuil.ttf").render(
            f"{self.TITLE}  ·  in {len(self.langs)} languages", True, (214, 182, 194)).convert_alpha()
        self.dust = np.random.default_rng(99).random((70, 4))
        self.dust_sprites = []
        r = max(2, round(4 * self.k))
        for level in (0.35, 0.6, 1.0):
            s = pygame.Surface((2 * r + 1, 2 * r + 1))
            for i in range(r, 0, -1):
                c = [int(v * level * (1 - i / (r + 1)) ** 1.5) for v in DUST_COLOR]
                pygame.draw.circle(s, c, (r, r), i)
            self.dust_sprites.append(s)

    def timing(self, seconds: float) -> tuple[float, float]:
        phase = TAU * (seconds - self.INTRO_SECONDS) / self.LOOP_SECONDS
        t = min(1.0, seconds / self.INTRO_SECONDS) if self.INTRO_SECONDS > 0 else 1.0
        return phase, t

    def draw(self, seconds: float) -> pygame.Surface:
        raise NotImplementedError

    def phrase(self, lang: int, size: int, color) -> pygame.Surface:
        _, phrase, spec = self.langs[lang % len(self.langs)]
        return self.text.render(phrase, spec, max(6, int(size)), tuple(int(c) for c in np.clip(color, 0, 255)))

    def caption_state(self, seconds: float, t: float) -> tuple[int, float]:
        slot = max(0.0, seconds - 0.55 * self.INTRO_SECONDS) / CAPTION_SECONDS
        idx = int(slot) % len(self.langs)
        f = slot % 1.0
        alpha = float(smoothstep(0.0, 0.14, f) * (1 - smoothstep(0.84, 1.0, f)))
        return idx, alpha * float(smoothstep(0.5, 0.7, t))

    SHOW_CAPTION = False   # the "I love you · in N languages" title and the big phrase + language name

    def draw_caption(self, idx: int, alpha: float, y_frac: float | None = None) -> None:
        if not self.SHOW_CAPTION:
            return
        w, h = self.size
        self.canvas.blit(self.title, self.title.get_rect(center=(w / 2, h * (0.10 if self.portrait else 0.045))))
        if alpha <= 0.01:
            return
        if idx not in self.captions:
            name, phrase, spec = self.langs[idx]
            big = self.text.render(phrase, spec, round((54 if self.portrait else 44) * self.k), CAPTION_COLOR)
            small = self.text.latin(round((26 if self.portrait else 20) * self.k), "segoeui.ttf").render(
                f"{name}   ·   {idx + 1} / {len(self.langs)}", True, CAPTION_DIM).convert_alpha()
            self.captions[idx] = (big, small)
        big, small = self.captions[idx]
        y = h * (y_frac if y_frac is not None else (0.84 if self.portrait else 0.885))
        lift = (1 - alpha) * 8 * self.k
        big.set_alpha(int(255 * alpha))
        small.set_alpha(int(255 * alpha))
        self.canvas.blit(big, big.get_rect(center=(w / 2, y + lift)))
        self.canvas.blit(small, small.get_rect(center=(w / 2, y + big.get_height() * 0.5 + 22 * self.k + lift)))

    def draw_hud(self, lines: list[str]) -> None:
        font, margin = self.hud_font, round(44 * self.k)
        line = round(font.get_linesize() * 1.25)
        rows = [(USERNAME, HUD_COLOR)] + [(s, HUD_DIM) for s in lines]
        top = self.size[1] - margin - line * len(rows)
        for i, (s, color) in enumerate(rows):
            self.canvas.blit(font.render(s, True, color), (margin, top + i * line))

    def draw_glow(self, strength: int = 100) -> None:
        w, h = self.size
        small = pygame.transform.smoothscale(self.canvas, (max(1, w // 6), max(1, h // 6)))
        small = pygame.transform.smoothscale(small, (max(1, w // 14), max(1, h // 14)))
        small.fill((strength, strength, strength), special_flags=pygame.BLEND_RGB_MULT)
        self.canvas.blit(pygame.transform.smoothscale(small, self.size), (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def draw_dust(self, phase: float, t: float) -> None:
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


# ---------------------------------------------------------------- video export
class Exporter:
    MODES = {
        "lossless": ("libx264rgb", "rgb24", ["-qp", "0", "-preset", "veryfast"]),
        "social": ("libx264", "yuv420p",
                   ["-crf", "14", "-preset", "medium", "-tune", "animation", "-profile:v", "high",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart"]),
    }

    def __init__(self, mode: str, name: str, seconds: float, portrait: bool):
        import imageio.v2 as imageio
        codec, pixfmt, params = self.MODES[mode]
        self.total = round(seconds * FPS)
        self.index = 0
        sub = "daily" if name.startswith("day") or name in ("xmas_name_tree", "solstice_2026") else "flowers"
        folder = Path(__file__).resolve().parent.parent / VIDEO_FOLDER / sub
        folder.mkdir(parents=True, exist_ok=True)
        suffix = ("" if mode == "social" else f"_{mode}") + ("_reel" if portrait else "")
        self.path = folder / f"{name}{suffix}.mp4"
        self.temp = self.path.with_suffix(".part.mp4")
        self.writer = imageio.get_writer(str(self.temp), fps=FPS, codec=codec, quality=None,
                                         pixelformat=pixfmt, macro_block_size=2, ffmpeg_params=params)

    def step(self, stage: Stage) -> bool:
        canvas = stage.draw(self.index / FPS)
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


# ---------------------------------------------------------------- window loop
def _open_window(width: int, height: int, fullscreen: bool) -> pygame.Surface:
    if fullscreen:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
    fit = min(1.0, desk_w * 0.95 / width, desk_h * 0.88 / height)
    return pygame.display.set_mode((round(width * fit), round(height * fit)), pygame.RESIZABLE)


def _fit(window: pygame.Surface, width: int, height: int) -> tuple[int, int]:
    w, h = window.get_size()
    fit = min(w / width, h / height)
    return max(240, round(width * fit)), max(240, round(height * fit))


def _present(window: pygame.Surface, canvas: pygame.Surface, size, background) -> None:
    if canvas.get_size() != size:
        canvas = pygame.transform.smoothscale(canvas, size)
    w, h = window.get_size()
    window.fill(background)
    window.blit(canvas, ((w - size[0]) // 2, (h - size[1]) // 2))
    pygame.display.flip()


# ---------------------------------------------------------------- 9:16 reel with scrolling code
REEL_SIZE = (1080, 1920)
REEL_SECONDS = 25.0
CODE_SHARE = 0.30
CODE_FONT = 19
CODE_BG, CODE_BAR, CODE_CURSOR = (13, 13, 18), (24, 24, 32), (30, 30, 42)
CODE_COLORS = {"kw": (198, 120, 221), "str": (152, 195, 121), "com": (110, 118, 129),
               "num": (209, 154, 102), "def": (97, 175, 239), "txt": (210, 214, 222), "ln": (80, 86, 98)}
CODE_TOKENS = re.compile(r"(#.*$)|(\"[^\"]*\"|'[^']*')|(\b\d+\.?\d*\b)|([A-Za-z_]\w*)|(\s+|.)")


def _code_font(size: int) -> pygame.font.Font:
    return pygame.font.Font(pygame.font.match_font("consolas,jetbrainsmono,couriernew,monospace"), size)


class CodeReel:
    """9:16 reel: the scene on top, its own source code scrolling in an editor panel below."""

    def __init__(self, stage_cls: type[Stage], width: int, height: int, source: Path):
        self.size = (width, height)
        self.code_h = round(height * CODE_SHARE)
        self.art = stage_cls(width, height - self.code_h, True)
        self.canvas = pygame.Surface(self.size, 0, 32)
        k = width / REEL_SIZE[0]
        self.pad, self.header = round(26 * k), round(58 * k)
        lines = source.read_text(encoding="utf-8").splitlines()
        widest = "0" * (min(max(map(len, lines)), 110) + 7)
        size = max(8, round(CODE_FONT * k))
        while size > 8 and _code_font(size).size(widest)[0] > width - 2 * self.pad:
            size -= 1
        self.font = _code_font(size)
        self.line_h = round(self.font.get_linesize() * 1.15)
        self.lines = [self._render(line) for line in lines]
        self.numbers = [self.font.render(f"{i + 1:>4}", True, CODE_COLORS["ln"]) for i in range(len(lines))]
        self.gutter = self.font.size("0000  ")[0]
        self.title = _code_font(max(10, round(22 * k))).render(source.name, True, CODE_COLORS["txt"])
        fade_h = round(70 * k)
        self.fade = pygame.Surface((width, fade_h), pygame.SRCALPHA)
        for y in range(fade_h):
            self.fade.fill((*CODE_BG, round(255 * (y / fade_h) ** 1.5)), (0, y, width, 1))

    def _render(self, line: str) -> pygame.Surface:
        surf = pygame.Surface((max(1, self.font.size(line)[0]), self.line_h), pygame.SRCALPHA)
        x, last = 0, ""
        for m in CODE_TOKENS.finditer(line):
            com, text, num, word, _ = m.groups()
            kind = "com" if com else "str" if text else "num" if num else "txt"
            if word:
                kind = "kw" if keyword.iskeyword(word) else "def" if last in ("def", "class") else \
                       "num" if word.isupper() and len(word) > 1 else "txt"
                last = word
            glyph = self.font.render(m.group(0), True, CODE_COLORS[kind])
            surf.blit(glyph, (x, 0))
            x += glyph.get_width()
        return surf

    def draw(self, seconds: float) -> pygame.Surface:
        width, height = self.size
        canvas = self.canvas
        top = height - self.code_h
        canvas.fill(CODE_BG)
        canvas.blit(self.art.draw(seconds), (0, 0))
        body = top + self.header
        view_h = height - body
        travel = max(0, len(self.lines) * self.line_h - view_h)
        scroll = min(1.0, seconds / REEL_SECONDS) * travel
        first = int(scroll // self.line_h)
        y = body - scroll % self.line_h
        canvas.set_clip((0, body, width, view_h))
        canvas.fill(CODE_CURSOR, (0, body + view_h // 2, width, self.line_h))
        for i in range(first, min(len(self.lines), first + view_h // self.line_h + 2)):
            row = round(y + (i - first) * self.line_h)
            canvas.blit(self.numbers[i], (self.pad, row))
            canvas.blit(self.lines[i], (self.pad + self.gutter, row))
        canvas.set_clip(None)
        canvas.fill(CODE_BAR, (0, top, width, self.header))
        r = max(4, self.header // 8)
        for j, dot in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
            pygame.draw.circle(canvas, dot, (self.pad + r + j * 3 * r, top + self.header // 2), r)
        canvas.blit(self.title, self.title.get_rect(center=(width // 2, top + self.header // 2)))
        canvas.blit(self.fade, (0, top - self.fade.get_height()))
        return canvas


# ---------------------------------------------------------------- command line + window
def run(stage_cls: type[Stage], name: str, description: str) -> None:
    """Default: 9:16 Instagram reel (scene on top, code scrolling below, 25 s).
    --landscape gives a plain 16:9 scene without the code panel.

    Keys: Space pause · R restart · F fullscreen · S record (Shift+S social mp4) · Esc quit
    """
    for stream in (sys.stdout, sys.stderr):     # consoles that can't show every script: don't crash
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--scale", type=float, default=4 / 3, help="canvas scale (default 4/3 = 2K 1440x2560)")
    parser.add_argument("--export", choices=tuple(Exporter.MODES), help="record the video and exit")
    parser.add_argument("--landscape", action="store_true", help="16:9 scene only, no code panel")
    args = parser.parse_args()
    if not 0.2 <= args.scale <= 4.0:
        parser.error("--scale must be between 0.2 and 4")
    reel = not args.landscape
    base = REEL_SIZE if reel else (1920, 1080)
    width, height = (2 * round(v * args.scale / 2) for v in base)
    source = Path(sys.modules[stage_cls.__module__].__file__).resolve()
    seconds = REEL_SECONDS if reel else stage_cls.INTRO_SECONDS + stage_cls.LOOP_SECONDS

    def make(w: int, h: int):
        return CodeReel(stage_cls, w, h, source) if reel else stage_cls(w, h, False)

    os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    pygame.init()
    try:
        if args.export:
            pygame.display.set_mode((1, 1), pygame.HIDDEN)
            exporter = Exporter(args.export, name, seconds, reel)
            try:
                scene = make(width, height)
                while not exporter.step(scene):
                    print(f"\rframe {exporter.index}/{exporter.total}", end="", flush=True)
            except BaseException:
                exporter.cancel()
                raise
            print(f"\nSaved: {exporter.path}")
            return
        _interactive(make, name, width, height, reel, seconds, stage_cls.BACKGROUND)
    finally:
        pygame.quit()


def _interactive(make, name, width, height, reel, seconds_total, background) -> None:
    fullscreen = False
    window = _open_window(width, height, fullscreen)
    title = f"{name}.py"
    pygame.display.set_caption(title)
    scene = make(*_fit(window, width, height))
    export_scene = None
    exporter = None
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
                    window = _open_window(width, height, fullscreen)
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    seconds = 0.0
                elif event.key == pygame.K_s:
                    try:
                        mode = "social" if event.mod & pygame.KMOD_SHIFT else "lossless"
                        exporter = Exporter(mode, name, seconds_total, reel)
                    except (ImportError, OSError, RuntimeError) as err:
                        print(f"Could not start recording: {err}")
        size = _fit(window, width, height)
        if exporter:
            export_scene = export_scene or make(width, height)
            done = exporter.step(export_scene)
            pygame.display.set_caption(f"{title} - recording {exporter.index}/{exporter.total}")
            if done:
                print(f"Saved: {exporter.path}")
                pygame.display.set_caption(f"{title} - saved {exporter.path.name}")
                exporter = None
            _present(window, export_scene.canvas, size, background)
            clock.tick()
            continue
        dt = min(clock.tick(FPS) / 1000.0, 0.1)
        if not paused:
            seconds += dt
            if reel and seconds > seconds_total:
                seconds = 0.0                                   # replay the reel like Instagram does
        if scene.size != size:
            scene = make(*size)
        _present(window, scene.draw(seconds), size, background)


# ======================================================================
# the scene
# ======================================================================
import math

import numpy as np
import pygame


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
