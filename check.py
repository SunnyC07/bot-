#!/usr/bin/env python3
"""監控番薯市場 (번개장터) 商品價格與狀態，變動時透過 Telegram 通知。"""
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://m.bunjang.co.kr/products/385014281"
STATE_FILE = Path("last_content.txt")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
}


def fetch_state() -> dict:
    r = requests.get(URL, headers=HEADERS, timeout=30)
    if r.status_code in (404, 410):
        return {"狀態": "已下架或無法存取", "價格": "-"}
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    def meta(prop: str) -> str:
        tag = soup.find("meta", attrs={"property": prop}) or soup.find(
            "meta", attrs={"name": prop}
        )
        return tag["content"].strip() if tag and tag.get("content") else ""

    price = meta("product:price:amount")
    if not price:
        m = re.search(r"가격:\s*([\d,]+)원", meta("og:description"))
        price = m.group(1).replace(",", "") if m else ""

    title = soup.title.get_text(strip=True) if soup.title else ""
    availability = meta("product:availability") or "unknown"

    if not price:
        raise RuntimeError("抓不到價格 (頁面可能被擋或結構改變)")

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
