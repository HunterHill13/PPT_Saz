#!/usr/bin/env python3
"""
Comprehensive Speaker Guide Generator (PPT_Saz v7.0)
Generates publication-grade HTML and PDF speaker guides with:
  - Slide-by-slide word-for-word speech scripts (designed for inexperienced speakers).
  - Pacing & time management cues.
  - Body language & stage presence directives.
  - Preemptive Defense & Tough Jury Q&A Cheat Sheet.
"""

import os
import sys
from typing import List, Dict, Any

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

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
    """
    Builds a standalone HTML and PDF speaker handbook.
    """
    if golden_rules is None:
        golden_rules = [
            "قانون ارتباط چشمی مثلثی: نگاه خود را بین داور بالینی/فنی، داور اقتصادی و کل سالن تقسیم کنید.",
            "مدیریت زمان بی‌رحمانه: برای هر اسلاید میانگین ۳۰ تا ۴۵ ثانیه زمان صرف کنید و در اسلایدهای کلیدی مکث کنید.",
            "جادوی دموی زنده: تبلت یا نمونه کاربری را دست داور بگذارید؛ لمس محصول ۸۰٪ مسیر پذیرش ایده است.",
            "انرژی و لحن متغیر: بحران را با دغدغه‌مندی، راه‌حل را با انرژی و شادی، و متدولوژی را با طمأنینه علمی ارائه دهید.",
            "پرهیز از روخوانی: اسلاید پشت‌صحنه کلام شماست؛ هرگز متن اسلاید را کلمه‌به‌کلمه نخوانید.",
            "قانون ۳۰ ثانیه در پرسش‌وپاسخ: ادعای محوری + دلیل فنی + عدد یا رفرنس. هرگز وارد بحث فرسایشی نشوید.",
        ]

    slides_html = []
    for s in slides_data:
        s_num = s.get('number', '')
        s_title = s.get('title', '')
        s_time = s.get('time', '۳۰ ثانیه')
        s_concept = s.get('concept', '')
        s_script = s.get('script', '')
        s_body = s.get('body_language', 'ارتباط چشمی استوار و لحن قاطع.')
        s_trap = s.get('trap_defense', 'پاسخ کوتاه بر مبنای اعداد مستند اسلاید.')

        card = f"""
        <div class="slide-card">
            <div class="slide-header">
                <span class="slide-number">اسلاید {s_num}</span>
                <span class="slide-title-text">{s_title}</span>
                <span class="slide-time">{s_time}</span>
            </div>
            <div class="core-concept">
                <strong>مفهوم کلیدی برای ارائه‌دهنده:</strong> {s_concept}
            </div>
            <div class="speech-script">
                <strong>متن گفتاری واژه‌به‌واژه:</strong>
                «{s_script}»
            </div>
            <div class="meta-box">
                <div class="body-language">
                    <strong>زبان بدن و لحن:</strong> {s_body}
                </div>
                <div class="traps-defense">
                    <strong>پاسخ به سوالات احتمالی:</strong> {s_trap}
                </div>
            </div>
        </div>
        """
        slides_html.append(card)

    qa_html = []
    if top_qa:
        for qa in top_qa:
            qa_html.append(f"""
            <div class="slide-card" style="border-right: 4px solid #A65B6F;">
                <div style="font-weight: 800; color: #234155; margin-bottom: 8px;">پرسش داور: {qa.get('q', '')}</div>
                <div style="font-size: 9.5pt; line-height: 1.8; color: #334155;"><strong>پاسخ قاطع ۳۰ ثانیه‌ای:</strong> {qa.get('a', '')}</div>
            </div>
            """)

    rules_li = "".join([f"<li>{r}</li>" for r in golden_rules])
    qa_section = f'<div class="section-header">جعبه ابزار دفاع در برابر داوران (Tough Q&A)</div>{"".join(qa_html)}' if qa_html else ""

    html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>کتابچه جامع راهنمای سخنران — {project_title}</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;600;700;900&display=swap');
        @page {{
            size: A4;
            margin: 18mm 15mm 20mm 15mm;
            @bottom-center {{
                content: "صفحه " counter(page) " از " counter(pages);
                font-family: 'Dubai', 'Vazirmatn', Tahoma, sans-serif;
                font-size: 9pt;
                color: #718096;
            }}
        }}
        body {{
            font-family: 'Dubai', 'Vazirmatn', Tahoma, sans-serif;
            font-size: 9.8pt;
            line-height: 1.7;
            color: #2D3748;
            background-color: #FFFFFF;
            margin: 0; padding: 0;
            direction: rtl; text-align: justify;
        }}
        .cover-page {{
            text-align: center; padding: 40px 20px;
            page-break-after: always;
            border: 3px double #234155; border-radius: 12px;
            background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%);
        }}
        .cover-badge {{
            display: inline-block; background-color: #A65B6F; color: white;
            padding: 6px 18px; border-radius: 20px; font-size: 11pt; font-weight: 700; margin-bottom: 25px;
        }}
        .cover-title {{ color: #234155; font-size: 24pt; font-weight: 900; margin: 10px 0 15px; line-height: 1.3; }}
        .cover-subtitle {{ color: #4A5568; font-size: 13pt; font-weight: 600; margin-bottom: 25px; line-height: 1.6; }}
        .cover-meta {{
            margin-top: 35px; padding: 15px; background-color: #EDF2F7;
            border-radius: 8px; font-size: 10pt; color: #2D3748; line-height: 1.8;
            border-right: 4px solid #234155; text-align: right;
        }}
        .section-header {{
            background-color: #234155; color: #FFFFFF; padding: 10px 18px;
            border-radius: 6px; font-size: 13pt; font-weight: 700; margin-top: 30px; margin-bottom: 20px;
            page-break-after: avoid;
        }}
        .slide-card {{
            border: 1px solid #E2E8F0; border-radius: 8px; padding: 16px 20px;
            margin-bottom: 24px; background-color: #FFFFFF;
            box-shadow: 0 2px 4px rgba(0,0,0,0.02); page-break-inside: avoid;
        }}
        .slide-header {{
            display: flex; justify-content: space-between; align-items: center;
            border-bottom: 2px solid #EDF2F7; padding-bottom: 8px; margin-bottom: 12px;
        }}
        .slide-number {{ background-color: #234155; color: white; padding: 3px 10px; border-radius: 4px; font-weight: 700; font-size: 9pt; }}
        .slide-title-text {{ color: #234155; font-weight: 800; font-size: 11.5pt; flex-grow: 1; margin: 0 12px; }}
        .slide-time {{ background-color: #FEEBC8; color: #7B341E; padding: 3px 8px; border-radius: 4px; font-weight: 700; font-size: 8.5pt; }}
        .core-concept {{ background-color: #EBF8FF; border-right: 4px solid #3182CE; padding: 8px 12px; margin-bottom: 10px; font-size: 9.3pt; border-radius: 0 4px 4px 0; }}
        .speech-script {{ background-color: #F7FAFC; border-right: 4px solid #48BB78; padding: 10px 14px; margin-bottom: 10px; font-size: 9.8pt; line-height: 1.8; color: #1A202C; border-radius: 0 4px 4px 0; }}
        .meta-box {{ display: flex; gap: 15px; margin-top: 10px; }}
        .body-language {{ flex: 1; background-color: #EDF2F7; padding: 8px 12px; border-radius: 4px; font-size: 8.8pt; border-right: 3px solid #718096; }}
        .traps-defense {{ flex: 1; background-color: #FFF5F5; padding: 8px 12px; border-radius: 4px; font-size: 8.8pt; border-right: 3px solid #E53E3E; }}
    </style>
</head>
<body>
    <div class="cover-page">
        <div class="cover-badge">{event_title}</div>
        <div class="cover-title">کتابچه جامع و سناریوی واژه‌به‌واژه سخنران</div>
        <div class="cover-subtitle">{project_title}</div>
        <div style="margin: 30px auto; width: 80%; border-top: 1px dashed #CBD5E0;"></div>
        <div class="cover-meta">
            <strong>ارائه‌دهنده:</strong> {author_name}<br>
            <strong>رویکرد آموزشی:</strong> طراحی‌شده با این فرض که ارائه‌دهنده مطالب را به صورت صفر-تا-صد می‌آموزد و با متن‌های واژه‌به‌واژه و نشانه‌های زبان بدن برای دفاع قدرتمند آماده می‌شود.<br>
            <strong>تعداد اسلایدها:</strong> {len(slides_data)} اسلاید در ساختار پیوسته و متوالی.
        </div>
    </div>

    <div class="section-header">اصول طلایی سخنران در روز ارائه</div>
    <div class="slide-card">
        <ol style="margin: 0; padding-right: 20px; line-height: 2;">
            {rules_li}
        </ol>
    </div>

    <div class="section-header">سناریوی گام‌به‌گام و واژه‌به‌واژه اسلایدها</div>
    {"".join(slides_html)}

    {qa_section}
</body>
</html>
"""
    with open(output_html_path, 'w', encoding='utf-8') as f:
        f.write(html)
        
    if output_pdf_path and HAS_PLAYWRIGHT:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_content(html, wait_until='networkidle')
                page.pdf(
                    path=output_pdf_path,
                    format='A4',
                    print_background=True,
                    margin={'top': '18mm', 'bottom': '20mm', 'left': '15mm', 'right': '15mm'}
                )
                browser.close()
        except Exception as e:
            print(f"[Warning] Failed to render PDF via Playwright: {e}", file=sys.stderr)
            output_pdf_path = None
            
    return output_html_path, output_pdf_path

if __name__ == '__main__':
    print("Speaker Guide Generator loaded successfully.")
