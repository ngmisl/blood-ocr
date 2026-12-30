#!/usr/bin/env python3
"""Packs the digit reader's weights into Blood source, since Blood cannot embed files.

    python3 -I tools/pack_digits.py WEIGHTS

WEIGHTS is the file that `tools/digits/train.py` leaves behind: numpy arrays, for each of the seven layers
the weights (height, width, from, to) and the bias. The weights are rounded to 8 bits, with one unit for each output.
"""
import base64, pathlib, struct, sys, zlib
import numpy as np

z = np.load(sys.argv[1], allow_pickle=False)
n = len(z.files) // 2
data = struct.pack("<i", n)
for i in range(n):
    w, b = z[f"w{i}"].astype(np.float64), z[f"b{i}"].astype(np.float64)
    unit = np.abs(w).max((0, 1, 2)) / 127
    unit[unit == 0] = 1
    whole = np.clip(np.round(w / unit), -127, 127).astype(np.int8)
    data += struct.pack("<4i", *w.shape) + unit.astype("<f8").tobytes() + b.astype("<f8").tobytes() + whole.tobytes()
text = base64.b64encode(zlib.compress(data, 9)).decode()
out = pathlib.Path(__file__).resolve().parent.parent / "ocr" / "model_digits.blood"
out.write_text(
    "/// The weights of the digit reader, trained for this project on drawn lines (see `tools/digits/`) and packed\n"
    "/// (zlib, base64) by `tools/pack_digits.py`.\n"
    "namespace ocr\n\n"
    f"priv const DIG_SIZE: u64 = {len(data)}\n"
    f'priv const DIG: str = "{text}"\n'
)
print(f"{len(data)} bytes, packed {len(text)}")
