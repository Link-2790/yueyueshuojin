import json
import os
import requests
from bs4 import BeautifulSoup

ANALYST_URL = "https://pinglun.fx678.com/pinglun/analyst/60763"
PUSHPLUS_TOKEN = os.environ["PUSHPLUS_TOKEN"]
SEEN_FILE = "seen_articles.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen), f, ensure_ascii=False, indent=2)


def push_to_wechat(title, content):
    url = "https://www.pushplus.plus/send"
    payload = {
        "token": PUSHPLUS_TOKEN,
        "title": title,
        "content": content,
        "template": "markdown",
        "channel": "wechat",
    }
    resp = requests.post(url, json=payload, timeout=15)
    print(f"[PushPlus] {resp.status_code} {resp.text[:200]}")


def fetch_articles():
    resp = requests.get(ANALYST_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding
    soup = BeautifulSoup(resp.text, "html.parser")

    articles = []
    for a in soup.select('a[href*="/pinglun/article/"]'):
        href = a.get("href", "").strip()
        title = a.get_text(strip=True) or a.get("title", "").strip()
        if href and title:
            if href.startswith("/"):
                href = "https://pinglun.fx678.com" + href
            articles.append({"href": href, "title": title})

    seen_href = set()
    unique = []
    for item in articles:
        if item["href"] not in seen_href:
            seen_href.add(item["href"])
            unique.append(item)
    return unique


def main():
    seen = load_seen()
    articles = fetch_articles()

    if not articles:
        print("未抓取到任何文章，可能是页面结构变化或抓取被拦截。")
        return

    if not seen:
        for a in articles:
            seen.add(a["href"])
        save_seen(seen)
        print(f"首次初始化，已记录 {len(articles)} 篇历史文章，不推送。")
        return

    new_articles = [a for a in articles if a["href"] not in seen]

    if not new_articles:
        print("没有新文章。")
        return

    print(f"发现 {len(new_articles)} 篇新文章：")
    for a in new_articles:
        push_to_wechat(
            title="汇通网·李馨玥 新帖",
            content=f"**{a['title']}**\n\n[点击查看原文]({a['href']})"
        )
        seen.add(a["href"])

    save_seen(seen)


if __name__ == "__main__":
    main()