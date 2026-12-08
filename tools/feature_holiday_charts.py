"""Charts for the Weekend Feature "Home for the Holidays" (data/features/home-for-the-holidays.html).

    python3 tools/feature_holiday_charts.py

Each chart is an inline SVG written between <!-- chart:NAME --> and <!-- /chart:NAME --> in the
article, with a <title> on every mark (the hover tooltip) and a table of the same numbers under it.
Run it again after changing any number below; it rewrites only what sits between the markers.

Sources for the numbers are listed in the article's sources:
  sunset      NOAA solar-position equations, computed here (checked against the US Naval
              Observatory: Central Park 16:28 and Red Hook 16:24 on 2026-12-08)
  searches    Google Trends, worldwide, "porsche christmas tree", monthly, 2012-01 to 2026-12-08
  production  Porsche Newsroom, "One millionth 911" (2017), cars built per generation
  tipdip      Air & Fir research archive, porsche_4cat_simulation output (7 ft wet Nordmann fir)
  sway        Air & Fir research archive, porsche_tree_physics_v2 output (7 ft trees)
"""
import math
import re
from datetime import date, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLE = ROOT / "data/features/home-for-the-holidays.html"

INK, INK2, INK3, HAIR = "#161616", "#4a4741", "#6f6a60", "#cfc7b4"
PINE, RED, GRAY = "#244d41", "#b8322a", "#9c968a"
FONT = 'font-family="Libre Franklin, Helvetica Neue, Arial, sans-serif"'
W = 720


# ---------------------------------------------------------------- sunset (NOAA equations)
def sunset_minutes(d, lat, lon, tz=-5):
    """Local standard time of sunset, in minutes after midnight (NOAA spreadsheet method)."""
    jd = d.toordinal() + 1721424.5 + 0.5 - tz / 24  # Julian day at local noon
    t = (jd - 2451545) / 36525
    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (math.sin(math.radians(m)) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + math.sin(math.radians(2 * m)) * (0.019993 - 0.000101 * t) + math.sin(math.radians(3 * m)) * 0.000289)
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(omega))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(app_long))))
    y = math.tan(math.radians(eps / 2)) ** 2
    eqt = 4 * math.degrees(y * math.sin(2 * math.radians(l0)) - 2 * e * math.sin(math.radians(m))
                           + 4 * e * y * math.sin(math.radians(m)) * math.cos(2 * math.radians(l0))
                           - 0.5 * y * y * math.sin(4 * math.radians(l0)) - 1.25 * e * e * math.sin(2 * math.radians(m)))
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(math.radians(lat)) * math.cos(math.radians(decl)))
                                - math.tan(math.radians(lat)) * math.tan(math.radians(decl))))
    noon = 720 - 4 * lon - eqt + tz * 60
    return noon + 4 * ha


def hhmm(minutes):
    m = int(round(minutes))
    return f"{m // 60 - 12}:{m % 60:02d} p.m."


def svg(h, body, label):
    return (f'<svg class="chart-svg" viewBox="0 0 {W} {h}" role="img" aria-label="{escape(label)}" {FONT}>\n'
            f'{body}\n</svg>')


def text(x, y, s, size=12, anchor="start", fill=INK2, weight=500, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
            f'font-weight="{weight}"{extra}>{escape(s)}</text>')


def table(caption, head, rows):
    th = "".join(f"<th scope=\"col\">{escape(h)}</th>" for h in head)
    tr = "\n".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return (f'<details class="chart-data"><summary>{escape(caption)}</summary>\n'
            f'<table><thead><tr>{th}</tr></thead><tbody>\n{tr}\n</tbody></table></details>')


