#!/usr/bin/env python3
"""Draws lines of Arabic, and writes down what the network will get to see of them and what stands in them.

    python3 tools/arabic/make.py lines|pages SET OUT.npz SEED COUNT MATERIAL

`lines` draws COUNT single lines, some of them worn badly. `pages` draws COUNT pages as they are met
every day (books, web pages, chats, signs, photos, scans), and lets blood_ocr's own code cut them into lines, so that
the network learns from what it will get to see. SET is `train` or `test`: `fonts.txt` says which typeface is
in which. MATERIAL is a folder with

    fonts/          the files named in fonts.txt, in any folders
    sentences       one sentence a line
    words           one Arabic word a line, frequent ones first
    unicharset      the letters of the model: combine_tessdata -u ara.traineddata x. gives x.lstm-unicharset
    recoder         the codes for them: x.lstm-recoder from the same command
    cut             tools/arabic/cut, built

Needs Pillow with Raqm, numpy, fontTools and python-bidi.
"""
import collections
import io
import math
import os
import pathlib
import random
import re
import struct
import subprocess
import sys
import tempfile

import numpy as np
from bidi.algorithm import get_display
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import network

ARABIC = {"direction": "rtl", "language": "ar"}
MARKS = "\u064b-\u0652"
HIGH = 36


class Material:
    def __init__(self, folder, which):
        d = pathlib.Path(folder)
        where = {p.name: str(p) for p in (d / "fonts").rglob("*.[to]tf")}
        self.fonts, self.often = collections.defaultdict(list), {}
        for line in (pathlib.Path(__file__).parent / "fonts.txt").read_text("utf8").splitlines():
            if line.startswith("#") or not line:
                continue
            part, family, often, name = line.split("\t")
            if part == which and name in where:
                self.fonts[family].append(where[name])
                self.often[family] = int(often)
        self.families = sorted(self.fonts)
        self.sentences = [x for x in (d / "sentences").read_text("utf8").split("\n") if x]
        self.words = [x for x in (d / "words").read_text("utf8").split("\n") if re.fullmatch("[ء-غف-ي]{1,14}", x)]
        self.codes = network.codes(d / "unicharset", d / "recoder")
        self.cut = str(d / "cut")
        self.signs = {}

    def face(self, r):
        """A typeface, and the letters that it has."""
        p = r.choice(self.fonts[r.choices(self.families, [self.often[x] for x in self.families])[0]])
        if p not in self.signs:
            self.signs[p] = set(TTFont(p, lazy=True, fontNumber=0).getBestCmap())
        return p, self.signs[p]

    def known(self, text):
        return all(c in self.codes for c in as_model(text))


def as_model(text):
    """The model has one comma for both scripts, and no letter for the stroke that makes words longer."""
    return text.replace("،", ",").replace("ـ", "")


def as_seen(text):
    """As the network spells it: from left to right as it stands in the picture, a vowel mark before its letter."""
    return re.sub(f"(.)([{MARKS}]+)", lambda m: m[2][::-1] + m[1], get_display(as_model(text)))


def often_first(r, words, top=1.0):
    return words[int(len(words) * top * r.random() ** 3)]


def some_text(r, m):
    """A part of a sentence, or words and numbers put together by chance."""
    kind = r.random()
    if kind < .55:
        for _ in range(20):
            w = r.choice(m.sentences).split()
            n = r.randint(2, 13)
            i = r.randrange(max(1, len(w) - n + 1))
            if m.known(" ".join(w[i:i + n])):
                return " ".join(w[i:i + n])
    if kind < .92:
        out = [often_first(r, m.words) for _ in range(r.randint(1, 11))]
        if r.random() < .25:
            k = r.randrange(len(out))
            out[k] = r.choice(["{}،", "{}.", "{}:", "«{}»", "({})", "\"{}\"", "{}؟", "{}!", "{}؛"]).format(out[k])
        t = " ".join(out) + r.choice(["", "", ".", ".", "؟", ":"])
        if r.random() < .2:
            a = t.split()
            a.insert(r.randrange(len(a) + 1), r.choice([str(r.randint(1, 99)), str(r.randint(1900, 2030)), f"{r.randint(1, 999)},{r.randint(0, 999):03d}"]))
            t = " ".join(a)
        return t if m.known(t) else some_text(r, m)
    return f"{often_first(r, m.words, .05)} {r.randint(0, 999)}.{r.randint(0, 99):02d}"


