"""Build the final deck as a PowerPoint file on the Illinois slide template (for Google Slides).

  python3 presentation/make_pptx.py --template <Illinois template .pptx> --out <deck.pptx>

The slide text, tables, figure alt text and speaker notes are read from deck/slides/*.html, in the
order of deck/deck.json: the same files that check_numbers.py checks, so the PowerPoint carries the
checked numbers. Figures come from presentation/figures/. The template (the university's Illinois
PowerPoint template, exported from Google Slides) is not in the repo; its sample slides are removed
and its own layouts, logo, colors and fonts are used: the photo title slide for the cover, and the
two photo section dividers, in turn, before parts 2 to 6 of deck.json's sections. Each divider's notes
give the part's slides and time with a blank presenter line. Neither the template nor the output is
committed.
"""
import argparse
import copy
import io
import json
import re
import zipfile
from pathlib import Path

import lxml.html
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
SLIDES, FIGS = HERE / "deck" / "slides", HERE / "figures"
FIGURE = {"codes": "human_vs_ai_codes.png", "controlled": "controlled_tests.png", "real": "real_adoption_by_claim.png",
          "breakdown": "adoption_breakdown.png", "pilot": "layer_pilot.png"}

BLUE, ORANGE = RGBColor(0x12, 0x28, 0x4B), RGBColor(0xFF, 0x5F, 0x03)
INK, MUTED, RULE = RGBColor(0x1E, 0x2A, 0x38), RGBColor(0x5B, 0x67, 0x78), RGBColor(0xC9, 0xD3, 0xDE)
WHITE, ONBLUE = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xC8, 0xD3, 0xE0)
TINT = RGBColor(0xF2, 0xF5, 0xF8)
SERIF, SANS = "Georgia", "Arial"
X0, W0, TOP = 0.92, 11.5, 2.2          # content left edge, width and top (under the title bar)

# layouts of the Illinois template, as (master, layout) indices
COVER, WHITE_L, BLUE_L, QUESTIONS = (0, 0), (0, 1), (1, 5), (1, 7)
DIVIDERS = [(1, 2), (1, 3)]           # the template's two photo section dividers, used in turn

# what the incoming presenter says on each part's divider (about five seconds)
TRANSITION = {2: "Next: how we studied this, and what changed since the midterm.",
              3: "Next: how real people push back, and what scripted tests show.",
              4: "Next: what happens in real conversations, when the user is right and when they are wrong.",
              5: "Next: the response layer we built, and what our pilot showed.",
              6: "Finally: what this means for people, what we can't claim yet, and what comes next."}
BLANK = "________"


# ---------- reading the slide files ----------

def clean(s):
    return re.sub(r"\s+", " ", s or "")


def runs(el):
    """Text of an element as [(text, bold, italic)], keeping <b> and <i>."""
    out = [(clean(el.text), False, False)] if el.text else []
    for ch in el:
        b, i = ch.tag in ("b", "strong"), ch.tag in ("i", "em")
        for t, cb, ci in runs(ch):
            out.append((t, cb or b, ci or i))
        if ch.tail:
            out.append((clean(ch.tail), False, False))
    out = [r for r in out if r[0]]
    if out:
        out[0] = (out[0][0].lstrip(), *out[0][1:])
        out[-1] = (out[-1][0].rstrip(), *out[-1][1:])
    return out


def plain(el):
    return "".join(t for t, _, _ in runs(el)) if el is not None else ""


def sel(el, css):
    """Elements matching simple selectors: "tag", ".cls", "tag.cls", descendant chains, comma lists."""
    found = []
    for alt in css.split(","):
        path = []
        for part in alt.split():
            tag, _, cls = part.partition(".")
            step = f"descendant::{tag or '*'}"
            if cls:
                step += f"[contains(concat(' ', normalize-space(@class), ' '), ' {cls} ')]"
            path.append(step)
        found += el.xpath("/".join(path))
    return sorted(set(found), key=lambda e: e.sourceline or 0) if "," in css else found


def one(sec, css):
    found = sel(sec, css)
    return found[0] if found else None


def read_slide(sid):
    sec = lxml.html.fromstring((SLIDES / f"{sid}.html").read_text(encoding="utf-8"))
    aside = one(sec, "aside")
    return {"sec": sec, "dark": "dark" in (sec.get("class") or ""),
            "eyebrow": plain(one(sec, "p.eyebrow")), "title": plain(one(sec, "h2") if one(sec, "h2") is not None else one(sec, "h1")),
            "src": plain(one(sec, "p.src")), "notes": clean(aside.text_content()).strip() if aside is not None else ""}


