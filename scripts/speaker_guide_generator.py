#!/usr/bin/env python3
"""
Comprehensive Speaker Guide Generator (PPT_Saz v8.0)
Generates publication-grade interactive HTML and A4 PDF speaker handbooks with:
  - Bundled Yekan Bakh @font-face typography (works offline on any machine).
  - Multi-presenter chapter grouping, presenter filter bar, and non-presenting member credits.
  - Per-slide timing (start_time -> end_time), optional-slide badges, on-slide summary,
    word-for-word speech scripts, handoff cues, and per-chapter Q&A cheat sheets.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FONT_DIR = SKILL_ROOT / "assets" / "fonts"

CH_COLORS = [
    "#234155",
    "#B84A4E",
    "#2B6CB0",
    "#B7791F",
    "#2F855A",
    "#6B46C1",
]


def _font_face_css(font_dir: Path = DEFAULT_FONT_DIR) -> str:
    weights = [
        ("YekanBakh-Light.ttf", 300),
        ("YekanBakh-Regular.ttf", 400),
        ("YekanBakh-SemiBold.ttf", 600),
        ("YekanBakh-Bold.ttf", 700),
        ("YekanBakh-ExtraBold.ttf", 800),
        ("YekanBakh-Black.ttf", 900),
    ]
    rules = []
    for fname, w in weights:
        fp = font_dir / fname
        if fp.exists():
            rules.append(
                f"@font-face {{ font-family: 'Yekan Bakh'; src: url('{fp.as_uri()}') format('truetype'); font-weight: {w}; font-style: normal; }}"
            )
    if not rules:
        rules.append("@font-face { font-family: 'Yekan Bakh'; src: local('Yekan Bakh'); }")
    return "\n".join(rules)


def _format_on_slide_summary(s: Dict[str, Any]) -> str:
    parts: List[str] = []
    if s.get("subtitle"):
        parts.append(f"<div class='mini-sub'>{s['subtitle']}</div>")
    if s.get("stat"):
        parts.append(f"<div class='mini-stat' dir='ltr'>{s['stat']}</div>")
    if s.get("bullets"):
        lis = "".join(f"<li>{b}</li>" for b in s["bullets"])
        parts.append(f"<ul class='mini-list'>{lis}</ul>")
    if s.get("cols"):
        lis = "".join(f"<li><b>{t}:</b> {b}</li>" for t, b in s["cols"])
        parts.append(f"<ul class='mini-list'>{lis}</ul>")
    if s.get("items"):
        lis = "".join(f"<li><b>{t}:</b> {b}</li>" for t, b in s["items"])
        parts.append(f"<ul class='mini-list'>{lis}</ul>")
    if s.get("steps"):
        lis = "".join(f"<li><b>{t}:</b> {b}</li>" for t, b in s["steps"])
        parts.append(f"<ul class='mini-list'>{lis}</ul>")
    if s.get("right_title"):
        parts.append(
            f"<ul class='mini-list'><li><b>{s['right_title']}:</b> {s.get('right_body', '')}</li>"
            f"<li><b>{s.get('left_title', '')}:</b> {s.get('left_body', '')}</li></ul>"
        )
    if s.get("table"):
        rows = s["table"]
        th = "".join(f"<th>{c}</th>" for c in rows[0])
        trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[1:])
        parts.append(f"<table class='mini-tbl'><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>")
    if s.get("diagram_path"):
        parts.append("<div class='mini-sub'>[نمودار تمام‌صفحه باکیفیت ۳۰۰ DPI روی اسلاید]</div>")
    return "".join(parts)


def _render_pdf_from_html_file(html_path: Path, pdf_path: Path) -> Optional[Path]:
    if not HAS_PLAYWRIGHT:
        print("[Warning] Playwright not installed; skipping PDF export.", file=sys.stderr)
        return None
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(html_path.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            margin={"top": "14mm", "bottom": "14mm", "left": "12mm", "right": "12mm"},
        )
        browser.close()
    return pdf_path


def build_handbook_from_spec(
    deck_spec_path: str | Path,
    output_html_path: str | Path,
    output_pdf_path: Optional[str | Path] = None,
) -> Tuple[Path, Optional[Path]]:
    """Generates a multi-presenter or single-presenter speaker handbook from deck_spec.json."""
    spec = json.loads(Path(deck_spec_path).read_text(encoding="utf-8"))
    slides: List[Dict[str, Any]] = spec["slides"]
    title = spec.get("title", "کتابچه راهنمای سخنران")
    total_min = spec.get("duration_min") or sum(float(s.get("duration_min", 1.0)) for s in slides)
    presenters: List[Dict[str, Any]] = spec.get("presenters", [])
    non_presenting: List[str] = spec.get("non_presenting_members", [])

    # Group slides by chapter_idx (chapter 0 merges into chapter 1 if chapters >= 1 exist)
    chapter_ids = sorted({int(s.get("chapter_idx", 1)) for s in slides if int(s.get("chapter_idx", 1)) > 0})
    if not chapter_ids:
        chapter_ids = [1]

    presenter_by_ch: Dict[int, str] = {}
    for p in presenters:
        presenter_by_ch[int(p.get("chapter_idx", 1))] = p.get("name", "")

    chapters_html: List[str] = []
    filter_buttons: List[str] = [f'<button class="btn active" onclick="filterP(0, this)">همه ({total_min:.0f} دقیقه)</button>']

    for idx_c, ch_id in enumerate(chapter_ids):
        if idx_c == 0:
            ch_slides = [s for s in slides if int(s.get("chapter_idx", 1)) in (0, ch_id)]
        else:
            ch_slides = [s for s in slides if int(s.get("chapter_idx", 1)) == ch_id]
        if not ch_slides:
            continue

        ch_min = sum(float(s.get("duration_min", 1.0)) for s in ch_slides)
        color = CH_COLORS[idx_c % len(CH_COLORS)]
        pb_cls = "page-break" if idx_c > 0 else ""
        p_name = presenter_by_ch.get(ch_id) or ch_slides[0].get("presenter", "")
        ch_title = spec.get("chapter_titles", {}).get(str(ch_id), f"فصل {ch_id}")
        if p_name:
            banner_title = f"{ch_title} — ارائه‌دهنده: {p_name}"
            filter_buttons.append(f'<button class="btn" onclick="filterP({ch_id}, this)">{idx_c + 1}. {p_name}</button>')
        else:
            banner_title = ch_title

        cards_html: List[str] = []
        handoffs: List[str] = []
        qas: List[Any] = []
        for s in ch_slides:
            opt_badge = "<span class='badge-opt'>اختیاری در صورت کمبود وقت</span>" if s.get("optional") else ""
            s_id = s.get("slide_id", "")
            s_title = s.get("title", f"اسلاید {s_id}")
            on_slide = _format_on_slide_summary(s)
            t_range = ""
            if s.get("start_time") and s.get("end_time"):
                t_range = f"{s['start_time']} → {s['end_time']} ({s.get('duration_min', 1)} min)"
            elif s.get("duration_min"):
                t_range = f"{s['duration_min']} min"

            cards_html.append(f"""
            <div class="slide-card">
              <div class="card-hdr">
                <div class="card-title"><span class="s-num">اسلاید {s_id}</span> {s_title} {opt_badge}</div>
                {f'<div class="time-pill" dir="ltr">{t_range}</div>' if t_range else ''}
              </div>
              {f"<div class='on-slide-box'><div class='box-lbl'>خلاصه روی اسلاید:</div>{on_slide}</div>" if on_slide else ""}
              <div class="script-box">
                <div class="box-lbl">متن گفتاری واژه‌به‌واژه (Speaker Script):</div>
                <p>{s.get('script', '')}</p>
              </div>
            </div>
            """)
            if s.get("handoff_cue"):
                handoffs.append(s["handoff_cue"])
            if s.get("qa"):
                qas.extend(s["qa"])

        handoff_html = f"<div class='handoff-box'><b>تحویل نوبت (Handoff Cue):</b> {' '.join(handoffs)}</div>" if handoffs else ""
        qa_html = ""
        if qas:
            qa_items = ""
            for item in qas:
                q_txt, a_txt = (item[0], item[1]) if isinstance(item, (list, tuple)) else (item.get("q", ""), item.get("a", ""))
                qa_items += f"<div class='qa-item'><div class='q'>س: {q_txt}</div><div class='a'>ج: {a_txt}</div></div>"
            qa_html = f"<div class='qa-box'><h4>پرسش‌وپاسخ احتمالی داوران/استاد (بخش {ch_id})</h4>{qa_items}</div>"

        start_lbl = ch_slides[0].get("start_time", "")
        end_lbl = ch_slides[-1].get("end_time", "")
        span_lbl = f" | بازه: {start_lbl} تا {end_lbl}" if start_lbl and end_lbl else ""
        chapters_html.append(f"""
        <section class="chapter-sec {pb_cls}" data-presenter="{ch_id}">
          <div class="ch-banner" style="background:{color};">
            <div>
              <h2>{banner_title}</h2>
              <div class="ch-meta">{len(ch_slides)} اسلاید | بودجه زمانی: {ch_min:.1f} دقیقه{span_lbl}</div>
            </div>
          </div>
          {''.join(cards_html)}
          {handoff_html}
          {qa_html}
        </section>
        """)

    presenter_summary = ""
    if presenter_by_ch:
        items_p = " | ".join(f"{idx+1}) {presenter_by_ch[cid]}" for idx, cid in enumerate(chapter_ids) if presenter_by_ch.get(cid))
        presenter_summary += f"• <b>ارائه‌دهندگان:</b> {items_p}.<br>"
    if non_presenting:
        presenter_summary += f"• <b>سایر اعضای گروه (بدون نوبت ارائه):</b> {'، '.join(non_presenting)}.<br>"

    filter_bar_html = f'<div class="filters">{"".join(filter_buttons)}<button class="btn" onclick="window.print()">چاپ</button></div>' if len(chapter_ids) > 1 else '<div class="filters"><button class="btn" onclick="window.print()">چاپ</button></div>'

    html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<title>کتابچه راهنمای سخنران — {title}</title>
<style>
  {_font_face_css()}
  * {{ box-sizing: border-box; font-family: 'Yekan Bakh', Tahoma, sans-serif; }}
  body {{ margin: 0; padding: 0; background: #F4F6F8; color: #1F2933; line-height: 1.65; }}
  .topbar {{
    position: sticky; top: 0; z-index: 100; background: #2A2B2A; color: #FFFFFF;
    padding: 12px 24px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
    border-bottom: 4px solid #FCD55D;
  }}
  .topbar h1 {{ margin: 0; font-size: 18px; color: #FCD55D; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .btn {{
    background: #3E403E; color: #fff; border: 1px solid #666; border-radius: 8px;
    padding: 6px 12px; cursor: pointer; font-size: 13px; font-weight: 600;
  }}
  .btn.active, .btn:hover {{ background: #FCD55D; color: #2A2B2A; border-color: #FCD55D; }}
  .container {{ max-width: 960px; margin: 20px auto; padding: 0 18px 40px; }}
  .hero-note {{
    background: #FFF9E6; border: 1.5px solid #FCD55D; border-right: 6px solid #2A2B2A;
    border-radius: 10px; padding: 14px 18px; margin-bottom: 22px; font-size: 14px;
  }}
  .ch-banner {{
    color: #FFFFFF; padding: 14px 20px; border-radius: 12px; margin-bottom: 16px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  }}
  .ch-banner h2 {{ margin: 0 0 4px; font-size: 19px; }}
  .ch-meta {{ font-size: 13px; opacity: 0.92; }}
  .slide-card {{
    background: #FFFFFF; border: 1px solid #DCE2E8; border-radius: 10px;
    padding: 14px 18px; margin-bottom: 14px; page-break-inside: avoid;
  }}
  .card-hdr {{
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
    border-bottom: 1.5px solid #EEF2F5; padding-bottom: 8px; margin-bottom: 10px;
  }}
  .card-title {{ font-size: 16px; font-weight: 700; color: #234155; }}
  .s-num {{
    display: inline-block; background: #2A2B2A; color: #FCD55D;
    padding: 2px 9px; border-radius: 6px; font-size: 13px; margin-left: 6px;
  }}
  .badge-opt {{
    display: inline-block; background: #FEEBC8; color: #9C4221; border: 1px solid #F6AD55;
    padding: 1px 8px; border-radius: 12px; font-size: 12px; margin-right: 6px;
  }}
  .time-pill {{
    background: #EBF1F5; color: #234155; padding: 3px 10px; border-radius: 20px;
    font-size: 12.5px; font-weight: 700;
  }}
  .on-slide-box {{
    background: #F8FAFC; border-right: 4px solid #CBD5E1; padding: 8px 12px;
    border-radius: 6px; margin-bottom: 10px; font-size: 13px;
  }}
  .box-lbl {{ font-size: 12px; font-weight: 700; color: #475569; margin-bottom: 4px; }}
  .mini-list {{ margin: 4px 0 0; padding-right: 18px; }}
  .mini-stat {{ font-weight: 700; color: #234155; text-align: center; font-size: 14px; }}
  .mini-tbl {{ width: 100%; border-collapse: collapse; font-size: 11.5px; margin-top: 4px; }}
  .mini-tbl th {{ background: #234155; color: #fff; padding: 4px 6px; text-align: right; }}
  .mini-tbl td {{ border: 1px solid #CBD5E1; padding: 4px 6px; }}
  .mini-tbl tr:nth-child(even) td {{ background: #F1F5F8; }}
  .script-box p {{ margin: 0; font-size: 14.5px; color: #111827; text-align: justify; }}
  .handoff-box {{
    background: #E6FFFA; border: 1.5px solid #38B2AC; border-right: 6px solid #285E61;
    border-radius: 10px; padding: 12px 16px; margin: 14px 0; font-size: 14.5px; page-break-inside: avoid;
  }}
  .qa-box {{
    background: #FFF5F5; border: 1.5px solid #FEB2B2; border-radius: 10px;
    padding: 12px 16px; margin-bottom: 24px; page-break-inside: avoid;
  }}
  .qa-box h4 {{ margin: 0 0 8px; color: #9B2C2C; font-size: 15px; }}
  .qa-item {{ margin-bottom: 8px; font-size: 13.5px; }}
  .qa-item .q {{ font-weight: 700; color: #742A2A; }}
  .qa-item .a {{ color: #2D3748; margin-top: 2px; }}
  @media print {{
    body {{ background: #FFFFFF; }}
    .topbar {{ display: none; }}
    .container {{ max-width: 100%; margin: 0; padding: 0; }}
    .page-break {{ page-break-before: always; }}
  }}
</style>
</head>
<body>
<div class="topbar">
  <h1>کتابچه راهنمای سخنران | {title}</h1>
  {filter_bar_html}
</div>
<div class="container">
  <div class="hero-note">
    <b>ساختار ارائه ({len(slides)} اسلاید / {total_min:.0f} دقیقه):</b><br>
    {presenter_summary}
    در صورت کمبود وقت، اسلایدهای دارای برچسب <b>«اختیاری در صورت کمبود وقت»</b> را می‌توان بدون آسیب به انسجام علمی رد کرد. در نسخه PDF هر فصل از صفحه جدید آغاز می‌شود.
  </div>
  {''.join(chapters_html)}
</div>
<script>
function filterP(p, btn) {{
  document.querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.chapter-sec').forEach(sec => {{
    sec.style.display = (p === 0 || parseInt(sec.dataset.presenter) === p) ? 'block' : 'none';
  }});
}}
</script>
</body>
</html>"""

    out_html = Path(output_html_path)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")

    out_pdf = _render_pdf_from_html_file(out_html, Path(output_pdf_path)) if output_pdf_path else None
    return out_html, out_pdf


