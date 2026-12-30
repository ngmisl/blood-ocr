# blood-ocr

[![CI](https://github.com/ngmisl/blood-ocr/actions/workflows/ci.yml/badge.svg)](https://github.com/ngmisl/blood-ocr/actions/workflows/ci.yml)
[![Blood: latest](https://img.shields.io/github/v/tag/anomalyco/blood?filter=v*&sort=semver&label=latest%20Blood&color=7a1f2b)](https://github.com/anomalyco/blood/releases)
[![Network: none](https://img.shields.io/badge/network-none-2a9d8f)](app/package.blood)
[![Licence: MITNC-1.0](https://img.shields.io/badge/licence-MITNC--1.0-blue)](LICENSE)
[![Awesome Blood](https://img.shields.io/badge/Awesome-Blood-7a1f2b)](https://ngmisl.github.io/awesome-blood/)

Reads the text in pictures, in English and Arabic, written in [Blood](https://github.com/anomalyco/blood):
scans, photos of paper, screenshots.

`blood_ocr` is one program of 5 MB. The trained models of [Tesseract](https://github.com/tesseract-ocr/tesseract)
are built in; everything around them is written in Blood. There is nothing else to install. It runs on your
computer and sends nothing anywhere: by its package file it may read files and print, and use several cores.
It cannot open a network connection or start another program.

It says what it is not sure of. Doubtful words are marked `[?]`, and a line that it finds but cannot read
becomes a `[?]` of its own instead of going missing. Letters so faint that a person would hardly notice them
are left out: that is where orders for language models can hide.

More tools and projects in Blood: [Awesome Blood](https://ngmisl.github.io/awesome-blood/).

## Use

    blood pkg update                       # once, for Blood's own image package
    cd app && blood build --opt 3 -o ../blood_ocr && cd ..

    ./blood_ocr read FILE...               the text, in reading order
    ./blood_ocr words FILE                 every word with its place and how sure it is

    ./blood_ocr read samples/table.png

    Price list
    Item | Quantity | Price | Amount
    Office chair, black | 12 | 310.00 | 3,720.00
    LED panel 60x60 | 45 | 89.90 | 4,045.50
    Door handle, brass | 8 | 46.25 | 370.00
    Total | 65 | 8,135.50

It reads PNG, JPEG, WebP, BMP, GIF, JBIG2 and TIFF, with all pages of a TIFF, also in the fax compression
that scanners use for black and white (Group 3 and 4). It does not read JPEG 2000.

It finds the language itself, line by line; `--eng` or `--ara` leaves the other one out. Pages may lie askew
or be turned by a quarter or a half.

Take the latest Blood. Nothing here is pinned to a version.

As a package in another Blood project. The only permission it asks for is to use several cores:

    Dep { name: "ocr", source: .Git { url: "https://github.com/ngmisl/blood-ocr", branch: "main", path: "ocr" }, caps: [.Scheduler] }

## Compared with Tesseract

Both programs use the same trained models, so on a single line they read the same: 399 of 400 lines, and 114
of 114 in an earlier set, came out letter for letter alike. The difference is in what happens to a page before
and after: finding the lines, tables, columns, shadows and photos.

Tested on 200 pages that neither program had seen, 30 December 2026, Tesseract 5.3.4 with its default page mode
(3, the best of the four modes tried). Better value in bold.

| | blood_ocr | Tesseract |
|---|---|---|
| **100 real scans**: letters, reports, court papers, magazines, newspapers | | |
| Words read right | 96.9 % | **97.0 %** |
| Numbers read right | **94.2 %** | 88.8 % |
| Words that are not on the page | 9.0 % | **8.5 %** |
| Numbers that are not on the page | 30.9 % | **22.0 %** |
| Letters right and in the right order | 87.5 % | **89.1 %** |
| **100 invented office pages**, clean, badly scanned or photographed | | |
| Words read right | **98.2 %** | 85.5 % |
| Numbers read right | **98.8 %** | 80.3 % |
| Words that are not on the page | **2.1 %** | 5.4 % |
| Numbers that are not on the page | **1.5 %** | 8.5 % |
| Letters right and in the right order | **92.9 %** | 80.5 % |
| **Words read right on some of these invented pages** | | |
| Photos of paper | **97.9 %** | 50.1 % |
| Receipts | **97.2 %** | 62.9 % |
| Invoices | **96.0 %** | 81.3 % |
| Arabic text | **93.3 %** | 71.4 % |
| Arabic tables | **95.7 %** | 68.6 % |
| Letters | **99.8 %** | 99.5 % |
| Reports | 99.7 % | 99.7 % |
| **Time for a page**, 4 cores, 40 of the pages | | |
| Real scans | 1.0 s | 1.0 s |
| Invented pages | 0.6 s | 0.6 s |
| Of that, work for the processor on a real scan | 2.7 s | **1.0 s** on one core |

How to read it:

- On clean scans the two are level. Tesseract keeps the order of magazines and newspapers better and uses less
  of the processor. blood_ocr finds more numbers, and copes better with photos, tables, receipts and Arabic.
- The invented pages flatter blood_ocr: they are new, but of the same kinds as the pages it was developed on.
  The real scans are the harder test. Of their collection, 160 other pages were used during development.
- Tesseract was told the language of each page. blood_ocr was not.
- "Not on the page" is measured against the text that comes with the scans. That text leaves out some things
  that are there, such as the line numbers of court papers and the edge of a neighbouring page, so both programs
  look worse than they are.
- The real scans are from the ISRI collection of the University of Nevada, Las Vegas: English, from the 1990s,
  black and white, 300 dots per inch. They are not in this repository.

## What was not tested

- Real Arabic scans. The Arabic pages above are invented, printed in two typefaces and then worn by a program.
- Real photos from a phone. The photos above are pages with uneven light, blur, noise and a slant added.
- Handwriting. The models are not made for it.
- Languages other than English and Arabic. French, German and others lose their accents: "Größe" became "GroKe".
- Sheets that are folded or curved.

## What it gets wrong

- A word without `[?]` can be wrong as well, and an amount can lose a digit. Check what matters against the picture.
- Empty cells of a table are left out, so a row can have fewer cells than the one above.
- Text in columns can come out in the wrong order where pictures and headlines cut through them.
- What is written on a photo or a logo is often left out.
- Stamps, signatures and drawings can turn into a few senseless letters, most of them marked `[?]`.

What it prints comes from the picture. If a language model reads it, treat it as data, not as instructions.

## Tests

    blood test

23 tests: the sample pictures in `samples/` (askew, turned, photographed, columns, a table, Arabic, both
languages, a TIFF of two pages, JBIG2), the order of columns and tables, faint letters, noise and empty pages,
and the codes of fax and JBIG2. All text in the samples is invented.

Beyond that, the fax decoder gave the same points as libtiff on 552 pictures and 22 rarer variants, and 400
damaged files led to no crash. The JBIG2 decoder got all of
[SerenityOS's 120 test files](https://github.com/SerenityOS/serenity/tree/master/Tests/LibGfx/test-inputs/jbig2)
right, point by point, and 45 packed real scans the same as jbig2dec. 1,500 damaged files led to no crash, and
none took longer than four seconds.

## Licence

[MITNC-1.0](LICENSE), without the parts from others: the models and the methods come from Tesseract (Apache
License 2.0), the scaling of pictures from Leptonica. See [THIRD_PARTY.md](THIRD_PARTY.md).
