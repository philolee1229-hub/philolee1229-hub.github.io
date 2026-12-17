"""Save each video's thumbnail into thumbs/ so copies of the site can show them without YouTube."""
import json, pathlib, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
root = pathlib.Path(__file__).resolve().parent.parent
out = root / "thumbs"
out.mkdir(exist_ok=True)
videos = json.loads((root / "videos.json").read_text(encoding="utf-8"))["videos"]
keep = set()
for v in videos:
    vid = v["id"]
    keep.add(f"{vid}.jpg")
    f = out / f"{vid}.jpg"
    if f.exists():
        continue
    for name in (["oardefault", "hqdefault"] if v.get("short") else ["mqdefault", "hqdefault"]):
        try:
            req = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/{name}.jpg", headers=UA)
            data = urllib.request.urlopen(req, timeout=30).read()
            if len(data) > 2000:
                f.write_bytes(data)
                break
        except Exception as e:
            print(vid, name, e)
for f in out.glob("*.jpg"):
    if f.name not in keep:
        f.unlink()
print(len(list(out.glob("*.jpg"))), "thumbnails")
