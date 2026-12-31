"""Reads and writes the weights of Tesseract's small Arabic network, and turns letters into its codes."""
import struct

import numpy as np

LAYERS = ["look", "down.cell", "down.enter", "down.keep", "down.leave"] + [f"{n}.{p}" for n in ("first", "back", "last") for p in ("cell", "enter", "keep", "leave")] + ["say"]


def walk(data):
    """All sets of weights in an .lstm file: where they start, rows, columns, whole numbers or not."""
    at, out = 0, []

    def take(n):
        nonlocal at
        at += n
        assert at <= len(data)
        return data[at - n:at]

    def number():
        return struct.unpack("<i", take(4))[0]

    def word():
        return take(number()).decode()

    def weights():
        start, mode = at, take(1)[0]
        if mode & 1:
            rows, wide = number(), number()
            take(1 + rows * wide)
            take(8 * struct.unpack("<I", take(4))[0])
        else:
            assert mode & 128, "only weights in 64 bits"
            rows, wide = number(), number()
            take(8 + 8 * rows * wide)
        out.append((start, rows, wide, bool(mode & 1), at))

    def step():
        assert take(1) == b"\0"
        kind = word()
        training = take(1)[0]
        assert training != 1, "take the network out of the checkpoint first: lstmtraining --stop_training"
        take(1)
        flags = number()
        number(), number(), number(), word()
        if kind == "Input":
            take(20)
        elif kind in ("Series", "RTLReversed", "XYTranspose"):
            for _ in range(number()):
                step()
            if flags & 64:
                take(4 * number())
        elif kind in ("Convolve", "Maxpool"):
            take(8)
        elif kind in ("LSTM", "SummLSTM"):
            number()
            for _ in range(4):
                weights()
        elif kind in ("Tanh", "Softmax"):
            weights()
        else:
            raise SystemExit(f"unknown layer {kind}")

    step()
    return out


def read(path):
    """The weights by name. In every row the last one is added as it is."""
    data, out = open(path, "rb").read(), {}
    places = walk(data)
    assert len(places) == len(LAYERS), "not the network of tessdata_fast"
    for name, (at, rows, wide, whole, end) in zip(LAYERS, places):
        if whole:
            w = np.frombuffer(data, np.int8, rows * wide, at + 10).reshape(rows, wide).astype(float)
            out[name] = (w * np.frombuffer(data, "<f8", rows, at + 14 + rows * wide)[:, None]).astype(np.float32)
        else:
            out[name] = np.frombuffer(data, "<f8", rows * wide, at + 17).reshape(rows, wide).astype(np.float32)
    return out


def write(like, path, weights):
    """The same file as `like`, one with real numbers, with other weights in it."""
    data = bytearray(open(like, "rb").read())
    for name, (at, rows, wide, whole, end) in zip(LAYERS, walk(bytes(data))):
        assert not whole and weights[name].shape == (rows, wide)
        data[at + 17:end] = np.asarray(weights[name], "<f8").tobytes()
    open(path, "wb").write(data)


def codes(unicharset, recoder):
    """Which code of the network stands for which letter."""
    names = [x.split(" ")[0] for x in open(unicharset, encoding="utf8").read().split("\n")[1:] if x]
    data, at, out = open(recoder, "rb").read(), 4, {}
    for i in range(struct.unpack("<i", data[:4])[0]):
        n = struct.unpack("<i", data[at + 1:at + 5])[0]
        code = struct.unpack(f"<{n}i", data[at + 5:at + 5 + 4 * n])
        at += 5 + 4 * n
        if i < len(names) and n == 1:
            out[" " if i == 0 else names[i]] = code[0]
    return out
