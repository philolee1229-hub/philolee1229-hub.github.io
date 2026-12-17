"""Fetch the owner's Naver blog posts from their public RSS, try to read each post's body text, and keep a growing list in blogs.json."""
import html, json, re, sys, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

BLOGS = ["philoleee", "nobase_inseoul"]
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Mobile Safari/537.36"}
OUT = Path(__file__).resolve().parent.parent / "blogs.json"

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

class Body(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "blockquote"}
    def __init__(self):
        super().__init__(); self.depth = 0; self.out = []
    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class") or ""
        if self.depth == 0 and "se-main-container" in cls:
            self.depth = 1; return
        if self.depth:
            if tag not in ("br", "img", "hr", "input", "meta", "link"):
                self.depth += 1
            if tag in self.BLOCK: self.out.append("\n")
    def handle_endtag(self, tag):
        if self.depth and tag not in ("br", "img", "hr", "input", "meta", "link"):
            self.depth -= 1
    def handle_data(self, d):
        if self.depth: self.out.append(d)
    def text(self):
        t = "".join(self.out).replace("\u200b", "")
        t = re.sub(r"[ \t]+", " ", t)
        t = re.sub(r"\n\s*\n\s*\n+", "\n\n", re.sub(r" *\n *", "\n", t))
        return t.strip()

def body(blog, log_no):
    try:
        p = Body(); p.feed(get(f"https://m.blog.naver.com/PostView.naver?blogId={blog}&logNo={log_no}")); return p.text()[:20000]
    except Exception as ex:
        print("body failed", blog, log_no, ex, file=sys.stderr); return ""

def main():
    old = {}
    if OUT.exists():
        try:
            for x in json.loads(OUT.read_text(encoding="utf-8")).get("posts", []): old[x["url"]] = x
        except Exception: pass
    ok = 0
    for blog in BLOGS:
        try:
            root = ET.fromstring(get(f"https://rss.blog.naver.com/{blog}.xml").encode())
        except Exception as ex:
            print("rss failed", blog, ex, file=sys.stderr); continue
        ok += 1
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            m = re.search(r"blog\.naver\.com/([\w-]+)/(\d+)", link)
            if not m: continue
            url = f"https://blog.naver.com/{m.group(1)}/{m.group(2)}"
            desc = re.sub(r"<[^>]+>", "", html.unescape(it.findtext("description") or "")).strip()[:300]
            prev = old.get(url, {})
            text = prev.get("text") or body(m.group(1), m.group(2))
            old[url] = {"url": url, "title": html.unescape(it.findtext("title") or "").strip(), "desc": desc, "text": text,
                        "date": (it.findtext("pubDate") or "")[:16].strip(), "sort": prev.get("sort") or int(m.group(2)), "blog": blog}
    if not ok: sys.exit(1)
    posts = sorted(old.values(), key=lambda x: x.get("sort", 0), reverse=True)
    OUT.write_text(json.dumps({"posts": posts}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(posts), "posts")

if __name__ == "__main__":
    main()