# ---------------------------------------------------------------- chart 1: the light you have
def chart_sunset():
    days = [date(2026, 12, d) for d in range(1, 32)]
    cp = [sunset_minutes(d, 40.7794, -73.9692) for d in days]   # Belvedere Castle, Central Park
    rh = [sunset_minutes(d, 42.0187, -73.8754) for d in days]   # Red Hook, NY
    L, R, T, B = 64, 120, 30, 46
    h = 300
    lo, hi = 16 * 60 + 16, 16 * 60 + 36
    X = lambda i: L + (W - L - R) * i / 30
    Y = lambda v: T + (h - T - B) * (hi - v) / (hi - lo)
    out = []
    for m in range(lo, hi + 1, 4):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(m):.1f}" y2="{Y(m):.1f}" stroke="{HAIR}" stroke-width="1"/>')
        out.append(text(L - 8, Y(m) + 4, f"{m // 60 - 12}:{m % 60:02d}", 11, "end", INK3))
    for i, d in enumerate(days):
        if d.day in (1, 8, 15, 21, 25, 31):
            out.append(text(X(i), h - B + 18, f"Dec. {d.day}", 11, "middle", INK3))
    # the game's deadline
    dl = 16 * 60 + 20
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(dl):.1f}" y2="{Y(dl):.1f}" stroke="{RED}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(text(W - R + 6, Y(dl) + 4, "Air & Fir’s", 11, "start", RED, 700))
    out.append(text(W - R + 6, Y(dl) + 18, "4:20 deadline", 11, "start", RED, 700))
    for series, colour, name in ((cp, PINE, "Central Park"), (rh, INK3, "Red Hook")):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(series))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round"/>')
        out.append(text(W - R + 6, Y(series[-1]) + 4, name, 11.5, "start", INK, 700))
        for i, v in enumerate(series):
            out.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="7" fill="transparent"><title>{name}, Dec. {i + 1}: sunset {hhmm(v)}</title></circle>')
    i0 = min(range(31), key=lambda i: cp[i])
    out.append(f'<circle cx="{X(i0):.1f}" cy="{Y(cp[i0]):.1f}" r="4.5" fill="{PINE}" stroke="#fff" stroke-width="2"/>')
    out.append(text(X(i0), Y(cp[i0]) + 22, f"Earliest sunset, {hhmm(cp[i0])}", 11.5, "middle", INK, 700))
    body = "\n".join(out)
    rows = [(f"Dec. {d.day}", hhmm(a), hhmm(b)) for d, a, b in zip(days, cp, rh)]
    return (svg(h, body, "Line chart of sunset times in December 2026. Central Park’s sunset bottoms out near 4:28 p.m. around Dec. 7 and 8, Red Hook’s about four minutes earlier; both stay above Air & Fir’s 4:20 deadline.")
            + "\n" + table("Sunset times, December 2026 (Eastern Standard Time)", ["Day", "Central Park", "Red Hook"], rows))


# ---------------------------------------------------------------- chart 2: searches
SEARCHES = [(2012, 11), (2013, 18), (2014, 11), (2015, 20), (2016, 19), (2017, 21), (2018, 16), (2019, 24),
            (2020, 23), (2021, 23), (2022, 21), (2023, 46), (2024, 44), (2025, 100), (2026, 44)]


def chart_searches():
    L, R, T, B, h = 44, 16, 24, 40, 280
    n = len(SEARCHES)
    slot = (W - L - R) / n
    bw = slot - 10
    Y = lambda v: T + (h - T - B) * (100 - v) / 100
    out = ['<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<rect width="6" height="6" fill="#fff"/><line x1="0" y1="0" x2="0" y2="6" stroke="{PINE}" stroke-width="2.4"/></pattern></defs>']
    for v in (0, 25, 50, 75, 100):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{HAIR if v else INK}" stroke-width="1"/>')
        out.append(text(L - 8, Y(v) + 4, str(v), 11, "end", INK3))
    for i, (yr, v) in enumerate(SEARCHES):
        x = L + i * slot + 5
        partial = yr == 2026
        fill = "url(#hatch)" if partial else (RED if v == 100 else PINE)
        tip = f"December {yr}: {v}" + (" (through Dec. 8)" if partial else "")
        out.append(f'<path d="M{x:.1f},{Y(0):.1f} V{Y(v) + 4:.1f} q0,-4 4,-4 h{bw - 8:.1f} q4,0 4,4 V{Y(0):.1f} Z" fill="{fill}"'
                   f'{" stroke=\"" + PINE + "\" stroke-width=\"1.2\"" if partial else ""}><title>{tip}</title></path>')
        out.append(text(x + bw / 2, h - B + 16, f"’{yr % 100:02d}", 11, "middle", INK3))
    out.append(text(L + 13 * slot + 5 + bw / 2, Y(100) - 6, "100", 11.5, "middle", INK, 700))
    out.append(text(L + 11 * slot + 5 + bw / 2, Y(46) - 6, "46", 11.5, "middle", INK, 700))
    out.append(text(L + 14 * slot + 5 + bw / 2, Y(44) - 6, "so far", 10.5, "middle", INK3, 600))
    body = "\n".join(out)
    rows = [(f"December {y}" + (" (through Dec. 8)" if y == 2026 else ""), v) for y, v in SEARCHES]
    return (svg(h, body, "Column chart of worldwide Google searches for “porsche christmas tree” each December, 2012 to 2026, indexed so the peak is 100. Interest idles near 20 until 2022, jumps to 46 in 2023, and peaks at 100 in December 2025.")
            + "\n" + table("Search interest each December (peak month = 100)", ["Month", "Index"], rows))


