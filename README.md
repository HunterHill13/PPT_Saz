# 🚀 PPT_Saz (v8.0) — اسکیل هوشمند و نیتیو تولید پاورپوینت با هوش مصنوعی

<p align="center">
  <b>تولید خودکار ارائه‌های حرفه‌ای، آکادمیک و ۱۰۰٪ قابل ویرایش در مایکروسافت پاورپوینت (.pptx)</b><br>
  ممیزی کامل تمپلیت‌های Slidesgo، چرخش غیرتکراری آیکون‌ها، تایپوگرافی بسته‌بندی‌شده «یکان‌بخ» (Yekan Bakh)، ایزوله‌سازی قطعی BiDi/فرمول‌ها، انیمیشن‌های آبشاری RTL، کنترل کیفیت بصری PDF/PNG و کتابچه راهنمای چندنفره سخنران
</p>

---

## 🌟 ویژگی‌های کلیدی نسخه ۸.۰ (v8.0)

1. **ممیزی خودکار و کامل تمپلیت (`template_auditor.py`):**
   - هر فایل `.pptx` ورودی (مانند تمپلیت‌های Slidesgo) را به صورت کامل اسکن کرده و `template_audit.json` می‌سازد.
   - کهن‌الگوهای اسلایدها (`cover`, `divider`, `big_stat`, `two_col`, `three_col`, `four_col`, `timeline`, `table`, `photo_frame`, `content`, `closing`, `icon_bank`) و مختصات مکانی دقیق اسلات‌ها را استخراج می‌کند.
   - **بانک کامل آیکون‌ها:** تمام آیکون‌های وکتوری اسلایدهای انتهایی تمپلیت را استخراج کرده و با چرخش غیرتکراری (`auto_rotate_icons`) در اسلایدهای محتوایی جایگذاری می‌کند.
2. **تایپوگرافی پیش‌فرض `Yekan Bakh` (بسته‌بندی‌شده در مخزن):**
   - تمام فایل‌های `YekanBakh-*.ttf` درون مسیر `assets/fonts/` قرار دارند تا نمودارها و کتابچه راهنما روی هر سیستمی بدون وابستگی خارجی رندر شوند و در XML پاورپوینت نیز تگ‌های `<a:latin>`, `<a:cs>`, `<a:ea>` تنظیم گردند.
3. **ایزوله‌سازی قطعی BiDi و فرمول‌های علمی/آماری:**
   - جداسازی خودکار عبارات انگلیسی، اعداد، توان‌های یونی‌کد (`²³`)، حروف یونانی (`αβ`) و عملگرهای ریاضی (`±≤≥×|`) درون متن فارسی با ایزوله‌سازهای `\u2066...\u2069` و `lang="en-US"`.
   - تشخیص خودکار خطوط تماماً فرمولی/آماری (مانند `r = 0.52 | R² = 0.61 | 2.4×`) و تنظیم `rtl="0"` در سطح پاراگراف برای جلوگیری از معکوس شدن معادلات.
4. **رندر نمودارهای شفاف ۳۰۰ DPI (`diagram_renderer.py`):**
   - تبدیل نمودارهای HTML/CSS/SVG پیچیده (فلوچارت‌ها، ساختارهای سلسله‌مراتبی و...) به تصاویر PNG شفاف با مقیاس `2.5x` و فونت `Yekan Bakh` از طریق Playwright.
5. **استیجینگ نیتیو، تصاویر متناسب با فریم و انیمیشن‌های RTL (`native_template_stager.py`):**
   - تکثیر مستقیم اسلایدهای تمپلیت با COM (`Duplicate()` / `MoveTo()`) بدون پوشاندن گرافیک‌های اصیل تمپلیت با باکس‌های کدر.
   - برش مرکزگرای تصاویر (`crop_to_aspect`) متناسب با فریم‌های عکس تمپلیت (فقط در اسلایدهای نیازمند تصویر).
   - جداول راست‌چین (`<a:tblPr rtl="1">`) با هدر سرمه‌ای، ستون شاخص متمایز و ردیف‌های زبرا.
   - انیمیشن‌های ورودی آبشاری از **راست به چپ (RTL)** بر اساس مختصات هندسی (`Zoom` برای آیکون‌ها، `Wipe` برای خطوط جداکننده و `Fade` برای متن‌ها) + خروجی خودکار `qa_deck.pdf` و `slide_XX.png` برای کنترل کیفیت بصری پیش از تحویل.
6. **کتابچه راهنمای جامع سخنران چندنفره (`speaker_guide_generator.py`):**
   - تولید هم‌زمان **HTML تعاملی** (با نوار فیلتر ارائه‌دهندگان) و **PDF چاپی A4**.
   - تفکیک اعضای ارائه‌دهنده (به ترتیب اجرا) و اعضای غیرارائه‌دهنده، زمان‌بندی دقیق اسلایدها، نشان «اختیاری در صورت کمبود وقت»، خلاصه محتوای اسلاید، متن گفتاری واژه‌به‌واژه، سرنخ تحویل نوبت (`Handoff Cue`) و بانک پرسش‌وپاسخ هر فصل.
7. **کشف خودکار تمپلیت‌های رایگان Slidesgo (`slidesgo_crawler.py`):**
   - در صورت نداشتن تمپلیت، ۵ تمپلیت رایگان مرتبط از Slidesgo را پیشنهاد می‌دهد.

