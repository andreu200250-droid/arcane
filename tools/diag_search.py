#!/usr/bin/env python3
"""Диагностика, часть 5: сохраняем живые страницы как фикстуры для харнесса.

Страница поиска (с count=100 — все результаты) и страницы лотов базовой арканы.
Кладём в ветку fixtures, чтобы офлайн-харнесс проверял парсеры на настоящей
разметке, а не на выдуманной.
"""
import os
import subprocess
import traceback
from urllib.parse import quote

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
out = []


def say(s):
    out.append(s)


def fetch(url, path=None):
    p = subprocess.run(["curl", "-sSL", "-m", "120", "-H", "User-Agent: " + UA,
                        "-H", "Accept: */*", "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = p.stdout.decode("utf-8", "replace").rpartition("\n")
    say("fetch %s -> %s, %d байт" % (url[:110], code.strip(), len(body)))
    if code.strip() != "200":
        raise RuntimeError("HTTP %s" % code.strip())
    if path:
        open(path, "w", encoding="utf-8").write(body)
        say("   сохранено в %s" % path)
    return body


try:
    os.makedirs("fixtures", exist_ok=True)
    fetch("https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
          "&count=100", "fixtures/search_full.html")
    lurl = ("https://steamcommunity.com/market/listings/570/"
            + quote("Fractal Horns of Inner Abysm"))
    # лоты Steam отдаёт по возрастанию цены, поэтому первые страницы — одни
    # дешёвые лоты с дефолтным гемом. Берём страницы из разных частей списка,
    # чтобы в харнессе были и разные гемы, и разные цены
    for tag, start in (("p1", 0), ("p2", 20), ("p3", 100), ("p4", 200), ("p5", 300)):
        fetch(lurl + "?start=%d&count=20&currency=1" % start,
              "fixtures/listings_%s.html" % tag)
    say("итого: %s" % sorted(os.listdir("fixtures")))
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
subprocess.run(["git", "commit", "-m", "фикстуры [skip ci]"],
               capture_output=True, text=True)
r = subprocess.run(["git", "push", "-q", "-f", "origin", "HEAD:fixtures"],
                   capture_output=True, text=True)
say("push fixtures -> %s %s" % (r.returncode, (r.stdout + r.stderr).strip()[:200]))
open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
