# How the digit reader was trained

Tesseract's Arabic model knows only two of the ten Arabic digits, ٠ and ١. The digit reader in
`ocr/digits.blood` is a small network of its own for numbers next to Arabic text, in both kinds of digits.
Its weights are in `ocr/model_digits.blood`. To make them anew:

1. Get the typefaces named in `fonts.txt`, from [Google Fonts](https://github.com/google/fonts) and from the Debian
   packages `fonts-arabeyes`, `fonts-farsiweb`, `fonts-freefarsi`, `fonts-hosny-thabit`, `fonts-kacst`,
   `fonts-kacst-one`, `fonts-paktype`, `fonts-freefont-ttf`, `fonts-liberation` and `fonts-dejavu`. They are not in this
   repository. `fonts.txt` also says which ones the network learned from, which ones showed how far it was, and which
   ones it had never seen when it was tested.
2. Get a list of Arabic words, one a line. Used was the one inside Tesseract's Arabic model
   (`combine_tessdata -u`, then `dawg2wordlist`).
3. Draw lines of text. 14,000 of them take a few minutes; 896,000 were used in all.

       python3 tools/digits/lines.py train1.npz train 14000 1 FONTS WORDS
       python3 tools/digits/lines.py val.npz val 3000 1 FONTS WORDS

4. Train, and pack the result.

       python3 tools/digits/train.py digits.npz 8000 0.004 val.npz train*.npz
       python3 tools/pack_digits.py digits.npz

   The weights here come from three rounds, each going on from the one before (`--from`): 3,000 steps at a rate of
   0.005, 8,000 at 0.004 and 6,000 at 0.003. `lines.py` was changed between them, and is here as it was in the last
   round. The change that helped most: words stand as close together as the typeface wants it.

All numbers and sentences in these lines are put together by chance. No real document was used.