---

## 🏗️ معماری پایپ‌لاین (v8.0 Pipeline)

```text
دریافت ورودی پروژه (موضوع، سطح علمی مخاطب، زمان، فصل‌ها، اعضا/ارائه‌دهندگان، محدودیت تصاویر)
       │
       ▼
1. ممیزی کامل تمپلیت (scripts/template_auditor.py) ──► template_audit.json + icon_bank
       │
       ▼
2. رندر نمودارهای پیچیده (scripts/diagram_renderer.py) ──► Transparent 2.5x PNGs (Yekan Bakh)
       │
       ▼
3. استیجینگ نیتیو و انیمیشن RTL (scripts/native_template_stager.py)
   ├── Phase A: تکثیر نیتیو اسلایدهای تمپلیت via COM
   ├── Phase B: جایگذاری فضایی متون، آیکون‌های غیرتکراری، جداول RTL، تصاویر crop‌شده و ایزوله‌سازی BiDi
   └── Phase C: انیمیشن‌های آبشاری RTL + خروجی QA (qa_deck.pdf + slide_XX.png)
       │
       ▼
4. گیت کنترل کیفیت بصری (Visual QA Gate) ──► بررسی PDF/PNG و رفع سرریز یا هم‌پوشانی
       │
       ▼
5. تولید کتابچه راهنمای سخنران (scripts/speaker_guide_generator.py) ──► HTML + A4 PDF
```

---

## 📁 ساختار پوشه‌ها

```text
PPT_Saz/
├── SKILL.md                          # دستورالعمل و قوانین ۱۰‌گانه اسکیل برای ایجنت‌های هوش مصنوعی
├── README.md                         # مستندات پروژه
├── requirements.txt                  # وابستگی‌های پایتون
├── assets/
│   └── fonts/                        # فایل‌های فونت YekanBakh-*.ttf
├── scripts/
│   ├── template_auditor.py           # ممیزی تمپلیت و استخراج بانک آیکون‌ها
│   ├── diagram_renderer.py           # رندر نمودارهای HTML به PNG شفاف ۳۰۰ DPI
│   ├── native_template_stager.py     # موتور ۳فازی ساخت PPTX نیتیو، BiDi، انیمیشن RTL و QA
│   ├── speaker_guide_generator.py    # تولید کتابچه راهنمای سخنران (HTML + PDF)
│   ├── slidesgo_crawler.py           # جستجو و پیشنهاد تمپلیت‌های رایگان Slidesgo
│   ├── language_tags.py              # تشخیص زبان و جهت (BCP-47 / RTL)
│   └── ...                           # ماژول‌های کمکی OOXML/SVG/Validation
├── presets/                          # پریست‌های تم و انیمیشن
└── templates/                        # الگوهای استایل و نمودار
```

---

## 📦 نصب و راه‌اندازی (Quick Start)

```powershell
git clone https://github.com/HunterHill13/PPT_Saz.git
cd PPT_Saz

# نصب وابستگی‌ها (با pip یا uv)
pip install -r requirements.txt
pip install python-pptx pillow playwright pywin32
playwright install chromium
```

> **نکته:** برای تکثیر نیتیو اسلایدها، انیمیشن‌های COM و خروجی QA به فرمت PDF/PNG، نصب **Microsoft PowerPoint** روی ویندوز (به همراه `pywin32`) مورد نیاز است.

---

## 💻 نحوه استفاده (Usage)

### ۱. اجرا از طریق خط فرمان:

```powershell
# ۱. ممیزی کامل تمپلیت ورودی
uv run --with python-pptx python scripts/template_auditor.py "template.pptx" -o template_audit.json

# ۲. رندر نمودارهای HTML (در صورت وجود فایل مشخصات نمودارها)
uv run --with playwright python scripts/diagram_renderer.py diagrams_spec.json

# ۳. ساخت کامل پاورپوینت نیتیو + انیمیشن‌های RTL + خروجی QA
uv run --with python-pptx --with pywin32 --with pillow python scripts/native_template_stager.py `
  --spec deck_spec.json `
  --template "template.pptx" `
  --audit template_audit.json `
  --output "presentation.pptx" `
  --qa-pdf qa_deck.pdf `
  --qa-png-dir qa_slides

# ۴. تولید کتابچه راهنمای سخنران (HTML + PDF)
uv run --with playwright python scripts/speaker_guide_generator.py `
  --spec deck_spec.json `
  --html "کتابچه_راهنمای_سخنران.html" `
  --pdf "کتابچه_راهنمای_سخنران.pdf"
```

### ۲. استفاده به عنوان اسکیل در Antigravity / Claude:
این مخزن را در مسیر اسکیل‌های خود (مثلاً `~/.gemini/config/skills/ppt-saz/`) قرار دهید و در چت بنویسید:
> «با اسکیل `ppt-saz` و این تمپلیت `.pptx`، یک ارائه ۶۰ دقیقه‌ای در ۵ فصل با فونت یکان‌بخ و کتابچه راهنمای سخنران بساز.»

---

## 📄 لایسنس و قدردانی

این پروژه تحت لایسنس **MIT** منتشر شده است.
