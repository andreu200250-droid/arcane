#!/usr/bin/env python3
"""Диагностика страницы поиска рынка: почему парсер находит лишь часть гемов.

Смотрим сырую разметку живой страницы поиска и считаем, сколько товаров
узнаёт каждый вариант парсера. Отчёт уходит в ветку diag.
"""
import re
import subprocess

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def fetch(url):
    p = subprocess.run(["curl", "-sS", "-m", "60", "-H", "User-Agent: " + UA,
                        "-H", "Accept: */*", "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = p.stdout.decode("utf-8", "replace").rpartition("\n")
    if code.strip() != "200":
        raise SystemExit("HTTP %s" % code.strip())
    return body


def unesc(s):
    """Как в воркфлоу: снимаем экранирование из разметки лотов."""
    s = s.replace('\\"', '"')
    return s.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&")


URL = "https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
b = fetch(URL)
out = []
out.append("URL: %s" % URL)
out.append("len(body) = %d" % len(b))
out.append("")
out.append("--- счётчики маркеров ---")
for pat in ['<a href="https://steamcommunity.com/market/listings/570/',
            'href=\\"https://steamcommunity.com/market/listings/570/',
            "market/listings/570/",
            "Prismatic:", "Prismatic%3A", "Quantity for sale", "From $",
            "market_listing_row_link", "search_result_row"]:
    out.append("%6d  %s" % (b.count(pat), pat))
out.append("")
out.append("--- окно вокруг первого 'Quantity for sale' (±400) ---")
i = b.find("Quantity for sale")
out.append(repr(b[max(0, i - 400):i + 400]))
out.append("")
out.append("--- окно вокруг 25-го 'Quantity for sale' (±400) ---")
idx = [m.start() for m in re.finditer("Quantity for sale", b)]
out.append("всего вхождений: %d" % len(idx))
if len(idx) > 24:
    j = idx[24]
    out.append(repr(b[max(0, j - 400):j + 400]))
out.append("")

QTY = re.compile(r"Quantity for sale:\s*<span[^>]*>\s*([\d,]+)\s*</span>")
PRICE = re.compile(r"From \$([\d,]+(?:\.\d+)?)")


def report(name, chunks):
    """Сколько товаров узнал вариант парсера и сколько из них — самоцветы."""
    items = []
    for c in chunks:
        mq, mp = QTY.search(c), PRICE.search(c)
        if not (mq and mp):
            continue
        href = c.split('"', 1)[0]
        mt = re.search(r"<span[^>]*>([^<]{2,60})</span>", c)
        items.append({"name": href, "type": mt.group(1).strip() if mt else "",
                      "n": mq.group(1), "ask": mp.group(1)})
    gems = [x for x in items if x["name"].startswith("Prismatic: ")]
    out.append("вариант «%s»: товаров %d, из них самоцветов %d" % (name, len(items), len(gems)))
    return gems


# --- как в воркфлоу сейчас ---
cur = [c for c in re.split(r'<a href="https://steamcommunity\.com/market/listings/570/', b)[1:]]
g_cur = report("как сейчас: ссылка в двойных кавычках", cur)

# --- вариант: режем по любому появлению ссылки на лот ---
loose = [b[m.end():] for m in re.finditer(r'market/listings/570/', b)]
g_loose = report("любое появление market/listings/570/", loose)

# --- вариант: режем по ссылке с любыми кавычками/экранированием ---
esc = [b[m.end():] for m in re.finditer(r'listings/570/(?:%[0-9A-Fa-f]{2}|[A-Za-z0-9\'\.\-])', b)]
g_esc = report("слово после listings/570/", esc)

out.append("")
out.append("--- чего не хватает текущему варианту ---")
have = {x["name"][11:] for x in g_cur}
allnames = set(re.findall(r"Prismatic:\s*([A-Za-z'’\- ]{2,40})", unesc(b)))
out.append("самоцветы в разметке (по тексту): %d" % len(allnames))
out.append("самоцветы, которые текущий парсер пропустил: %s"
           % sorted(allnames - have))
out.append("")
out.append("--- первые 3 пропущенных карточки целиком (первые 700 символов) ---")
seen = set()
for m in re.finditer(r'listings/570/Prismatic', b):
    nm = re.match(r"listings/570/Prismatic(?::|%3A)\s*([A-Za-z'’\- ]{2,40})", b[m.start():])
    if not nm:
        continue
    key = nm.group(1).strip()
    if key in have or key in seen:
        continue
    seen.add(key)
    out.append(">>> %s" % key)
    out.append(repr(b[m.start():m.start() + 700]))
    if len(seen) >= 3:
        break

open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
