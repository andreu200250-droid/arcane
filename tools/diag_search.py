#!/usr/bin/env python3
"""Диагностика страницы поиска рынка, часть 2.

В HTML только 30 карточек из 65 результатов. Смотрим: (а) работает ли листание
через start=, (б) что лежит в остальном HTML — там 114 упоминаний «Prismatic:».
"""
import os
import re
import subprocess
import traceback

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
out = []


def say(s):
    out.append(s)


def fetch(url):
    p = subprocess.run(["curl", "-sSL", "-m", "90", "-H", "User-Agent: " + UA,
                        "-H", "Accept: */*", "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = p.stdout.decode("utf-8", "replace").rpartition("\n")
    say("fetch %s\n   -> %s, %d байт" % (url, code.strip(), len(body)))
    if code.strip() != "200":
        raise RuntimeError("HTTP %s" % code.strip())
    return body


try:
    base = "https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
    pages = {}
    for start in (0, 30, 60):
        url = base + ("&start=%d" % start if start else "")
        pages[start] = fetch(url)

    for start, b in sorted(pages.items()):
        say("")
        say("=== start=%d: len=%d ===" % (start, len(b)))
        for pat in ['<a href="https://steamcommunity.com/market/listings/570/',
                    "market/listings/570/", "Quantity for sale", "From $",
                    "Prismatic%3A", "Prismatic:"]:
            say("   %6d  %r" % (b.count(pat), pat))
        names = [unq for unq in
                 (__import__("urllib.parse", fromlist=["unquote"]).unquote(m)
                  for m in re.findall(r'market/listings/570/([^"\\]+)', b))
                 if unq.startswith("Prismatic: ")]
        say("   самоцветов в ссылках: %d" % len(names))
        say("   первые 8: %s" % sorted(set(n[11:] for n in names))[:8])

    say("")
    say("=== чем отличаются страницы ===")
    s0 = set(re.findall(r'market/listings/570/([^"\\]+)', pages[0]))
    s30 = set(re.findall(r'market/listings/570/([^"\\]+)', pages.get(30, "")))
    s60 = set(re.findall(r'market/listings/570/([^"\\]+)', pages.get(60, "")))
    say("start=0: %d имён, start=30: %d, start=60: %d" % (len(s0), len(s30), len(s60)))
    say("только в start=30: %s" % sorted(s30 - s0)[:10])
    say("только в start=60: %s" % sorted(s60 - s0)[:10])

    say("")
    say("=== что в остальном HTML: окно вокруг 'Prismatic:' до карточек ===")
    b = pages[0]
    first_card = b.find("Quantity for sale")
    j = b.find("Prismatic:")
    say("первое 'Prismatic:' на смещении %d, первые карточки на %d" % (j, first_card))
    say(repr(b[max(0, j - 500):j + 900]))

    say("")
    say("=== есть ли данные всех 65 результатов в HTML (ищем 'total_count'/'results') ===")
    for pat in ["total_count", "search_result", "market_listing_row",
                "g_rgAssets", "rgSearchResults", "data-appid", "More results",
                "Load more", "show_more"]:
        say("   %6d  %r" % (b.count(pat), pat))

    say("")
    say("=== окно вокруг 40-го 'Prismatic:' ===")
    idx = [m.start() for m in re.finditer(r"Prismatic:", b)]
    say("всего вхождений 'Prismatic:': %d" % len(idx))
    if len(idx) > 39:
        k = idx[39]
        say(repr(b[max(0, k - 400):k + 400]))
except BaseException:
    say("СБОЙ: " + traceback.format_exc())

try:
    open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))
except BaseException:
    out.append("файл не записан: " + traceback.format_exc())
    open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))

for cmd in (["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            ["git", "config", "user.name", "github-actions[bot]"],
            ["git", "add", "-A"]):
    subprocess.run(cmd, capture_output=True, text=True)
subprocess.run(["git", "commit", "-m", "разметка поиска 2 [skip ci]"],
               capture_output=True, text=True)
ref = os.environ.get("GITHUB_REF_NAME", "arena/617a7a31-arcane")
subprocess.run(["git", "push", "origin", "HEAD:" + ref], capture_output=True, text=True)
print("\n".join(out))