# ---------------------------------------------------------------- chart 3: production
PRODUCTION = [("Original 911", "1963–73", 81100, True), ("G-series", "1973–89", 198414, True),
              ("964", "1988–94", 74008, True), ("993", "1993–98", 67535, True),
              ("996", "1997–2005", 179163, False), ("997", "2004–12", 215092, False)]


def chart_production():
    L, R, T, B, h = 112, 70, 14, 14, 26 * 6 + 28 + 40
    rowh = 26
    mx = 220000
    X = lambda v: L + (W - L - R) * v / mx
    out = []
    # legend
    out.append(f'<rect x="{L}" y="{T}" width="12" height="12" rx="2" fill="{RED}"/>')
    out.append(text(L + 18, T + 10, "Air-cooled", 11.5, "start", INK, 600))
    out.append(f'<rect x="{L + 110}" y="{T}" width="12" height="12" rx="2" fill="{GRAY}"/>')
    out.append(text(L + 128, T + 10, "Water-cooled", 11.5, "start", INK, 600))
    y0 = T + 30
    for i, (name, yrs, n, air) in enumerate(PRODUCTION):
        y = y0 + i * rowh
        out.append(text(L - 10, y + 12, name, 12, "end", INK, 700))
        out.append(text(L - 10, y + 23, yrs, 10, "end", INK3))
        w = X(n) - L
        out.append(f'<path d="M{L},{y} h{w - 4:.1f} q4,0 4,4 v10 q0,4 -4,4 h{-(w - 4):.1f} Z" fill="{RED if air else GRAY}">'
                   f'<title>{name} ({yrs}): {n:,} built</title></path>')
        out.append(text(X(n) + 6, y + 13, f"{n:,}", 11.5, "start", INK2, 600))
    out.append(f'<line x1="{L}" x2="{L}" y1="{y0 - 4}" y2="{y0 + 6 * rowh - 6}" stroke="{INK}" stroke-width="1"/>')
    body = "\n".join(out)
    rows = [(n, y, f"{c:,}", "Air-cooled" if a else "Water-cooled") for n, y, c, a in PRODUCTION]
    return (svg(h, body, "Bar chart of Porsche 911s built per generation: original 81,100; G-series 198,414; 964 74,008; 993 67,535; 996 179,163; 997 215,092. The first four are air-cooled.")
            + "\n" + table("Porsche 911s built, by generation", ["Generation", "Years", "Built", "Engine"], rows))


# ---------------------------------------------------------------- chart 4: how far the tip dips
TIPDIP = [("Classic", "G-series Carrera 3.2", 5.7, 32), ("Modern", "992 Carrera S", 14.3, 24),
          ("Sports", "991.2 GT3", 17.8, 10), ("Safari", "992 Dakar", 1.3, 34)]


def chart_tipdip():
    L, R, T, h = 150, 60, 34, 4 * 44 + 80
    rowh = 44
    mx = 36
    X = lambda v: L + (W - L - R) * v / mx
    out = []
    for v in range(0, 37, 6):
        out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T - 6}" y2="{T + 4 * rowh}" stroke="{HAIR if v else INK}" stroke-width="1"/>')
        out.append(text(X(v), T + 4 * rowh + 16, f"{v} cm", 11, "middle", INK3))
    out.append(f'<rect x="{L}" y="{T - 26}" width="12" height="12" rx="2" fill="{PINE}"/>')
    out.append(text(L + 18, T - 16, "Tip dips over a 2 g-class bump", 11.5, "start", INK, 600))
    out.append(f'<line x1="{L + 232}" x2="{L + 232}" y1="{T - 28}" y2="{T - 12}" stroke="{RED}" stroke-width="2.5"/>')
    out.append(text(L + 240, T - 16, "Room before the tip meets wing or glass", 11.5, "start", INK, 600))
    for i, (cat, car, dip, clear) in enumerate(TIPDIP):
        y = T + i * rowh + 10
        out.append(text(L - 10, y + 10, cat, 12.5, "end", INK, 700))
        out.append(text(L - 10, y + 23, car, 10, "end", INK3))
        w = max(X(dip) - L, 5)
        out.append(f'<path d="M{L},{y} h{w - 4:.1f} q4,0 4,4 v8 q0,4 -4,4 h{-(w - 4):.1f} Z" fill="{PINE}">'
                   f'<title>{cat} ({car}): tip dips {dip} cm; {clear} cm of clearance</title></path>')
        out.append(f'<line x1="{X(clear):.1f}" x2="{X(clear):.1f}" y1="{y - 6}" y2="{y + 22}" stroke="{RED}" stroke-width="2.5">'
                   f'<title>{cat}: {clear} cm of clearance</title></line>')
        lab = f"{dip} cm" + ("  strikes the wing" if dip > clear else "")
        out.append(text(max(X(dip), X(clear) if dip > clear else 0) + 8, y + 12, lab, 11.5, "start", RED if dip > clear else INK2, 700 if dip > clear else 600))
    body = "\n".join(out)
    rows = [(c, car, f"{d} cm", f"{cl} cm", "Strikes" if d > cl else "Clear") for c, car, d, cl in TIPDIP]
    return (svg(h, body, "Bar chart of how far the tip of a seven-foot wet Nordmann fir dips over a hard bump on four cars: Classic 5.7 cm, Modern 14.3 cm, Sports 17.8 cm, Safari 1.3 cm. Only the Sports car’s dip passes its 10 cm of clearance.")
            + "\n" + table("Seven-foot wet Nordmann fir (32.4 kg), model estimates", ["Car", "Model", "Tip dip", "Clearance", "Result"], rows))


