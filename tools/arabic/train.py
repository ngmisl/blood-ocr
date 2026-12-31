#!/usr/bin/env python3
"""Trains Tesseract's small Arabic network further, on the lines that `make.py` drew.

    python3 tools/arabic/train.py START.lstm OUT.lstm STEPS RATE VAL.npz TRAIN.npz... [--from STATE.pickle]

START is the network with real numbers in 64 bits (see README.md). 32 lines a step. Every 500 steps it says how it
does on VAL: letters and words wrong, without any word list. Needs jax and optax.
"""
import pickle
import sys
import time

import jax
import jax.numpy as jnp
import numpy as np
import optax

import network

HIGH, BLANK, BATCH = 36, 2, 32
WIDTHS = (192, 336, 480, 624, 768, 960, 1248)


def memory(x, w, there=None, back=False):
    """Goes along the first axis. `there` is 0 behind the end of a line."""
    wide = w["cell"].shape[0]
    all_ = jnp.concatenate([w["cell"], w["enter"], w["keep"], w["leave"]]).T

    def step(carry, now):
        held, shown = carry
        inp, on = now
        a, b, k, l = jnp.split(jnp.concatenate([inp, shown], -1) @ all_[:-1] + all_[-1], 4, -1)
        held = jnp.clip(held * jax.nn.sigmoid(k) + jnp.tanh(a) * jax.nn.sigmoid(b), -100, 100)
        shown = jnp.tanh(held) * jax.nn.sigmoid(l)
        if on is not None:
            held, shown = held * on, shown * on
        return (held, shown), shown

    zero = jnp.zeros((x.shape[1], wide))
    (_, last), out = jax.lax.scan(step, (zero, zero), (x, there), reverse=back)
    return last, out


def part(w, name):
    return {k: w[f"{name}.{k}"] for k in ("cell", "enter", "keep", "leave")}


