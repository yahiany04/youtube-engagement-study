"""CSCI322 Project 9: YouTube data collection (official Data API v3).

Step 1:  python src/collector.py channels label   -> channels.csv (review it by hand)
Step 2:  python src/collector.py videos label     -> videos.csv
"""
import csv, json, os, random, re, sys, time
import requests

API = "https://www.googleapis.com/youtube/v3/"
KEY = os.environ.get("YT_API_KEY")
START, END = "2026-06-01T00:00:00Z", "2026-11-24T00:00:00Z"  
PER_TIER = 10   # candidates per language x category x size tier (spares included)
MIN_UPLOADS = 10
random.seed(322)

QUERIES = {
    ("english", "Education"): ["science explained", "math lessons", "history lesson", "learn english grammar", "study skills", "physics explained"],
    ("english", "Entertainment"): ["comedy skits", "challenge video", "reaction video", "funny vlog", "prank", "talk show"],
    ("english", "Gaming"): ["gameplay walkthrough", "minecraft", "fifa gameplay", "game review", "lets play", "mobile gaming"],
    ("english", "Tech"): ["phone review", "laptop review", "programming tutorial", "tech news", "pc build", "AI tools"],
    ("english", "Food"): ["easy recipes", "street food", "cooking at home", "baking", "food review", "healthy meals"],
    ("arabic", "Education"): ["شرح علوم", "شرح رياضيات", "معلومات تاريخية", "تعلم الانجليزية", "مهارات المذاكرة", "شرح فيزياء"],
    ("arabic", "Entertainment"): ["اسكتش كوميدي", "تحدي", "ردة فعل", "فلوج مضحك", "مقالب", "برنامج حواري"],
    ("arabic", "Gaming"): ["جيم بلاي", "ماين كرافت", "فيفا", "مراجعة لعبة", "تختيم لعبة", "العاب موبايل"],
    ("arabic", "Tech"): ["مراجعة موبايل", "مراجعة لابتوب", "شرح برمجة", "اخبار التكنولوجيا", "تجميعة كمبيوتر", "ادوات الذكاء الاصطناعي"],
    ("arabic", "Food"): ["وصفات سهلة", "اكل الشارع", "طبخ البيت", "حلويات", "تجربة مطاعم", "اكلات صحية"],
}

def get(endpoint, **params):
    params["key"] = KEY
    for attempt in range(6):
        try:
            r = requests.get(API + endpoint, params=params, timeout=60)
        except requests.exceptions.RequestException as e:
            print(f"  network problem ({type(e).__name__}), retrying...")
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return {"items": []}
        if r.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        sys.exit(f"API error {r.status_code}. Check quota and authorization.")
    sys.exit("Still failing after 6 tries. Check your internet, then run the same command again.")

def chunks(seq, n=50):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]

def tier(subs):
    if subs < 10_000: return None
    if subs < 100_000: return "small"
    if subs <= 1_000_000: return "medium"
    return "large"

def save(path, rows):
    if not rows:
        sys.exit("No rows collected.")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} rows to {path}")

def collect_channels():
    seen, rows = set(), []
    for (lang, cat), queries in QUERIES.items():
        ids = []
        for q in queries:
            data = get("search", part="snippet", q=q, type="video", maxResults=50,
                       publishedAfter=START, publishedBefore=END,
                       relevanceLanguage="ar" if lang == "arabic" else "en")
            ids += [i["snippet"]["channelId"] for i in data["items"]]
        ids = [i for i in dict.fromkeys(ids) if i not in seen]
        seen.update(ids)
        groups = {"small": [], "medium": [], "large": []}
        for batch in chunks(ids):
            for c in get("channels", part="snippet,statistics,contentDetails",
                         id=",".join(batch), maxResults=50)["items"]:
                stats = c["statistics"]
                if stats.get("hiddenSubscriberCount"):
                    continue
                subs = int(stats.get("subscriberCount", 0))
                t = tier(subs)
                if t:
                    groups[t].append({
                        "keep": "y", "language": lang, "category": cat, "tier": t,
                        "channel_name": c["snippet"]["title"],
                        "url": "https://www.youtube.com/channel/" + c["id"],
                        "channel_id": c["id"], "subscribers": subs,
                        "uploads_playlist": c["contentDetails"]["relatedPlaylists"]["uploads"],
                    })
        for t, found in groups.items():
            picked = random.sample(found, min(PER_TIER, len(found)))
            print(f"{lang:8} {cat:14} {t:7} {len(picked)}")
            rows += picked
    save("channels.csv", rows)

