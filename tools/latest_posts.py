# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Write the latest nothans.com posts into README.md, between the posts markers. Standard library only.

uv run tools/latest_posts.py            (or python3 tools/latest_posts.py)

Reads https://nothans.com/feed and keeps the README unchanged when the feed cannot be read, so a bad day at the blog
never empties the list.
"""
import email.utils
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

FEED = "https://nothans.com/feed"
COUNT = 5
START, END = "<!-- posts:start -->", "<!-- posts:end -->"
README = pathlib.Path(__file__).resolve().parent.parent / "README.md"


def posts():
    request = urllib.request.Request(FEED, headers={"User-Agent": "nothans-profile (+https://github.com/nothans/nothans)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        date = email.utils.parsedate_to_datetime(item.findtext("pubDate"))
        if title and link.startswith("https://nothans.com/"):
            yield title, link, date


def main():
    try:
        latest = list(posts())[:COUNT]
    except Exception as error:  # noqa: BLE001  network or feed trouble: keep what is there
        print(f"feed not read ({error}); README unchanged")
        return 0
    if not latest:
        print("feed had no posts; README unchanged")
        return 0
    lines = [f"- [{title}]({link}), {date:%B} {date.day}, {date:%Y}" for title, link, date in latest]
    readme = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(readme):
        print("posts markers not found in README.md")
        return 1
    updated = pattern.sub(lambda _: START + "\n" + "\n".join(lines) + "\n" + END, readme)
    if updated != readme:
        README.write_text(updated, encoding="utf-8", newline="\n")
        print(f"README updated with {len(lines)} posts")
    else:
        print("README already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
