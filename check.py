#!/usr/bin/env python3
"""監控 K-MONSTAR 搜尋結果，有新商品出現時透過 Telegram 通知。"""
import os
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

URL = "https://www.kmonstar.com.tw/search?q=solar+2027+sign"
STATE_FILE = Path("last_content.txt")


def fetch_products() -> dict:
    """回傳 {商品連結: 商品名稱}"""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(8000)
        items = page.eval_on_selector_all(
            "a[href*='/products/']",
            "els => els.map(e => [e.href, (e.innerText || e.title || '').trim()])",
        )
        browser.close()

    products = {}
    for href, text in items:
        href = href.split("?")[0].split("#")[0]
        if href not in products or (text and not products[href]):
            products[href] = " ".join(text.split())
    return products


def notify(text: str) -> None:
    token, chat_id = os.getenv("TG_BOT_TOKEN"), os.getenv("TG_CHAT_ID")
    print(text)
    if token and chat_id:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=15,
        )


def main() -> None:
    products = fetch_products()
    print("目前搜尋到商品數量:", len(products))
    for href, name in products.items():
        print("-", name or "(無名稱)", href)

    old = None
    if STATE_FILE.exists():
        old = set(STATE_FILE.read_text(encoding="utf-8").split())

    if old is None:
        print("首次記錄完成")
    else:
        new_links = [h for h in products if h not in old]
        if new_links:
            lines = [f"{products[h] or '(無名稱)'}\n{h}" for h in new_links[:15]]
            notify(
                "K-MONSTAR 搜尋出現新商品！\n"
                + URL
                + "\n\n"
                + "\n\n".join(lines)
            )
        else:
            print("無新商品")

    STATE_FILE.write_text("\n".join(products.keys()), encoding="utf-8")


if __name__ == "__main__":
    main()
