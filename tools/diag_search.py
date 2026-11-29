#!/usr/bin/env python3
"""Диагностика, часть 3.

1) Можно ли вытянуть со страницы поиска все 65 результатов (count=, вид сортировки).
2) Сортирует ли страница лотов по цене — тогда даже неполный скан видит дешёвые лоты.
"""
import json
import os
import re
import subprocess
import traceback
from urllib.parse import quote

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


def gem_names(b):
    """Имена самоцветов из ссылок на лоты в отрендеренных карточках."""
    names = set()
    for m in re.findall(r'market/listings/570/([^"\\]+)', b):
        n = m.replace("%3A", ":").replace("%20", " ").replace("%27", "'")
        if n.startswith("Prismatic: "):
            names.add(n[11:])
    return names


try:
    base = "https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
    say("=== варианты страницы поиска ===")
    for extra in ("", "&count=100", "&count=65", "&start=30&count=30",
                  "&start=30&count=100", "&sort_column=name&sort_dir=asc"):
        b = fetch(base + extra)
        names = gem_names(b)
        cards = b.count("Quantity for sale")
        say("   %-28s карточек %3d, самоцветов в ссылках %2d"
            % (extra or "(нет)", cards, len(names)))
        say("      всего различных имён за все варианты ниже")

    say("")
    say("=== все ли 65 результатов лежат в React-кеше страницы ===")
    b = fetch(base)
    hashes = re.findall(r'\\"strHash\\":\\"([^"\\\\]{2,60})\\"', b)
    say("   strHash в кеше: %d, различных: %d" % (len(hashes), len(set(hashes))))
    say("   самоцветы среди них: %d" % len({h[11:] for h in set(hashes)
                                            if h.startswith("Prismatic: ")}))
    say("   distinct strHash (первые 40): %s" % sorted(set(hashes))[:40])

    say("")
    say("=== сколько страниц в кеше (pages:[...]) ===")
    for m in re.finditer(r'\\"pages\\":\[', b):
        say("   pages[ на смещении %d, дальше: %s"
            % (m.start(), repr(b[m.start():m.start() + 120])))
        break
    say("   вхождений '\\\"start\\\":' рядом с results: %d"
        % len(re.findall(r'\\"start\\":(\d+)', b)))

    say("")
    say("=== страница лотов: сортировка по цене ===")
    lurl = ("https://steamcommunity.com/market/listings/570/"
            + quote("Fractal Horns of Inner Abysm") + "?start=0&count=20&currency=1")
    b1 = fetch(lurl)
    p1 = [float(x) for x in re.findall(r'strSubtotal":"\$([\d,\.]+)"', b1)]
    say("   без сортировки: лотов %d, цены %s ... %s, минимум %.2f"
        % (len(p1), p1[:3], p1[-3:], min(p1) if p1 else -1))
    for extra in ("&sort_column=price&sort_dir=asc", "&sort=price&sort_dir=asc"):
        try:
            b2 = fetch(lurl + extra)
            p2 = [float(x) for x in re.findall(r'strSubtotal":"\$([\d,\.]+)"', b2)]
            say("   %-32s лотов %d, первые %s, минимум %.2f"
                % (extra, len(p2), p2[:3], min(p2) if p2 else -1))
        except Exception as e:
            say("   %s -> %s" % (extra, e))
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
subprocess.run(["git", "commit", "-m", "разметка поиска 3 [skip ci]"],
               capture_output=True, text=True)
ref = os.environ.get("GITHUB_REF_NAME", "arena/617a7a31-arcane")
subprocess.run(["git", "push", "origin", "HEAD:" + ref], capture_output=True, text=True)
print("\n".join(out))
