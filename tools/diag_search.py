#!/usr/bin/env python3
"""Диагностика страницы поиска рынка: почему парсер находит лишь часть гемов.

Смотрим сырую разметку живой страницы поиска, считаем, сколько товаров узнаёт
каждый вариант парсера. Отчёт кладём в файл и в сообщение коммита — сообщение
читается через API даже если что-то пошло не так.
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
    p = subprocess.run(["curl", "-sS", "-m", "60", "-H", "User-Agent: " + UA,
                        "-H", "Accept: */*", "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = p.stdout.decode("utf-8", "replace").rpartition("\n")
    say("fetch %s -> %s, %d байт, stderr=%r"
        % (url[:60], code.strip(), len(body), p.stderr.decode()[:200]))
    if code.strip() != "200":
        raise RuntimeError("HTTP %s" % code.strip())
    return body


try:
    URL = "https://steamcommunity.com/market/search?q=prismatic&appid=570&currency=1"
    b = fetch(URL)
    say("len(body) = %d" % len(b))
    say("")
    say("--- счётчики маркеров ---")
    for pat in ['<a href="https://steamcommunity.com/market/listings/570/',
                'href=\\"https://steamcommunity.com/market/listings/570/',
                "market/listings/570/",
                "Prismatic:", "Prismatic%3A", "Quantity for sale", "From $",
                "market_listing_row_link", "search_result_row", "\\\"Quantity"]:
        say("%6d  %r" % (b.count(pat), pat))

    QTY = re.compile(r"Quantity for sale:\s*<span[^>]*>\s*([\d,]+)\s*</span>")
    PRICE = re.compile(r"From \$([\d,]+(?:\.\d+)?)")

    def report(name, chunks):
        items = []
        for c in chunks:
            mq, mp = QTY.search(c), PRICE.search(c)
            if not (mq and mp):
                continue
            href = c.split('"', 1)[0].replace("\\", "")
            mt = re.search(r"<span[^>]*>([^<]{2,60})</span>", c)
            items.append({"name": href, "type": mt.group(1).strip() if mt else "",
                          "n": mq.group(1), "ask": mp.group(1)})
        gems = [x for x in items if x["name"].startswith("Prismatic: ")]
        say("вариант «%s»: товаров %d, самоцветов %d" % (name, len(items), len(gems)))
        return gems

    cur = re.split(r'<a href="https://steamcommunity\.com/market/listings/570/', b)[1:]
    g_cur = report("как сейчас: <a href=\"...\"", cur)
    loose = [b[m.end():] for m in re.finditer(r"market/listings/570/", b)]
    g_loose = report("любое появление market/listings/570/", loose)

    say("")
    say("--- кого не хватает текущему варианту ---")
    have = {x["name"][11:] for x in g_cur}
    allnames = set(re.findall(r"Prismatic:\s*([A-Za-z'’\- ]{2,40})", b.replace('\\"', '"')))
    say("в разметке по тексту: %d самоцветов" % len(allnames))
    say("пропущено: %s" % sorted(allnames - have))

    say("")
    say("--- окно вокруг 1-го и 20-го 'Quantity for sale' (±350) ---")
    idx = [m.start() for m in re.finditer("Quantity for sale", b)]
    say("вхождений: %d" % len(idx))
    for k in (0, min(19, len(idx) - 1)):
        if k < len(idx):
            j = idx[k]
            say("### вхождение %d (смещение %d)" % (k, j))
            say(repr(b[max(0, j - 350):j + 350]))
except BaseException:
    say("СБОЙ: " + traceback.format_exc())

say("")
say("CWD=%s" % os.getcwd())
say("LS=%s" % sorted(os.listdir("."))[:40])
try:
    open("diag_search.txt", "w", encoding="utf-8").write("\n".join(out))
    say("файл diag_search.txt записан")
except BaseException:
    say("файл не записан: " + traceback.format_exc())

for cmd in (["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
            ["git", "config", "user.name", "github-actions[bot]"],
            ["git", "add", "-A"]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    say("git %s -> %s %s" % (" ".join(cmd[1:3]), r.returncode, (r.stdout + r.stderr).strip()[:200]))

msg = "разметка поиска [skip ci]\n\n" + "\n".join(out)[:1200]
r = subprocess.run(["git", "commit", "-m", msg], capture_output=True, text=True)
say("commit -> %s %s" % (r.returncode, (r.stdout + r.stderr).strip()[:200]))
ref = os.environ.get("GITHUB_REF_NAME", "arena/617a7a31-arcane")
r = subprocess.run(["git", "push", "origin", "HEAD:" + ref], capture_output=True, text=True)
say("push -> %s %s" % (r.returncode, (r.stdout + r.stderr).strip()[:300]))
print("\n".join(out))
