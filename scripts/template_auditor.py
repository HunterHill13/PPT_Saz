#!/usr/bin/env python3
"""
Template Auditor (PPT_Saz v8.0)
Inspects every slide of any user-provided .pptx template (e.g., Slidesgo) and produces
template_audit.json containing:
  - Slide dimensions (inches)
  - Per-slide structural archetype classification (cover, divider, two_col, three_col,
    four_col, big_stat, timeline, table, photo_frame, content, closing, icon_bank)
  - Spatial coordinates and metadata for every shape (no hardcoded blind indices)
  - Photo frame inventory (with aspect ratios for crop_to_aspect)
  - Complete icon/graphic bank extracted from Slidesgo icon & resource slides
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import pptx
from pptx.enum.shapes import MSO_SHAPE_TYPE

EMU_PER_INCH = 914400.0

RESOURCE_KEYWORDS = (
    "icon", "icons", "alternative resources", "resources",
    "instructions for use", "fonts & colors", "infographic",
    "freepik", "storyset", "flaticon",
)

CLOSING_KEYWORDS = (
    "thanks", "thank you", "gracias", "obrigado", "merci",
    "سپاس", "ممنون", "پایان", "credits",
)


def _emu_to_in(val: int) -> float:
    return round(val / EMU_PER_INCH, 3)


def _max_font_pt(shape) -> float:
    if not shape.has_text_frame:
        return 0.0
    max_pt = 0.0
    for p in shape.text_frame.paragraphs:
        if p.font.size and p.font.size.pt > max_pt:
            max_pt = float(p.font.size.pt)
        for r in p.runs:
            if r.font.size and r.font.size.pt > max_pt:
                max_pt = float(r.font.size.pt)
    return max_pt


def _classify_slide(slide_num: int, slide, shapes_info: List[Dict[str, Any]], slide_w_in: float) -> str:
    layout_name = (slide.slide_layout.name or "").lower()
    all_text = " ".join(s["text"].lower() for s in shapes_info if s["text"])

    small_groups = [
        s for s in shapes_info
        if s["shape_type"] == int(MSO_SHAPE_TYPE.GROUP)
        and 0.15 <= s["width_in"] <= 1.6
        and 0.15 <= s["height_in"] <= 1.6
    ]
    if len(small_groups) >= 8 or any(k in all_text for k in RESOURCE_KEYWORDS):
        # Distinguish actual icon banks / resource slides from regular content slides
        if len(small_groups) >= 8 or "alternative resources" in all_text or "instructions for use" in all_text or "fonts & colors" in all_text:
            return "icon_bank"

    if slide_num == 1 or "title slide" in layout_name:
        return "cover"

    if any(k in all_text for k in CLOSING_KEYWORDS) and slide_num > 3:
        return "closing"

    if any(s["has_table"] for s in shapes_info):
        return "table"

    pics = [
        s for s in shapes_info
        if s["shape_type"] in (int(MSO_SHAPE_TYPE.PICTURE), int(MSO_SHAPE_TYPE.PLACEHOLDER))
        and s["width_in"] >= 2.0 and s["height_in"] >= 1.8
        and (s["shape_type"] == int(MSO_SHAPE_TYPE.PICTURE) or "picture" in s["placeholder_type"].lower())
    ]

    text_boxes = [s for s in shapes_info if s["text"]]
    max_pt = max((s["max_font_pt"] for s in text_boxes), default=0.0)

    if len(text_boxes) <= 3 and max_pt >= 26.0 and not pics:
        # Check if big_stat (short numeric/percent hero) vs divider
        short_big = [s for s in text_boxes if s["max_font_pt"] >= 32.0 and len(s["text"]) <= 25]
        if short_big and any(ch.isdigit() or ch in "%×" for ch in short_big[0]["text"]):
            return "big_stat"
        return "divider"

    if pics:
        return "photo_frame"

    # Column detection by clustering horizontal centers of mid-slide body boxes
    body_boxes = [
        s for s in text_boxes
        if s["top_in"] >= 1.4 and s["width_in"] <= slide_w_in * 0.55
    ]
    if len(body_boxes) >= 2:
        # Cluster x-centers within 0.8 inches
        centers = sorted(s["left_in"] + s["width_in"] / 2.0 for s in body_boxes)
        clusters: List[float] = []
        for c in centers:
            if not clusters or abs(c - clusters[-1]) > 0.85:
                clusters.append(c)
        if len(clusters) == 2:
            return "two_col"
        if len(clusters) == 3:
            return "three_col"
        if len(clusters) >= 4:
            # Check if staggered heights -> timeline
            tops = [round(s["top_in"], 1) for s in body_boxes]
            if len(set(tops)) >= 2 and len(clusters) >= 4:
                return "timeline"
            return "four_col"

    return "content"


def audit_template(pptx_path: str | Path, out_json_path: str | Path | None = None) -> Dict[str, Any]:
    pptx_path = Path(pptx_path)
    prs = pptx.Presentation(str(pptx_path))
    slide_w_in = _emu_to_in(prs.slide_width)
    slide_h_in = _emu_to_in(prs.slide_height)

    slides_out: List[Dict[str, Any]] = []
    icon_bank: List[Dict[str, Any]] = []
    archetype_index: Dict[str, List[int]] = {}

    for idx, slide in enumerate(prs.slides, start=1):
        shapes_info: List[Dict[str, Any]] = []
        for s_idx, sh in enumerate(slide.shapes):
            txt = sh.text_frame.text.strip().replace("\n", " | ") if sh.has_text_frame else ""
            ph_type = ""
            if sh.is_placeholder:
                try:
                    ph_type = str(sh.placeholder_format.type)
                except Exception:
                    ph_type = "PLACEHOLDER"

            info = {
                "shape_idx": s_idx,
                "name": sh.name,
                "shape_type": int(sh.shape_type),
                "is_placeholder": bool(sh.is_placeholder),
                "placeholder_type": ph_type,
                "has_table": bool(sh.has_table),
                "left_in": _emu_to_in(sh.left),
                "top_in": _emu_to_in(sh.top),
                "width_in": _emu_to_in(sh.width),
                "height_in": _emu_to_in(sh.height),
                "max_font_pt": _max_font_pt(sh),
                "text": txt[:140],
            }
            shapes_info.append(info)

        archetype = _classify_slide(idx, slide, shapes_info, slide_w_in)
        archetype_index.setdefault(archetype, []).append(idx)

        photo_frames = [
            {
                "shape_idx": s["shape_idx"],
                "left_in": s["left_in"],
                "top_in": s["top_in"],
                "width_in": s["width_in"],
                "height_in": s["height_in"],
                "aspect_ratio": round(s["width_in"] / max(s["height_in"], 0.01), 3),
            }
            for s in shapes_info
            if s["shape_type"] == int(MSO_SHAPE_TYPE.PICTURE)
            and s["width_in"] >= 2.0 and s["height_in"] >= 1.8
        ]

        if archetype == "icon_bank":
            for s in shapes_info:
                if (
                    s["shape_type"] == int(MSO_SHAPE_TYPE.GROUP)
                    and 0.15 <= s["width_in"] <= 1.6
                    and 0.15 <= s["height_in"] <= 1.6
                ):
                    icon_bank.append({
                        "slide_num": idx,
                        "shape_idx": s["shape_idx"],
                        "name": s["name"],
                        "left_in": s["left_in"],
                        "top_in": s["top_in"],
                        "width_in": s["width_in"],
                        "height_in": s["height_in"],
                    })

        slides_out.append({
            "slide_num": idx,
            "layout_name": slide.slide_layout.name,
            "archetype": archetype,
            "photo_frames": photo_frames,
            "shapes": shapes_info,
        })

    audit = {
        "template_path": str(pptx_path),
        "slide_width_in": slide_w_in,
        "slide_height_in": slide_h_in,
        "slide_count": len(prs.slides),
        "archetype_index": archetype_index,
        "icon_bank_count": len(icon_bank),
        "icon_bank": icon_bank,
        "slides": slides_out,
    }

    if out_json_path:
        out_p = Path(out_json_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    return audit


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a Slidesgo/custom .pptx template into template_audit.json")
    parser.add_argument("template_pptx", help="Path to the .pptx template file")
    parser.add_argument("-o", "--output", default="template_audit.json", help="Output JSON path")
    args = parser.parse_args()

    audit = audit_template(args.template_pptx, args.output)
    print(f"Audited {audit['slide_count']} slides ({audit['slide_width_in']}x{audit['slide_height_in']} in)")
    print("Archetypes:", json.dumps(audit["archetype_index"], ensure_ascii=False))
    print(f"Extracted {audit['icon_bank_count']} vector icons into icon_bank.")
    print(f"Saved -> {args.output}")


if __name__ == "__main__":
    main()
