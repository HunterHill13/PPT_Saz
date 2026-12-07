#!/usr/bin/env python3
"""
Native Slidesgo Hybrid PPTX Stager & Polish Engine (PPT_Saz v8.0)
Combines direct native template slide staging with spatial-coordinate population,
Yekan Bakh typography, BiDi/Formula isolation, icon-bank rotation, aspect-safe
photo cropping, RTL zebra tables, geometry-based RTL animations, and PDF/PNG QA export.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pptx
from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from language_tags import language_uses_rtl, normalize_language_tag, office_language_tag
except ImportError:
    def normalize_language_tag(tag: Optional[str]) -> str:
        return tag or "fa-IR"
    def language_uses_rtl(tag: Optional[str]) -> bool:
        return (tag or "fa-IR").lower().startswith(("fa", "ar", "he", "ur"))
    def office_language_tag(tag: Optional[str]) -> str:
        return "fa-IR" if language_uses_rtl(tag) else "en-US"

try:
    import win32com.client
    HAS_COM = True
except ImportError:
    HAS_COM = False

# Default Brand Palette (Yekan Bakh default)
DEFAULT_THEME = {
    "primary": "234155",
    "charcoal": "2A2B2A",
    "muted": "4B4747",
    "accent": "FD6A6E",
    "highlight": "FCD55D",
    "green": "5F8C82",
    "blue": "2B6CB0",
    "gold": "8C7335",
    "zebra_1": "FFFFFF",
    "zebra_2": "F1F5F8",
    "col_right": "EBF1F5",
    "font_fa": "Yekan Bakh",
    "font_en": "Yekan Bakh",
}

# Captures Latin words, numbers, math/stat formulas, Greek symbols, superscripts, and operators
LTR_PATTERN = re.compile(
    r'([A-Za-z0-9\u0391-\u03C9][A-Za-z0-9\u0391-\u03C9\u00B2\u00B3\u00B9\u2070-\u2079\s\-\/\.\:\+\=\<\>\×\±\≤\≥\≈\≠\%\|\(\)]{0,60}[A-Za-z0-9\u00B2\u00B3\u00B9\u2070-\u2079\%\)]|[A-Za-z\u0391-\u03C9]+)'
)

LRI = "\u2066"
PDI = "\u2069"


def hex_to_rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def is_pure_ltr_formula(text: str) -> bool:
    """Returns True if text contains no Persian/Arabic letters and has math/Latin tokens."""
    if not text:
        return False
    has_arabic = any("\u0600" <= ch <= "\u06FF" or "\uFB50" <= ch <= "\uFEFF" for ch in text)
    if has_arabic:
        return False
    return any(ch.isalpha() or ch in "=<>±≤≥×÷²³|" for ch in text)


def format_run(
    r,
    font_name: str = "Yekan Bakh",
    size: Optional[Pt] = None,
    bold: Optional[bool] = None,
    color_hex: Optional[str] = None,
    is_ltr: bool = False,
    lang: str = "fa-IR",
):
    """Format a python-pptx text run with explicit Latin/CS/EA typefaces and BCP-47 language tags."""
    r.font.name = font_name
    if size is not None:
        r.font.size = size
    if bold is not None:
        r.font.bold = bold
    if color_hex:
        r.font.color.rgb = hex_to_rgb(color_hex)

    rPr = r._r.get_or_add_rPr()
    rtl_lang = office_language_tag(lang) if language_uses_rtl(lang) else "fa-IR"
    rPr.set("lang", "en-US" if is_ltr else rtl_lang)
    rPr.set("altLang", rtl_lang if is_ltr else "en-US")

    for tag in ("a:latin", "a:cs", "a:ea"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set("typeface", font_name)


def set_para_direction(paragraph, align: PP_ALIGN = PP_ALIGN.RIGHT, rtl: bool = True) -> None:
    paragraph.alignment = align
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("rtl", "1" if rtl else "0")
    algn_map = {
        PP_ALIGN.RIGHT: "r",
        PP_ALIGN.CENTER: "ctr",
        PP_ALIGN.LEFT: "l",
        PP_ALIGN.JUSTIFY: "just",
    }
    pPr.set("algn", algn_map.get(align, "r" if rtl else "l"))


def add_bidi_runs(
    paragraph,
    text: str,
    size_pt: float,
    bold: bool = False,
    color_hex: Optional[str] = None,
    align: PP_ALIGN = PP_ALIGN.RIGHT,
    font_name: str = "Yekan Bakh",
    lang: str = "fa-IR",
) -> None:
    """Splits mixed RTL/LTR/formula text into isolated runs to prevent BiDi scrambling."""
    if is_pure_ltr_formula(text):
        set_para_direction(paragraph, align=align, rtl=False)
        r = paragraph.add_run()
        r.text = text
        format_run(r, font_name=font_name, size=Pt(size_pt), bold=bold, color_hex=color_hex, is_ltr=True, lang=lang)
        return

    rtl_mode = language_uses_rtl(lang)
    set_para_direction(paragraph, align=align, rtl=rtl_mode)
    if not rtl_mode:
        r = paragraph.add_run()
        r.text = text
        format_run(r, font_name=font_name, size=Pt(size_pt), bold=bold, color_hex=color_hex, is_ltr=True, lang=lang)
        return

    pos = 0
    for m in LTR_PATTERN.finditer(text):
        start, end = m.span()
        if start > pos:
            r = paragraph.add_run()
            r.text = text[pos:start]
            format_run(r, font_name=font_name, size=Pt(size_pt), bold=bold, color_hex=color_hex, is_ltr=False, lang=lang)
        chunk = m.group(0)
        needs_isolate = any(c.isalpha() for c in chunk) or any(c in "-/<>=×±≤≥|²³" for c in chunk)
        r = paragraph.add_run()
        r.text = f"{LRI}{chunk}{PDI}" if needs_isolate else chunk
        format_run(r, font_name=font_name, size=Pt(size_pt), bold=bold, color_hex=color_hex, is_ltr=needs_isolate, lang=lang)
        pos = end
    if pos < len(text):
        r = paragraph.add_run()
        r.text = text[pos:]
        format_run(r, font_name=font_name, size=Pt(size_pt), bold=bold, color_hex=color_hex, is_ltr=False, lang=lang)


def set_clean_text(
    shp,
    title: str | List[str],
    body: Optional[str] = None,
    title_size: float = 14,
    body_size: float = 10.5,
    title_color: str = "234155",
    body_color: str = "334155",
    align: str = "r",
    font_name: str = "Yekan Bakh",
    space_after: float = 4,
    no_bullet: bool = False,
    lang: str = "fa-IR",
):
    """Sets clean title and optional bullet body with BiDi isolation and Yekan Bakh typography."""
    tf = shp.text_frame
    tf.word_wrap = True
    tf.clear()

    al_code = PP_ALIGN.RIGHT
    if align == "ctr":
        al_code = PP_ALIGN.CENTER
    elif align == "l":
        al_code = PP_ALIGN.LEFT

    lines = [title] if isinstance(title, str) else list(title)
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        if no_bullet:
            pPr = p._p.get_or_add_pPr()
            for bu_tag in ("a:buChar", "a:buAutoNum", "a:buFont", "a:buClr"):
                old_bu = pPr.find(qn(bu_tag))
                if old_bu is not None:
                    pPr.remove(old_bu)
            if pPr.find(qn("a:buNone")) is None:
                pPr.append(OxmlElement("a:buNone"))
        add_bidi_runs(
            p, line, size_pt=title_size, bold=(idx == 0 and body is not None) or (len(lines) == 1),
            color_hex=title_color, align=al_code, font_name=font_name, lang=lang,
        )

    if body:
        for line in body.split("\n"):
            line = line.strip()
            p = tf.add_paragraph()
            p.space_before = Pt(3)
            if not line:
                set_para_direction(p, align=al_code, rtl=language_uses_rtl(lang))
                continue
            add_bidi_runs(
                p, line, size_pt=body_size, bold=False,
                color_hex=body_color, align=al_code, font_name=font_name, lang=lang,
            )


def style_table_perfect(
    tbl_shape,
    header_fill_hex: str = "234155",
    metric_col_fill_hex: str = "EBF1F5",
    zebra_even_hex: str = "FFFFFF",
    zebra_odd_hex: str = "F1F5F8",
    font_name: str = "Yekan Bakh",
    lang: str = "fa-IR",
):
    """Applies RTL DrawingML table styling with solid header fill, rightmost metric column, and zebra rows."""
    tbl = tbl_shape.table
    tblPr = tbl._tbl.tblPr
    if tblPr is not None:
        tblPr.set("rtl", "1" if language_uses_rtl(lang) else "0")

    n_rows = len(tbl.rows)
    body_pt = 11.0 if n_rows <= 5 else (10.0 if n_rows <= 7 else 9.0)
    hdr_pt = 11.5 if n_rows <= 6 else 10.5

    for r_idx, row in enumerate(tbl.rows):
        is_header = (r_idx == 0)
        row_bg = zebra_even_hex if (r_idx % 2 == 1) else zebra_odd_hex
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.fill.solid()

            if is_header:
                cell.fill.fore_color.rgb = hex_to_rgb(header_fill_hex)
                txt_color, is_bold, pt = "FFFFFF", True, hdr_pt
            elif c_idx == 0:
                cell.fill.fore_color.rgb = hex_to_rgb(metric_col_fill_hex)
                txt_color, is_bold, pt = "2A2B2A", True, body_pt
            else:
                cell.fill.fore_color.rgb = hex_to_rgb(row_bg)
                txt_color, is_bold, pt = "2A2B2A", False, body_pt

            raw_text = cell.text_frame.text.strip()
            cell.text_frame.clear()
            cell.text_frame.word_wrap = True
            p = cell.text_frame.paragraphs[0]
            al = PP_ALIGN.CENTER if is_header else PP_ALIGN.RIGHT
            add_bidi_runs(p, raw_text, size_pt=pt, bold=is_bold, color_hex=txt_color, align=al, font_name=font_name, lang=lang)


def build_rtl_table(
    slide,
    rows_data: List[List[str]],
    left: float = 0.60,
    top: float = 1.45,
    width: float = 8.80,
    height: float = 3.60,
    theme: Optional[Dict[str, str]] = None,
    lang: str = "fa-IR",
):
    theme = theme or DEFAULT_THEME
    n_rows = len(rows_data)
    n_cols = len(rows_data[0])
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
    table = tbl_shape.table
    col_w = int(Inches(width) / n_cols)
    for c_idx in range(n_cols):
        table.columns[c_idx].width = col_w
    for r_idx, row in enumerate(rows_data):
        for c_idx, val in enumerate(row):
            table.cell(r_idx, c_idx).text = str(val)
    style_table_perfect(
        tbl_shape,
        header_fill_hex=theme.get("primary", "234155"),
        metric_col_fill_hex=theme.get("col_right", "EBF1F5"),
        zebra_even_hex=theme.get("zebra_1", "FFFFFF"),
        zebra_odd_hex=theme.get("zebra_2", "F1F5F8"),
        font_name=theme.get("font_fa", "Yekan Bakh"),
        lang=lang,
    )
    return tbl_shape


def crop_to_aspect(src_path: str | Path, target_w: float, target_h: float, out_path: str | Path) -> Path:
    """Center-crops an image to match a template photo frame's exact aspect ratio."""
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src_path)
    sw, sh = im.size
    target_ratio = target_w / max(target_h, 0.01)
    src_ratio = sw / max(sh, 1)
    if src_ratio > target_ratio:
        new_w = int(sh * target_ratio)
        left = (sw - new_w) // 2
        im = im.crop((left, 0, left + new_w, sh))
    else:
        new_h = int(sw / target_ratio)
        top = (sh - new_h) // 2
        im = im.crop((0, top, sw, top + new_h))
    im.save(out_p, quality=95)
    return out_p


