#!/usr/bin/env python3
"""Render logic-analyzer style timing diagrams (PNG) from sim/directed.vcd.

One figure per directed test scenario, windows taken from sim/test_marks.txt.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIOD_PS = 1_000_000        # 1000 ns clock in the functional run

INK = "#257de0"              # single trace hue (rows carry identity)
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"

SEG = {0b0111111: 0, 0b0000110: 1, 0b1011011: 2, 0b1001111: 3, 0b1100110: 4,
       0b1101101: 5, 0b1111100: 6, 0b0000111: 7, 0b1111111: 8, 0b1100111: 9}


def parse_vcd(path):
    ids, scope, vals, t = {}, [], {}, 0
    with open(path) as f:
        header = True
        for line in f:
            tok = line.split()
            if not tok:
                continue
            if header:
                if tok[0] == "$scope":
                    scope.append(tok[2])
                elif tok[0] == "$upscope":
                    scope.pop()
                elif tok[0] == "$var" and scope == ["tb_system"]:
                    name = tok[4]
                    ids.setdefault(tok[3], []).append(name)
                    vals[name] = []
                elif tok[0] == "$enddefinitions":
                    header = False
                continue
            c = tok[0]
            if c[0] == "#":
                t = int(c[1:])
            elif c[0] in "01xz" and len(tok) == 1:
                for n in ids.get(c[1:], []):
                    vals[n].append((t, c[0]))
            elif c[0] == "b":
                for n in ids.get(tok[1], []):
                    vals[n].append((t, c[1:]))
    return vals


def value_at(series, t):
    v = None
    for tt, vv in series:
        if tt > t:
            break
        v = vv
    return v


def sample(vals, names, t0, t1, step):
    """sample several 1-bit signals -> list of (t, tuple)"""
    out = []
    t = t0
    while t <= t1:
        out.append((t, tuple(value_at(vals[n], t) for n in names)))
        t += step
    return out


def bit(v):
    return 1 if v == "1" else 0


def build_rows(vals, t0, t1):
    step = PERIOD_PS // 4
    ts = list(range(t0, t1 + 1, step))

    def b(name):
        return [(t, bit(value_at(vals[name], t))) for t in ts]

    def bus(fn, names):
        return [(t, fn(*[bit(value_at(vals[n], t)) for n in names])) for t in ts]

    coin = bus(lambda a, b_, c: ("5" if a else "") + ("10" if b_ else "") + ("20" if c else "") or "-",
               ["K5", "K10", "K20"])
    sel = bus(lambda s1, s0: ["none", "Water", "Juice", "Biscuit"][s1 * 2 + s0], ["SEL1", "SEL0"])
    credit = bus(lambda c3, c2, c1, c0: str(5 * (c3 * 8 + c2 * 4 + c1 * 2 + c0)), ["C3", "C2", "C1", "C0"])
    state = bus(lambda v, d: "VEND" if v else ("DONE" if d else "IDLE"), ["V", "D"])

    def stock(prefix):
        return bus(lambda q3, q2, q1, q0: str(15 - (q3 * 8 + q2 * 4 + q1 * 2 + q0)),
                   [f"{prefix}3", f"{prefix}2", f"{prefix}1", f"{prefix}0"])

    def disp(t):
        tens = sum(bit(value_at(vals[f"T_{s}"], t)) << i for i, s in enumerate("abcdefg"))
        ones = sum(bit(value_at(vals[f"O_{s}"], t)) << i for i, s in enumerate("abcdefg"))
        return f"{SEG.get(tens, '?')}{SEG.get(ones, '?')}"

    display = [(t, disp(t)) for t in ts]
    rows = [
        ("INSERT btn", "d", b("BTN_INS")), ("BUY btn", "d", b("BTN_BUY")), ("CANCEL btn", "d", b("BTN_CAN")),
        ("coin switch", "b", coin), ("selection", "b", sel),
        ("ACCEPT", "d", b("ACCEPT")), ("GO", "d", b("GO")), ("CLR", "d", b("CLR")),
        ("FSM state", "b", state), ("credit reg", "b", credit), ("7-seg display", "b", display),
        ("READY", "d", b("READY")), ("INSUFFICIENT", "d", b("LT")), ("OUT OF STOCK", "d", b("EMPTY")),
        ("DISPENSE", "d", b("V")), ("CHANGE DUE", "d", b("CHANGE")),
        ("stock W/J/B", "b", [(t, f"{w}/{j}/{bb}") for (t, w), (_, j), (_, bb)
                              in zip(stock("QW"), stock("QJ"), stock("QB"))]),
    ]
    return rows


def draw(rows, t0, t1, title, path):
    n = len(rows)
    fig, ax = plt.subplots(figsize=(13, 0.42 * n + 1.1), dpi=200)
    cyc = lambda t: (t - t0) / PERIOD_PS  # noqa: E731
    width = cyc(t1)
    for k in range(int(width) + 1):
        ax.axvline(k, color=GRID, lw=0.6, zorder=0)
    for i, (label, kind, data) in enumerate(rows):
        y = n - 1 - i
        ax.text(-0.6, y + 0.35, label, ha="right", va="center", fontsize=8.5, color=TEXT2)
        if kind == "d":
            xs, ys = [], []
            for t, v in data:
                xs.append(cyc(t)); ys.append(y + 0.1 + 0.55 * v)
            ax.step(xs, ys, where="post", color=INK, lw=1.4, zorder=3)
            ax.fill_between(xs, y + 0.1, ys, step="post", color=INK, alpha=0.12, lw=0, zorder=2)
        else:
            segs = []
            start, cur = data[0]
            for t, v in data[1:]:
                if v != cur:
                    segs.append((start, t, cur)); start, cur = t, v
            segs.append((start, data[-1][0], cur))
            for s, e, v in segs:
                xs, xe = cyc(s), cyc(e)
                d = min(0.12, (xe - xs) / 3)
                poly = Polygon([(xs, y + 0.375), (xs + d, y + 0.65), (xe - d, y + 0.65), (xe, y + 0.375),
                                (xe - d, y + 0.1), (xs + d, y + 0.1)], closed=True,
                               facecolor="#f4f8fd", edgecolor=INK, lw=1.0, zorder=2)
                ax.add_patch(poly)
                need = 0.35 * len(str(v)) + 0.2
                if xe - xs > need or (xe - xs >= 0.9 and len(str(v)) <= 4):
                    fs = 7.5 if xe - xs > need else 5.5
                    ax.text((xs + xe) / 2, y + 0.375, str(v), ha="center", va="center",
                            fontsize=fs, color=TEXT, zorder=4)
    ax.set_xlim(-0.2, width + 0.2)
    ax.set_ylim(-0.3, n)
    ax.set_yticks([])
    ax.set_xlabel("clock cycles", fontsize=8.5, color=TEXT2)
    ax.tick_params(axis="x", labelsize=7.5, colors=TEXT2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_title(title, loc="left", fontsize=11, color=TEXT, pad=10)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main():
    vals = parse_vcd(os.path.join(ROOT, "sim", "directed.vcd"))
    marks = [l.strip().split("|") for l in open(os.path.join(ROOT, "sim", "test_marks.txt")) if l.strip()]
    os.makedirs(os.path.join(ROOT, "docs", "waves"), exist_ok=True)
    wanted = {"T02", "T03", "T04", "T05", "T06", "T07", "T08", "T11", "T13", "T15", "T16"}
    made = []
    for tid, name, ts, te, res in marks:
        if tid not in wanted:
            continue
        t0, t1 = int(float(ts) * 1000), int(float(te) * 1000)
        if t1 - t0 > 140 * PERIOD_PS:           # keep windows readable
            continue
        rows = build_rows(vals, t0, t1)
        path = os.path.join(ROOT, "docs", "waves", f"{tid}.png")
        draw(rows, t0, t1, f"{tid}  {name}   [{res}]", path)
        made.append(path)
    print("\n".join(made))


if __name__ == "__main__":
    sys.exit(main())
