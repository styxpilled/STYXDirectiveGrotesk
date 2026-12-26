"""Builds STYX Directive Grotesk into fonts/.

variable/  TTF; axes opsz, wght (upright and italic), and in the Widths font wdth, wght
static/    TTF and OTF of each weight, and of the Text, Condensed and Extended families; Condensed and Extended have no italics
web/       WOFF2 and CSS

    pip install -r requirements.txt
    python scripts/build.py
"""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables, ttProgram
from fontTools.varLib.instancer import setMacOverlapFlags

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "fonts"
FILE, FAMILY = "STYXDirectiveGrotesk", "STYX Directive Grotesk"
VARIABLE = {FILE: f"{FILE}[opsz,wght]", f"{FILE}-Italic": f"{FILE}-Italic[opsz,wght]", f"{FILE}Widths": f"{FILE}Widths[wdth,wght]"}  # by designspace
WIDTHS = {75: "Condensed", 125: "Extended"}
FACE = """@font-face {{
  font-family: "{family}";
  font-weight: {weight};{more}
  font-display: swap;
  src: url("{file}.woff2") format("woff2");
}}
"""


def fontmake(source, *args):
    run = subprocess.run([sys.executable, "-m", "fontmake", "-m", f"sources/{source}.designspace", *args], capture_output=True, text=True, cwd=ROOT)
    if run.returncode:
        sys.exit(run.stderr[-3000:])


def variable(source):
    fontmake(source, "-o", "variable", "--output-path", str(OUT / "variable" / f"{VARIABLE[source]}.ttf"))


def static(source, names):
    """names: a pattern for the names of the instances."""
    fontmake(source, "-i", names, "-o", "ttf", "otf", "--output-dir", str(OUT / "static"), "--overlaps-backend", "pathops")


def instances(font):
    """The size follows from the application; the names of the widths."""
    fvar, name = font["fvar"], font["name"]
    default = {a.axisTag: a.defaultValue for a in fvar.axes}
    if "opsz" in default:
        fvar.instances = [i for i in fvar.instances if i.coordinates["opsz"] == default["opsz"]]
        return
    for i in fvar.instances:
        width = WIDTHS.get(i.coordinates["wdth"])
        if width:
            style = name.getDebugName(i.subfamilyNameID)
            i.subfamilyNameID = name.addMultilingualName({"en": width if style == "Regular" else f"{width} {style}"}, font, mac=False)


def italic_axis(font):
    """The upright and the italic file name each other's style in STAT."""
    stat, name = font["STAT"].table, font["name"]
    italic = font["OS/2"].fsSelection & 1
    axis, value = otTables.AxisRecord(), otTables.AxisValue()
    axis.AxisTag, axis.AxisNameID, axis.AxisOrdering = "ital", name.addMultilingualName({"en": "Italic"}, font, mac=False), len(stat.DesignAxisRecord.Axis)
    value.AxisIndex, value.ValueNameID = axis.AxisOrdering, axis.AxisNameID if italic else name.addMultilingualName({"en": "Roman"}, font, mac=False)
    value.Format, value.Flags, value.Value = (1, 0, 1) if italic else (3, 2, 0)
    if not italic:
        value.LinkedValue = 1
    stat.DesignAxisRecord.Axis.append(axis)
    stat.AxisValueArray.AxisValue.append(value)
    stat.DesignAxisCount += 1
    stat.AxisValueCount += 1


def finish(path):
    """Smart dropout control and gasp for a font without hints (as gftools fix-nonhinting); overlap flags for the variable font."""
    font = TTFont(path)
    if "fvar" in font:
        setMacOverlapFlags(font["glyf"])
        instances(font)
        if "opsz" in path.stem:
            italic_axis(font)
    prep = newTable("prep")
    prep.program = ttProgram.Program()
    prep.program.fromAssembly(["PUSHW[ ]", "511", "SCANCTRL[ ]", "PUSHB[ ]", "4", "SCANTYPE[ ]"])
    font["prep"] = prep
    gasp = newTable("gasp")
    gasp.version, gasp.gaspRange = 1, {0xFFFF: 0x000F}
    font["gasp"] = gasp
    font.save(path)


def woff2(path):
    font = TTFont(path)
    font.flavor = "woff2"
    font.save(OUT / "web" / f"{path.stem}.woff2")
    return path.stem, font["OS/2"].usWeightClass


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    for d in ("variable", "static", "web"):
        (OUT / d).mkdir(parents=True)
    with ThreadPoolExecutor() as pool:
        for job in [*(pool.submit(variable, s) for s in VARIABLE), pool.submit(static, FILE, ".*"), pool.submit(static, f"{FILE}-Italic", ".*"),
                    pool.submit(static, f"{FILE}Widths", ".*(Condensed|Extended)-.*")]:
            job.result()
        fonts = sorted(OUT.rglob("*.ttf"))
        list(pool.map(finish, fonts))
        weights = dict(pool.map(woff2, fonts))
    for v in VARIABLE.values():
        del weights[v]
    kinds = "", "Text", "Condensed", "Extended"
    kind = lambda f: next((k for k in kinds[1:] if k in f), "")  # noqa: E731
    slope = lambda f: "\n  font-style: italic;" if "Italic" in f else ""  # noqa: E731
    css = {"": "\n".join(FACE.format(family=FAMILY, weight="400 900", more=slope(s), file=VARIABLE[s]) for s in (FILE, f"{FILE}-Italic")),
           "Widths": FACE.format(family=f"{FAMILY} Widths", weight="400 900", more="\n  font-stretch: 75% 125%;", file=VARIABLE[f"{FILE}Widths"]),
           "-static": "\n".join(FACE.format(family=f"{FAMILY} {kind(f)}".strip(), weight=w, more=slope(f), file=f)
                                for f, w in sorted(weights.items(), key=lambda x: (kinds.index(kind(x[0])), x[1], x[0])))}
    for suffix, text in css.items():
        (OUT / "web" / f"{FILE}{suffix}.css").write_text(text, encoding="utf-8", newline="\n")
    for f in sorted(OUT.rglob("*.*")):
        print(f"{f.relative_to(ROOT).as_posix():50} {f.stat().st_size / 1000:6.1f} kB")


if __name__ == "__main__":
    main()
