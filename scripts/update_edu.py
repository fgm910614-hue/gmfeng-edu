#!/usr/bin/env python3
"""Fetch public education RSS/Atom feeds and update data.json without inventing items."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data.json"
MAX_ITEMS = 50
USER_AGENT = "GMFENG-EDU-Intelligence/1.0 (+https://edu.gmfeng.com)"

# Public RSS/Atom endpoints. A failed feed is skipped and reported; no placeholder news is generated.
FEEDS = [
    {"name": "The PIE News", "url": "https://thepienews.com/feed/", "region": "全球"},
    {"name": "ICEF Monitor", "url": "https://monitor.icef.com/feed/", "region": "全球"},
    {"name": "Inside Higher Ed", "url": "https://www.insidehighered.com/rss.xml", "region": "美国"},
    {"name": "Department for Education", "url": "https://www.gov.uk/government/organisations/department-for-education.atom", "region": "英国"},
]

def clean(value):
    value = unescape(re.sub(r"<[^>]+>", " ", value or ""))
    return re.sub(r"\s+", " ", value).strip()

def child_text(element, names):
    for child in element.iter():
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in names and child.text:
            return child.text.strip()
    return ""

def item_link(element):
    for child in element:
        if child.tag.rsplit("}", 1)[-1].lower() == "link":
            href = child.attrib.get("href")
            if href:
                return href.strip()
            if child.text:
                return child.text.strip()
    return ""

def normalize_url(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))

def published_date(raw):
    if not raw:
        return ""
    try:
        dt = parsedate_to_datetime(raw)
    except Exception:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).date().isoformat()

def classify(title, summary):
    text = (title + " " + summary).lower()
    rules = [
        ("考试与测评", ["ielts", "toefl", "sat", "act", "esat", "tmua", "ucas", "考试", "assessment", "testing"]),
        ("国际课程研究", ["ib ", "international baccalaureate", "a-level", "alevel", "igcse", "curriculum", "ap course"]),
        ("国际学校情报", ["international school", "school admissions", "school enrolment", "国际学校", "招生"]),
        ("AI与未来教育", ["artificial intelligence", " generative ai", " edtech", "education technology", "人工智能", "生成式ai"]),
        ("教育行业研究", ["international student", "student mobility", "higher education", "tuition", "visa", "university sector"]),
    ]
    for category, terms in rules:
        if any(term in text for term in terms):
            return category
    return "全球教育快讯"

def parse_feed(xml_bytes, feed):
    root = ET.fromstring(xml_bytes)
    entries = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1].lower() in ("item", "entry")]
    results = []
    for entry in entries:
        title = clean(child_text(entry, {"title"}))
        link = item_link(entry)
        if not title or not link.startswith("http"):
            continue
        summary = clean(child_text(entry, {"description", "summary", "content", "encoded"}))
        date = published_date(child_text(entry, {"pubdate", "published", "updated", "date"}))
        results.append({
            "title": title[:240],
            "summary": (summary or "打开原文查看完整内容。")[:600],
            "source": feed["name"],
            "url": normalize_url(link),
            "category": classify(title, summary),
            "region": feed["region"],
            "published": date,
        })
    return results

def main():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    existing_sources = data.get("sources", [])
    collected = []
    errors = []
    for feed in FEEDS:
        try:
            request = urllib.request.Request(feed["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = response.read(4_000_000)
            entries = parse_feed(payload, feed)
            collected.extend(entries)
            print(f"[OK] {feed['name']}: {len(entries)} entries")
        except Exception as exc:
            errors.append(f"{feed['name']}: {type(exc).__name__}: {exc}")
            print(f"[WARN] {feed['name']}: {type(exc).__name__}: {exc}")

    # Keep only unique, dated items from the feeds; sort newest first.
    seen = set()
    unique = []
    for item in sorted(collected, key=lambda x: x["published"], reverse=True):
        key = item["url"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    data["items"] = unique[:MAX_ITEMS]
    data["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data["collection"] = {
        "feed_count": len(FEEDS),
        "successful_feed_count": len(FEEDS) - len(errors),
        "collected_count": len(collected),
        "unique_count": len(unique),
        "target_per_day": "30-50; actual count is not padded",
        "errors": errors,
    }
    data["sources"] = existing_sources
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[DONE] saved {len(data['items'])} unique items")

if __name__ == "__main__":
    main()
