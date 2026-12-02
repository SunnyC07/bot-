#!/usr/bin/env python3
"""監控番薯市場 (번개장터) 商品價格與狀態，變動時透過 Telegram 通知。"""
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL = "https://m.bunjang.co.kr/products/385014281"
STATE_FILE = Path("last_content.txt")
UA = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36"
)


def fetch_state() -> dict:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(user_agent=UA, locale="ko-KR")
        page = ctx.new_page()
        resp = page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        status = resp.status if resp else 0
        html = page.content()
        body_text = page.inner_text("body")
        browser.close()

    print("HTTP 狀態:", status)
    print("頁面文字前 300 字:", body_text[:300].replace("\n", " | "))

    if status in (404, 410):
        return {"商品": "-", "價格": "-", "狀態": "已下架或無法存取"}

    soup = BeautifulSoup(html, "html.parser")

    def meta(prop: str) -> str:
        tag = soup.find("meta", attrs={"property": prop}) or soup.find(
            "meta", attrs={"name": prop}
        )
        return tag["content"].strip() if tag and tag.get("content") else ""

    price = meta("product:price:amount")
    if not price:
        m = re.search(r"가격:\s*([\d,]+)원", meta("og:description"))
        if m:
            price = m.group(1).replace(",", "")
    if not price:
        m = re.search(r"([\d,]{4,})\s*원", body_text)
        if m:
            price = m.group(1).replace(",", "")

    if not price:
        raise RuntimeError("抓不到價格 (頁面可能被擋或結構改變)")

    title = soup.title.get_text(strip=True) if soup.title else ""
    availability = meta("product:availability") or "unknown"

    return {
        "商品": title.split("|")[0].strip(),
        "價格": f"{int(price):,} 韓元",
        "狀態": availability,
    }


def notify(text: str) -> None:
    token, chat_id = os.getenv("TG_BOT_TOKEN"), os.getenv("TG_CHAT_ID")
    print(text)
    if token and chat_id:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=15,
        )


def to_text(state: dict) -> str:
    return "\n".join(f"{k}: {v}" for k, v in state.items())


def main() -> None:
    state = fetch_state()
    new_text = to_text(state)
    print(new_text)

    old_text = STATE_FILE.read_text(encoding="utf-8") if STATE_FILE.exists() else None

    if old_text is None:
        print("首次記錄完成")
    elif old_text != new_text:
        notify(
            "番薯市場商品有變動！\n"
            + URL
            + "\n\n【舊】\n"
            + old_text
            + "\n\n【新】\n"
            + new_text
        )
    else:
        print("無變動")

    STATE_FILE.write_text(new_text, encoding="utf-8")


if __name__ == "__main__":
    main()