def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m: return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s

def upload_ids(playlist):
    ids, token = [], None
    while True:
        params = dict(part="contentDetails", playlistId=playlist, maxResults=50)
        if token: params["pageToken"] = token
        data = get("playlistItems", **params)
        dates = []
        for item in data["items"]:
            d = item["contentDetails"].get("videoPublishedAt")
            if not d: continue
            dates.append(d)
            if START <= d < END:
                ids.append(item["contentDetails"]["videoId"])
        token = data.get("nextPageToken")
        if not token or (dates and max(dates) < START):
            return ids

def collect_videos():
    with open("channels.csv", encoding="utf-8-sig") as f:
        channels = [r for r in csv.DictReader(f) if r["keep"].strip().lower() == "y"]
    rows, kept = [], 0
    today = time.strftime("%Y-%m-%d", time.gmtime())
    os.makedirs("cache", exist_ok=True)
    for n, ch in enumerate(channels, 1):
        cache = os.path.join("cache", ch["channel_id"] + ".json")
        found, done = [], os.path.exists(cache)
        if done:
            with open(cache, encoding="utf-8") as f:
                found = json.load(f)
        for batch in ([] if done else chunks(upload_ids(ch["uploads_playlist"]))):
            for v in get("videos", part="snippet,contentDetails,statistics,liveStreamingDetails",
                         id=",".join(batch))["items"]:
                if "liveStreamingDetails" in v:   # livestreams and premieres
                    continue
                s = v.get("statistics", {})
                found.append({
                    "video_id": v["id"], "channel_id": ch["channel_id"],
                    "channel_name": ch["channel_name"], "language": ch["language"],
                    "category": ch["category"], "tier": ch["tier"],
                    "subscribers": ch["subscribers"], "title": v["snippet"]["title"],
                    "published_at": v["snippet"]["publishedAt"],
                    "duration_sec": seconds(v["contentDetails"].get("duration")),
                    "views": s.get("viewCount", ""), "likes": s.get("likeCount", ""),
                    "comments": s.get("commentCount", ""), "collected_on": today,
                })
        if not done:
            with open(cache + ".tmp", "w", encoding="utf-8") as f:
                json.dump(found, f)
            os.replace(cache + ".tmp", cache)
        ok = len(found) >= MIN_UPLOADS
        if ok:
            rows += found
            kept += 1
        print(f"[{n}/{len(channels)}] {ch['channel_name']}: {len(found)}{'' if ok else ' (skipped)'}")
    print(f"Channels kept: {kept}")
    save("videos.csv", rows)

if __name__ == "__main__":
    # Optional new cohort only. Require a new directory for each search and never
    # allow mixed-date cache reuse. The frozen offline study never calls this file.
    from pathlib import Path
    if not KEY:
        sys.exit("Set the YT_API_KEY environment variable first.")
    actions = {"channels": collect_channels, "videos": collect_videos}
    if len(sys.argv) != 3 or sys.argv[1] not in actions:
        sys.exit("Usage: python src/collector.py channels|videos label")
    action, label = sys.argv[1:]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", label):
        sys.exit("Use a simple run label.")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    folder = Path(__file__).resolve().parents[1] / "followup" / (today + "_" + label)
    if action == "channels":
        folder.mkdir(parents=True,exist_ok=False)
    elif not (folder / "channels.csv").is_file() or (folder / "videos.csv").exists():
        sys.exit("Use today's reviewed candidate file in a fresh run.")
    os.chdir(folder)
    if action == "videos":
        with open("channels.csv", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if not re.fullmatch(r"UC[0-9a-zA-Z_-]{22}",row["channel_id"]):
                    sys.exit("Invalid channel ID.")
        for file in Path("cache").glob("*.json"):
            if any(v["collected_on"] != today for v in json.loads(file.read_text(encoding="utf8"))):
                sys.exit("Stale cache. Use a new run.")
    actions[action]()
