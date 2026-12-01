#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTML 구조 검증: sitemap XML, JSON-LD 파싱, 필수 메타·구조화 데이터·광고 슬롯·면책 확인."""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path("/workspace/work/sbc")
SITE = "https://monpick.github.io/salary-benefit-calculator"

problems = []

# 1) sitemap
tree = ET.parse(ROOT / "sitemap.xml")
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
locs = [e.text for e in tree.getroot().findall("s:url/s:loc", ns)]
print("sitemap urls:", len(locs))
for loc in locs:
    rel = loc.replace(SITE, "").lstrip("/") or "index.html"
    if not (ROOT / rel).exists():
        problems.append(f"sitemap target missing: {loc}")

pages = ["index.html", "guides.html", "about.html", "privacy.html"] + [
    "guide/" + p.name for p in sorted((ROOT / "guide").glob("*.html"))
]

for rel in pages:
    html = (ROOT / rel).read_text(encoding="utf-8")
    # 2) JSON-LD
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not blocks:
        problems.append(f"{rel}: no JSON-LD")
    for b in blocks:
        try:
            json.loads(b)
        except Exception as e:
            problems.append(f"{rel}: JSON-LD parse error {e}")
    # 3) 메타
    for pat in [r'<link rel="canonical" href="([^"]+)"', r'<meta property="og:title"', r'<meta property="og:image"',
                r'<meta name="description"', r'<meta name="twitter:card"']:
        if not re.search(pat, html):
            problems.append(f"{rel}: missing {pat}")
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html).group(1)
    og_image = re.search(r'<meta property="og:image" content="([^"]+)"', html).group(1)
    if not og_image.startswith(SITE):
        problems.append(f"{rel}: og:image not absolute {og_image}")
    else:
        p = ROOT / og_image.replace(SITE, "").lstrip("/")
        if not p.exists():
            problems.append(f"{rel}: og:image file missing {og_image}")
    if rel != "index.html" and canonical != f"{SITE}/{rel}":
        problems.append(f"{rel}: canonical mismatch {canonical}")
    # 4) 공통 요소
    if rel.startswith("guide/"):
        for need in ['class="skip-link"', 'class="ad-slot"', 'class="related"', 'class="sources"',
                     'class="post-head"', 'class="keyfacts"', 'class="toc"', 'class="cta"',
                     'aria-current="page"', 'id="themeToggle"']:
            if need not in html:
                problems.append(f"{rel}: missing {need}")
        if html.count('class="ad-slot"') != 2:
            problems.append(f"{rel}: ad slot count {html.count('class=\"ad-slot\"')}")
    if "google1928ecafbcec13ef" in html:
        pass

# 5) 필수 파일 유지
for f in ["google1928ecafbcec13ef.html", "robots.txt", "sitemap.xml", "assets/site.css"]:
    if not (ROOT / f).exists():
        problems.append(f"missing file {f}")

print("pages checked:", len(pages))
print("problems:", len(problems))
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
