#!/usr/bin/env python3
"""Packs Tesseract's trained models into Blood source, since Blood cannot embed files.

    python3 -I tools/pack_models.py FOLDER

FOLDER holds `eng.traineddata` and `ara.traineddata` from https://github.com/tesseract-ocr/tessdata_fast,
tag 4.1.0. Only those exact files are taken.
"""
import base64, hashlib, pathlib, sys, zlib

MODELS = {
    "eng": ("7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2", "English"),
    "ara": ("e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729", "Arabic"),
}
out = pathlib.Path(__file__).resolve().parent.parent / "ocr"
for name, (want, language) in MODELS.items():
    data = (pathlib.Path(sys.argv[1]) / f"{name}.traineddata").read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != want:
        sys.exit(f"{name}.traineddata is not the file of tag 4.1.0: {got}")
    text = base64.b64encode(zlib.compress(data, 9)).decode()
    (out / f"model_{name}.blood").write_text(
        f"/// Tesseract's trained model for {language}, `{name}.traineddata` of tessdata_fast 4.1.0, unchanged but\n"
        f"/// packed (zlib, base64) by `tools/pack_models.py`. Apache License 2.0, see THIRD_PARTY.md.\n"
        f"/// SHA-256 of the file: {want}\n"
        f"namespace ocr\n\n"
        f"priv const {name.upper()}_SIZE: u64 = {len(data)}\n"
        f"priv const {name.upper()}: str = \"{text}\"\n"
    )
    print(f"{name}: {len(data)} bytes, packed {len(text)}")
