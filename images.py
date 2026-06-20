from __future__ import annotations
import json
import math
import os
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFilter, ImageFont
def make_icon(
    kind: str,
    size: int = 22,
    fg=(44, 62, 80, 255),
) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = float(size)
    def rect(x0, y0, x1, y1, color=fg):
        d.rectangle([x0, y0, x1, y1], fill=color)
    def poly(points, color=fg):
        d.polygon(points, fill=color)
    def ellipse(x0, y0, x1, y1, color=fg):
        d.ellipse([x0, y0, x1, y1], fill=color)
    def line(x1, y1, x2, y2, width=2, color=fg):
        d.line([x1, y1, x2, y2], fill=color, width=max(1, int(width * s / 22)))
    if kind == "home":
        poly([(s*0.5, s*0.08), (s*0.94, s*0.5), (s*0.06, s*0.5)])
        rect(s*0.18, s*0.46, s*0.82, s*0.88)
    elif kind == "food":
        line(s*0.48, s*0.12, s*0.48, s*0.88, width=3)
        line(s*0.52, s*0.12, s*0.52, s*0.88, width=3)
        rect(s*0.22, s*0.28, s*0.78, s*0.38)
        rect(s*0.28, s*0.12, s*0.72, s*0.30)
        ellipse(s*0.30, s*0.34, s*0.70, s*0.86)
    elif kind == "bed":
        rect(s*0.08, s*0.22, s*0.92, s*0.78)
        rect(s*0.08, s*0.68, s*0.92, s*0.78)
        rect(s*0.08, s*0.32, s*0.52, s*0.60)
        ellipse(s*0.18, s*0.54, s*0.42, s*0.74)
    elif kind == "bus":
        rect(s*0.10, s*0.18, s*0.90, s*0.72)
        rect(s*0.30, s*0.04, s*0.70, s*0.18)
        ellipse(s*0.16, s*0.68, s*0.36, s*0.90)
        ellipse(s*0.64, s*0.68, s*0.84, s*0.90)
        rect(s*0.42, s*0.24, s*0.76, s*0.52)
    elif kind == "pin":
        ellipse(s*0.18, s*0.08, s*0.82, s*0.72)
        poly([(s*0.5, s*0.94), (s*0.28, s*0.60), (s*0.72, s*0.60)])
    elif kind == "search":
        d.ellipse([s*0.08, s*0.08, s*0.56, s*0.56], fill=None, outline=fg, width=max(2, int(s/10)))
        line(s*0.50, s*0.50, s*0.88, s*0.88, width=3)
    elif kind == "eye":
        ellipse(s*0.04, s*0.28, s*0.96, s*0.72)
        ellipse(s*0.28, s*0.34, s*0.72, s*0.66)
        ellipse(s*0.38, s*0.42, s*0.62, s*0.58)
    elif kind == "back":
        poly([(s*0.80, s*0.10), (s*0.20, s*0.50), (s*0.80, s*0.90)])
        rect(s*0.74, s*0.45, s*0.92, s*0.55)
    elif kind in ("tramway", "train"):
        rect(s*0.08, s*0.22, s*0.92, s*0.76)
        rect(s*0.28, s*0.06, s*0.72, s*0.22)
        ellipse(s*0.14, s*0.70, s*0.34, s*0.92)
        ellipse(s*0.66, s*0.70, s*0.86, s*0.92)
        rect(s*0.40, s*0.28, s*0.76, s*0.52)
    elif kind == "taxi":
        rect(s*0.16, s*0.48, s*0.84, s*0.86)
        poly([(s*0.26, s*0.48), (s*0.32, s*0.14), (s*0.68, s*0.14), (s*0.74, s*0.48)])
        ellipse(s*0.20, s*0.80, s*0.40, s*1.00)
        ellipse(s*0.60, s*0.80, s*0.80, s*1.00)
        rect(s*0.30, s*0.20, s*0.70, s*0.26)
    elif kind == "carriage":
        rect(s*0.08, s*0.22, s*0.48, s*0.54)
        ellipse(s*0.12, s*0.48, s*0.30, s*0.66)
        poly([(s*0.28, s*0.30), (s*0.82, s*0.08), (s*0.88, s*0.16), (s*0.48, s*0.44)])
    elif kind == "jeep":
        rect(s*0.12, s*0.32, s*0.88, s*0.78)
        poly([(s*0.22, s*0.32), (s*0.28, s*0.08), (s*0.72, s*0.08), (s*0.78, s*0.32)])
        ellipse(s*0.18, s*0.72, s*0.40, s*0.94)
        ellipse(s*0.60, s*0.72, s*0.82, s*0.94)
    elif kind == "camel":
        poly([(s*0.72, s*0.12), (s*0.60, s*0.32), (s*0.32, s*0.32),
              (s*0.32, s*0.62), (s*0.18, s*0.36), (s*0.10, s*0.38),
              (s*0.28, s*0.62), (s*0.44, s*0.62)])
        rect(s*0.68, s*0.52, s*0.90, s*0.66)
        rect(s*0.10, s*0.58, s*0.24, s*0.88)
        rect(s*0.60, s*0.58, s*0.74, s*0.88)
    return img
