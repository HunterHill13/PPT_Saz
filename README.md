<p align="center"><b>English</b> | <a href="README.fa.md">فارسی (Persian)</a></p>

# 🚀 PPT_Saz (v8.0) — AI Presentation Director & Native PowerPoint Studio

<p align="center">
  <b>Automated generation of academic, clinical, and professional 100% editable PowerPoint (.pptx) presentations</b><br>
  Full Slidesgo template auditing, non-repeating icon-bank rotation, bundled <b>Yekan Bakh</b> typography, deterministic BiDi & formula isolation, geometry-based RTL cascading animations, visual QA export, and multi-presenter speaker handbooks
</p>

---

## 🌟 Key Features in v8.0

1. **Full Template Auditing (`scripts/template_auditor.py`):**
   - Inspects every slide of any user-provided `.pptx` template (such as Slidesgo decks) and generates `template_audit.json`.
   - Classifies slide archetypes (`cover`, `divider`, `big_stat`, `two_col`, `three_col`, `four_col`, `timeline`, `table`, `photo_frame`, `content`, `closing`, `icon_bank`) and records exact spatial coordinates.
   - **Icon Bank Extraction:** Catalogs all vector icons from the template's icon/resource slides so `native_template_stager.py` can rotate through them without repetition (`auto_rotate_icons`).
2. **Bundled `Yekan Bakh` Typography (`assets/fonts/`):**
   - Bundles all 8 `YekanBakh-*.ttf` weights directly inside the repository so Playwright diagrams and speaker handbooks render identically across any machine, while PowerPoint XML explicitly sets `<a:latin>`, `<a:cs>`, and `<a:ea>`.
3. **Deterministic BiDi & Formula Isolation:**
   - Automatically isolates English terms, numbers, Unicode superscripts (`²³`), Greek letters (`αβ`), and math operators (`±≤≥×|`) inside RTL prose using Unicode directional isolates (`\u2066...\u2069`) and `lang="en-US"`.
   - Detects pure formula/metric lines (e.g., `r = 0.52 | R² = 0.61 | 2.4×`) and switches paragraph direction to `rtl="0"` so equations never scramble.
4. **High-DPI Transparent Diagram Rendering (`scripts/diagram_renderer.py`):**
   - Renders complex HTML/CSS/SVG diagrams (flowcharts, hierarchies, clinical schemas) to `2.5x` (~300 DPI) transparent PNGs with bundled `Yekan Bakh` `@font-face`.
5. **Native Staging, Aspect-Safe Photos & RTL Animations (`scripts/native_template_stager.py`):**
   - Duplicates template slides natively via PowerPoint COM (`Duplicate()` / `MoveTo()`) while preserving original vector artwork without flat boxy overlays.
   - Center-crops photos (`crop_to_aspect`) to match template photo frames (only on slides where photography adds value).
   - Generates RTL tables (`<a:tblPr rtl="1">`) with solid dark-teal headers, highlighted rightmost index columns, and zebra striping.
   - Applies geometry-based RTL cascading entrance animations (`Zoom` for icons, `Wipe` for dividers, `Fade` for text) and exports `qa_deck.pdf` + per-slide `slide_XX.png` for mandatory Visual QA before delivery.
6. **Multi-Presenter Speaker Handbook (`scripts/speaker_guide_generator.py`):**
   - Outputs both an interactive **HTML** guide (with presenter filter bar) and a print-ready **A4 PDF**.
   - Supports 1..N presenters (in speaking order) + non-presenting group member credits, slide timing ranges, *"optional if short on time"* badges, on-slide summaries, word-for-word scripts, handoff cues, and per-chapter Q&A.
7. **Slidesgo Free Template Discovery (`scripts/slidesgo_crawler.py`):**
   - Searches Slidesgo for free templates matching the presentation topic when no template is supplied.

---

## 🏗️ Pipeline Architecture

```text
Upfront Intake (Topic, Audience Level, Duration, Chapters, Presenters/Group Members, Image Constraints)
       │
       ▼
1. Template Audit (scripts/template_auditor.py) ──► template_audit.json + icon_bank
       │
       ▼
2. Diagram Rendering (scripts/diagram_renderer.py) ──► Transparent 2.5x PNGs (Yekan Bakh)
       │
       ▼
3. Native Staging & RTL Animations (scripts/native_template_stager.py)
   ├── Phase A: Native template slide duplication via COM
   ├── Phase B: Spatial population, icon rotation, RTL tables, cropped photos & BiDi isolation
   └── Phase C: Geometry-based RTL animations + QA export (qa_deck.pdf + slide_XX.png)
       │
       ▼
4. Mandatory Visual QA Gate ──► Inspect PDF/PNGs and fix any overflow or overlap
       │
       ▼
5. Speaker Handbook Generation (scripts/speaker_guide_generator.py) ──► Interactive HTML + A4 PDF
```

---

## 📁 Repository Structure

```text
PPT_Saz/
├── README.md                         # English documentation
├── README.fa.md                      # Persian documentation (مستندات فارسی)
├── SKILL.md                          # AI Agent Skill instructions & 10 quality rules
├── requirements.txt                  # Python dependencies
├── assets/
│   └── fonts/                        # Bundled YekanBakh-*.ttf font files
└── scripts/
    ├── template_auditor.py           # Template archetype & icon-bank auditor
    ├── diagram_renderer.py           # Playwright HTML-to-PNG diagram renderer
    ├── native_template_stager.py     # 3-phase native PPTX stager, BiDi fixer, COM animator & QA
    ├── speaker_guide_generator.py    # Multi-presenter HTML + PDF speaker handbook generator
    ├── slidesgo_crawler.py           # Free Slidesgo template discovery
    └── language_tags.py              # BCP-47 & RTL language helpers
```

---

## 📦 Installation (Quick Start)

```powershell
git clone https://github.com/HunterHill13/PPT_Saz.git
cd PPT_Saz

pip install -r requirements.txt
pip install python-pptx pillow playwright pywin32
playwright install chromium
```

> **Note:** Native slide duplication, COM animations, and PDF/PNG QA export require **Microsoft PowerPoint** on Windows with `pywin32`.

---

## 💻 Usage

### 1. Command Line Pipeline

```powershell
# 1. Audit your .pptx template
uv run --with python-pptx python scripts/template_auditor.py "template.pptx" -o template_audit.json

# 2. Render complex HTML diagrams (if needed)
uv run --with playwright python scripts/diagram_renderer.py diagrams_spec.json

# 3. Build native PPTX + RTL animations + QA PDF/PNGs
uv run --with python-pptx --with pywin32 --with pillow python scripts/native_template_stager.py `
  --spec deck_spec.json `
  --template "template.pptx" `
  --audit template_audit.json `
  --output "presentation.pptx" `
  --qa-pdf qa_deck.pdf `
  --qa-png-dir qa_slides

# 4. Generate Speaker Handbook (HTML + A4 PDF)
uv run --with playwright python scripts/speaker_guide_generator.py `
  --spec deck_spec.json `
  --html "speaker_handbook.html" `
  --pdf "speaker_handbook.pdf"
```

### 2. AI Skill Usage (Antigravity / Claude)
Place this repository in your skills directory (e.g. `~/.gemini/config/skills/ppt-saz/`) and prompt the agent:
> *"Using `ppt-saz` and this `.pptx` template, build a 60-minute presentation split into 5 chapters with Yekan Bakh typography and a speaker handbook."*

---

## 📄 License

This project is released under the **MIT License**.