def remove_shape(shape) -> None:
    sp = shape._element
    parent = sp.getparent()
    if parent is not None:
        parent.remove(sp)


def purge_empty_placeholders(prs: pptx.Presentation) -> int:
    """Scans all slides and removes empty placeholder shapes to prevent 'Click to add subtitle' leaks."""
    total_purged = 0
    for s in prs.slides:
        for shp in list(s.shapes):
            if shp.is_placeholder:
                txt = shp.text_frame.text.strip() if shp.has_text_frame else ""
                if not txt:
                    try:
                        remove_shape(shp)
                        total_purged += 1
                    except Exception:
                        pass
    return total_purged


def swap_icons_xml(
    slide,
    icon_refs: List[Tuple[int, int]],
    tpl_prs: pptx.Presentation,
    target_side_in: float = 0.72,
) -> int:
    """Replaces small vector icon groups on a slide with icons from the template's icon bank."""
    old_icons = sorted(
        [
            sh for sh in slide.shapes
            if sh.shape_type == int(MSO_SHAPE_TYPE.GROUP)
            and Inches(0.25) <= sh.width <= Inches(1.6)
            and Inches(0.25) <= sh.height <= Inches(1.6)
            and sh.top >= Inches(1.2)
        ],
        key=lambda x: x.left,
        reverse=True,
    )
    if not old_icons or len(old_icons) != len(icon_refs):
        return 0
    swapped = 0
    for old_sh, (src_s, src_idx) in zip(old_icons, icon_refs):
        bx_l, bx_t, bx_w, bx_h = old_sh.left, old_sh.top, old_sh.width, old_sh.height
        src_sh = tpl_prs.slides[src_s - 1].shapes[src_idx]
        new_el = copy.deepcopy(src_sh._element)
        slide.shapes._spTree.append(new_el)
        new_sh = slide.shapes[-1]
        target_side = Inches(target_side_in)
        ratio = target_side / max(new_sh.width, new_sh.height, 1)
        new_sh.width = int(new_sh.width * ratio)
        new_sh.height = int(new_sh.height * ratio)
        new_sh.left = int(bx_l + (bx_w - new_sh.width) / 2)
        new_sh.top = int(bx_t + (bx_h - new_sh.height) / 2)
        remove_shape(old_sh)
        swapped += 1
    return swapped


