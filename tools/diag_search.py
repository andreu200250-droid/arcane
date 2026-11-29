#!/usr/bin/env python3
"""Диагностика, часть 4.

1) Страница поиска с count=100: сколько самоцветов узнаёт тот же парсер,
   что и в воркфлоу (без count=100 он видел лишь 19 из ~36).
2) Страница лотов: сортирует ли sort_column=price&sort_dir=asc по цене.
"""
import os
import re
import subprocess
import traceback
from html import unescape
from urllib.parse import quote, unquote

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
    say("fetch %s -> %s, %d байт" % (url, code.strip(), len(body)))
    if code.strip() != "200":
        raise RuntimeError("HTTP %s" % code.strip())
    return body


def search_items(body):
    """Ровно как в воркфлоу."""
    res = []
    for chunk in re.split(r'<a href="https://steamcommunity\.com/market/listings/570/',
                          body)[1:]:
        href = chunk.split('"', 1)[0]
        m_qty = re.search(r'Quantity for sale:\s*<span[^>]*>\s*([\d,]+)\s*</span>', chunk)
        m_price = re.search(r'From \$([\d,]+(?:\.\d+)?)', chunk)
        if not (m_qty and m_price):
            continue
        m_type = re.search(r"<span[^>]*>([^<]{2,60})</span>", chunk)
        res.append({"name": unquote(unescape(href)),
                    "type": m_type.group(1).strip() if m_type else "",
                    "n": int(m_qty.group(1).replace(",", "")),
                    "ask": float(m_price.group(1).replace(",", ""))})
    return res


def unesc(s):
    return s.replace('\\"', '"').replace("\\u003c", "<").replace("\\u003e", ">").replace(
        "\\u0026", "&")


try:
    say("=== парсер поиска: без count= и с count=100 ===")
    for extra in ("", "&count=100"):
        b = fetch("https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
                  + extra)
        items = search_items(b)
        gems = [i for i in items if i["name"].startswith("Prismatic: ")]
        say("   %-12s товаров %d, самоцветов %d" % (extra or "(нет)", len(items), len(gems)))
        for i in sorted(gems, key=lambda x: x["name"])[:40]:
            say("      %-28s заявок %4d, от %8.2f" % (i["name"][11:], i["n"], i["ask"]))

    say("")
    say("=== страница лотов: сортировка по цене ===")
    lurl = ("https://steamcommunity.com/market/listings/570/"
            + quote("Fractal Horns of Inner Abysm") + "?start=0&count=20&currency=1")
    for extra in ("", "&sort_column=price&sort_dir=asc", "&sort=price&sort_dir=asc",
                  "&sort_column=price&sort_dir=desc"):
        try:
            b = fetch(lurl + extra)
        except Exception as e:
            say("   %s -> %s" % (extra, e))
            continue
        sub = unesc(b)
        prices = [float(x.strip("$").replace(",", ""))
                  for x in re.findall(r'strSubtotal":"(\$[\d,\.]+)"', sub)]
        say("   %-32s лотов %d, первые %s, минимум %.2f"
            % (extra, len(prices), prices[:4], min(prices) if prices else -1))
except BaseException:
    say("СБОЙ: " + traceback.format_exc())

try:
    open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))
except BaseException:
    open("diag_search.txt", "w", encoding="utf-8").write(
        "\n".join(out + ["файл: " + traceback.format_exc()]))

for cmd in (["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            ["git", "config", "user.name", "github-actions[bot]"],
            ["git", "add", "-A"]):
    subprocess.run(cmd, capture_output=True, text=True)
subprocess.run(["git", "commit", "-m", "разметка поиска 4 [skip ci]"],
               capture_output=True, text=True)
ref = os.environ.get("GITHUB_REF_NAME", "arena/617a7a31-arcane")
subprocess.run(["git", "push", "origin", "HEAD:" + ref], capture_output=True, text=True)
print("\n".join(out))
