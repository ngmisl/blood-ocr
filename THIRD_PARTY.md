# Parts from others

They keep their own terms; the licence of this project does not change them.

## Tesseract

- The trained models for English and Arabic are the files `eng.traineddata` and `ara.traineddata` of
  [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast), tag 4.1.0. `tools/pack_models.py` checks
  their checksums and packs them into the source files `ocr/model_eng.blood` and `ocr/model_ara.blood`, so that
  nothing has to be installed. The English one is unchanged. In the Arabic one the network was trained further for
  this project, see `tools/arabic`, and every word of its word list is turned around, because the network spells
  the other way.
- In `ocr/`, `model.blood`, `network.blood`, `noise.blood`, `books.blood`, `search.blood` and parts of `picture.blood`
  and `line.blood` follow [Tesseract](https://github.com/tesseract-ocr/tesseract) 5: the file format, the
  layers of the network, the search for the best reading and the rules for words and numbers. They are
  written anew in Blood, and changed.

Tesseract and its models are Copyright Google Inc. and the Tesseract contributors, under the Apache License,
Version 2.0. The text is in [LICENSE-APACHE](LICENSE-APACHE).

## What the Arabic network learned from

It was trained further on lines drawn for this project, with

- sentences from the training part of [FLEURS](https://huggingface.co/datasets/google/fleurs), Arabic, by Google,
  under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cut and put together anew,
- words from the Arabic list of [langdata_lstm](https://github.com/tesseract-ocr/langdata_lstm), Apache License 2.0,
- the typefaces that `tools/arabic/fonts.txt` names, from [Google Fonts](https://github.com/google/fonts) and Debian
  packages.

None of these are in this repository, and neither are the drawn lines.

## What the digit reader learned from

`ocr/model_digits.blood` was trained for this project, on lines of text drawn in the typefaces that
`tools/digits/fonts.txt` names, from [Google Fonts](https://github.com/google/fonts) and Debian packages, with words from
the list inside Tesseract's Arabic model. Neither the typefaces nor the drawn lines are in this repository.

## Leptonica

`ocr/picture.blood` makes pictures larger and smaller the way [Leptonica](http://www.leptonica.org/) 1.84 does,
so that the network sees the same points. Written anew in Blood.

```
Copyright (C) 2001-2020 Leptonica.  All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:
1. Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above
   copyright notice, this list of conditions and the following
   disclaimer in the documentation and/or other materials
   provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
``AS IS'' AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL ANY
CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY
OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

```
