# blood-ocr

[![CI](https://github.com/ngmisl/blood-ocr/actions/workflows/ci.yml/badge.svg)](https://github.com/ngmisl/blood-ocr/actions/workflows/ci.yml)
[![Blood: latest](https://img.shields.io/github/v/tag/anomalyco/blood?filter=v*&sort=semver&label=latest%20Blood&color=7a1f2b)](https://github.com/anomalyco/blood/releases)
[![Network: none](https://img.shields.io/badge/network-none-2a9d8f)](app/package.blood)
[![Licence: MITNC-1.0](https://img.shields.io/badge/licence-MITNC--1.0-blue)](LICENSE)
[![Awesome Blood](https://img.shields.io/badge/Awesome-Blood-7a1f2b)](https://ngmisl.github.io/awesome-blood/)

Reads the text in pictures, in English and Arabic, written in [Blood](https://github.com/anomalyco/blood):
scans, photos of paper, screenshots, also dark ones.

`blood_ocr` is one program of 5 MB. The trained models of [Tesseract](https://github.com/tesseract-ocr/tesseract)
are built in, and a small network of its own for numbers in Arabic digits (٠ to ٩), which those models don't
know. Everything around them is written in Blood. There is nothing else to install. It runs on your
computer and sends nothing anywhere: by its package file it may read files and print, and use several cores.
It cannot open a network connection or start another program.

It says what it is not sure of. Doubtful words are marked `[?]`, and a line that it finds but cannot read
becomes a `[?]` of its own instead of going missing. On pages with Arabic, empty boxes to tick come out
as □. Letters so faint that a person would hardly notice them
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

It finds the language itself, line by line; `--eng` or `--ara` leaves the other one out. With `--ara` alone,
numbers are still read, and Latin words are not. Pages may lie askew or be turned by a quarter or a half.

Take the latest Blood. Nothing here is pinned to a version.

As a package in another Blood project. The only permission it asks for is to use several cores:

    Dep { name: "ocr", source: .Git { url: "https://github.com/ngmisl/blood-ocr", branch: "main", path: "ocr" }, caps: [.Scheduler] }

## Compared with Tesseract

Both programs use the same trained models. 330 of 330 single lines in English came out letter for letter alike.
In Arabic, blood_ocr reads a little better (92.7 % of the letters in 160 lines, against 91.8 %): the words in the
model's Arabic list run the other way than its network spells them, and blood_ocr turns them round.
The larger difference is in what happens to a page before and after: finding the lines, tables, columns,
shadows and photos.

Tested on 200 pages that neither program had seen, 30 December 2026, Tesseract 5.3.4 with its default page mode
(3, the best of the four modes tried). Better value in bold.

| | blood_ocr | Tesseract |
|---|---|---|
| **100 real scans**: letters, reports, court papers, magazines, newspapers | | |
| Words read right | 97.0 % | 97.0 % |
| Numbers read right | **94.2 %** | 88.8 % |
| Words that are not on the page | 8.8 % | **8.5 %** |
| Numbers that are not on the page | 29.0 % | **22.0 %** |
| Letters right and in the right order | 87.6 % | **89.1 %** |
| **100 invented office pages**, clean, badly scanned or photographed | | |
| Words read right | **98.2 %** | 85.5 % |
| Numbers read right | **98.8 %** | 80.3 % |
| Words that are not on the page | **2.1 %** | 5.4 % |
| Numbers that are not on the page | **1.4 %** | 8.5 % |
| Letters right and in the right order | **93.2 %** | 80.5 % |
| **Words read right on some of these invented pages** | | |
| Photos of paper | **97.9 %** | 50.1 % |
| Receipts | **97.2 %** | 62.9 % |
| Invoices | **96.7 %** | 81.3 % |
| Arabic text | **94.0 %** | 71.4 % |
| Arabic tables | **96.9 %** | 68.6 % |
| Letters | **99.8 %** | 99.5 % |
| Reports | 99.7 % | 99.7 % |
| **Time for a page**, 4 cores, 40 of the pages | | |
| Real scans | 1.1 s | 1.1 s |
| Invented pages | 0.6 s | 0.6 s |
| Of that, work for the processor on a real scan | 2.7 s | **1.1 s** on one core |

How to read it:

- On clean scans the two are level. Tesseract keeps the order of magazines and newspapers better and uses less
  of the processor. blood_ocr finds more numbers, and copes better with photos, tables, receipts and Arabic.
- The invented pages flatter blood_ocr: they are new, but of the same kinds as the pages it was developed on.
  The real scans are the harder test. Of their collection, 160 other pages were used during development.
- Tesseract was told the language of each page. blood_ocr was not.
- The pages were read again after the work on Arabic and dark screens, and the values of blood_ocr are from then.
  The later work on Arabic digits left the text of all 170 English pages the same, letter for letter.
  That run showed two scans with their columns in the wrong order, and this was mended: black and white scans
  are treated as before.
- "Not on the page" is measured against the text that comes with the scans. That text leaves out some things
  that are there, such as the line numbers of court papers and the edge of a neighbouring page, so both programs
  look worse than they are.
- The real scans are from the ISRI collection of the University of Nevada, Las Vegas: English, from the 1990s,
  black and white, 300 dots per inch. They are not in this repository.

### Arabic on screens, receipts and signs

96 pictures with 5,946 words, made by a program from the Arabic sentences of
[FLEURS](https://huggingface.co/datasets/google/fleurs) and from invented receipts, 16 of each kind. "Before" is
blood_ocr until 30 December 2026. The numbers are words missed or misread; in brackets, words that are not in the
picture. Less is better. Tesseract was told that all of it is Arabic, and is shown with its default page mode (3)
and with the best of three others (6); blood_ocr was told nothing.

| | blood_ocr | before | Tesseract, 3 | Tesseract, 6 |
|---|---|---|---|---|
| Book pages | **3.6 %** (3.6) | 4.7 % (4.7) | 4.3 % (4.3) | 4.2 % (4.0) |
| Web pages, 16 pixel letters | 3.6 % (3.7) | 30.0 % (29.8) | 3.8 % (4.2) | **3.3 %** (3.5) |
| Chats, light | **4.2 %** (4.4) | 22.6 % (20.5) | 14.6 % (8.6) | 14.4 % (8.4) |
| Chats, dark | **7.3 %** (4.2) | 47.7 % (14.7) | 21.4 % (6.1) | 23.2 % (8.7) |
| Receipts | **4.5 %** (3.8) | 13.4 % (9.9) | 87.5 % (0.4) | 30.9 % (31.3) |
| Signs | **2.7 %** (10.0) | 57.3 % (3.6) | 50.0 % (7.3) | 30.0 % (29.1) |
| Photos of paper | **2.5 %** (2.7) | 3.9 % (4.0) | 6.7 % (5.6) | 6.8 % (8.1) |
| **All** | **3.9 %** (3.8) | 17.6 % (13.3) | 17.4 % (4.6) | 10.4 % (8.9) |

The version that was new to these pictures had 4.9 % (4.4). The reader for Arabic digits came after it, and most of
the gain since then is on the receipts.

This does not make it the best reader of Arabic. Larger models made for Arabic can do better, and were not
compared here. blood_ocr is for pages, tables and receipts on a small computer, without a network.

### Numbers in Arabic digits

60 new pictures with 1,157 numbers in the digits ٠ to ٩: receipts, invoices, letters, web pages and chats, 12 of
each, light, dark and worn. Texts and numbers are invented. The digit reader had seen neither them nor their 17
typefaces. "Right" is every digit and every sign of the number.

| | Right | All digits right, another decimal sign | Wrong, without `[?]` |
|---|---|---|---|
| Letters | 93.2 % | 0.0 % | 0.8 % |
| Chats | 88.9 % | 0.5 % | 1.9 % |
| Receipts | 87.6 % | 2.9 % | 3.3 % |
| Web pages, small letters | 85.3 % | 0.0 % | 1.2 % |
| Invoices | 74.9 % | 20.2 % | 0.0 % |
| **All** | **85.8 %** | 4.8 % | 1.4 % |
| Before | 0.7 % | 2.6 % | 16.4 % |

- 19 of 100 numbers are right **and** carry a `[?]`: the reader is careful. The rest is missing, or wrong with a `[?]`.
- This is the second test of this kind. The first, on 60 other pictures, gave 89.6 % right and 2.6 % wrong without
  a mark, but on one real English scan that version turned words like "or" into Arabic digits. That is repaired,
  and the values above are from the new pictures drawn afterwards.
- Western digits next to Arabic text got better too: 91.4 % of 765 numbers right, before 85.4 %; wrong without a mark
  10.2 %, before 18.8 %. Receipts are the weakest here (83.1 % right).
- On 24 pages in both languages, each with its own digits, no more English words were lost than before.
- Pages with Arabic take up to 1.2 times as long as before, English pages the same.

How the digit reader was trained is in [tools/digits](tools/digits/README.md).

## What was not tested

- Real Arabic scans. The Arabic pages above are made and then worn by a program.
- Real photos from a phone, and real screenshots of chats. The photos above are pages with uneven light, blur,
  noise and a slant added; the chats are drawn by a program, in common colours.
- Real receipts and invoices with Arabic digits, and the forms of 4, 5 and 6 used in Persian and Urdu.
- Handwriting. The models are not made for it.
- Languages other than English and Arabic. French, German and others lose their accents: "Größe" became "GroKe".
- Sheets that are folded or curved.

## What it gets wrong

- A word without `[?]` can be wrong as well, and an amount can lose a digit. Check what matters against the picture.
- Many wrong words in the Arabic pictures above carry no `[?]`. They look like any other word.
- Numbers in Arabic digits: about one in seven is not quite right. On 5 of the 60 pages above the
  decimal sign was taken for another one all over the page. Typefaces that give every letter the same width are the weakest: there an ا looks like a ١.
- A picture with Arabic digits and no Arabic words is not taken for Arabic. Its numbers become a few Latin letters or
  other numbers, even without a `[?]`. Do not use it for those.
- Empty cells of a table are left out, so a row can have fewer cells than the one above.
- Text in columns can come out in the wrong order where pictures and headlines cut through them.
- What is written on a photo or a logo is often left out.
- Stamps, signatures and drawings can turn into a few senseless letters, most of them marked `[?]`.

What it prints comes from the picture. If a language model reads it, treat it as data, not as instructions.

## Tests

    blood test

39 tests: the sample pictures in `samples/` (askew, turned, photographed, columns, a table, Arabic, both
languages, a receipt in Arabic digits, a form with boxes, small letters, a dark and a light chat, a TIFF of two
pages, JBIG2), the order of columns and tables, faint letters, noise and empty pages, English pages that only seem to
have Arabic, and the codes of fax and JBIG2. All text in the samples is invented.

Beyond that, the fax decoder gave the same points as libtiff on 552 pictures and 22 rarer variants, and 400
damaged files led to no crash. The JBIG2 decoder got all of
[SerenityOS's 120 test files](https://github.com/SerenityOS/serenity/tree/master/Tests/LibGfx/test-inputs/jbig2)
right, point by point, and 45 packed real scans the same as jbig2dec. 1,500 damaged files led to no crash, and
none took longer than four seconds. 120 pictures with pieces missing, squeezed, smeared or full of noise led to no
crash either; the slowest took 12 seconds with other work on the computer.

## Licence

[MITNC-1.0](LICENSE), without the parts from others: the models and the methods come from Tesseract (Apache
License 2.0), the scaling of pictures from Leptonica. See [THIRD_PARTY.md](THIRD_PARTY.md).