def _add_anim_obj(seq, sh, effect_id=10, delay=0.0, duration=0.38, level=0, direction=None):
    before = seq.Count
    eff = seq.AddEffect(sh, effect_id, level, 2)  # 2 = msoAnimTriggerWithPrevious
    eff.Timing.TriggerDelayTime = delay
    eff.Timing.Duration = duration
    if direction is not None:
        try:
            eff.EffectParameters.Direction = direction
        except Exception:
            pass
    after = seq.Count
    if after > before + 1:
        for k, i in enumerate(range(before + 1, after + 1)):
            seq.Item(i).Timing.TriggerDelayTime = round(delay + k * 0.18, 2)
            seq.Item(i).Timing.Duration = duration


def apply_com_polish_and_animations(
    pptx_path: str,
    font_name: str = "Yekan Bakh",
    slide_roles: Optional[List[str]] = None,
    qa_pdf_path: Optional[str] = None,
    qa_png_dir: Optional[str] = None,
    lang: str = "fa-IR",
):
    """
    Connects to Microsoft PowerPoint via COM to enforce:
      1. Section & Flow Transitions.
      2. Master/Slide typography & RTL direction.
      3. Geometry-based cascading RTL entrance animations (icons + text).
      4. Optional PDF + per-slide PNG export for visual QA inspection.
    """
    if not HAS_COM:
        print("[Notice] pywin32 COM not available. Skipping PowerPoint COM runtime polish.", file=sys.stderr)
        return

    abs_path = os.path.abspath(pptx_path)
    ppt = win32com.client.Dispatch("PowerPoint.Application")
    prs = ppt.Presentations.Open(abs_path, ReadOnly=False, WithWindow=False)
    EFF_FADE, EFF_ZOOM, EFF_WIPE, DIR_RIGHT = 10, 23, 22, 3
    rtl_mode = language_uses_rtl(lang)
    lang_id = 1065 if rtl_mode else 1033

    try:
        for s_idx in range(1, prs.Slides.Count + 1):
            s = prs.Slides(s_idx)
            role = slide_roles[s_idx - 1] if (slide_roles and s_idx - 1 < len(slide_roles)) else "content"

            tr = s.SlideShowTransition
            if "divider" in role:
                tr.EntryEffect, tr.Duration = 2817, 0.5
            elif role in ("table", "diagram", "timeline", "four_col"):
                tr.EntryEffect, tr.Duration = 3844, 0.5
            else:
                tr.EntryEffect, tr.Duration = 3844, 0.4
            tr.AdvanceOnClick = True

            seq = s.TimeLine.MainSequence
            for i in range(seq.Count, 0, -1):
                seq.Item(i).Delete()

            shapes = [s.Shapes(i) for i in range(1, s.Shapes.Count + 1)]
            slide_h_pt = float(prs.PageSetup.SlideHeight)

            if role in ("cover", "divider", "divider_dark", "divider_yellow", "cross_bridge", "closing"):
                ordered = sorted(shapes, key=lambda x: x.Top)
                for k, sh in enumerate(ordered[:6]):
                    eff_id = EFF_ZOOM if (sh.Width < 130 and sh.Height < 130) else EFF_FADE
                    _add_anim_obj(seq, sh, eff_id, round(k * 0.14, 2), 0.38)
            else:
                n_cols = 2 if role == "two_col" else (3 if role == "three_col" else (4 if role in ("four_col", "timeline") else 1))
                slide_w_pt = float(prs.PageSetup.SlideWidth)
                col_w = slide_w_pt / n_cols

                for sh in shapes:
                    if sh.Top < 20 or sh.Top > slide_h_pt - 24:
                        continue  # keep edge decorative stripes static
                    if sh.Width > slide_w_pt * 0.85 and sh.Height > slide_h_pt * 0.80:
                        continue  # keep full-bleed background photos static

                    if sh.Top < 105:
                        _add_anim_obj(seq, sh, EFF_ZOOM if sh.Width < 70 else EFF_FADE, 0.00, 0.35)
                    elif sh.Height < 5:
                        _add_anim_obj(seq, sh, EFF_WIPE, 0.12, 0.35, direction=DIR_RIGHT)
                    elif n_cols > 1:
                        cx = sh.Left + sh.Width / 2.0
                        col_ltr = min(n_cols - 1, max(0, int(cx / col_w)))
                        col_idx = ((n_cols - 1) - col_ltr) if rtl_mode else col_ltr
                        delay = 0.20 + col_idx * 0.24
                        eff_id = EFF_ZOOM if (sh.Width < 120 and sh.Height < 120) else EFF_FADE
                        _add_anim_obj(seq, sh, eff_id, round(delay, 2), 0.36)
                    else:
                        delay = 0.22 if sh.Left > (slide_w_pt * 0.4) else 0.38
                        eff_id = EFF_ZOOM if (sh.Width < 120 and sh.Height < 120) else EFF_FADE
                        _add_anim_obj(seq, sh, eff_id, delay, 0.38)

        prs.Save()

        if qa_pdf_path:
            Path(qa_pdf_path).parent.mkdir(parents=True, exist_ok=True)
            prs.SaveAs(os.path.abspath(qa_pdf_path), 32)  # ppSaveAsPDF
        if qa_png_dir:
            Path(qa_png_dir).mkdir(parents=True, exist_ok=True)
            for s_idx in range(1, prs.Slides.Count + 1):
                out_png = os.path.join(os.path.abspath(qa_png_dir), f"slide_{s_idx:02d}.png")
                prs.Slides(s_idx).Export(out_png, "PNG", 1280, 720)
    finally:
        prs.Close()
        ppt.Quit()