def build_speaker_guide(
    project_title: str,
    event_title: str,
    author_name: str,
    slides_data: List[Dict[str, Any]],
    output_html_path: str,
    output_pdf_path: Optional[str] = None,
    golden_rules: Optional[List[str]] = None,
    top_qa: Optional[List[Dict[str, str]]] = None,
) -> Tuple[str, Optional[str]]:
    """Legacy single-presenter API (upgraded to bundled Yekan Bakh typography)."""
    spec_slides = []
    for idx, s in enumerate(slides_data, start=1):
        spec_slides.append({
            "slide_id": s.get("number", idx),
            "chapter_idx": 1,
            "title": s.get("title", ""),
            "subtitle": s.get("concept", ""),
            "script": s.get("script", ""),
            "duration_min": 1.0,
            "qa": [[qa.get("q", ""), qa.get("a", "")]] if top_qa and idx == len(slides_data) else [],
        })
    tmp_spec = Path(output_html_path).with_suffix(".tmp_spec.json")
    tmp_spec.write_text(json.dumps({
        "title": f"{project_title} ({event_title})",
        "presenters": [{"chapter_idx": 1, "name": author_name}],
        "slides": spec_slides,
    }, ensure_ascii=False), encoding="utf-8")
    try:
        h, p = build_handbook_from_spec(tmp_spec, output_html_path, output_pdf_path)
        return str(h), (str(p) if p else None)
    finally:
        if tmp_spec.exists():
            tmp_spec.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate HTML + PDF Speaker Handbook from deck_spec.json")
    parser.add_argument("--spec", required=True, help="Path to deck_spec.json")
    parser.add_argument("--html", default="کتابچه_راهنمای_سخنران.html", help="Output HTML path")
    parser.add_argument("--pdf", default="کتابچه_راهنمای_سخنران.pdf", help="Output PDF path")
    args = parser.parse_args()

    h, p = build_handbook_from_spec(args.spec, args.html, args.pdf)
    print(f"Saved HTML handbook -> {h}")
    if p:
        print(f"Saved PDF handbook  -> {p}")


if __name__ == "__main__":
    main()
