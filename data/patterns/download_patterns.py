#!/usr/bin/env python3
"""
Male Sewing Patterns Downloader
Run from Terminal: python3 download_patterns.py
"""
import urllib.request, os

PATTERNS = [
    ("TianasCloset_Tshirt_MensCrewNeckLongSleeve.pdf",
     "https://tianascloset.com/wp-content/uploads/2021/02/Mens-crew-neck-long-sleeve-t-shirt.pdf",
     "Tiana's Closet", "Men's crew neck long sleeve T-shirt (XS-5XL)"),
    ("MoodFabrics_Trouser_BasquiatTrousers.pdf",
     "https://blog.moodfabrics.com/wp-content/uploads/MoodFabrics.com-MDF251-Basquiat-Pattern.pdf",
     "Mood Fabrics", "The Basquiat Trousers, men's sizes 34-52"),
    ("UnfetteredPatterns_Waistcoat_SimpleWaistcoat.pdf",
     "https://unfetteredpatterns.blog/wp-content/uploads/2024/11/UP1038-A4-LETTER.pdf",
     "Unfettered Patterns", "Simple open-front waistcoat (XXS-XXL, unisex)"),
    ("UnfetteredPatterns_Tshirt_LooseTshirt.pdf",
     "https://unfetteredpatterns.wordpress.com/wp-content/uploads/2023/05/up1014-a4-letter_compressed-1.pdf",
     "Unfettered Patterns", "Loose crew-neck T-shirt (XXS-XXL, confirmed for men)"),
    ("ClothHouse_Vest_OrionVest.pdf",
     "https://cdn.shopify.com/s/files/1/0502/3209/8975/files/CH-ORION-VEST-Print-A4.pdf?v=1727183864",
     "Cloth House", "Orion Vest — unisex waistcoat with pockets (2 sizes)"),
    ("ClothHouse_Vest_OrionVestMakersGuide.pdf",
     "https://cdn.shopify.com/s/files/1/0502/3209/8975/files/Orion-Vest-Maker-Guide.pdf?v=1727183863",
     "Cloth House", "Orion Vest maker's guide"),
]

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
DEST = os.path.dirname(os.path.abspath(__file__))

def download(filename, url):
    path = os.path.join(DEST, filename)
    if os.path.exists(path):
        print(f"  Already exists: {filename}"); return True
    print(f"  Downloading {filename}...", end=" ", flush=True)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        if data[:4] != b"%PDF":
            print(f"SKIP (not PDF)"); return False
        open(path, "wb").write(data)
        print(f"OK ({len(data):,} bytes)"); return True
    except Exception as e:
        print(f"FAILED: {e}"); return False

if __name__ == "__main__":
    print(f"\nDownloading {len(PATTERNS)} patterns to:\n  {DEST}\n")
    ok = sum(1 for fn, url, src, desc in PATTERNS if (print(f"[{src}] {desc}") or True) and download(fn, url))
    print(f"\nDone: {ok}/{len(PATTERNS)} succeeded.")