def duplicate_template_slides(template_pptx: str, slide_numbers: List[int], staged_pptx: str) -> None:
    """Phase A: Duplicates selected 1-based template slides natively via COM and removes originals."""
    if not HAS_COM:
        raise RuntimeError("PowerPoint COM (pywin32) is required for native slide duplication.")
    shutil.copyfile(template_pptx, staged_pptx)
    app = win32com.client.Dispatch("PowerPoint.Application")
    prs = app.Presentations.Open(os.path.abspath(staged_pptx), ReadOnly=False, WithWindow=False)
    try:
        orig_count = prs.Slides.Count
        for idx, t_idx in enumerate(slide_numbers):
            dup = prs.Slides(int(t_idx)).Duplicate()
            dup.Item(1).MoveTo(orig_count + idx + 1)
        for i in range(orig_count, 0, -1):
            prs.Slides(i).Delete()
        prs.Save()
    finally:
        prs.Close()
        app.Quit()


def _pick_header_and_badge(slide, slide_w_in: float) -> Tuple[Optional[Any], Optional[Any]]:
    top_text = [sh for sh in slide.shapes if sh.has_text_frame and sh.top < Inches(1.45)]
    badge = next((sh for sh in top_text if sh.width < Inches(1.2) and sh.height < Inches(1.0)), None)
    title_cands = [sh for sh in top_text if sh is not badge and sh.width >= Inches(2.5)]
    title_sh = max(title_cands, key=lambda x: x.width) if title_cands else None
    return title_sh, badge


