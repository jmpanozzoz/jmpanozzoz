"""Draws the profile artwork in the visual language of juanpanozzo.dev.

GitHub strips CSS and web fonts from a README, so every piece is an SVG with its text
already outlined, in light and dark, for wide and narrow screens.

    pip install fonttools brotli uharfbuzz
    python scripts/build.py path/to/portfolio/node_modules/@fontsource-variable
"""
import io
import re
import sys
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONTS = Path(sys.argv[1])

THEMES = {
    "light": dict(bg="#E9E9E6", ink="#111111", text="#2A2A27", muted="#5C5C56", line="#C3C3BF", gold="#7A5E2A",
                  ink_blot="#6B5F4A", ink_core="#8F6F32"),
    "dark": dict(bg="#0F0F11", ink="#E9E9E6", text="#C6C6C1", muted="#8C8C86", line="#333335", gold="#D8BC86",
                 ink_blot="#6E5A34", ink_core="#D8BC86"),
}
ROLES = [("Backend", "Architect"), ("AI Systems", "Engineer"), ("HealthTech", "Founder"),
         ("AdTech", "Tech Lead"), ("Full-Stack", "Builder")]
PROJECTS = [
    ("esus", "Esus Health", "Clinical API built on HL7 FHIR, and MyClinic, the app that puts it to work in a practice.",
     "TypeScript · Bun · PostgreSQL", "esus-health.svg", "https://esus.health"),
    ("tachyon", "TachyonAPI", "Typed async Python framework, on Starlette and msgspec.",
     "Python · ASGI · on PyPI", "tachyon-api.svg", "https://github.com/jmpanozzoz/tachyon_api"),
    ("gitten", "Gitten", "Git assistant for the terminal: the few commands you use every day, from the keyboard.",
     "TypeScript · CLI", "gitten.svg", "https://github.com/jmpanozzoz/gitten"),
]
NOTES = [
    ("bun", "From 153 to 27 megs", "Performance · Bun", "bun-compile-api"),
    ("calendar", "One appointment, two screens", "Product · MyClinic", "myclinic-calendar"),
    ("asthma", "“Asthma” is not data", "Interoperability · FHIR", "clinical-terminology"),
]
LINKS = [("site", "juanpanozzo.dev", "https://juanpanozzo.dev/en/"), ("resume", "Résumé", "https://juanpanozzo.dev/en/cv/"),
         ("linkedin", "LinkedIn", "https://www.linkedin.com/in/juan-manuel-panozzo-zenere/")]