def open_font(r, path, size):
    f = ImageFont.truetype(path, size)
    if "[" in path and r.random() < .6:  # a typeface with a weight to choose
        try:
            f.set_variation_by_axes([r.randint(int(a["minimum"]), int(a["maximum"])) if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
        except Exception:
            pass
    return f


def even(r, lo, hi):
    """Small sizes as often as large ones."""
    return int(round(math.exp(r.uniform(math.log(lo), math.log(hi)))))


def as_jpeg(im, quality):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=quality)
    return Image.open(io.BytesIO(b.getvalue())).convert("L")


# Single lines

def one_line(r, g, m):
    text = some_text(r, m)
    path, signs = m.face(r)
    if any(ord(c) not in signs and c != " " for c in text):
        return None
    size = even(r, 13, 64)
    f = open_font(r, path, size)
    x0, y0, x1, y1 = f.getbbox(text, **ARABIC)
    w, h, edge = x1 - x0, y1 - y0, 2 * size
    if w < 4 or h < 4:
        return None
    im = Image.new("L", (w + 2 * edge, h + 2 * edge), 255)
    ImageDraw.Draw(im).text((edge - x0, edge - y0), text, font=f, fill=0, **ARABIC)
    wear, turn = r.random(), 0
    if wear > .35:
        turn = r.gauss(0, .35 if wear < .75 else .7)
        im = im.rotate(turn, Image.BICUBIC, fillcolor=255)
        im = im.filter(ImageFilter.GaussianBlur(size / 40 * r.uniform(.4, 1.9 if wear > .75 else 1.2)))
    ink, paper = r.uniform(0, .35), r.uniform(.75, 1)
    v = ink + (paper - ink) * np.asarray(im, float) / 255
    if wear > .6:
        v = v * (1 + r.uniform(-.12, .12) * np.linspace(-1, 1, v.shape[1])[None] + r.uniform(-.05, .05) * np.linspace(-1, 1, v.shape[0])[:, None])
    if wear > .35:
        v = v + g.normal(0, r.uniform(.005, .07 if wear > .75 else .035), v.shape)
    if .35 < wear < .45:
        v = (v > r.uniform(.45, .68)).astype(float)
    im = Image.fromarray((np.clip(v, 0, 1) * 255).astype("uint8"))
    lean = math.tan(math.radians(abs(turn))) * w / 2
    room = lambda: r.uniform(.02, .28) * max(h, size)
    side = lambda: r.uniform(.05, .5) * size
    im = im.crop((int(edge - side()), int(edge - lean - room()), int(edge + w + side()), int(edge + h + lean + room())))
    if wear > .75 and r.random() < .6:
        im = as_jpeg(im, r.randint(35, 85))
    return im, text


# Whole pages

KINDS = {  # how often, letters from and to, how many of them wide
    "book": (5, 20, 38, 35), "web": (5, 13, 19, 50), "chat": (5, 17, 32, 25),
    "photo": (5, 20, 36, 33), "sign": (2, 40, 90, 14), "scan": (3, 24, 44, 36),
}
# page, bubble, letters
DARK = [("#0b141a", "#202c33", "#e9edef"), ("#0b141a", "#005c4b", "#e9edef"), ("#1c1c1e", "#2c2c2e", "#ffffff"), ("#000000", "#262626", "#f5f5f5")]
LIGHT = [("#efeae2", "#ffffff", "#111b21"), ("#efeae2", "#d9fdd3", "#111b21"), ("#ffffff", "#e9e9eb", "#000000"), ("#f0f2f5", "#ffffff", "#050505")]
SIGNS = [("#0a5c2f", "white"), ("#123a7a", "white"), ("#ffffff", "black"), ("#a01818", "white"), ("#ffcc00", "black"), ("#222222", "white"), ("#f4f4f4", "#1a1a1a"), ("#5b2a86", "white"), ("#e85d04", "white"), ("#00695c", "white")]


def lines_of(r, m, signs, f, width, count):
    words = []
    while len(words) < count * 9:
        t = some_text(r, m) if r.random() < .45 else r.choice(m.sentences)
        if m.known(t) and all(c == " " or ord(c) in signs for c in t):
            words += t.split()
    out, line = [], ""
    for w in words:
        t = (line + " " + w).strip()
        if f.getlength(t, **ARABIC) <= width:
            line = t
            continue
        if line:
            out.append(line)
        line = w
        if len(out) >= count:
            break
    for i in range(len(out)):  # the last line of a paragraph is short
        if r.random() < .15:
            a = out[i].split()
            out[i] = " ".join(a[:max(1, int(len(a) * r.random()))])
    return out


def one_page(r, g, m):
    kind = r.choices(list(KINDS), [k[0] for k in KINDS.values()])[0]
    _, lo, hi, wide = KINDS[kind]
    path, signs = m.face(r)
    size = even(r, lo, hi)
    f = open_font(r, path, size)
    high, width = size * r.uniform(1.45, 2.1), int(size * wide * r.uniform(.6, 1.1))
    lines = lines_of(r, m, signs, f, width, r.randint(1, 3) if kind == "sign" else r.randint(9, 16))
    page, bubble, ink = "#ffffff", "#ffffff", r.choice(["#000000", "#222222", "#333333", "#111111"])
    if kind == "chat":
        page, bubble, ink = r.choice(DARK if r.random() < .5 else LIGHT)
    if kind == "sign":
        page, ink = r.choice(SIGNS)
    if kind == "web" and r.random() < .2:
        _, page, ink = r.choice(DARK)
    edge = int(size * r.uniform(1, 2))
    if kind == "chat":
        im = Image.new("RGB", (width + 2 * edge + 3 * size, int(len(lines) * high * 1.7) + 3 * edge + 2 * size), page)
        d, i, y = ImageDraw.Draw(im), 0, int(size * .8)
        while i < len(lines):
            n = min(len(lines) - i, r.randint(1, 4))
            w = max(f.getlength(t, **ARABIC) for t in lines[i:i + n]) + 1.2 * size
            x = im.width - int(.8 * size) - w if r.random() < .5 else int(.8 * size)
            d.rounded_rectangle((x, y, x + w, y + n * high + .8 * size), radius=int(.4 * size), fill=bubble)
            for j in range(n):
                d.text((x + w - .6 * size, y + .4 * size + high * (j + .68)), lines[i + j], font=f, fill=ink, anchor="rs", **ARABIC)
            y += int(n * high + 1.5 * size)
            i += n
        im = im.crop((0, 0, im.width, min(im.height, y + size)))
    else:
        im = Image.new("RGB", (width + 2 * edge, int(len(lines) * high) + 2 * edge), page)
        d = ImageDraw.Draw(im)
        for i, t in enumerate(lines):
            d.text((width + edge, edge + high * (i + .68)), t, font=f, fill=ink, anchor="rs", **ARABIC)
    im = im.convert("L")
    if kind in ("photo", "scan"):
        im = im.rotate(r.uniform(-1.6, 1.6), expand=True, fillcolor=im.getpixel((0, 0)), resample=Image.BICUBIC)
        q = r.uniform(.65, 1)
        im = im.resize((int(im.width * q), int(im.height * q)), Image.BICUBIC)
        im = im.filter(ImageFilter.GaussianBlur(r.uniform(.3, 1.15) * size * q / 24))
        v = r.uniform(0, 50) + np.asarray(im, float) * r.uniform(.75, .8)
        if kind == "photo":
            v = v * np.linspace(1, r.uniform(.6, 1), v.shape[1])[None] * np.linspace(1, r.uniform(.8, 1), v.shape[0])[:, None]
        v = v + g.normal(0, r.uniform(1, 9), v.shape)
        if kind == "scan" and r.random() < .5:
            v = np.where(v > r.uniform(.5, .68) * np.median(v), 255., 0.)
        im = Image.fromarray(np.clip(v, 0, 255).astype("uint8"))
        if r.random() < .5:
            im = as_jpeg(im, r.randint(45, 92))
    return im, lines


def cut(m, what, pictures):
    """What blood_ocr's own code makes of pages or lines: for each picture its lines, ready for the network."""
    out = []
    with tempfile.TemporaryDirectory() as folder:
        names = [os.path.join(folder, f"{i}.png") for i in range(len(pictures))]
        for im, name in zip(pictures, names):
            im.save(name, compress_level=1)
        subprocess.run([m.cut, what] + names, check=True)
        for name in names:
            b, at, lines = pathlib.Path(name + ".cuts").read_bytes(), 0, []
            while at < len(b):
                w = struct.unpack("<I", b[at:at + 4])[0]
                lines.append((w, b[at + 4:at + 4 + HIGH * w]))
                at += 4 + HIGH * w
            out.append(lines)
    return out


def main():
    what, which, path, seed, count, material = sys.argv[1:]
    m, seed, count, lost = Material(material, which), int(seed), int(count), 0
    r, g, px, width, text, n = random.Random(seed), np.random.default_rng(seed), [], [], [], []
    for first in range(0, count, 48):
        made = []
        while len(made) < min(48, count - first):
            x = one_page(r, g, m) if what == "pages" else one_line(r, g, m)
            if x:
                made.append((x[0], x[1] if what == "pages" else [x[1]]))
        for (_, want), lines in zip(made, cut(m, what, [x[0] for x in made])):
            if len(want) != len(lines):  # a line in two parts: which part is which?
                lost += 1
                continue
            for t, (w, points) in zip(want, lines):
                if m.known(t):
                    px.append(points)
                    width.append(w)
                    c = [m.codes[x] for x in as_seen(t)]
                    text += c
                    n.append(len(c))
    np.savez(path, px=np.frombuffer(b"".join(px), np.uint8), width=np.array(width), text=np.array(text), n=np.array(n), space=m.codes[" "])
    print(f"{len(m.families)} typefaces, {len(n)} lines, {lost} pages left out")


if __name__ == "__main__":
    main()
