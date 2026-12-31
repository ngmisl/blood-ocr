#!/usr/bin/env python3
"""Packs Tesseract's trained models into Blood source, since Blood cannot embed files.

    python3 -I tools/pack_models.py FOLDER NETWORK.lstm

FOLDER holds `eng.traineddata` and `ara.traineddata` from https://github.com/tesseract-ocr/tessdata_fast,
tag 4.1.0. Only those exact files are taken. NETWORK.lstm is the Arabic network after more training, see
`tools/arabic`: it takes the place of the one in `ara.traineddata`.

The network spells an Arabic word from left to right, as it stands in the picture, but the Arabic word list
has its words from right to left, so that hardly any is ever found. Here every word of that list is turned
around. This needs dawg2wordlist, wordlist2dawg, combine_tessdata and lstmtraining, which come with Tesseract 5.
"""
import base64, hashlib, pathlib, subprocess, sys, tempfile, zlib

MODELS = {
    "eng": ("7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2", "English"),
    "ara": ("e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729", "Arabic"),
}


def turn_words(data, network):
    with tempfile.TemporaryDirectory() as folder:
        d = pathlib.Path(folder)
        run = lambda *a: subprocess.run(a, cwd=d, check=True, capture_output=True)
        (d / "old.traineddata").write_bytes(data)
        # In whole numbers, as the fast models have them.
        run("lstmtraining", "--stop_training", "--convert_to_int", "--continue_from", str(network),
            "--traineddata", "old.traineddata", "--model_output", "in.traineddata")
        run("combine_tessdata", "-u", "in.traineddata", "x.")
        run("dawg2wordlist", "x.lstm-unicharset", "x.lstm-word-dawg", "words")
        words = (d / "words").read_text("utf8").split("\n")
        (d / "turned").write_text("\n".join(sorted({w[::-1] for w in words if w})) + "\n", "utf8")
        run("wordlist2dawg", "turned", "x.lstm-word-dawg", "x.lstm-unicharset")
        run("combine_tessdata", "x.")
        return (d / "x.traineddata").read_bytes()


if len(sys.argv) != 3:
    sys.exit(__doc__)
out = pathlib.Path(__file__).resolve().parent.parent / "ocr"
network = pathlib.Path(sys.argv[2]).resolve()
for name, (want, language) in MODELS.items():
    data = (pathlib.Path(sys.argv[1]) / f"{name}.traineddata").read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != want:
        sys.exit(f"{name}.traineddata is not the file of tag 4.1.0: {got}")
    if name == "ara":
        data = turn_words(data, network)
    how = "trained further (see tools/arabic), with its word list turned around and" if name == "ara" else "unchanged but"
    text = base64.b64encode(zlib.compress(data, 9)).decode()
    (out / f"model_{name}.blood").write_text(
        f"/// Tesseract's trained model for {language}, `{name}.traineddata` of tessdata_fast 4.1.0, {how}\n"
        f"/// packed (zlib, base64) by `tools/pack_models.py`. Apache License 2.0, see THIRD_PARTY.md.\n"
        f"/// SHA-256 of the original file: {want}\n"
        f"namespace ocr\n\n"
        f"priv const {name.upper()}_SIZE: u64 = {len(data)}\n"
        f"priv const {name.upper()}: str = \"{text}\"\n"
    )
    print(f"{name}: {len(data)} bytes, packed {len(text)}")
