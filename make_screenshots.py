"""Render the radar dashboard's three screenshots with PIL.

The shots mirror what the shipped dashboard renders from the same board.json:
the ranked board, one protocol's detail (model equation + farm plan), and a
category-filtered board. Colours match dashboard/app.css (dark slate + teal).
Run after main.ts:  python3 make_screenshots.py out screenshots
"""
import json
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
DEST = sys.argv[2] if len(sys.argv) > 2 else "screenshots"

W, H = 1440, 1024
BG = (13, 17, 23)
PANEL = (22, 27, 34)
LINE = (48, 54, 61)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
TEAL = (45, 212, 191)
GREEN = (63, 185, 80)
RED = (248, 81, 73)

F_TITLE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
F_H2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
F_BODY = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
F_SMALL = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
F_MONO = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 18)
F_MONO_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 18)


def usd(v):
    if v >= 1e9:
        return f"${v / 1e9:.2f}B"
    if v >= 1e6:
        return f"${v / 1e6:.1f}M"
    if v >= 1e3:
        return f"${v / 1e3:.0f}K"
    return f"${v:.0f}"


def pct(v):
    if v is None:
        return "—"
    return f"{v:+.1f}%"


def header(d, subtitle):
    d.text((48, 36), "Token Radar", font=F_TITLE, fill=TEXT)
    d.text((48, 84), subtitle, font=F_SMALL, fill=MUTED)
    d.line([(48, 122), (W - 48, 122)], fill=LINE, width=2)


def table(d, rows, y0, limit):
    cols = [(48, "#"), (110, "Protocol"), (470, "Category"), (760, "TVL"), (920, "7d"), (1030, "x cat"), (1140, "Implied value")]
    for x, label in cols:
        d.text((x, y0), label, font=F_SMALL, fill=MUTED)
    d.line([(48, y0 + 30), (W - 48, y0 + 30)], fill=LINE, width=2)
    y = y0 + 46
    for r in rows[:limit]:
        d.text((48, y), str(r["rank"]), font=F_MONO, fill=MUTED)
        name = r["name"][:26]
        d.text((110, y), name, font=F_BODY, fill=TEXT)
        d.text((470, y), (r["category"] or "Other")[:22], font=F_SMALL, fill=MUTED)
        d.text((760, y), usd(r["tvl_usd"]), font=F_MONO, fill=TEXT)
        d.text((920, y), pct(r["change_7d"]), font=F_MONO, fill=GREEN if (r["change_7d"] or 0) >= 0 else RED)
        d.text((1030, y), f"{r['model']['base_multiple']:.2f}", font=F_MONO, fill=TEAL)
        d.text((1140, y), usd(r["implied_value_usd"]), font=F_MONO_B, fill=TEXT)
        y += 40
        d.line([(48, y - 8), (W - 48, y - 8)], fill=(30, 36, 44), width=1)
    return y


def main():
    board = json.load(open(f"{OUT}/board.json"))["rows"]
    import os
    os.makedirs(DEST, exist_ok=True)

    # 1 — the board
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    header(d, "radar-2 model · 226 pre-token protocols ranked by implied value · snapshot 2026-11-14")
    table(d, board, 150, 20)
    img.save(f"{DEST}/1-board.png", optimize=True)

    # 2 — detail of the top row
    top = board[0]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    header(d, f"Rank 1 of 226 · {top['category']} on {', '.join(top['chains'][:3])}")
    d.text((48, 150), top["name"], font=F_TITLE, fill=TEXT)
    y = 230
    d.text((48, y), "Implied value", font=F_H2, fill=TEAL)
    y += 48
    eq = [
        ("TVL", usd(top["tvl_usd"])),
        ("Category multiple (Risk Curators, calibrated)", f"{top['model']['base_multiple']}x"),
        ("Seven-day growth", pct(top["change_7d"])),
        ("Growth multiplier", str(top["model"]["growth_multiplier"])),
        ("Maturity multiplier", str(top["model"]["maturity_multiplier"])),
        ("Implied value", usd(top["implied_value_usd"])),
    ]
    for label, val in eq:
        d.text((48, y), label, font=F_BODY, fill=MUTED)
        d.text((900, y), val, font=F_MONO_B, fill=TEXT)
        y += 40
    y += 24
    d.text((48, y), "Farm plan", font=F_H2, fill=TEAL)
    y += 48
    for i, step in enumerate(top["farm_steps"], 1):
        text = f"{i}. {step}"
        # crude wrap at 96 chars
        while len(text) > 96:
            cut = text.rfind(" ", 0, 96)
            d.text((48, y), text[:cut], font=F_SMALL, fill=TEXT)
            y += 26
            text = "    " + text[cut + 1:]
        d.text((48, y), text, font=F_SMALL, fill=TEXT)
        y += 34
    img.save(f"{DEST}/2-detail.png", optimize=True)

    # 3 — filtered view: Liquid Staking, the category the market discounts most
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    header(d, "Filter: category = Liquid Staking · multiple 0.05x (live median 0.04x, 9 samples)")
    filtered = [r for r in board if r["category"] == "Liquid Staking"]
    for i, r in enumerate(filtered):
        r = dict(r)
        r["rank"] = i + 1
        filtered[i] = r
    table(d, filtered, 150, 20)
    img.save(f"{DEST}/3-filtered.png", optimize=True)
    print("wrote 3 screenshots")


if __name__ == "__main__":
    main()
