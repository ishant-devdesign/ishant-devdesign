"""Refresh only the latest-reading card and its README link from the portfolio RSS."""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from html import escape
from textwrap import wrap
import sys

ROOT = Path(__file__).resolve().parents[1]
FEED = "https://ishant-devdesign.vercel.app/rss.xml"
START, END = "<!-- latest-blog:start -->", "<!-- latest-blog:end -->"

def load_item(data):
    root = ET.fromstring(data)
    item = root.find("./channel/item")
    if item is None:
        raise ValueError("No published blog in the feed")
    title = " ".join((item.findtext("title") or "").split())
    description = " ".join((item.findtext("description") or "").split())
    link = (item.findtext("link") or "").strip()
    u = urlsplit(link)
    if u.scheme != "https" or u.netloc != "ishant-devdesign.vercel.app" or not u.path.startswith("/blogs/") or u.query or u.fragment:
        raise ValueError("Invalid article URL")
    if not title:
        raise ValueError("Missing article title")
    return title, description, link

def lines(text, width, limit):
    result = wrap(text, width=width, break_long_words=True, break_on_hyphens=False)
    if len(result) > limit:
        result = result[:limit]
        result[-1] = result[-1].rstrip(".,;:") + "…"
    return result

def card(title, description, light):
    bg, line, fg, muted, accent, chip = ("#F8FAFC","#D4DAE3","#17202E","#475569","#6D28D9","#EDE9FE") if light else ("#09090B","#303036","#FAFAFA","#A1A1AA","#C084FC","#241636")
    t = lines(title, 57, 2)
    d = lines(description, 98, 2)
    title_text = "".join(f'<text x="48" y="{98+i*41}" fill="{fg}" font-family="system-ui, sans-serif" font-size="32" font-weight="650">{escape(value)}</text>' for i,value in enumerate(t))
    description_text = "".join(f'<text x="48" y="{191+i*25}" fill="{muted}" font-family="system-ui, sans-serif" font-size="18">{escape(value)}</text>' for i,value in enumerate(d))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="252" viewBox="0 0 1200 252" role="img" aria-label="{escape(title,quote=True)}">
  <rect x="1" y="1" width="1198" height="250" rx="21" fill="{bg}" stroke="{line}" stroke-width="2"/>
  <path d="M1 26Q1 1 26 1H1174Q1199 1 1199 26" stroke="{accent}" stroke-width="2" opacity=".55"/>
  <circle cx="51" cy="37" r="4" fill="{accent}"/>
  <text x="65" y="42" fill="{accent}" font-family="system-ui, sans-serif" font-size="13" font-weight="650" letter-spacing="2">LATEST ARTICLE / FIELD NOTES</text>
  {title_text}
  <path d="M48 157H1152" stroke="{line}"/>
  {description_text}
  <circle cx="1108" cy="72" r="28" fill="{chip}" stroke="{line}"/>
  <path d="M1098 63H1117V82H1113V69.8L1098 84L1094 80L1108 67H1098Z" fill="{accent}"/>
</svg>
'''

def update(data):
    title, description, link = load_item(data)
    readme = ROOT / "README.md"
    content = readme.read_text()
    if content.count(START) != 1 or content.count(END) != 1:
        raise ValueError("Expected one latest-blog marker")
    block = (
        START + "\n"
        f'<p><a href="{escape(link,quote=True)}"><picture><source media="(prefers-color-scheme: dark)" srcset="./assets/latest-blog.svg"><source media="(prefers-color-scheme: light)" srcset="./assets/light/latest-blog.svg"><img src="./assets/latest-blog.svg" width="100%" alt="{escape(title,quote=True)}" /></picture></a></p>\n'
        f'<p><a href="{escape(link,quote=True)}">Read {escape(title)}</a> · <a href="https://ishant-devdesign.vercel.app/blogs">All articles</a></p>\n'
        + END
    )
    before, tail = content.split(START)
    _, after = tail.split(END)
    (ROOT / "assets/latest-blog.svg").write_text(card(title, description, False))
    (ROOT / "assets/light/latest-blog.svg").write_text(card(title, description, True))
    readme.write_text(before+block+after)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urlopen(FEED, timeout=25) as response:
            data = response.read(1_000_001)
    if len(data) > 1_000_000:
        raise ValueError("Unexpected feed size")
    update(data)
