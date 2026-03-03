from django.shortcuts import render
import requests
from bs4 import BeautifulSoup
from gnewsclient import gnewsclient 

 
def scrap(b):
    # NewsClient send these parameters to the gnewsclient
    client = gnewsclient.NewsClient(language='english', location='india', topic=b, use_opengraph=True, max_results=20)
    news = client.get_news()  # getnews helps to fetch data
        # debug logging removed
    l = []
    for i in news:
        if i.get('url') and i.get('title') and i.get('description') and i.get('image'):
            l.append(i)
    if len(l) > 9:
        return l
    # fallback: replace missing values
    for i in news:
        if not i.get('url'):
            i['url'] = "https://news.google.com/topstories?hl=en-IN&gl=IN&ceid=IN:en"
        if not i.get('title'):
            i['title'] = "Latest News"
        if not i.get('description'):
            i['description'] = ""
        if not i.get('image'):
            i['image'] = "https://images-eu.ssl-images-amazon.com/images/I/91IHWG8HUNL.png"
    return news
from django.core.paginator import Paginator


# helpers for banners
import urllib.parse
import base64
import io

def _svg_data_uri(text, width=600, height=300):
    # Generate an SVG image that contains the headline text wrapped into lines.
    # This produces an inline image that visually represents the headline.
    def _escape(s):
        return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    # naive wrapping: max chars per line
    max_chars = 40
    words = (text or '').split()
    lines = []
    cur = ''
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur = cur + ' ' + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    # limit lines
    if len(lines) > 4:
        lines = lines[:4]
        lines[-1] = lines[-1].rstrip() + '...'

    # font sizing based on number of lines
    n = len(lines) or 1
    if n == 1:
        font_size = 30
        line_height = 36
    elif n == 2:
        font_size = 24
        line_height = 30
    else:
        font_size = 18
        line_height = 22

    # vertical centering
    total_h = line_height * n
    start_y = (height - total_h) // 2 + int(font_size * 0.8)

    parts = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">')
    parts.append('<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0%" stop-color="#25313a"/><stop offset="100%" stop-color="#162027"/></linearGradient></defs>')
    parts.append(f'<rect width="100%" height="100%" fill="url(#g)"/>')
    # subtle overlay pattern
    parts.append(f'<g fill-opacity="0.06" fill="#ffffff"><rect x="0" y="0" width="{width}" height="{height}" /></g>')

    # render lines centered
    for i, line in enumerate(lines):
        esc = _escape(line)
        y = start_y + i * line_height
        parts.append(f'<text x="50%" y="{y}" text-anchor="middle" fill="#f1f5f9" style="font-family:Arial,Helvetica,sans-serif; font-size:{font_size}px; font-weight:700">{esc}</text>')

    parts.append('</svg>')
    svg = ''.join(parts)
    uri = 'data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg)
    return uri


def _svg_decorative_data_uri(width=600, height=300, category=None):
    """Generate a decorative SVG gradient (no text) used as a fallback banner.
    Optionally tints the gradient based on category.
    """
    colors = {
        'world': ('#25313a', '#162027'),
        'nation': ('#2b3a2a', '#152012'),
        'business': ('#2b2f4a', '#151423'),
        'technology': ('#2b3040', '#10121a'),
        'entertainment': ('#3b2430', '#1a0f16'),
        'sports': ('#203635', '#0b1412'),
        'science': ('#253142', '#0e1620'),
        'health': ('#3b2f23', '#16120d'),
    }
    name = (category or '').lower()
    g1, g2 = colors.get(name, ('#25313a', '#162027'))
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0%" stop-color="{g1}"/><stop offset="100%" stop-color="{g2}"/></linearGradient></defs>'
        f'<rect width="100%" height="100%" fill="url(#g)"/>'
        f'<g fill-opacity="0.06" fill="#ffffff"><rect x="0" y="0" width="{width}" height="{height}" /></g>'
        f'</svg>'
    )
    return 'data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg)


