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

    if status
