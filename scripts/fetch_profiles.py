"""Fetch the owner's public profile names and pictures (YouTube, Naver blog, Instagram) into profiles.json."""
import html, json, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "ko-KR,ko;q=0.9"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def meta(page, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), page)
    return html.unescape(m.group(1)) if m else ""

def main():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    out_p = ROOT / "profiles.json"
    out = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}
    for s in cfg["sections"]:
        for a in s.get("accounts", []):
            url = a["url"]
            try:
                if "youtube.com" in url:
                    page = get(url.replace("/@", "/@", 1).split("?")[0] if "%" in url else urllib.parse.quote(url, safe=":/@"))
                    name, img = meta(page, "og:title"), meta(page, "og:image")
                elif "blog.naver.com" in url:
                    blog = url.rstrip("/").split("/")[-1]
                    rss = get(f"https://rss.blog.naver.com/{blog}.xml")
                    t = re.search(r"<channel>\s*<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", rss, re.S)
                    i = re.search(r"<image>.*?<url>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</url>", rss, re.S)
                    name, img = (t.group(1).strip() if t else ""), (i.group(1).strip() if i else "")
                elif "instagram.com" in url:
                    page = get(url)
                    name, img = meta(page, "og:title"), meta(page, "og:image")
                else:
                    continue
                if img.startswith("https://") or name:
                    prev = out.get(url, {})
                    out[url] = {"name": name or prev.get("name", ""), "img": img if img.startswith("https://") else prev.get("img", "")}
            except Exception as ex:
                print("profile failed", url, ex, file=sys.stderr)
    av = ROOT / "avatars"; av.mkdir(exist_ok=True)
    for i, (u, v) in enumerate(out.items()):
        if v.get("img", "").startswith("https://yt3."):
            try:
                req = urllib.request.Request(re.sub(r"=s\d+", "=s240", v["img"]), headers=UA)
                (av / f"yt{i}.jpg").write_bytes(urllib.request.urlopen(req, timeout=30).read())
                v["local"] = f"avatars/yt{i}.jpg"
            except Exception as ex:
                print("avatar failed", u, ex, file=sys.stderr)
    out_p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False)[:600])

if __name__ == "__main__":
    main()
