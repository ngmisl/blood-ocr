#!/usr/bin/env python3
"""Turns the network of a fast Tesseract model, which has whole numbers, into one with real numbers.

    python3 tools/arabic/float.py IN.lstm OUT.lstm

It reads the same as before, and can be trained further. IN.lstm comes out of a model with `combine_tessdata -u`.
"""
import struct
import sys

import numpy as np

data = open(sys.argv[1], "rb").read()
at, out = 0, bytearray()


def take(n):
    global at
    at += n
    assert at <= len(data)
    return data[at - n:at]


def copy(n):
    out.extend(take(n))
    return bytes(out[-n:]) if n else b""


def number():
    return struct.unpack("<i", copy(4))[0]


def weights():
    mode = take(1)[0]
    assert mode & 129 == 129, "this network has real numbers already"
    rows, wide = struct.unpack("<ii", take(8))
    take(1)
    whole = np.frombuffer(take(rows * wide), np.int8).reshape(rows, wide)
    size = np.frombuffer(take(8 * struct.unpack("<I", take(4))[0]), "<f8")[:rows]
    # 132: weights in 64 bits, and learned with Adam.
    out.extend(struct.pack("<Biid", 132, rows, wide, 0.0) + (whole * size[:, None]).astype("<f8").tobytes())


def step():
    assert copy(1) == b"\0"
    kind = copy(number()).decode()
    assert take(1) == b"\0"
    out.append(2)  # may be trained
    copy(1)
    flags = number()
    number(), number(), number(), copy(number())
    if kind == "Input":
        copy(20)
    elif kind in ("Series", "RTLReversed", "XYTranspose"):
        for _ in range(number()):
            step()
        if flags & 64:
            copy(4 * number())
    elif kind in ("Convolve", "Maxpool"):
        copy(8)
    elif kind in ("LSTM", "SummLSTM"):
        number()
        for _ in range(4):
            weights()
    elif kind in ("Tanh", "Softmax"):
        weights()
    else:
        raise SystemExit(f"unknown layer {kind}")


step()
copy(number())
flags = struct.unpack("<i", take(4))[0]
out.extend(struct.pack("<i", flags & ~1))  # no whole numbers any more
out.extend(data[at:])
open(sys.argv[2], "wb").write(out)