# ---------- drawing helpers ----------

def set_bullet(p, char=None, color=None, auto=None, indent=0.28):
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buClr", "a:buFont", "a:buChar", "a:buAutoNum", "a:buNone"):
        for e in pPr.findall(qn(tag)):
            pPr.remove(e)
    if char is None and auto is None:
        pPr.append(pPr.makeelement(qn("a:buNone"), {}))
        return
    pPr.set("marL", str(Emu(Inches(indent)))); pPr.set("indent", str(-Emu(Inches(indent))))
    if color is not None:
        clr = pPr.makeelement(qn("a:buClr"), {}); s = clr.makeelement(qn("a:srgbClr"), {"val": str(color)}); clr.append(s); pPr.append(clr)
    if auto:
        pPr.append(pPr.makeelement(qn("a:buAutoNum"), {"type": auto}))
    else:
        pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": SANS}))
        pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def fill_paragraph(p, rr, size, color, font, bold=False, italic=False, align=None, after=0, line=None):
    if align is not None:
        p.alignment = align
    p.space_after = Pt(after)
    if line:
        p.line_spacing = line
    for t, b, i in rr:
        r = p.add_run()
        r.text = t
        f = r.font
        f.size, f.name, f.bold, f.italic = Pt(size), font, bold or b, italic or i
        f.color.rgb = color


