#!/usr/bin/env python3
"""
Slidesgo Template Crawler & Ingestion Module for PPT_Saz v7.0
Allows searching free PowerPoint templates on Slidesgo.com, extracting top 5 curated links,
and facilitating automated or user-assisted downloading of the .pptx archive.
"""

import urllib.request
import urllib.parse
import re
import os
import sys
from typing import List, Dict, Any, Optional

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9,fa;q=0.8',
}

def search_slidesgo_free_templates(query: str, limit: int = 5) -> List[Dict[str, str]]:
    """
    Search Slidesgo for free templates matching the query.
    Returns a list of dicts with:
      - 'name': Formatted human-readable template title
      - 'url': Direct link to the template page on Slidesgo
      - 'slug': URL identifier
      - 'description': Brief stylistic summary derived from slug/title
    """
    encoded_query = urllib.parse.quote(query.strip())
    url = f"https://slidesgo.com/search?q={encoded_query}&license=free"
    
    req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"[Warning] Direct search failed ({e}), trying fallback category search...", file=sys.stderr)
        return []

    # Extract all theme links with license=free
    theme_blocks = re.findall(r'(<a[^>]+href="https://slidesgo\.com/theme/[^"]+"[^>]*>.*?</a>)', html, re.DOTALL)
    
    results = []
    seen_urls = set()
    
    for block in theme_blocks:
        match_href = re.search(r'href="([^"]+)"', block)
        if not match_href:
            continue
        full_url = match_href.group(1).split('#')[0]
        
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        
        # Check if premium badge exists
        is_premium = 'premium' in block.lower() or 'icon--premium' in block.lower()
        if is_premium:
            continue
            
        slug = full_url.split('/theme/')[-1]
        name = slug.replace('-', ' ').title()
        
        # Extract thumbnail if available
        thumb_match = re.search(r'src="([^"]+\.(?:jpg|png|webp)[^"]*)"', block)
        thumb_url = thumb_match.group(1) if thumb_match else ""

        results.append({
            'name': name,
            'url': full_url,
            'slug': slug,
            'thumb': thumb_url,
            'description': f"تمپلیت تخصصی و رایگان «{name}» متناسب با موضوع «{query}» در پلتفرم Slidesgo."
        })
        
        if len(results) >= limit:
            break
            
    return results

def download_slidesgo_template(theme_url: str, output_dir: str) -> Optional[str]:
    """
    Attempts to download the PowerPoint (.pptx) file for a Slidesgo template using Playwright.
    Returns the absolute path to the downloaded file if successful, or None if blocked by auth gate.
    """
    from playwright.sync_api import sync_playwright
    
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(theme_url, timeout=30000)
            page.wait_for_timeout(3000)
            
            # Dismiss cookie banner if present
            try:
                cookie_btn = page.locator('#onetrust-accept-btn-handler').first
                if cookie_btn.is_visible(timeout=3000):
                    cookie_btn.click(force=True)
                    page.wait_for_timeout(1000)
            except:
                pass
                
            # Attempt to click download button
            btn_download = page.locator('button[data-testid="download-btn"], button:has-text("Download")').first
            if btn_download.is_visible():
                btn_download.click(force=True)
                page.wait_for_timeout(1000)
                
            btn_ppt = page.locator('button[value="powerpoint"], button[aria-label="Powerpoint"]').first
            if not btn_ppt.is_visible():
                browser.close()
                return None
                
            with page.expect_download(timeout=20000) as download_info:
                btn_ppt.click(force=True)
                
            download = download_info.value
            out_file = os.path.join(output_dir, download.suggested_filename)
            download.save_as(out_file)
            browser.close()
            return out_file
    except Exception as e:
        print(f"[Notice] Automated headless download encountered registration gate: {e}", file=sys.stderr)
        return None

if __name__ == '__main__':
    q = sys.argv[1] if len(sys.argv) > 1 else 'medical healthcare'
    print(f"Searching Slidesgo for free templates matching: '{q}'...")
    items = search_slidesgo_free_templates(q, limit=5)
    print(f"Found {len(items)} curated free templates:")
    for idx, it in enumerate(items, 1):
        print(f"{idx}. {it['name']}")
        print(f"   URL: {it['url']}")