def populate_deck_from_spec(
    deck_spec_path: str | Path,
    template_pptx_path: str | Path,
    output_pptx_path: str | Path,
    audit_json_path: Optional[str | Path] = None,
    qa_pdf_path: Optional[str | Path] = None,
    qa_png_dir: Optional[str | Path] = None,
) -> Path:
    """Runs the full 3-phase pipeline from deck_spec.json + template .pptx."""
    spec = json.loads(Path(deck_spec_path).read_text(encoding="utf-8"))
    slides_spec: List[Dict[str, Any]] = spec["slides"]
    theme = {**DEFAULT_THEME, **spec.get("theme", {})}
    lang = spec.get("language", "fa-IR")
    font_name = theme.get("font_fa", "Yekan Bakh")

    audit = json.loads(Path(audit_json_path).read_text(encoding="utf-8")) if audit_json_path else None
    icon_bank = audit.get("icon_bank", []) if audit else []
    icon_cursor = 0

    out_p = Path(output_pptx_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    staged_p = out_p.with_name(f"{out_p.stem}_staged.pptx")

    # Phase A: Native Slide Duplication
    template_nums = [int(s["template_slide"]) for s in slides_spec]
    duplicate_template_slides(str(template_pptx_path), template_nums, str(staged_p))

    # Phase B: Spatial Population
    prs = pptx.Presentation(str(staged_p))
    tpl_prs = pptx.Presentation(str(template_pptx_path))
    slide_w_in = prs.slide_width / 914400.0
    roles: List[str] = []

    for idx, s_spec in enumerate(slides_spec):
        slide = prs.slides[idx]
        role = s_spec.get("role", "content")
        roles.append(role)
        badge_num = str(s_spec.get("badge", s_spec.get("slide_id", idx + 1)))

        if s_spec.get("script"):
            slide.notes_slide.notes_text_frame.text = s_spec["script"]

        # Icon rotation from icon_bank if custom_icons specified or auto_rotate_icons enabled
        if s_spec.get("custom_icons"):
            swap_icons_xml(slide, [tuple(x) for x in s_spec["custom_icons"]], tpl_prs)
        elif s_spec.get("auto_rotate_icons") and icon_bank:
            n_slots = len([
                sh for sh in slide.shapes
                if sh.shape_type == int(MSO_SHAPE_TYPE.GROUP)
                and Inches(0.25) <= sh.width <= Inches(1.6)
                and Inches(0.25) <= sh.height <= Inches(1.6)
                and sh.top >= Inches(1.2)
            ])
            if n_slots > 0:
                refs = []
                for _ in range(n_slots):
                    ic = icon_bank[icon_cursor % len(icon_bank)]
                    refs.append((ic["slide_num"], ic["shape_idx"]))
                    icon_cursor += 1
                swap_icons_xml(slide, refs, tpl_prs)

        title_sh, badge_sh = _pick_header_and_badge(slide, slide_w_in)
        if badge_sh and role not in ("cover", "closing"):
            set_clean_text(badge_sh, badge_num, title_size=18, title_color=theme["charcoal"], align="ctr", font_name=font_name, space_after=0, lang=lang)

        if role == "big_stat" and title_sh:
            set_clean_text(title_sh, s_spec.get("stat", s_spec.get("title", "")), title_size=26, title_color=theme["charcoal"], align="ctr", font_name=font_name, space_after=0, lang=lang)
            sub_sh = next((sh for sh in slide.shapes if sh.has_text_frame and sh is not title_sh and sh.top >= Inches(2.5)), None)
            if sub_sh and s_spec.get("subtitle"):
                set_clean_text(sub_sh, s_spec["subtitle"], title_size=14, title_color="FFFFFF", align="r", font_name=font_name, lang=lang)

        elif role == "table":
            if title_sh and s_spec.get("title"):
                set_clean_text(title_sh, s_spec["title"], title_size=20, title_color="FFFFFF", align="r", font_name=font_name, lang=lang)
            for sh in list(slide.shapes):
                if sh.has_table or (sh.top >= Inches(1.3) and sh.width >= Inches(5.0)):
                    remove_shape(sh)
            if s_spec.get("table"):
                build_rtl_table(slide, s_spec["table"], theme=theme, lang=lang)

        elif role == "diagram" and s_spec.get("diagram_path"):
            if title_sh and s_spec.get("title"):
                set_clean_text(title_sh, s_spec["title"], title_size=19, title_color="FFFFFF", align="r", font_name=font_name, lang=lang)
            for sh in list(slide.shapes):
                if sh is not title_sh and sh is not badge_sh and sh.top >= Inches(1.2) and sh.width >= Inches(4.0):
                    remove_shape(sh)
            d_path = s_spec["diagram_path"]
            with Image.open(d_path) as im:
                pw, ph = im.size
            max_w, max_h = 8.90, 3.92
            scale = min(max_w / pw, max_h / ph)
            w_in, h_in = pw * scale, ph * scale
            slide.shapes.add_picture(d_path, Inches((slide_w_in - w_in) / 2.0), Inches(1.18 + (max_h - h_in) / 2.0), Inches(w_in), Inches(h_in))

        elif role == "closing":
            for sh in list(slide.shapes):
                if sh.has_text_frame and any(k in sh.text.lower() for k in ("attribution", "credits", "slidesgo", "freepik")):
                    remove_shape(sh)
            text_shs = sorted([sh for sh in slide.shapes if sh.has_text_frame], key=lambda x: x.top)
            if text_shs and s_spec.get("title"):
                set_clean_text(text_shs[0], s_spec["title"], title_size=32, title_color=theme["charcoal"], align="ctr", font_name=font_name, lang=lang)
            if len(text_shs) > 1 and s_spec.get("subtitle"):
                set_clean_text(text_shs[1], s_spec["subtitle"], title_size=15, title_color=theme["charcoal"], align="ctr", font_name=font_name, lang=lang)

        else:
            if title_sh and s_spec.get("title"):
                set_clean_text(title_sh, s_spec["title"], title_size=21, title_color=theme["charcoal"], align="r", font_name=font_name, lang=lang)
            body_shs = sorted(
                [sh for sh in slide.shapes if sh.has_text_frame and sh is not title_sh and sh is not badge_sh and sh.top >= Inches(1.4)],
                key=lambda x: (round(x.top / 914400.0, 1), -x.left),
            )
            if s_spec.get("bullets") and body_shs:
                bullets = [f"• {b}" for b in s_spec["bullets"]]
                set_clean_text(body_shs[0], bullets, title_size=13.5, title_color=theme["charcoal"], align="r", font_name=font_name, space_after=6, no_bullet=True, lang=lang)
            elif s_spec.get("subtitle") and body_shs:
                set_clean_text(body_shs[0], s_spec["subtitle"], title_size=13.5, title_color=theme["charcoal"], align="r", font_name=font_name, lang=lang)

    purge_empty_placeholders(prs)
    prs.save(str(out_p))

    # Phase C: COM Animations + QA PDF/PNG Export
    apply_com_polish_and_animations(
        str(out_p),
        font_name=font_name,
        slide_roles=roles,
        qa_pdf_path=str(qa_pdf_path) if qa_pdf_path else None,
        qa_png_dir=str(qa_png_dir) if qa_png_dir else None,
        lang=lang,
    )
    if staged_p.exists():
        staged_p.unlink()
    return out_p


def main() -> None:
    parser = argparse.ArgumentParser(description="PPT_Saz v8.0 Native Template Stager")
    parser.add_argument("--spec", help="Path to deck_spec.json")
    parser.add_argument("--template", help="Path to user/Slidesgo .pptx template")
    parser.add_argument("--output", help="Output .pptx path")
    parser.add_argument("--audit", help="Optional template_audit.json path")
    parser.add_argument("--qa-pdf", help="Optional QA PDF output path")
    parser.add_argument("--qa-png-dir", help="Optional QA slide PNG directory")
    args = parser.parse_args()

    if args.spec and args.template and args.output:
        out = populate_deck_from_spec(
            args.spec, args.template, args.output,
            audit_json_path=args.audit, qa_pdf_path=args.qa_pdf, qa_png_dir=args.qa_png_dir,
        )
        print(f"Built presentation -> {out}")
    else:
        print("Native Slidesgo Hybrid PPTX Stager (v8.0) loaded successfully.")


if __name__ == "__main__":
    main()