def _generate_banner(item, category=None):
    img = item.get('image','') or ''
    # prefer a real image if it looks like a proper URL and doesn't reference a logo
    if img:
        low = img.lower()
        is_http = low.startswith('http')
        looks_like_logo = 'logo' in low or 'google' in low or 'gstatic' in low
        if is_http and not looks_like_logo:
            return img
    # otherwise generate an image from the headline (try PNG via Pillow, fallback to SVG)
    title = (item.get('title') or 'News')[:200]
    try:
        return _title_png_data_uri(title, width=800, height=160, category=category)
    except Exception:
        return _svg_decorative_data_uri(width=800, height=160, category=category)


def _title_png_data_uri(text, width=800, height=160, category=None):
    """Generate a PNG data-uri with the headline rendered on a dark gradient background.
    Falls back to SVG if Pillow is not available.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return _svg_decorative_data_uri(width=width, height=height, category=category)

    def blend(a, b, t):
        return int(a + (b - a) * t)

    # dark gradient colors
    c1 = (47, 59, 73)
    c2 = (25, 40, 48)
    img = Image.new('RGB', (width, height), c1)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / (height - 1)
        r = blend(c1[0], c2[0], t)
        g = blend(c1[1], c2[1], t)
        b = blend(c1[2], c2[2], t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # choose a font; fallback to default
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        font = ImageFont.load_default()

    # No headline text inside the banner image — keep banners decorative
    # (headline is rendered below the banner as a link in the template)

    # optional: draw category badge top-left if category provided in `text` param format
    # draw a small category badge at top-left when a category name is provided
    if category:
        def hex_to_rgb(h):
            h = h.lstrip('#')
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

        colors = {
            'world': '#2b3a4a',
            'nation': '#3b4a2b',
            'business': '#2b2f4a',
            'technology': '#34324a',
            'entertainment': '#4a2b3b',
            'sports': '#2b4a3b',
            'science': '#2b3b4a',
            'health': '#4a3b2b',
        }
        name = (category or 'News').lower()
        badge_hex = colors.get(name, '#111827')
        try:
            badge_font = ImageFont.truetype("arial.ttf", 14)
        except Exception:
            badge_font = ImageFont.load_default()

        badge_text = (category or 'News').title()
        pad_x = 10
        pad_y = 6
        text_w, text_h = draw.textsize(badge_text, font=badge_font)
        x0 = 12
        y0 = 12
        x1 = x0 + text_w + pad_x * 2
        y1 = y0 + text_h + pad_y * 2
        badge_color = hex_to_rgb(badge_hex)
        # rounded rectangle if supported
        try:
            draw.rounded_rectangle([(x0, y0), (x1, y1)], radius=6, fill=badge_color)
        except Exception:
            draw.rectangle([(x0, y0), (x1, y1)], fill=badge_color)
        # draw text in white
        draw.text((x0 + pad_x, y0 + pad_y), badge_text, font=badge_font, fill=(255, 255, 255))

    bio = io.BytesIO()
    img.save(bio, format='PNG')
    data = base64.b64encode(bio.getvalue()).decode('ascii')
    return 'data:image/png;base64,' + data


def _enrich_list(news_list, category=None):
    for it in news_list:
        it['banner'] = _generate_banner(it, category=category)
        # add a category icon (per selected category) — default will be filled in list_news
        it.setdefault('icon', '')
        # add a tint color for overlays (RGBA string) based on the selected category
        colors = {
            'world': 'rgba(43,58,74,0.14)',
            'nation': 'rgba(59,74,43,0.14)',
            'business': 'rgba(43,47,74,0.14)',
            'technology': 'rgba(52,50,74,0.14)',
            'entertainment': 'rgba(74,43,59,0.14)',
            'sports': 'rgba(43,74,59,0.14)',
            'science': 'rgba(43,59,74,0.14)',
            'health': 'rgba(74,59,43,0.14)',
        }
        name = (category or '').lower()
        it['tint'] = colors.get(name, 'rgba(16,24,40,0.12)')
    return news_list


def list_news(req):
    category = req.GET.get('cat', 'World')
    news_list = scrap(category)
    # simple keyword search
    query = req.GET.get('q','').strip()
    if query:
        news_list = [a for a in news_list if query.lower() in a.get('title','').lower()]
    # assign banners (pass selected category so generated banners can be tinted)
    news_list = _enrich_list(news_list, category=category)
    # small inline SVG icons for categories (data URIs)
    def _svg_icon(cat, size=48, bg="#202733", fg="#ffffff"):
        name = (cat or 'News').lower()
        w = size
        h = size
        # per-category background colors
        colors = {
            'world': '#2b3a4a',
            'nation': '#3b4a2b',
            'business': '#2b2f4a',
            'technology': '#34324a',
            'entertainment': '#4a2b3b',
            'sports': '#2b4a3b',
            'science': '#2b3b4a',
            'health': '#4a3b2b',
        }
        bg = colors.get(name, bg)
        # pictogram SVGs for categories
        svgs = {
            'world': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><circle cx='24' cy='24' r='12' fill='none' stroke='{fg}' stroke-width='2'/><path d='M6 24h36' stroke='{fg}' stroke-width='1.2'/><path d='M24 6v36' stroke='{fg}' stroke-width='1.2'/></svg>",
            'business': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><rect x='10' y='16' width='28' height='18' fill='none' stroke='{fg}' stroke-width='2'/><rect x='16' y='10' width='16' height='6' fill='{fg}'/></svg>",
            'technology': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><rect x='12' y='12' width='24' height='24' rx='3' fill='none' stroke='{fg}' stroke-width='2'/><rect x='18' y='18' width='4' height='4' fill='{fg}'/><rect x='26' y='18' width='4' height='4' fill='{fg}'/><rect x='18' y='26' width='4' height='4' fill='{fg}'/><rect x='26' y='26' width='4' height='4' fill='{fg}'/></svg>",
            'entertainment': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><rect x='8' y='12' width='32' height='24' fill='none' stroke='{fg}' stroke-width='2'/><circle cx='16' cy='20' r='2' fill='{fg}'/><circle cx='20' cy='20' r='2' fill='{fg}'/><circle cx='24' cy='20' r='2' fill='{fg}'/><circle cx='28' cy='20' r='2' fill='{fg}'/></svg>",
            'sports': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><circle cx='24' cy='24' r='10' fill='none' stroke='{fg}' stroke-width='2'/><path d='M24 14v20' stroke='{fg}' stroke-width='1.5'/><path d='M14 24h20' stroke='{fg}' stroke-width='1.5'/></svg>",
            'science': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><ellipse cx='24' cy='24' rx='12' ry='6' fill='none' stroke='{fg}' stroke-width='1.6'/><ellipse cx='24' cy='24' rx='6' ry='12' fill='none' stroke='{fg}' stroke-width='1.6'/><circle cx='24' cy='24' r='2' fill='{fg}'/></svg>",
            'health': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><path d='M24 34s-8-5.5-10-9a5 5 0 0 1 8-6 5 5 0 0 1 8 6c-2 3.5-6 9-6 9z' fill='none' stroke='{fg}' stroke-width='1.6'/><path d='M24 34s-8-5.5-10-9' stroke='{fg}' stroke-width='1.6' fill='none'/></svg>",
            'nation': f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 48 48'><rect rx='6' width='48' height='48' fill='{bg}'/><rect x='12' y='10' width='18' height='8' fill='{fg}'/><rect x='12' y='20' width='18' height='8' fill='{fg}'/><rect x='12' y='30' width='18' height='8' fill='{fg}'/></svg>",
        }
        svg = svgs.get(name, svgs['world'])
        return 'data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg)

    cat_icon = _svg_icon(category)
    # annotate items with the same category icon
    for it in news_list:
        it['icon'] = cat_icon
    paginator = Paginator(news_list, 9)  # show 9 per page
    categories = ['World','Nation','Business','Technology','Entertainment','Sports','Science','Health']
    page_number = req.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(req, 'index.html', {
        'news': page_obj,
        'category': category,
        'page_obj': page_obj,
        'paginator': paginator,
        'categories': categories,
    })

def article_detail(req, cat, idx):
    news_list = scrap(cat)
    try:
        item = news_list[int(idx)]
    except (IndexError, ValueError):
        item = None
    if item:
        item['banner'] = _generate_banner(item, category=cat)
    return render(req, 'detail.html', {'item': item, 'category': cat})

# keep index for compatibility

def index(req):
    return list_news(req)
