"""Fetch the newest videos of the owner's YouTube channels from their public feeds and keep a growing list in videos.json."""
import json, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path

CHANNELS = {
    "@pianiko": "UC2owHGbC2q5gTvhgi3G7DyA",
    "@philoleee": "UCRx-7xk1U-z8tVnkS6GPlZg",
    "@노베에서인서울": "",
}
UA = {"User-Agent": "Mozilla/5.0 (site-builder)"}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
OUT = Path(__file__).resolve().parent.parent / "videos.json"

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def resolve(handle):
    html = get("https://www.youtube.com/" + urllib.parse.quote(handle)).decode("utf-8", "replace")
    m = re.search(r'"externalId":"(UC[\w-]{22})"', html) or re.search(r'channel_id=(UC[\w-]{22})', html)
    return m.group(1) if m else ""

def main():
    old = {}
    if OUT.exists():
        try:
            for v in json.loads(OUT.read_text(encoding="utf-8")).get("videos", []):
                old[v["id"]] = v
        except Exception:
            pass
    ok = 0
    for handle, cid in CHANNELS.items():
        try:
            cid = cid or resolve(handle)
            if not cid:
                print("no channel id for", handle, file=sys.stderr); continue
            root = ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid))
            for e in root.findall("a:entry", NS):
                vid = e.findtext("yt:videoId", default="", namespaces=NS)
                if not re.fullmatch(r"[\w-]{11}", vid):
                    continue
                link = (e.find("a:link", NS).get("href") if e.find("a:link", NS) is not None else "")
                old[vid] = {"id": vid, "title": e.findtext("a:title", default="", namespaces=NS), "short": "/shorts/" in link,
                            "published": e.findtext("a:published", default="", namespaces=NS), "channel": handle}
            ok += 1
        except Exception as ex:
            print("failed", handle, ex, file=sys.stderr)
    if not ok:
        sys.exit(1)
    vids = sorted(old.values(), key=lambda v: v.get("published", ""), reverse=True)
    OUT.write_text(json.dumps({"videos": vids}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(vids), "videos")

if __name__ == "__main__":
    main()