_ROOT = os.path.dirname(os.path.abspath(__file__))
_DATA = os.path.join(_ROOT, "data", "cities.json")
_CITIES_DIR = os.path.join(_ROOT, "assets", "cities")
_IMAGE_EXTS = ("jpg", "jpeg", "png", "webp")
# =========================
# GLOBAL CACHES
# =========================
_IMAGE_CACHE: Dict[str, Image.Image] = {}
_RENDER_CACHE: Dict[Tuple, Image.Image] = {}
_BG_CACHE: Dict[Tuple[int, int], Image.Image] = {}
_MAP_CACHE: Dict[Tuple, Image.Image] = {}
_FONT_CACHE: Dict[Tuple[str, int], Any] = {}
_ICON_CACHE: Dict[Tuple, Image.Image] = {}
# =========================
# DATA
# =========================
def load_cities() -> List[Dict[str, Any]]:
    with open(_DATA, "r", encoding="utf-8") as f:
        return json.load(f)
# =========================
# FONTS
# =========================
def _try_font(size: int):
    paths = (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "arial.ttf",
    )
    for path in paths:
        try:
            key = (path, size)
            if key not in _FONT_CACHE:
                _FONT_CACHE[key] = ImageFont.truetype(path, size)
            return _FONT_CACHE[key]
        except OSError:
            continue
    return ImageFont.load_default()
# =========================
# IMAGE HELPERS
# =========================
def _find_city_image(city: Dict[str, Any]) -> Optional[str]:
    explicit = city.get("image")
    if explicit:
        candidate = explicit if os.path.isabs(explicit) else os.path.join(_ROOT, explicit)
        if os.path.exists(candidate):
            return candidate
    if not os.path.isdir(_CITIES_DIR):
        return None
    cid = city.get("id", "")
    for ext in _IMAGE_EXTS:
        p = os.path.join(_CITIES_DIR, f"{cid}.{ext}")
        if os.path.exists(p):
            return p
    return None
# =========================
# RESIZE
# =========================
def _cover_resize(img: Image.Image, width: int, height: int) -> Image.Image:
    if img.size == (width, height):
        return img.copy()
    iw, ih = img.size
    if iw == 0 or ih == 0:
        return Image.new("RGB", (width, height), (40, 40, 50))
    target = width / height
    src = iw / ih
    if src > target:
        new_w = int(ih * target)
        x0 = (iw - new_w) // 2
        img = img.crop((x0, 0, x0 + new_w, ih))
    else:
        new_h = int(iw / target)
        y0 = (ih - new_h) // 2
        img = img.crop((0, y0, iw, y0 + new_h))
    return img.resize((width, height), Image.LANCZOS)
# =========================
# CITY IMAGE
# =========================
def make_city_image(
    city: Dict[str, Any],
    width: int,
    height: int,
    blur_edges: bool = False,
) -> Image.Image:
    width = max(int(width), 100)
    height = max(int(height), 60)
    cache_key = (
        city.get("id") or city.get("name") or city.get("image", ""),
        width,
        height,
        blur_edges,
    )
    if cache_key in _RENDER_CACHE:
        return _RENDER_CACHE[cache_key].copy()
    accent = tuple(city.get("accent", [80, 120, 160]))[:3]
    if len(accent) < 3:
        accent = (80, 120, 160)
    accent_t = (
        int(accent[0]),
        int(accent[1]),
        int(accent[2]),
    )
    img_path = _find_city_image(city)
    if img_path:
        try:
            if img_path not in _IMAGE_CACHE:
                _IMAGE_CACHE[img_path] = Image.open(img_path).convert("RGB")
            base = _IMAGE_CACHE[img_path].copy()
            base = _cover_resize(base, width, height)
        except Exception:
            base = Image.new("RGB", (width, height), accent_t)
    else:
        base = Image.new("RGB", (width, height), accent_t)
    if blur_edges and width > 700:
        base = base.filter(ImageFilter.GaussianBlur(radius=0.4))
    _RENDER_CACHE[cache_key] = base.copy()
    return base
def make_stars(filled: int, total: int = 5, size: int = 14, gap: int = 2):
    filled = max(0, min(filled, total))
    width = total * size + (total - 1) * gap
    img = Image.new("RGBA", (width, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    def star(x, color):
        # simple star (5 points)
        cx, cy = x + size/2, size/2
        r1, r2 = size/2, size/4
        pts = []
        for i in range(10):
            angle = i * math.pi / 5
            r = r1 if i % 2 == 0 else r2
            pts.append((cx + r*math.cos(angle), cy + r*math.sin(angle)))
        d.polygon(pts, fill=color)
    for i in range(total):
        color = (255, 196, 64, 255) if i < filled else (120, 120, 120, 255)
        star(i * (size + gap), color)
    return img
# =========================
# DASHBOARD BACKGROUND
# =========================
def make_dashboard_background(width: int, height: int) -> Image.Image:
    width = max(int(width), 320)
    height = max(int(height), 320)
    cache_key = (width, height)
    if cache_key in _BG_CACHE:
        return _BG_CACHE[cache_key].copy()
    casa_path = os.path.join(_CITIES_DIR, "casablanca.png")
    if casa_path not in _IMAGE_CACHE:
        try:
            _IMAGE_CACHE[casa_path] = Image.open(casa_path).convert("RGB")
        except Exception:
            _IMAGE_CACHE[casa_path] = Image.new("RGB", (width, height), (60, 95, 140))
    base = _IMAGE_CACHE[casa_path].copy()
    base = _cover_resize(base, width, height)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 120))
    composed = Image.alpha_composite(
        base.convert("RGBA"),
        overlay,
    ).convert("RGB")
    _BG_CACHE[cache_key] = composed.copy()
    return composed