#!/usr/bin/env python3
"""
PPT_Saz v7.0 Text Bundle Exporter
Consolidates the entire PPT_Saz skill into at most 7 aggregated, clean text files
for easy inspection and review by external AI models without zip archive restrictions.
"""

import os
import sys
from pathlib import Path
from typing import Dict, List

PART_DESCRIPTIONS = {
    1: {
        "title": "Part 1: Core Skill Spec, Architecture, Research & Verification",
        "filename": "PPT_Saz_v7_Part1_Spec_Architecture_Research.txt",
        "description": "Master SKILL.md specification, architecture blueprints, research papers, and verification test suites.",
    },
    2: {
        "title": "Part 2: Slidesgo Engine, Native Stager & Presentation Core",
        "filename": "PPT_Saz_v7_Part2_Slidesgo_Engine_and_Core_Stager.txt",
        "description": "The v7.0 core stager (9 golden rules, Dubai RTL, table styling, placeholder purge), Slidesgo crawler, and presentation generators.",
    },
    3: {
        "title": "Part 3: Project Orchestration, Presets, Image Pipeline & Media",
        "filename": "PPT_Saz_v7_Part3_Orchestration_Presets_Media.txt",
        "description": "Theme presets JSON, project config, image generation & search pipelines, video/audio sync, and utilities.",
    },
    4: {
        "title": "Part 4: OOXML & Native PPTX Shape Engine",
        "filename": "PPT_Saz_v7_Part4_OOXML_and_Native_Shapes_Engine.txt",
        "description": "DrawingML shape data, geometry builders, and low-level pptx_ooxml manipulation modules.",
    },
    5: {
        "title": "Part 5: SVG to PPTX Conversion Engine (Core & DrawingML)",
        "filename": "PPT_Saz_v7_Part5_SVG_to_PPTX_Converter_Core.txt",
        "description": "Vector parser, DrawingML bridge, fills, borders, text, and native smart object converters.",
    },
    6: {
        "title": "Part 6: SVG to PPTX Package & OPC Builder",
        "filename": "PPT_Saz_v7_Part6_SVG_to_PPTX_Package_and_OPC.txt",
        "description": "Open Packaging Conventions (OPC), relationships, slide parts, and presentation packager.",
    },
    7: {
        "title": "Part 7: PPTX to SVG Extractor & Quality Audit Suite",
        "filename": "PPT_Saz_v7_Part7_PPTX_to_SVG_and_Quality_Suite.txt",
        "description": "Reverse extraction pipeline (pptx_to_svg), SVG finalizer, visual quality checkers, and compactors.",
    },
}

PART2_ROOT_SCRIPTS = {
    'scripts/slidesgo_crawler.py',
    'scripts/native_template_stager.py',
    'scripts/speaker_guide_generator.py',
    'scripts/presentation_generator.py',
    'scripts/custom_template_ingestor.py',
    'scripts/semantic_layout_director.py',
    'scripts/archetype_layouts.py',
    'scripts/infographic_layouts.py',
    'scripts/art_style_skins.py',
    'scripts/pptx_animations.py',
    'scripts/pptx_animation_presets.json',
    'scripts/pptx_transitions.py',
    'scripts/pptx_effects.py',
    'scripts/pptx_gradients.py',
    'scripts/pptx_embedded_fonts.py',
    'scripts/apply_template.py',
    'scripts/register_template.py',
    'scripts/template_preview_pptx.py',
    'scripts/template_text_slots.py',
}

def get_part_assignment(rel_posix: str) -> int:
    if not rel_posix.startswith('scripts/'):
        if rel_posix.startswith('presets/'):
            return 3
        return 1

    if rel_posix in PART2_ROOT_SCRIPTS:
        return 2

    if rel_posix.startswith('scripts/pptx_ooxml/') or rel_posix.startswith('scripts/pptx_shapes/'):
        return 4

    if (rel_posix.startswith('scripts/svg_to_pptx/drawingml/') or 
        rel_posix.startswith('scripts/svg_to_pptx/native_objects/') or 
        rel_posix == 'scripts/svg_to_pptx.py'):
        return 5

    if rel_posix.startswith('scripts/svg_to_pptx/'):
        return 6

    if (rel_posix.startswith('scripts/pptx_to_svg') or 
        rel_posix.startswith('scripts/svg_finalize/') or 
        rel_posix.startswith('scripts/svg_quality/') or 
        'compact_svg' in rel_posix or 
        'extract_svg' in rel_posix or 
        'finalize_svg' in rel_posix or 
        rel_posix.startswith('scripts/svg_')):
        return 7

    return 3