def say(w, px, width, key):
    """px: lines, 36, points. Tesseract has noise where a line ends."""
    n, h, wide = px.shape
    noise = jax.random.uniform(key, (n, h + 2, wide + 2), minval=-1, maxval=1)
    x = jnp.arange(wide)[None, None] < width[:, None, None]
    v = noise.at[:, 1:-1, 1:-1].set(jnp.where(x, jnp.maximum(px.astype(jnp.float32) - 128, -127) / 127, noise[:, 1:-1, 1:-1]))
    # Nine points around each, column by column.
    kernel = w["look"][:, :9].reshape(16, 3, 3).transpose(2, 1, 0)[:, :, None]
    v = jnp.tanh(jax.lax.conv_general_dilated(v[..., None], kernel, (1, 1), "VALID", dimension_numbers=("NHWC", "HWIO", "NHWC")) + w["look"][:, 9])
    v = v.reshape(n, h // 3, 3, wide // 3, 3, 16).max((2, 4))
    t = wide // 3
    down, _ = memory(v.transpose(1, 0, 2, 3).reshape(h // 3, n * t, 16), part(w, "down"))
    v = down.reshape(n, t, 64).transpose(1, 0, 2)
    there = (jnp.arange(t)[:, None] < (width // 3)[None]).astype(jnp.float32)[..., None]
    _, v = memory(v, part(w, "first"), there)
    _, v = memory(v, part(w, "back"), there, True)
    _, v = memory(v, part(w, "last"), there)
    return (v @ w["say"][:, :-1].T + w["say"][:, -1]).transpose(1, 0, 2)


def cost(w, batch, key):
    px, width, text, n = batch
    odds = say(w, px, width, key)
    off = (jnp.arange(odds.shape[1])[None] >= (width // 3)[:, None]).astype(jnp.float32)
    none = (jnp.arange(text.shape[1])[None] >= n[:, None]).astype(jnp.float32)
    each = optax.ctc_loss(odds, off, text, none, blank_id=BLANK)
    # A line that cannot be read, or whose text is wrong, must not lead the way.
    return jnp.mean(jnp.minimum(each, 200.0) / jnp.sqrt(n + 4.0))


def load(files):
    """Lines of about the same width together."""
    out = {w: ([], [], [], []) for w in WIDTHS}
    for f in files:
        z = np.load(f)
        at, to = np.concatenate([[0], np.cumsum(z["width"] * HIGH)]), np.concatenate([[0], np.cumsum(z["n"])])
        px, text = z["px"], z["text"]
        for i, w in enumerate(z["width"]):
            fit = next((x for x in WIDTHS if w <= x), None)
            t = text[to[i]:to[i + 1]]
            if fit is None or len(t) > fit // 6 or w // 3 < len(t) + np.sum(t[1:] == t[:-1]) + 1:
                continue
            a, b = np.zeros((HIGH, fit), np.uint8), np.zeros(fit // 6, np.int32)
            a[:, :w] = px[at[i]:at[i + 1]].reshape(HIGH, w)
            b[:len(t)] = t
            for q, v in zip(out[fit], (a, w, b, len(t))):
                q.append(v)
    return {w: tuple(np.array(x) for x in v) for w, v in out.items() if v[0]}


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]


def wrong(w, data, space):
    letters, words, a, b = 0, 0, 0, 0
    for px, width, text, n in data.values():
        for i in range(0, len(px), BATCH):
            best = np.asarray(ask(w, px[i:i + BATCH], width[i:i + BATCH]))
            for k in range(len(best)):
                row = best[k, :width[i + k] // 3]
                got = [int(c) for q, c in enumerate(row) if c != BLANK and (q == 0 or row[q - 1] != c)]
                want = [int(c) for c in text[i + k, :n[i + k]]]
                cut = lambda t: [x for x in " ".join(str(c) if c != space else "|" for c in t).split(" | ")]
                a, letters, b, words = a + distance(got, want), letters + len(want), b + distance(cut(got), cut(want)), words + len(cut(want))
    return 100 * a / letters, 100 * b / words


@jax.jit
def ask(w, px, width):
    return say(w, px, width, jax.random.key(1)).argmax(-1)


def main():
    args = sys.argv[1:]
    state = args.pop(args.index("--from") + 1) if "--from" in args else None
    args = [a for a in args if a != "--from"]
    start, out, steps, rate, val, train = args[0], args[1], int(args[2]), float(args[3]), args[4], args[5:]
    w = {k: jnp.asarray(v) for k, v in network.read(start).items()}
    held = load([val])
    space = int(np.load(val)["space"])
    print("before: %.2f %% of the letters, %.2f %% of the words wrong" % wrong(w, held, space), flush=True)
    if steps == 0:
        return
    data = load(train)
    print({k: len(v[0]) for k, v in data.items()}, flush=True)
    plan = optax.warmup_cosine_decay_schedule(rate / 10, rate, min(300, steps // 10), steps, rate / 50)
    opt = optax.chain(optax.clip_by_global_norm(1.0), optax.adamw(plan, b2=0.99, weight_decay=1e-4))
    moves, slow, first = opt.init(w), w, 0
    if state:
        w, slow, moves, first = pickle.load(open(state, "rb"))

    @jax.jit
    def step(w, moves, slow, batch, key):
        c, g = jax.value_and_grad(cost)(w, batch, key)
        change, moves = opt.update(g, moves, w)
        w = optax.apply_updates(w, change)
        return w, moves, jax.tree.map(lambda a, b: a * .998 + b * .002, slow, w), c

    r = np.random.default_rng(first + 1)
    order, clock, seen = [], time.time(), []
    for i in range(first, steps):
        if not order:
            for k, v in data.items():
                ids = r.permutation(len(v[0]))
                size = BATCH if k <= 768 else BATCH // 2
                order += [(k, ids[j:j + size]) for j in range(0, len(ids) - size + 1, size)]
            r.shuffle(order)
        k, ids = order.pop()
        w, moves, slow, c = step(w, moves, slow, tuple(x[ids] for x in data[k]), jax.random.key(i))
        seen.append(float(c))
        if (i + 1) % 100 == 0:
            print(i + 1, "cost %.3f" % np.mean(seen), "%.0f s" % (time.time() - clock), flush=True)
            seen = []
        if (i + 1) % 500 == 0 or i + 1 == steps:
            print(i + 1, "letters %.2f %%, words %.2f %% wrong" % wrong(slow, held, space), flush=True)
            network.write(start, out, {k: np.asarray(v) for k, v in slow.items()})
            pickle.dump((w, slow, moves, i + 1), open(out + ".pickle", "wb"))


if __name__ == "__main__":
    main()