# ---------------------------------------------------------------- chart 5: each fir sways at its own pitch
SWAY = [("Douglas fir", 4.5, 8.8), ("Noble fir", 4.6, 8.4), ("Nordmann fir", 3.8, 12.3),
        ("Fraser fir", 3.7, 13.2), ("Norway spruce", 3.3, 16.1), ("Scots pine", 4.2, 10.2)]


def chart_sway():
    L, R, T, B, h = 60, 30, 20, 48, 300
    x0, x1, y0, y1 = 3.0, 5.0, 6, 18
    X = lambda v: L + (W - L - R) * (v - x0) / (x1 - x0)
    Y = lambda v: T + (h - T - B) * (y1 - v) / (y1 - y0)
    out = []
    for v in (6, 9, 12, 15, 18):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{HAIR}" stroke-width="1"/>')
        out.append(text(L - 8, Y(v) + 4, f"{v} cm", 11, "end", INK3))
    for v in (3.0, 3.5, 4.0, 4.5, 5.0):
        out.append(text(X(v), h - B + 18, f"{v:.1f} Hz", 11, "middle", INK3))
    out.append(text((L + W - R) / 2, h - 8, "Natural sway frequency (higher = stiffer, quicker bounce)", 11.5, "middle", INK2, 600))
    out.append(text(L, T - 6, "Tip dip over a 2 g bump", 11.5, "start", INK2, 600))
    nudge = {"Douglas fir": (-10, 18, "end"), "Noble fir": (10, 4, "start"), "Nordmann fir": (10, 4, "start"),
             "Fraser fir": (-10, -8, "end"), "Norway spruce": (10, 4, "start"), "Scots pine": (10, 4, "start")}
    for name, f, dip in SWAY:
        dx, dy, a = nudge[name]
        hot = name == "Fraser fir"
        out.append(f'<circle cx="{X(f):.1f}" cy="{Y(dip):.1f}" r="6" fill="{RED if hot else PINE}" stroke="#fff" stroke-width="2">'
                   f'<title>{name}, 7 ft: {f} Hz, tip dips {dip} cm</title></circle>')
        out.append(text(X(f) + dx, Y(dip) + dy, name, 12, a, INK, 700))
    body = "\n".join(out)
    rows = [(n, f"{f} Hz", f"{d} cm") for n, f, d in SWAY]
    return (svg(h, body, "Scatter plot of six seven-foot Christmas trees: the lower a tree’s natural sway frequency, the farther its tip dips over a bump. Norway spruce sways slowest and dips 16.1 cm; Douglas and noble fir are stiffest at about 8.5 cm.")
            + "\n" + table("Seven-foot trees, model estimates", ["Tree", "Natural frequency", "Tip dip, 2 g bump"], rows))


CHARTS = {"sunset": chart_sunset, "searches": chart_searches, "production": chart_production,
          "tipdip": chart_tipdip, "sway": chart_sway}


def main():
    s = ARTICLE.read_text()
    for name, fn in CHARTS.items():
        pat = re.compile(rf"(<!-- chart:{name} -->).*?(<!-- /chart:{name} -->)", re.S)
        if not pat.search(s):
            raise SystemExit(f"no <!-- chart:{name} --> markers in {ARTICLE}")
        s = pat.sub(lambda m: m.group(1) + "\n" + fn() + "\n" + m.group(2), s)
    ARTICLE.write_text(s)
    print("charts written into", ARTICLE.relative_to(ROOT))


if __name__ == "__main__":
    main()