def build_text_bundles(source_repo: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    
    ignore_dirs = {'.git', '.venv', '__pycache__', 'output', 'projects', 'test_downloads', 'templates', 'bundle_export'}
    binary_exts = {'.pptx', '.png', '.jpg', '.jpeg', '.webp', '.ico', '.woff', '.woff2', '.ttf', '.otf', '.exe', '.dll', '.pyc', '.zip'}

    all_files = []
    for p in source_repo.rglob('*'):
        if p.is_file():
            if any(part in ignore_dirs for part in p.parts):
                continue
            if p.suffix.lower() in binary_exts:
                continue
            all_files.append(p)

    all_files.sort(key=lambda p: p.relative_to(source_repo).as_posix())
    
    # Partition files
    parts_map: Dict[int, List[Path]] = {i: [] for i in range(1, 8)}
    for p in all_files:
        rel = p.relative_to(source_repo).as_posix()
        p_num = get_part_assignment(rel)
        parts_map[p_num].append(p)

    # Generate Manifest for Part 1
    manifest_lines = [
        "================================================================================",
        "PPT_SAZ v7.0 — FULL SOURCE CODE & DOCUMENTATION CONSOLIDATED TEXT BUNDLE",
        "================================================================================",
        "System: Autonomous Slidesgo Hybrid & Multi-Dimensional Presentation Engine",
        f"Total Files Consolidated: {len(all_files)} files across 7 logical parts",
        "Packaging: Multi-Part Structured Plain Text (Zero-Zip AI-Ready Format)",
        "================================================================================",
        "",
        "TABLE OF CONTENTS ACROSS ALL 7 PARTS:",
        "--------------------------------------------------------------------------------",
    ]

    for p_num in range(1, 8):
        info = PART_DESCRIPTIONS[p_num]
        files = parts_map[p_num]
        total_bytes = sum(f.stat().st_size for f in files)
        manifest_lines.append(f"[{info['filename']}] ({len(files)} files, {total_bytes:,} bytes / {total_bytes/1024/1024:.2f} MB)")
        manifest_lines.append(f"   Scope: {info['description']}")
        manifest_lines.append("   Files:")
        for f in files:
            manifest_lines.append(f"     - {f.relative_to(source_repo).as_posix()} ({f.stat().st_size:,} bytes)")
        manifest_lines.append("")

    manifest_text = "\n".join(manifest_lines) + "\n"

    # Write each part
    written_bundles = []
    for p_num in range(1, 8):
        info = PART_DESCRIPTIONS[p_num]
        out_file = output_dir / info["filename"]
        files = parts_map[p_num]

        with open(out_file, "w", encoding="utf-8") as out:
            # Header
            out.write("================================================================================\n")
            out.write(f"PPT_SAZ v7.0 CONSOLIDATED SOURCE BUNDLE — {info['title'].upper()}\n")
            out.write("================================================================================\n")
            out.write(f"Description: {info['description']}\n")
            out.write(f"Files included in this part: {len(files)}\n")
            out.write("Format: Verbatim plain text with <<< START FILE >>> and <<< END FILE >>> markers.\n")
            out.write("================================================================================\n\n")

            if p_num == 1:
                out.write(manifest_text)
                out.write("\n" + "="*80 + "\n\n")

            # Verbatim file contents
            for f in files:
                rel = f.relative_to(source_repo).as_posix()
                sz = f.stat().st_size
                out.write("================================================================================\n")
                out.write(f"<<< START FILE: {rel} >>>\n")
                out.write(f"SIZE: {sz} bytes\n")
                out.write("================================================================================\n")
                
                try:
                    with open(f, "r", encoding="utf-8", errors="replace") as in_f:
                        content = in_f.read()
                    out.write(content)
                    if not content.endswith("\n"):
                        out.write("\n")
                except Exception as e:
                    out.write(f"[ERROR READING FILE: {e}]\n")

                out.write("================================================================================\n")
                out.write(f"<<< END FILE: {rel} >>>\n")
                out.write("================================================================================\n\n")

        actual_sz = out_file.stat().st_size
        written_bundles.append((out_file, len(files), actual_sz))
        print(f"Generated: {out_file.name:60} | {len(files):3} files | {actual_sz:>10,} bytes ({actual_sz/1024/1024:.2f} MB)")

    print(f"\nAll 7 bundles generated successfully in: {output_dir}")
    return written_bundles


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r'G:\دانشگاه\اسکیل تولید پاورپوینت')
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(r'G:\دانشگاه\ترم6\پاور رویداد ایده جوانی\بسته_کامل_اسکیل_پاورپوینت_PPT_Saz_v7')
    build_text_bundles(src, dst)
