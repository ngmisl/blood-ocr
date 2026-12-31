# How the Arabic model was trained further

The Arabic network in `ocr/model_ara.blood` is Tesseract's small one from
[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) 4.1.0, trained further for this project. It has the same
size and speed as before. It was weak where letters stand on top of each other, as in the typeface Amiri, and on
small, blurred or tightly cut lines.

What it learned from:

- the 1,275 sentences of the training part of [FLEURS](https://huggingface.co/datasets/google/fleurs), Arabic, that are
  in neither of its test parts (Google, CC BY 4.0),
- the word list for Arabic of [langdata_lstm](https://github.com/tesseract-ocr/langdata_lstm) (Apache License 2.0), its
  words put together by chance, with signs and numbers,
- 51 families of typefaces, named in `fonts.txt`, from [Google Fonts](https://github.com/google/fonts) and Debian packages.
  Five more families are in that file only for testing. The most common ones are drawn more often.

None of these files are in this repository. No real document was used.

To do it again, in this order:

1. Make a folder, here `MATERIAL`, with `fonts/`, `sentences` and `words`, and with the letters of the model:

       combine_tessdata -u ara.traineddata x.        # x.lstm-unicharset → unicharset, x.lstm-recoder → recoder

2. Build the tool that cuts pages into lines just as the reader does. This helped the most: the network now learns
   from what it will get to see, and no longer from tidy lines.

       cd tools/arabic/cut && blood build --opt 3 -o MATERIAL/cut

3. Draw. 1,500 pages take a minute and give 11,500 lines. Use other sentences for `val.npz`.

       python3 tools/arabic/make.py pages train p1.npz 1 1500 MATERIAL
       python3 tools/arabic/make.py lines train l1.npz 1 2500 MATERIAL

4. Get a network with real numbers. The one in tessdata_fast has whole numbers, and `float.py` turns it back:

       python3 tools/arabic/float.py x.lstm start.lstm

5. Train, and pack the result, in whole numbers again. FOLDER has the two original models.

       python3 tools/arabic/train.py start.lstm out.lstm 4500 0.0005 val.npz p*.npz l*.npz
       python3 -I tools/pack_models.py FOLDER out.lstm

How it was really done, in December 2026:

1. A start with Tesseract's own `lstmtraining`, one line at a time.
2. `train.py`, 4,500 steps, rate 0.0005, on 6,000 pages and some lines. The average of the network after 1,000 steps and
   the one at the end was taken: the first was better in the everyday typefaces, the second in the rare ones.
3. 4,000 steps, rate 0.0003, on 12,000 new pages and 6,000 lines.
4. 2,500 steps, rate 0.0002, on 9,000 new pages and 4,000 lines, with the numbers that are in `fonts.txt` now.

Words read wrong in 570 lines (6,102 words) of 51 typefaces, by the reader with its word list: 13.2 % after the first
round, 4.8 %, 4.3 % and 4.1 % after the others (the last two with a word search that also got a little better). On whole pictures the last round brought nothing that could be told from
chance, so more of the same will not help much.

**In rounds 3 and 4 about half of the lines were in five everyday typefaces**: Amiri, DejaVu Sans, Noto Naskh, Noto Sans and
Noto Kufi Arabic. Amiri alone made up 18 % and then 25 %. The network is better in these than in others, and a test
that only uses them says little about the rest. The README of the project gives both.