def textbox(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name=None):
    """paras: list of dicts with runs (or text) and size, color, font, bold, italic, align, after, bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap, tf.auto_size, tf.vertical_anchor = True, None, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for k, d in enumerate(paras):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        rr = d.get("runs") or [(d.get("text", ""), False, False)]
        fill_paragraph(p, rr, d.get("size", 16), d.get("color", INK), d.get("font", SERIF), d.get("bold", False),
                       d.get("italic", False), d.get("align"), d.get("after", 0), d.get("line"))
        if d.get("bullet") or d.get("auto"):
            set_bullet(p, d.get("bullet"), d.get("bullet_color", ORANGE), d.get("auto"))
    return tb


def box(slide, x, y, w, h, fill=WHITE, line=BLUE, width=1.0, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb, s.line.width = line, Pt(width)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def hline(slide, x, y, w, color=RULE, width=1.0):
    return box(slide, x, y, w, width / 72, fill=color, line=None)


def eyebrow(slide, text, dark=False):
    if text:
        textbox(slide, X0, 1.8, W0, 0.3, [{"text": text.upper(), "size": 12, "font": SANS, "bold": True,
                                            "color": ORANGE}], name="Eyebrow")


def source(slide, text, dark=False):
    if text:
        textbox(slide, X0, 7.0, 10.6, 0.3, [{"text": text, "size": 10, "color": ONBLUE if dark else MUTED}], name="Source")


def figure(slide, sid, alt, x, y, w, h):
    path = FIGS / FIGURE[sid]
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    pic.name = f"Figure: {FIGURE[sid]}"
    return pic


def table(slide, x, y, w, col_w, header, body, size=13, row_h=0.34, right=(), dark=False):
    n_r, n_c = len(body) + 1, len(header)
    gf = slide.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(w), Inches(row_h * n_r))
    t = gf.table
    t.first_row, t.horz_banding = True, False
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i in range(n_r):
        t.rows[i].height = Inches(row_h)
        for j in range(n_c):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = BLUE if i == 0 else (TINT if i % 2 == 0 else WHITE)
            tf = c.text_frame
            tf.word_wrap = True
            rr = [(header[j], False, False)] if i == 0 else body[i - 1][j]
            p = tf.paragraphs[0]
            fill_paragraph(p, rr, size, WHITE if i == 0 else INK, SANS if i == 0 else SERIF, bold=(i == 0),
                           align=PP_ALIGN.RIGHT if j in right else PP_ALIGN.LEFT)
    return gf


def card(slide, x, y, w, h, dark=False):
    return box(slide, x, y, w, h, fill=WHITE, line=BLUE, width=1.0)


def set_alpha(shape, alpha):
    """Make a solid-filled shape partly transparent (alpha in thousandths of a percent, 100000 = opaque)."""
    clr = shape._element.spPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
    clr.append(clr.makeelement(qn("a:alpha"), {"val": str(alpha)}))


# ---------- the deck ----------

class Deck:
    def __init__(self, template):
        self.prs = Presentation(template)
        lst = self.prs.slides._sldIdLst
        for sid in list(lst):                       # drop the template's sample slides
            self.prs.part.drop_rel(sid.rId)
            lst.remove(sid)

    def layout(self, key):
        m, i = key
        return self.prs.slide_masters[m].slide_layouts[i]

    def new(self, key, title=None, keep_body=False, title_pt=26, number=True):
        lay = self.layout(key)
        s = self.prs.slides.add_slide(lay)
        for ph in list(s.placeholders):
            t = ph.placeholder_format.type
            if t is not None and ph.placeholder_format.idx not in (0,) and not (keep_body and ph.placeholder_format.idx == 1):
                ph._element.getparent().remove(ph._element)
        for ph in lay.placeholders:                 # the template's slide number
            if number and ph.placeholder_format.type is not None and "SLIDE_NUMBER" in str(ph.placeholder_format.type):
                s.shapes._spTree.append(copy.deepcopy(ph._element))
        if title is not None and s.shapes.title is not None:
            tf = s.shapes.title.text_frame
            tf.paragraphs[0].text = ""
            r = tf.paragraphs[0].add_run()
            r.text = title
            if key != QUESTIONS:                     # one line in the title bar, without relying on autofit
                r.font.size = Pt(title_pt)
        return s


def card_body(slide, c, x, y, w, h, pad=0.22):
    """Label, heading, text and bullets of one .card, drawn inside a box."""
    paras = []
    for el in c:
        cls = el.get("class") or ""
        if el.tag == "p" and ("lab" in cls):
            paras.append({"text": plain(el).upper(), "size": 12, "font": SANS, "bold": True,
                          "color": ORANGE if "labwarn" in cls else BLUE, "after": 4})
        elif el.tag == "h3":
            paras.append({"runs": runs(el), "size": 19, "font": SANS, "bold": True, "color": BLUE, "after": 6})
        elif el.tag == "p" and ("txt" in cls or "sm" in cls):
            paras.append({"runs": runs(el), "size": 15, "after": 8, "line": 1.08})
        elif el.tag == "ul":
            for li in sel(el, "li"):
                paras.append({"runs": runs(li), "size": 15, "after": 6, "bullet": "▪", "line": 1.05})
    card(slide, x, y, w, h)
    textbox(slide, x + pad, y + pad, w - 2 * pad, h - 2 * pad, paras)


TIMES = re.compile(r"(\d+:\d\d)–(\d+:\d\d)")


def plan(deck):
    """The slides in order with a divider before parts 2 to 6, and each part's slide numbers and time.
    Parts come from deck.json's sections; a part's time runs from its first slide's start to the end of
    its last slide whose notes say "Part N of 6" (the closing Q&A is everyone's)."""
    starts = {v["start"]: int(k[1:]) for k, v in deck["sections"].items()}
    titles = {int(k[1:]): v["description"].split(" · ", 1)[1] for k, v in deck["sections"].items()}
    seq, part, info = [], 0, {}
    for sid in deck["order"]:
        if sid in starts:
            part = starts[sid]
            info[part] = {"title": titles[part], "slides": [], "start": None, "end": None}
            if part > 1:
                seq.append(("divider", part))
        seq.append(("slide", sid))
        if sid == "backup":
            continue
        p = info[part]
        p["slides"].append(len(seq))
        notes = read_slide(sid)["notes"]
        if notes.startswith(f"Part {part} of 6"):
            a, b = TIMES.search(notes).groups()
            p["start"] = p["start"] or a
            p["end"] = b
    for n, p in info.items():
        p["first"] = p["slides"][0] - (1 if n > 1 else 0)   # the divider opens the part
        p["last"] = p["slides"][-1]
    return seq, info


def presenter_line(n, p):
    return (f"Part {n} of 6 · {p['title']} · {p['start']}–{p['end']} · slides {p['first']}–{p['last']}. "
            f"Presenter: {BLANK}.")


def divider(d, n, p):
    s = d.new(DIVIDERS[n % 2], p["title"])
    tag = box(s, 0.92, 1.86, 1.95, 0.42, fill=ORANGE, line=None)
    tag.name = "Part tag"
    textbox(s, 0.92, 1.86, 1.95, 0.42, [{"text": f"PART {n} OF 6", "size": 14, "font": SANS, "bold": True,
                                         "color": WHITE, "align": PP_ALIGN.CENTER}], anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = (
        presenter_line(n, p) + f" Section divider, about 5 seconds: the Part {n} presenter steps up and says one line, "
        f"then moves on. Suggested line: “{TRANSITION[n]}”")
    return s


def build(template, out):
    d = Deck(template)
    deck = json.loads((HERE / "deck" / "deck.json").read_text())
    seq, info = plan(deck)
    for kind, sid in seq:
        if kind == "divider":
            divider(d, sid, info[sid])
            continue
        S = read_slide(sid)
        sec, dark = S["sec"], S["dark"]
        if sid == "cover":
            s = d.new(COVER, plain(one(sec, "h1")), title_pt=30, number=False)
            textbox(s, 0.39, 0.62, 12.55, 0.32, [{"text": S["eyebrow"].upper(), "size": 13, "font": SANS, "bold": True,
                                                 "color": BLUE, "align": PP_ALIGN.CENTER}], name="Course")
            band = box(s, 0.4, 5.42, 12.54, 1.55, fill=BLUE, line=None)   # over the bottom of the template's photo
            set_alpha(band, 88000)
            band.name = "Cover band"
            textbox(s, 0.9, 5.54, 11.54, 0.5, [{"runs": runs(one(sec, "p.lead")), "size": 20, "color": WHITE, "italic": True,
                                                "align": PP_ALIGN.CENTER}])
            textbox(s, 0.9, 6.08, 11.54, 0.38, [{"text": plain(one(sec, "p.names")), "size": 16, "color": WHITE,
                                                 "align": PP_ALIGN.CENTER}])
            textbox(s, 0.9, 6.5, 11.54, 0.32, [{"text": S["src"], "size": 13, "color": ONBLUE, "align": PP_ALIGN.CENTER}])
            S["notes"] = presenter_line(1, info[1]) + " " + re.sub(r"^Part 1 of 6 · ([0-9:–]+)\. ", r"This slide \1. ", S["notes"])
        elif sid == "thanks":
            s = d.new(QUESTIONS, plain(one(sec, "h1")))
            textbox(s, X0, 2.2, W0, 0.35, [{"text": S["eyebrow"].upper(), "size": 14, "font": SANS, "bold": True,
                                            "color": ORANGE, "align": PP_ALIGN.CENTER}])
            textbox(s, 1.67, 4.45, 10.0, 1.0, [{"runs": runs(one(sec, "p.lead")), "size": 20, "color": WHITE, "italic": True,
                                                "align": PP_ALIGN.CENTER, "line": 1.1}])
            textbox(s, 1.67, 5.75, 10.0, 0.35, [{"text": plain(one(sec, "p.names")), "size": 15, "color": ONBLUE, "align": PP_ALIGN.CENTER}])
            textbox(s, X0, 7.02, 8.2, 0.3, [{"text": S["src"], "size": 10, "color": ONBLUE}])
        elif sid in ("implications", "limits", "next"):
            s = d.new(BLUE_L if dark else WHITE_L, S["title"], keep_body=True)
            eyebrow(s, S["eyebrow"], dark)
            body = [ph for ph in s.placeholders if ph.placeholder_format.idx == 1][0]
            body.left, body.top, body.width, body.height = Inches(X0), Inches(2.3), Inches(W0), Inches(4.45)
            tf = body.text_frame
            items = sel(sec, "ul.points li, ol.points li")
            size = {"implications": 19, "limits": 17, "next": 18}[sid]
            for k, li in enumerate(items):
                p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                p.text = ""
                fill_paragraph(p, runs(li), size, WHITE if dark else INK, SERIF, after=12, line=1.05)
                if sid == "next":
                    set_bullet(p, auto="arabicPeriod", color=ORANGE, indent=0.4)
                else:
                    set_bullet(p, "▪", ORANGE, indent=0.32)
            source(s, S["src"], dark)
        else:
            s = d.new(BLUE_L if sid == "finding" else WHITE_L, S["title"])
            dk = sid == "finding"
            eyebrow(s, S["eyebrow"], dk)
            draw = DRAW[sid]
            draw(s, sec, S, sid)
            source(s, S["src"], dk)
        if S["notes"]:
            s.notes_slide.notes_text_frame.text = S["notes"]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    d.prs.save(out)
    return out


# ---------- per-slide bodies ----------

def two_cards(s, sec, S, sid, y=TOP, h=None, gap=0.3):
    cards = sel(sec, "div.card")
    w = (W0 - gap * (len(cards) - 1)) / len(cards)
    note = one(sec, "p.note")
    h = h or (2.75 if note is not None else 3.45)
    for k, c in enumerate(cards):
        card_body(s, c, X0 + k * (w + gap), y, w, h)
    if note is not None:
        textbox(s, X0, y + h + 0.3, W0, 1.2, [{"runs": runs(note), "size": 16, "line": 1.1}])


def questions(s, sec, S, sid):
    rows = sel(sec, "div.rq")
    rh = 1.38
    for k, r in enumerate(rows):
        y = TOP + 0.05 + k * rh
        hline(s, X0, y, W0)
        textbox(s, X0, y, 1.0, rh, [{"text": plain(one(r, ".tag")), "size": 26, "font": SANS, "bold": True, "color": ORANGE}],
                anchor=MSO_ANCHOR.MIDDLE)
        textbox(s, X0 + 1.15, y, 4.6, rh, [{"runs": runs(one(r, ".q")), "size": 20, "font": SANS, "bold": True, "color": BLUE,
                                            "line": 1.05}], anchor=MSO_ANCHOR.MIDDLE)
        textbox(s, X0 + 6.05, y, 5.45, rh, [{"runs": runs(one(r, ".how")), "size": 16, "line": 1.08}], anchor=MSO_ANCHOR.MIDDLE)
    hline(s, X0, TOP + 0.05 + len(rows) * rh, W0)


def stats(s, sec, S, sid):
    st = sel(sec, "div.stat")
    w = (W0 - 0.5 * (len(st) - 1)) / len(st)
    for k, e in enumerate(st):
        x = X0 + k * (w + 0.5)
        textbox(s, x, TOP + 0.1, w, 1.0, [{"text": plain(one(e, ".big")), "size": 56, "font": SANS, "bold": True, "color": ORANGE}])
        textbox(s, x, TOP + 1.2, w, 1.1, [{"runs": runs(one(e, ".txt")), "size": 16, "color": WHITE, "line": 1.1}])
    textbox(s, X0, 4.95, W0, 1.4, [{"runs": runs(one(sec, "p.note")), "size": 16, "color": WHITE, "line": 1.12}])


def fig(s, sec, S, sid):
    img = one(sec, "img")
    note = one(sec, "p.note")
    h = 3.85 if note is not None else 4.55
    figure(s, sid, img.get("alt", ""), X0, TOP - 0.05, W0, h)
    if note is not None:
        textbox(s, X0, TOP - 0.05 + h + 0.15, W0, 0.75, [{"runs": runs(note), "size": 15, "line": 1.08}])


def data_table(s, sec, S, sid):
    trs = sel(sec, "table.data tr")
    header = [plain(th) for th in sel(trs[0], "th")]
    body = [[runs(td) for td in sel(tr, "td")] for tr in trs[1:]]
    right = {j for j, th in enumerate(sel(trs[0], "th")) if "right" in (th.get("style") or "")}
    widths = [float(re.search(r"width:([\d.]+)%", th.get("style") or "width:0%").group(1)) for th in sel(trs[0], "th")]
    col_w = [W0 * x / sum(widths) for x in widths]
    cfg = {"strategies": (13, 0.36), "since": (14, 0.66), "backup": (13, 0.5)}[sid]
    table(s, X0, TOP, W0, col_w, header, body, size=cfg[0], row_h=cfg[1], right=right)
    note = one(sec, "p.note")
    if note is not None:
        textbox(s, X0, TOP + cfg[1] * len(trs) + 0.2, W0, 0.7, [{"runs": runs(note), "size": 14, "line": 1.08}])


def flow(s, sec, S, sid):
    steps = sel(sec, "div.step")
    aw, gap = 0.3, 0.12
    w = (W0 - (len(steps) - 1) * (aw + 2 * gap)) / len(steps)
    for k, st in enumerate(steps):
        x = X0 + k * (w + aw + 2 * gap)
        bar = box(s, x, TOP, w, 0.5, fill=ORANGE, line=None)
        tf = bar.text_frame; tf.margin_left = Inches(0.15)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        fill_paragraph(tf.paragraphs[0], [(plain(one(st, ".num")), True, False)], 16, WHITE, SANS)
        box(s, x, TOP + 0.5, w, 2.35, fill=WHITE, line=BLUE)
        textbox(s, x + 0.18, TOP + 0.66, w - 0.36, 2.1, [{"runs": runs(one(st, ".txt")), "size": 14, "line": 1.08}])
        if k < len(steps) - 1:
            box(s, x + w + gap, TOP + 1.5, aw, 0.32, fill=BLUE, line=None, shape=MSO_SHAPE.RIGHT_ARROW)
    textbox(s, X0, TOP + 3.15, W0, 1.3, [{"runs": runs(one(sec, "p.note")), "size": 16, "line": 1.12}])


def demo(s, sec, S, sid):
    textbox(s, X0, TOP - 0.05, W0, 0.35, [{"runs": runs(one(sec, "p.note")), "size": 15, "italic": True, "color": BLUE}])
    cards = sel(sec, "div.card")
    gap = 0.3
    w = (W0 - gap * 2) / 3
    y, h = TOP + 0.45, 4.1
    for k, c in enumerate(cards):
        x = X0 + k * (w + gap)
        card(s, x, y, w, h)
        pill = box(s, x + 0.2, y + 0.2, w - 0.4, 0.36, fill=ORANGE, line=None)
        tf = pill.text_frame; tf.margin_left = Inches(0.12); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        fill_paragraph(tf.paragraphs[0], [(plain(one(c, ".pill")), True, False)], 13, WHITE, SANS)
        paras = [{"runs": runs(one(c, ".quote")), "size": 14, "italic": True, "color": BLUE, "after": 8, "line": 1.05},
                 {"text": plain(one(c, ".lab")).upper(), "size": 11, "font": SANS, "bold": True, "color": ORANGE, "after": 3},
                 {"runs": runs(one(c, ".sm")), "size": 13, "after": 8, "line": 1.05},
                 {"runs": runs(one(c, ".muted")), "size": 12, "color": MUTED, "line": 1.05}]
        textbox(s, x + 0.2, y + 0.72, w - 0.4, h - 0.9, paras)


def team(s, sec, S, sid):
    people = sel(sec, "div.person")
    gap, cols = 0.3, 3
    w = (W0 - gap * (cols - 1)) / cols
    h = 2.1
    for k, p in enumerate(people):
        x, y = X0 + (k % cols) * (w + gap), TOP + (k // cols) * (h + gap)
        card(s, x, y, w, h)
        textbox(s, x + 0.2, y + 0.2, w - 0.4, h - 0.4,
                [{"text": plain(one(p, "h3")), "size": 17, "font": SANS, "bold": True, "color": BLUE, "after": 6},
                 {"runs": runs(one(p, ".txt")), "size": 14, "line": 1.08}])


DRAW = {"problem": two_cards, "approach": two_cards, "codebook": two_cards, "questions": questions, "finding": stats,
        "codes": fig, "controlled": fig, "real": fig, "breakdown": fig, "pilot": fig, "strategies": data_table,
        "since": data_table, "backup": data_table, "layer": flow, "demo": demo, "team": team}


def shrink_media(path, min_bytes=800_000):
    """Re-encode the template's large photos (PNG) as 256-colour PNGs, keeping names, so the file uploads.
    Our figures are under the threshold and are left as they are."""
    src = zipfile.ZipFile(path)
    items, saved = [], 0
    for info in src.infolist():
        data = src.read(info.filename)
        if info.filename.startswith("ppt/media/") and info.filename.endswith(".png") and len(data) > min_bytes:
            im = Image.open(io.BytesIO(data))
            if im.mode == "RGBA" and im.getchannel("A").getextrema() == (255, 255):
                im = im.convert("RGB")
            q = im.quantize(256) if im.mode == "RGBA" else im.convert("P", palette=Image.ADAPTIVE, colors=256)
            buf = io.BytesIO()
            q.save(buf, "PNG", optimize=True)
            if buf.tell() < len(data):
                saved += len(data) - buf.tell()
                data = buf.getvalue()
        items.append((info, data))
    src.close()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in items:
            z.writestr(info, data)
    return saved


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = build(a.template, a.out)
    saved = shrink_media(out)
    print(f"{out} ({out.stat().st_size / 1e6:.1f} MB; {saved / 1e6:.1f} MB saved on template photos)")
    return out


if __name__ == "__main__":
    main()