class Face:
    def __init__(self, family: str, weight: int):
        font = TTFont(FONTS / family / "files" / f"{family}-latin-wght-normal.woff2")
        font = instantiateVariableFont(font, {"wght": weight})
        font.flavor = None
        raw = io.BytesIO()
        font.save(raw)
        self.font = hb.Font(hb.Face(raw.getvalue()))
        self.upem = self.font.face.upem
        self.paths: dict[int, str] = {}

    def glyph(self, gid: int) -> str:
        if gid not in self.paths:
            self.paths[gid] = self.font.draw_glyph_to_svg_path(gid) if hasattr(self.font, "draw_glyph_to_svg_path") else pen(self.font, gid)
        return self.paths[gid]

    def shape(self, text: str, size: float, track: float = 0):
        """Glyph outlines with their x position, plus the total width."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"liga": False})
        k, x, out = size / self.upem, 0.0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            assert info.codepoint, f"missing glyph in {text!r}"
            out.append((self.glyph(info.codepoint), x + pos.x_offset * k))
            x += pos.x_advance * k + track * size
        return out, x - track * size, k


def pen(font, gid: int) -> str:
    cmds: list[str] = []
    f = hb.DrawFuncs()
    n = lambda *v: " ".join(f"{round(c)}" for c in v)
    f.set_move_to_func(lambda x, y, _: cmds.append(f"M{n(x, y)}"))
    f.set_line_to_func(lambda x, y, _: cmds.append(f"L{n(x, y)}"))
    f.set_quadratic_to_func(lambda a, b, x, y, _: cmds.append(f"Q{n(a, b, x, y)}"))
    f.set_cubic_to_func(lambda a, b, c, d, x, y, _: cmds.append(f"C{n(a, b, c, d, x, y)}"))
    f.set_close_path_func(lambda _: cmds.append("Z"))
    font.draw_glyph(gid, f)
    return "".join(cmds)


SANS, SANS_M, MONO = Face("instrument-sans", 400), Face("instrument-sans", 500), Face("jetbrains-mono", 400)


def text(face, s, x, y, size, fill, track=0.0, anchor="start"):
    glyphs, width, k = face.shape(s, size, track)
    x -= width if anchor == "end" else 0
    body = "".join(f'<path transform="translate({gx / k:.0f})" d="{d}"/>' for d, gx in glyphs if d)
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" fill="{fill}">{body}</g>'


def label(s, x, y, size, fill, anchor="start"):
    return text(MONO, s.upper(), x, y, size, fill, 0.08, anchor)


def display(s, x, y, size, fill, limit):
    s = s.upper()
    width = SANS.shape(s, size, -0.03)[1]
    return text(SANS, s, x, y, size * min(1, limit / width), fill, -0.03)


def wrap(s, size, limit):
    lines = [""]
    for word in s.split():
        trial = f"{lines[-1]} {word}".strip()
        if SANS.shape(trial, size)[1] > limit and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def paragraph(s, x, y, size, fill, limit):
    return "".join(text(SANS, line, x, y + i * size * 1.42, size, fill) for i, line in enumerate(wrap(s, size, limit)))


def arrow(x, y, size, stroke):
    return (f'<path d="M{x} {y}l{size} {-size}m{-size * .72:.1f} 0h{size * .72:.1f}v{size * .72:.1f}" fill="none" '
            f'stroke="{stroke}" stroke-width="{size / 9:.1f}"/>')


def svg(name, w, h, title, body, bg=None, style="", defs=""):
    panel = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="{bg["bg"]}" stroke="{bg["line"]}"/>' if bg else ""
    OUT.joinpath(f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{escape(title)}</title>{f'<style>{style}</style>' if style else ''}{f'<defs>{defs}</defs>' if defs else ''}"
        f"{panel}{body}</svg>\n")


SLOT, ROUNDS = 3, 3
CYCLE = SLOT * len(ROLES)
# Without motion support or preference, the first role simply stays. With it, the roles turn
# three times and settle back on the first, so nothing keeps moving next to the text.
MOTION = f"""
.c{{opacity:0}}.r0 .c{{opacity:1}}
@media (prefers-reduced-motion:no-preference){{
.c{{animation:turn {CYCLE}s calc(var(--r)*{SLOT}s + var(--i)*22ms) {ROUNDS} backwards}}
.r0 .c{{animation:turn {CYCLE}s calc(var(--i)*22ms) {ROUNDS} backwards,rest .7s calc({CYCLE * ROUNDS}s + var(--i)*22ms) cubic-bezier(.2,.7,.2,1) forwards}}
.b1{{animation:drift 15s ease-in-out {ROUNDS}}}.b2{{animation:drift 11s ease-in-out 4 reverse}}
}}
@keyframes turn{{0%{{opacity:0;transform:translateY(-300px);animation-timing-function:cubic-bezier(.2,.7,.2,1)}}
4%{{opacity:1;transform:none}}16.5%{{opacity:1;transform:none;animation-timing-function:cubic-bezier(.7,0,.2,1)}}
19.5%,100%{{opacity:0;transform:translateY(300px)}}}}
@keyframes rest{{from{{opacity:0;transform:translateY(-300px)}}to{{opacity:1;transform:none}}}}
@keyframes drift{{25%{{transform:translate(-190px,40px) scale(1.2)}}50%{{transform:translate(-60px,110px) scale(.85)}}75%{{transform:translate(150px,30px) scale(1.12)}}}}
"""


def hero(theme, t, narrow, still=False):
    w, h, pad = (600, 640, 32) if narrow else (1200, 600, 48)
    size = 84 if narrow else 164
    base = 280 if narrow else 262
    used, body = {}, ""
    for r, pair in enumerate(ROLES[:1] if still else ROLES):
        i, lines = 0, ""
        for row, word in enumerate(pair):
            glyphs, width, k = SANS.shape(word.upper(), size, -0.03)
            x0 = pad - size * .05 if row == 0 else w - pad - width
            for d, gx in glyphs:
                if d:
                    gid = used.setdefault(d, f"g{len(used)}")
                    lines += (f'<g transform="translate({x0 + gx:.1f} {base + row * size * .92:.1f}) scale({k:.5f} {-k:.5f})">'
                              f'<use href="#{gid}" class="c" style="--i:{i}"/></g>')
                i += 1
        body += f'<g class="r{r}" style="--r:{r}">{lines}</g>'
    stop = lambda o, c, a: f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>'
    defs = "".join(f'<path id="{g}" d="{d}"/>' for d, g in used.items())
    defs += (f'<radialGradient id="b1">{stop(0, t["ink_blot"], .62)}{stop(.45, t["ink_blot"], .3)}{stop(1, t["ink_blot"], 0)}</radialGradient>'
             f'<radialGradient id="b2">{stop(0, t["ink_core"], .5)}{stop(.5, t["ink_core"], .17)}{stop(1, t["ink_core"], 0)}</radialGradient>'
             f'<clipPath id="clip"><rect width="{w}" height="{h}" rx="14"/></clipPath>')
    cx, cy, rad = (w * .62, base - 10, w * .36) if narrow else (w * .56, base - 20, w * .24)
    blots = (f'<g clip-path="url(#clip)"><circle class="b1" cx="{cx:.0f}" cy="{cy:.0f}" r="{rad:.0f}" fill="url(#b1)"/>'
             f'<circle class="b2" cx="{cx - rad * .5:.0f}" cy="{cy + rad * .5:.0f}" r="{rad * .7:.0f}" fill="url(#b2)"/></g>')
    brand = 26 if narrow else 27
    top = text(SANS_M, "JUAN MANUEL", pad, pad + brand, brand, t["ink"], -.02) + text(SANS_M, "PANOZZO", pad, pad + brand * 2.08, brand, t["ink"], -.02)
    lab = 17 if narrow else 16
    role = "Tech Lead at GroovinAds and founder of Esus Health."
    if narrow:
        foot = paragraph(role, pad, h - 118, 25, t["ink"], w - pad * 2) + label("Concordia, Argentina · Remote", pad, h - 36, lab, t["muted"])
    else:
        top += label("juanpanozzo.dev", w - pad, pad + brand - 4, lab, t["gold"], "end")
        foot = text(SANS, role, pad, h - 78, 25, t["ink"]) + label("Concordia, Argentina · Remote, worldwide", pad, h - 46, lab, t["muted"])
    svg(f"hero{'-still' if still else ''}-{theme}{'-m' if narrow else ''}", w, h, "Juan Manuel Panozzo Zenere, Backend Architect",
        f'{blots}{top}<g fill="{t["ink"]}">{body}</g>{foot}', t, "" if still else MOTION, defs)


def art(file, theme, uid):
    raw = (ROOT / "scripts/art" / file).read_text()
    inner = re.search(r"<svg[^>]*>(.*)</svg>", raw, re.S)[1]
    schemes = re.findall(r"svg\s*\{([^}]*)\}", inner)
    if schemes:  # the plate follows the requested theme, not the media query
        for key, value in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", schemes[-1 if theme == "dark" else 0]):
            inner = inner.replace(f"var({key})", value)
        inner = re.sub(r"<style>.*?</style>", "", inner, flags=re.S)
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    inner = re.sub(r'id="([\w-]+)"', rf'id="{uid}-\1"', inner)
    inner = re.sub(r"url\(#([\w-]+)\)", rf"url(#{uid}-\1)", inner)
    return re.sub(r">\s+<", "><", inner.strip())


def project(theme, t, narrow, i, item):
    key, name, desc, stack, file, _ = item
    num = f"0{i + 1}"
    w = 600 if narrow else 1200
    pw = 536 if narrow else 416
    ph = pw * .625
    h = 640 if narrow else 324
    px, py = (32, 32) if narrow else (w - pw - 32, 32)
    plate = (f'<clipPath id="p"><rect x="{px}" y="{py}" width="{pw}" height="{ph:.0f}" rx="8"/></clipPath><g clip-path="url(#p)">'
             f'<svg x="{px}" y="{py}" width="{pw}" height="{ph:.0f}" viewBox="0 0 800 500">{art(file, theme, key)}</svg></g>')
    if narrow:
        body = (label(num, 32, 420, 18, t["gold"]) + display(name, 72, 426, 46, t["ink"], 440) + arrow(544, 422, 22, t["ink"])
                + paragraph(desc, 32, 474, 25, t["text"], 536) + label(stack, 32, 608, 17, t["muted"]))
    else:
        body = (label(num, 48, 74, 16, t["gold"]) + display(name, 45, 148, 64, t["ink"], 600) + paragraph(desc, 48, 194, 24, t["text"], 600)
                + label(stack, 48, 284, 16, t["muted"]) + arrow(676, 70, 20, t["ink"]))
    svg(f"project-{key}-{theme}{'-m' if narrow else ''}", w, h, name, plate + body, t)


def note(theme, t, narrow, item):
    key, name, topic, _ = item
    if narrow:
        w, h = 600, 138
        body = display(name, 30, 68, 40, t["ink"], 490) + label(topic, 32, 108, 17, t["muted"]) + arrow(546, 62, 20, t["ink"])
    else:
        w, h = 1200, 116
        body = display(name, 45, 75, 50, t["ink"], 760) + label(topic, 1100, 68, 16, t["muted"], "end") + arrow(1132, 69, 18, t["ink"])
    svg(f"note-{key}-{theme}{'-m' if narrow else ''}", w, h, name, body, t)


def eyebrow(theme, t, narrow, key, s):
    # Transparent on purpose: mid tones that read on both GitHub backgrounds.
    size = 20 if narrow else 17
    color = "#6E6E68" if theme == "light" else "#9A9A94"
    w = 600 if narrow else 1200
    svg(f"label-{key}-{theme}{'-m' if narrow else ''}", w, 40, s, f'<path d="M0 22h34" stroke="{color}"/>' + label(s, 50, 22 + size * .36, size, color))


def pill(theme, t, key, s):
    width = MONO.shape(s.upper(), 13, .08)[1]
    w = round(width + 62)
    svg(f"link-{key}-{theme}", w, 44, s,
        f'<rect x=".5" y=".5" width="{w - 1}" height="43" rx="21.5" fill="{t["bg"]}" stroke="{t["muted"]}"/>'
        + label(s, 20, 26.7, 13, t["ink"]) + arrow(w - 31, 26.5, 9, t["ink"]))


def picture(name, alt, href=None, narrow=True, attrs='width="100%"', still=False):
    src = lambda variant: f"./assets/{name}-{variant}.svg"
    sources = []
    if still:  # browsers do not reliably pass the motion preference into an SVG image
        fixed = lambda variant: f"./assets/{name}-still-{variant}.svg"
        calm, dark, small = "(prefers-reduced-motion: reduce)", "(prefers-color-scheme: dark)", "(max-width: 600px)"
        sources += [(f"{calm} and {small} and {dark}", fixed("dark-m")), (f"{calm} and {small}", fixed("light-m")),
                    (f"{calm} and {dark}", fixed("dark")), (calm, fixed("light"))]
    if narrow:
        sources += [("(max-width: 600px) and (prefers-color-scheme: dark)", src("dark-m")), ("(max-width: 600px)", src("light-m"))]
    sources += [("(prefers-color-scheme: dark)", src("dark"))]
    body = "".join(f'<source media="{m}" srcset="{s}">' for m, s in sources)
    out = f'<picture>{body}<img src="{src("light")}" alt="{escape(alt)}" {attrs}></picture>'
    return f'<a href="{href}">{out}</a>' if href else out


def readme():
    blocks = [
        picture("hero", "Juan Manuel Panozzo Zenere. Backend Architect, AI Systems Engineer, HealthTech Founder, AdTech Tech Lead and Full-Stack Builder. Concordia, Argentina, working remotely.", "https://juanpanozzo.dev/en/", still=True),
        "I taught myself to code by modifying game servers. Today I lead the backend at **GroovinAds**, which handles millions of bid requests a day, "
        "and I founded **[Esus Health](https://esus.health)**, a clinical API built on HL7 FHIR. I work from Concordia, Argentina, with teams anywhere.",
        f'<h3>{picture("label-building", "Building")}</h3>',
        *(picture(f"project-{k}", f"{n}: {d}", u) for k, n, d, _, _, u in PROJECTS),
        f'<h3>{picture("label-writing", "Writing")}</h3>',
        *(picture(f"note-{k}", f"{n} ({topic})", f"https://juanpanozzo.dev/en/notes/{slug}/") for k, n, topic, slug in NOTES),
        f'<h3>{picture("label-elsewhere", "Elsewhere")}</h3>',
        "\n".join(picture(f"link-{k}", s, u, narrow=False, attrs='height="44"') for k, s, u in LINKS),
    ]
    (ROOT / "README.md").write_text("\n\n".join(blocks) + "\n")


OUT.mkdir(exist_ok=True)
for theme, t in THEMES.items():
    for narrow in (False, True):
        hero(theme, t, narrow)
        hero(theme, t, narrow, still=True)
        for i, item in enumerate(PROJECTS):
            project(theme, t, narrow, i, item)
        for item in NOTES:
            note(theme, t, narrow, item)
        for key in ("building", "writing", "elsewhere"):
            eyebrow(theme, t, narrow, key, key.capitalize())
    for key, s, _ in LINKS:
        pill(theme, t, key, s)
readme()
