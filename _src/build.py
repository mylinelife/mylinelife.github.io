#!/usr/bin/env python3
"""Сборщик сайта MyLineLife. Запуск: python3 _src/build.py (из корня репозитория).
Генерирует HTML-страницы, sitemap.xml, robots.txt, 404.html и общий CSS."""
import re, json, os, sys, html
sys.path.insert(0, os.path.dirname(__file__))
from data_tarot import TAROT
MORE = {}
from data_tarot_more6 import WORK
from data_tarot_more7 import MEN
for _n in ('data_tarot_more1', 'data_tarot_more2', 'data_tarot_more3', 'data_tarot_more4', 'data_tarot_more5'):
    try:
        _mod = __import__(_n)
        MORE.update(getattr(_mod, 'MORE' + _n[-1], {}))
    except ImportError:
        pass
from data_runes import RUNES
from data_palm import PALM
from data_palm_signs import SIGNS
from data_runes_extra1 import EXTRA1
from data_runes_extra2 import EXTRA2
from data_runes_extra3 import PRACTICE
RUNE_X = {**EXTRA1, **EXTRA2}
from data_hubs_extra import SUIT_X, RUNES_HUB_X, PALM_X, PALM_SHOWS, HUB_SOURCES, TAROT_HUB, RUNES_HUB, SUIT_HUB
from data_minor import MINOR, SUITS
from data_deepen import RUNE_DEEP, CARD_DEEP, DAY_DEEP, PALM_DEEP, SUIT_DEEP, MODIFIED
from data_rework import REWORK
from data_rework_more import REWORK_MORE
import data_arkan
import data_llm
import data_compat
import data_sudba
import data_spread
import data_matrica
from bot_links import bot_url

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE = "https://mylinelife.ru"
BOT = "https://t.me/mylinelife_bot"
CHANNEL = "https://t.me/mylinelife_daily"
VK = "https://vk.ru/mylinelife_daily"
PINTEREST = "https://ru.pinterest.com/mylinelife_bot/"
TODAY = "2026-10-24"
TODAY_RU = "24 октября 2026"
CSS_V = "14"
CSS_INLINE = open(os.path.join(ROOT, "assets", "style.css"), encoding="utf8").read().strip()
E = html.escape
RU_MONTHS = ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
for _s in WORK:
    MODIFIED.setdefault(f"/taro/{_s}/", "2026-11-08")


# народные названия линий, которые часто ищут (Вордстат, GSC)
PALM_ALIAS = {"liniya-serdca": "линия любви", "liniya-golovy": "линия ума"}
for _s in PALM_ALIAS:
    MODIFIED[f"/hiromantiya/{_s}/"] = "2026-11-08"
# 15.11.2026: схемы ладони для каждого варианта линии
for _s in ("liniya-serdca", "liniya-zhizni"):
    MODIFIED[f"/hiromantiya/{_s}/"] = "2026-11-15"
# 26.11.2026: ответы на формулировки запросов из Search Console
for _u in ("/hiromantiya/razdvoennaya-liniya-serdca/", "/taro/troyka-zhezlov/", "/runy/otala/"):
    MODIFIED[_u] = "2026-11-26"
# 7.12.2026: description под запросы из топ-10 и раздел «Двойная линия сердца»
for _u in ("/runy/algiz/", "/runy/eyvaz/", "/runy/mannaz/", "/hiromantiya/liniya-braka/", "/hiromantiya/razdvoennaya-liniya-serdca/"):
    MODIFIED[_u] = "2026-12-07"
# 9.12.2026: блоки «Часто ищут» на хабах, Organization с профилями на «О проекте»
for _u in ("/taro/", "/runy/", "/hiromantiya/", "/o-proekte/"):
    MODIFIED[_u] = "2026-12-09"
# 11.12.2026: ссылки на новый калькулятор «Число судьбы»
for _u in ("/taro/", "/sovmestimost-po-date-rozhdeniya/", "/taro/arkan-po-date-rozhdeniya/", "/llm-info/"):
    MODIFIED[_u] = "2026-12-11"
# 21.12.2026: ссылки на калькулятор «Матрица судьбы»
for _u in ("/taro/", "/taro/arkan-po-date-rozhdeniya/", "/chislo-sudby-po-date-rozhdeniya/", "/llm-info/"):
    MODIFIED[_u] = "2026-12-20"
# 22.12.2026: реворк рун, проверенные по источникам разделы вместо шаблона
for _s in ("fehu", "uruz", "ansuz", "algiz", "eyvaz", "dagaz", "hagalaz", "yera", "turisaz", "pert", "inguz"):
    MODIFIED[f"/runy/{_s}/"] = "2026-12-22"
# 22.12.2026: ссылки на новый инструмент «Расклад Таро на 3 карты»
for _u in ("/taro/", "/taro/karta-dnya/", "/llm-info/", "/taro/rasklad-na-3-karty/"):
    MODIFIED[_u] = "2026-12-22"


def mod_iso(url):
    """Дата последнего изменения страницы: общая TODAY, если страницу не правили позже."""
    return MODIFIED.get(url, TODAY)


def mod_ru(url):
    y, m, d = mod_iso(url).split("-")
    return f"{int(d)} {RU_MONTHS[int(m)]} {y}"


def summary_table(title, head, rows):
    """Сводная таблица хаба: короткие ответы, которые удобно цитировать поиску и ИИ-ответам."""
    th = "".join(f"<th scope=\"col\">{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" if i == 0 and not h.startswith(("№", "Число")) else f'<td data-l="{h}">{c}</td>' for i, (h, c) in enumerate(zip(head, r))) + "</tr>" for r in rows)
    return f'<section class="card prose"><h2>{title}</h2><div class="tbl"><table class="rows"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div></section>'


def sources_html(key):
    """Раздел «Источники» хаба: факты и ссылки на проверенные статьи."""
    li = "".join(f'<li>{t}' + (f' <a href="{u}" rel="noopener" target="_blank">{"Википедия" if "wikipedia" in u else "Project Gutenberg"}</a>' if u else "") + "</li>" for t, u in HUB_SOURCES[key])
    return f'<section class="prose card"><h2>Источники</h2><ol>{li}</ol></section>'


def first_sentence(t):
    return t.split(". ")[0].rstrip(".") + "."


def two_sentences(t, before="", after=""):
    """Первые две фразы толкования. Если фраза одна, добавляем первую фразу before (перед ней) или after (после)."""
    split = lambda x: re.split(r"(?<=[.!?…])\s+", x.strip())
    s = split(t)
    return " ".join(s[:2] if len(s) > 1 else [x for x in (split(before)[0], s[0], split(after)[0]) if x])


def deep_html(d):
    """Дополнительные разделы страницы из data_deepen: абзацы через пустую строку."""
    if not d:
        return ""
    return "".join(f'<section class="prose card"><h2>{h}</h2>' + "".join(f"<p>{x}</p>" for x in t.split("\n\n")) + "</section>"
                   for h, t in d["sections"])


# Переработанные страницы: свой текст и порядок разделов, короткий дисклеймер, 4-6 связанных страниц с пояснением,
# в FAQ только новые вопросы. Чтобы добавить карту или руну: текст в data_rework.REWORK и URL сюда.
# Страницы из индекса Google (check_site.GOOGLE_INDEX) не добавлять.
REWORKED = [
    "/taro/solnce/", "/taro/zvezda/", "/taro/mir/", "/taro/sud/", "/taro/otshelnik/", "/taro/dyavol/",
    "/taro/imperatrica/", "/taro/kolesnica/", "/taro/koleso-fortuny/", "/taro/poveshennyy/", "/taro/mag/", "/taro/shut/",
]
REWORK.update(REWORK_MORE)
REWORKED += list(REWORK_MORE)
# 22.12.2026: переработка карт и исправление ошибок из аудита
for _u in REWORKED + ["/taro/rycar-pentakley/", "/taro/mag/", "/taro/smert/", "/taro/kubki/", "/hiromantiya/"]:
    MODIFIED[_u] = "2026-12-22"


def rework_of(url):
    """Новый текст страницы, если она в списке REWORKED, иначе None (страница собирается по старому шаблону)."""
    return REWORK[url] if url in REWORKED else None


def rework_sections(rw, yesno=""):
    """Разделы переработанной страницы в её собственном порядке; вложенный список = два раздела рядом."""
    def one(h, t, cls):
        big = f'<p class="big">{yesno}</p>' if yesno and h.endswith(": да или нет") else ""
        return f'<section class="{cls}{" yes" if big else ""}"><h2>{h}</h2>{big}' + "".join(f"<p>{x}</p>" for x in t.split("\n\n")) + "</section>"
    return "".join('<div class="entry-grid">' + "".join(one(*x, "card") for x in s) + "</div>" if isinstance(s, list)
                   else one(*s, "prose card") for s in rw["sections"])


def rework_meta(url):
    """Дата, редакция и оговорка одной строкой вместо трёх."""
    return (f'<p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, толкования носят развлекательный характер · '
            f'<a href="/o-proekte/#metodika">как мы работаем</a></p>')


def rework_related(rw):
    """4-6 связанных страниц с пояснением вместо списка всех соседей."""
    title, items = rw["related"]
    li = "".join(f'<li><a href="{u}">{n}</a>: {why}</li>' for u, n, why in items)
    return f'<section class="prose card" data-related><h2>{title}</h2><ul class="combos">{li}</ul></section>'


for _u in (
    "/hiromantiya/",
    "/hiromantiya/linii-golovy-i-zhizni-nachinayutsya-vmeste/",
    "/hiromantiya/liniya-braka/",
    "/hiromantiya/liniya-golovy/",
    "/hiromantiya/liniya-serdca/",
    "/hiromantiya/liniya-sudby/",
    "/hiromantiya/liniya-zhizni/",
    "/hiromantiya/ostrov-na-linii-golovy/",
    "/hiromantiya/razdvoennaya-liniya-serdca/",
    "/hiromantiya/znaki-na-ladoni/",
    "/taro/chetverka-pentakley/",
    "/taro/devyatka-kubkov/",
    "/taro/korol-mechey/",
    "/taro/korol-zhezlov/",
    "/taro/mag/",
    "/taro/pyaterka-pentakley/",
    "/taro/rycar-pentakley/",
    "/taro/solnce/",
    "/taro/troyka-kubkov/",
    "/taro/troyka-zhezlov/",
    "/taro/umerennost/",
    "/taro/vosmerka-pentakley/",
):
    MODIFIED[_u] = "2026-12-28"


pages = []  # (path, priority, changefreq)


PINS = {
    "/hiromantiya/": ("pin-linii-na-ruke", "Линии на руке и их значение — схема ладони: линия жизни, сердца, головы и судьбы"),
    "/hiromantiya/liniya-zhizni/": ("pin-liniya-zhizni", "Линия жизни на руке — схема и значение в хиромантии"),
    "/hiromantiya/liniya-serdca/": ("pin-liniya-serdca", "Линия сердца на руке — схема и значение в хиромантии"),
    "/hiromantiya/liniya-golovy/": ("pin-liniya-golovy", "Линия головы на руке — схема и значение в хиромантии"),
    "/hiromantiya/liniya-sudby/": ("pin-liniya-sudby", "Линия судьбы на руке — схема и значение в хиромантии"),
    "/taro/": ("pin-znachenie-kart-taro", "Значение карт Таро Уэйта — шпаргалка: любовь, работа, совет, да или нет"),
    "/taro/vlyublennye/": ("pin-taro-vlyublennye", "Карта Таро Влюблённые — значение в любви и отношениях"),
    "/runy/": ("pin-vse-runy", "Все руны Старшего Футарка и их значение — таблица 24 рун"),
}


def pin_block(url):
    if url not in PINS:
        return ""
    name, alt = PINS[url]
    return f"""<section class="pin-block card">
  <img src="/assets/pins/{name}.jpg" width="500" height="750" loading="lazy" alt="{E(alt)}" data-pin-description="{E(alt)} — MyLineLife">
  <div><h2>Шпаргалка</h2><p>Сохрани картинку себе в Pinterest или на телефон, чтобы она была под рукой.</p>
  <p><a class="btn btn-ghost btn-sm" href="https://www.pinterest.com/pin/create/button/?url={SITE}{url}&amp;media={SITE}/assets/pins/{name}.jpg&amp;description={E(alt)}" target="_blank" rel="noopener">Сохранить в Pinterest</a></p></div>
</section>"""


def write(path, content):
    rel = path.lstrip("/")
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    full = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def bot(src):
    return bot_url(src)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}


def faq_ld(qa):
    if not qa:
        return None
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}


# страницы, вышедшие позже запуска сайта (24.10.2026): реальная дата публикации
PUBLISHED = {"/gadaniya-na-svyatki/": "2026-11-24", "/chislo-sudby-po-date-rozhdeniya/": "2026-12-11", "/matrica-sudby/": "2026-12-20", "/taro/rasklad-na-novyy-god/": "2026-12-20",
             "/taro/rasklad-na-3-karty/": "2026-12-22"}


def article_ld(title, desc, url):
    return {"@type": "Article", "headline": title, "description": desc, "inLanguage": "ru",
            "datePublished": PUBLISHED.get(url, TODAY), "dateModified": mod_iso(url), "mainEntityOfPage": SITE + url,
            "image": SITE + "/assets/og.png",
            "author": {"@type": "Organization", "name": "Редакция MyLineLife", "url": SITE + "/o-proekte/"},
            "publisher": {"@type": "Organization", "@id": SITE + "/#organization", "name": "MyLineLife",
                          "logo": {"@type": "ImageObject", "url": SITE + "/assets/icon-512.png"}}}


def img_for(url):
    parts = url.strip("/").split("/")
    if len(parts) == 2:
        rel = f"assets/img/{parts[0]}/{parts[1]}.jpg"
        if os.path.exists(os.path.join(ROOT, rel)):
            return "/" + rel
    return None


def webp_for(jpg):
    """WebP-копия иллюстрации рядом с JPG; пересоздаётся, только если JPG новее (идемпотентно)."""
    src = os.path.join(ROOT, jpg.lstrip("/"))
    dst = src[:-4] + ".webp"
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        from PIL import Image
        Image.open(src).save(dst, "WEBP", quality=80, method=6)
    return jpg[:-4] + ".webp"


from check_site import GOOGLE_INDEX


def plain(t):
    t = re.sub("(?:[\U0001F000-\U0001FAFF\u2600-\u2653\u2744\u2728\u2764]\uFE0F?\u200D?)+ ?", "", t)
    return re.sub(r'(class="chip[^"]*"[^>]*>[^<]*?) →</a>', r"\1</a>", t)


def page(url, title, desc, body, graph=(), og_type="article", priority="0.7", freq="monthly", robots="index, follow, max-image-preview:large, max-snippet:-1", sitemap=True):
    for suf in (" — MyLineLife", " | MyLineLife"):
        if len(title) > 70 and title.endswith(suf):
            title = title[:-len(suf)]
    canon = SITE + url
    graph = [g for g in graph if g]  # пустой FAQ не даёт разметки
    pimg = img_for(url) if og_type == "article" else None
    if pimg:
        alt = title.split(" | ")[0].split(" — ")[0]
        fig = (f'<figure class="shot"><picture><source type="image/webp" srcset="{webp_for(pimg)}">'
               f'<img src="{pimg}" width="1200" height="630" loading="lazy" alt="{E(alt)} — иллюстрация MyLineLife"></picture></figure>')
        body = body.replace("</article>", fig + "</article>", 1)
        graph = [dict(g, image=SITE + pimg) if g.get("@type") == "Article" else g for g in graph]
    gr = {"@context": "https://schema.org", "@graph": list(graph)} if graph else None
    body = body if url in GOOGLE_INDEX else plain(body)
    save = '\n<script src="/assets/save.js" defer></script>' if "arkan-form" in body or 'id="ny-out"' in body else ""
    out = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="p:domain_verify" content="6ca9b9bec06086458cbe8ece2f7eb6d4">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="{robots}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="MyLineLife">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE + pimg if pimg else SITE + '/assets/og.png'}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#120d1f">
<meta name="format-detection" content="telephone=no">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/manrope-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/manrope-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/cormorant-garamond-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preconnect" href="https://mc.yandex.ru">
<style>{CSS_INLINE}</style>
{ld(gr) if gr else ""}
<!-- Yandex.Metrika counter -->
<script type="text/javascript">
    (function(m,e,t,r,i,k,a){{
        m[i]=m[i]||function(){{(m[i].a=m[i].a||[]).push(arguments)}};
        m[i].l=1*new Date();
        for (var j = 0; j < document.scripts.length; j++) {{if (document.scripts[j].src === r) {{ return; }}}}
        k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)
    }})(window, document,'script','https://mc.yandex.ru/metrika/tag.js?id=113777002', 'ym');
    ym(113777002, 'init', {{ssr:true, clickmap:true, referrer: document.referrer, url: location.href, accurateTrackBounce:true, trackLinks:true, webvisor:true}});
</script>
<noscript><div><img src="https://mc.yandex.ru/watch/113777002" style="position:absolute; left:-9999px;" alt="" /></div></noscript>
<!-- /Yandex.Metrika counter -->
<script>document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href*="t.me/mylinelife_bot"]');if(a&&window.ym){{ym(113777002,'reachGoal','bot_click');}}}});</script>
</head>
<body>
<div class="wrap">
<header class="top">
  <a class="logo" href="/">MyLine<span>Life</span></a>
  <nav class="nav" aria-label="Разделы">
    <a href="/taro/">Таро</a><a href="/runy/">Руны</a><a href="/hiromantiya/">Хиромантия</a>
  </nav>
</header>
<main>
{body}
{pin_block(url)}{save}
</main>
<footer>
  <nav class="foot-nav" aria-label="Карта сайта">
    <div><b>Таро</b><a href="/taro/">Значения карт</a><a href="/taro/{TAROT[0]['slug']}/">Шут</a><a href="/taro/smert/">Смерть</a><a href="/taro/zhezly/">Масть Жезлов</a><a href="/taro/kubki/">Масть Кубков</a><a href="/taro/mechi/">Масть Мечей</a><a href="/taro/pentakli/">Масть Пентаклей</a></div>
    <div><b>Руны</b><a href="/runy/">Значения рун</a><a href="/runy/fehu/">Феху</a><a href="/runy/algiz/">Альгиз</a><a href="/runy/gebo/">Гебо</a><a href="/runy/odin/">Руна Одина</a></div>
    <div><b>Онлайн</b><a href="/taro/karta-dnya/">Карта дня</a><a href="/runy/runa-dnya/">Руна дня</a><a href="/taro/da-ili-net/">Таро да или нет</a><a href="/taro/arkan-po-date-rozhdeniya/">Аркан по дате рождения</a><a href="/sovmestimost-po-date-rozhdeniya/">Совместимость по дате рождения</a></div>
    <div><b>Хиромантия</b><a href="/hiromantiya/">Линии на руке</a>{''.join(f'<a href="/hiromantiya/{p["slug"]}/">{p["name"]}</a>' for p in PALM)}</div>
    <div><b>MyLineLife</b><span>Бот в Telegram: @mylinelife_bot</span><a href="{CHANNEL}">Канал с картой дня</a><a href="{VK}">Группа ВКонтакте</a><a href="{PINTEREST}">Pinterest</a><a href="/o-proekte/">О проекте</a><a href="/kontakty/">Контакты</a><a href="/privacy.html">Политика конфиденциальности</a></div>
  </nav>
  <p class="disc">Материалы сайта и бота MyLineLife не являются медицинской, психологической, юридической или финансовой консультацией.</p>
  <p class="disc">© 2026 MyLineLife</p>
</footer>
</div>
</body>
</html>
"""
    write(url if url.endswith((".html", "/")) else url, out)
    if sitemap:
        pages.append((url, priority, freq))


def breadcrumbs(items):
    parts = []
    for i, (n, u) in enumerate(items):
        if i == len(items) - 1:
            parts.append(f'<span aria-current="page">{E(n)}</span>')
        else:
            parts.append(f'<a href="{u}">{E(n)}</a>')
    return '<nav class="crumbs" aria-label="Навигация">' + ' <span class="sep">/</span> '.join(parts) + '</nav>'


def cta(title, text, src, label="🔮 Открыть MyLineLife в Telegram"):
    return f"""<aside class="final">
  <h2>{title}</h2>
  <p>{text}</p>
  <a class="btn btn-gold" href="{bot(src)}">{label}</a>
  <p class="note">Карта дня и руна дня — бесплатно.</p>
</aside>"""


def faq_html(qa):
    if not qa:
        return ""
    return '<section class="faq"><h2>Частые вопросы</h2>' + ''.join(
        f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in qa) + '</section>'


PALM_HAND = 'M73.88 190.96 C68.18 182.41 61.34 169.3 56.78 156.76 C51.08 142.51 43.1 128.26 40.82 115.72 C39.68 105.46 51.08 103.18 54.5 111.16 C57.92 121.42 63.62 129.4 68.18 131.68 C68.18 116.86 68.18 88.36 68.18 66.7 C68.18 55.3 80.72 55.3 80.72 66.7 L80.72 105.46 C81.29 108.31 83 108.31 83.57 105.46 L83.57 56.44 C83.57 45.04 96.11 45.04 96.11 56.44 L96.11 104.32 C96.68 107.17 98.39 107.17 98.96 104.32 L98.96 63.28 C98.96 52.45 111.5 52.45 111.5 63.28 L111.5 108.88 C112.07 111.73 113.78 111.73 114.35 108.88 L114.35 82.66 C114.35 73.54 124.61 73.54 124.61 82.66 C125.75 111.16 126.32 142.51 121.76 162.46 C118.34 176.71 113.78 185.26 111.5 190.96'
PALM_SVG_PATHS = {
    "liniya-zhizni": '<path d="M70 131 C84 140 90 160 82 189" />',
    "liniya-golovy": '<path d="M68.18 132.82 C83 132.82 98.96 137.95 111.5 152.2" />',
    "liniya-serdca": '<path d="M69.89 123.7 C85.28 122.56 108.08 123.7 125.18 130.54" />',
    "liniya-sudby": '<path d="M97 189.8 C96.5 166 93 142 90 113" />',
    "liniya-braka": '<path d="M125.75 119.71 C122.33 119.14 118.91 119.14 115.49 119.71" />',
}
# Схемы вариантов линии: (подпись для screen reader, список path d). Порядок = порядок variants в data_palm.
PALM_VARIANT_PATHS = {
    # линия жизни: от края ладони между большим и указательным пальцами вокруг бугра большого пальца
    "liniya-zhizni": [
        ("длинная глубокая линия жизни огибает бугор большого пальца до запястья", ["M70 131 C84 140 90 160 82 189"], "4", None),
        ("короткая линия жизни заканчивается на середине ладони", ["M70 131 C80 137 85 146 86 156"], None, (86, 156)),
        ("линия жизни идёт широкой дугой к центру ладони", ["M70 131 C94 140 102 166 90 190"], None, None),
        ("линия жизни прижата к большому пальцу узкой дугой", ["M70 131 C75 145 77 166 78 189"], None, None),
        ("линия жизни с разрывом посередине", ["M70 131 C82 138 87 149 87.6 157", "M87.4 165 C87 175 85 182 82 189"], None, None),
        ("линия жизни раздваивается внизу у запястья", ["M70 131 C84 140 89 158 86 175", "M86 175 C85 181 83 186 80 189", "M86 175 C89 180 92 185 95 189"], None, None),
    ],
    # линия сердца: от ребра ладони под мизинцем к пальцам
    "liniya-serdca": [
        ("линия сердца заканчивается под указательным пальцем", ["M125.18 130.54 C106 124 84 124 73 110"], None, (73, 110)),
        ("линия сердца заканчивается под средним пальцем", ["M125.18 130.54 C110 126 95 122 90 108"], None, (90, 108)),
        ("линия сердца заканчивается между указательным и средним пальцами", ["M125.18 130.54 C108 125 88 123 81.6 107"], None, (81.6, 107)),
        ("линия сердца изогнута вверх к основанию пальцев", ["M125.18 130.54 C112 134 92 128 80 109"], None, None),
        ("прямая линия сердца пересекает ладонь", ["M125.18 130.54 L70 127"], None, None),
        ("линия сердца раздваивается в конце", ["M125.18 130.54 C112 125 98 122 88 120", "M88 120 C82 118 77 116 74 111", "M88 120 C89 117 90 113 90 109"], None, None),
    ],
}


def variant_svg(slug, i):
    label, ds, w, dot = PALM_VARIANT_PATHS[slug][i]
    col, sw = PALM_COLORS[slug], w or "3"
    paths = "".join(f'<path d="{d}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>' for d in ds)
    if dot:  # точка в конце линии: где она заканчивается, видно и на маленькой схеме
        paths += f'<circle cx="{dot[0]}" cy="{dot[1]}" r="2.6" fill="{col}"/>'
    return (f'<svg class="variant-svg" viewBox="34 40 96 156" width="78" height="127" style="float:right;margin:0 0 6px 12px" fill="none" role="img" aria-label="Схема: {label}">'
            f'<path d="{PALM_HAND}" stroke="#efe9ff" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round" opacity=".8"/>{paths}</svg>')


PALM_MAIN = [p for p in PALM if not p.get("minor")]
PALM_MINOR = [p for p in PALM if p.get("minor")]
MINOR_SLUGS = {p["slug"] for p in PALM_MINOR}
PALM_COLORS = {p["slug"]: p["color"] for p in PALM}


def palm_svg(highlight=None, size_class="palm-svg"):
    lines = []
    for slug, path in PALM_SVG_PATHS.items():
        if slug in MINOR_SLUGS and slug != highlight:
            continue
        on = highlight is None or slug == highlight
        w = "3.4" if (highlight and on) else "2"
        op = "1" if on else ".25"
        lines.append(path.replace("/>", f'stroke="{PALM_COLORS[slug]}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>'))
    return f"""<svg class="{size_class}" viewBox="0 0 200 200" fill="none" role="img" aria-label="Схема ладони с основными линиями">
<circle cx="100" cy="100" r="92" stroke="#3a2f5c"/>
<circle cx="100" cy="100" r="80" stroke="#e8c27a33" stroke-dasharray="2 6"/>
<g transform="translate(100 102) scale(1.18) translate(-83 -118)"><path d="{PALM_HAND}" stroke="#efe9ff" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>{"".join(lines)}</g>

</svg>"""


# ---------------- ТАРО ----------------
def more_html(c, mo):
    if not mo:
        return ""
    return (f'<section class="prose card"><h2>{c["name"]} как человек или ситуация</h2><p>{mo["person"]}</p></section>'
            f'<section class="prose card"><h2>{c["name"]} как карта дня</h2><p>{mo["day"]}</p></section>'
            f'<section class="prose card"><h2>Сочетания карты {c["name"]}</h2><p>{mo["combo"]}</p></section>'
            + (f'<section class="prose card"><h2>{c["name"]}: что чувствует мужчина</h2><p>{MEN[c["slug"]]}</p></section>' if c["slug"] in MEN else '')
            + (f'<section class="prose card"><h2>{c["name"]}: карьера и деньги подробнее</h2><p>{WORK[c["slug"]]}</p></section>' if c["slug"] in WORK else ''))


def often_html(links):
    """Блок «Часто ищут» на хабах: ссылки на страницы, которые ищут в поиске (9.12.2026)."""
    chips = "".join(f'<a class="chip" href="{u}">{t}</a>' for t, u in links)
    return f'<section class="card" data-often style="margin:18px 0"><h2 style="margin-top:0">Часто ищут</h2><div class="chips">{chips}</div></section>'


def card_page(c, deck, i, eyebrow, crumbs_mid, others_title, others, hub_url, hub_label, sigil_top):
    n = len(deck)
    url = f"/taro/{c['slug']}/"
    rw = rework_of(url)
    title = f"{c['name']}: значение карты Таро в любви | MyLineLife"
    desc = f"Значение карты {c['name']} в Таро: {', '.join(c['kw'][:3])}. Прямое и перевёрнутое положение, любовь, работа, совет и ответ «да или нет»."
    if len(desc) > 160:
        desc = desc.replace(", совет и ответ «да или нет»", " и совет")
    h1 = f"Карта Таро {c['name']}: значение и толкование"
    prev = deck[(i - 1) % n]; nxt = deck[(i + 1) % n]
    if rw:
        qa = rw["faq"]
    else:
        qa = [(f"Что означает карта {c['name']} в Таро?", c["general"]),
              (f"Что значит перевёрнутая карта {c['name']}?", c["reversed"]),
              (f"Что означает {c['name']} в любви и отношениях?", c["love"]),
              (f"{c['name']}: да или нет?", f"В раскладе «да или нет» карта {c['name']} обычно трактуется как «{c['yesno']}».")]
        mo = MORE.get(c['slug'])
        if mo:
            qa += list(mo['faq'])
        qa += CARD_DEEP.get(c['slug'], {}).get('faq', [])
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/")] + crumbs_mid + [(c["name"], url)]
    chips = ''.join(f'<a class="chip" href="/taro/{t["slug"]}/">{t["name"]}</a>' for t in others if t is not c)
    lead = rw["lead"] if rw else c["general"]
    if rw:
        content = rework_meta(url) + "\n  " + rework_sections(rw, c["yesno"])
        related = rework_related(rw) + '\n<p class="chips"><a class="chip more" href="/taro/">Все 78 карт →</a><a class="chip more" href="/taro/da-ili-net/">Таро да или нет →</a><a class="chip more" href="/taro/rasklad-na-3-karty/">Расклад на 3 карты →</a>' + (
            '<a class="chip more" href="/matrica-sudby/">Матрица судьбы →</a><a class="chip more" href="/chislo-sudby-po-date-rozhdeniya/">Число судьбы →</a>' if deck is TAROT
            else '<a class="chip more" href="/taro/rasklad-na-novyy-god/">Расклад на Новый год →</a>') + '</p>'
    else:
        content = f"""<p class="meta">Обновлено {mod_ru(url)} · Толкования составлены редакцией MyLineLife по классической традиции, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <div class="entry-grid">
    <section class="card"><h2>Перевёрнутая карта {c['name']}</h2><p>{c['reversed']}</p></section>
    <section class="card"><h2>{c['name']} в любви и отношениях</h2><p>{c['love']}</p></section>
    <section class="card"><h2>{c['name']} в работе и финансах</h2><p>{c['work']}</p></section>
    <section class="card"><h2>Совет карты</h2><p>{c['advice']}</p></section>
    <section class="card yes"><h2>{c['name']}: да или нет</h2><p class="big">{c['yesno']}</p><p>Ответ зависит от вопроса и соседних карт в раскладе.</p></section>
  </div>
  {more_html(c, mo)}{deep_html(CARD_DEEP.get(c['slug']))}
  <p class="muted">Значение карты в конкретном раскладе зависит от вопроса и позиции. Описание приведено по традиции колоды Райдера — Уэйта и носит развлекательный характер.</p>"""
        related = f"""<section><h2>{others_title}</h2><div class="chips">{chips}<a class="chip more" href="/taro/">Все 78 карт →</a><a class="chip more" href="/taro/da-ili-net/">Таро да или нет →</a>{'<a class="chip more" href="/taro/arkan-po-date-rozhdeniya/">Аркан по дате рождения →</a>' if deck is TAROT else ''}</div></section>"""
    body = f"""{breadcrumbs(cr)}
<article class="entry">
  <header class="entry-head">
    <div class="sigil tarot-sigil" aria-hidden="true"><span class="num{" word" if len(sigil_top)>4 else ""}">{sigil_top}</span><span class="nm">{c['name']}</span></div>
    <div>
      <div class="eyebrow">{eyebrow}</div>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
      <ul class="kw">{''.join(f'<li>{k}</li>' for k in c['kw'])}</ul>
    </div>
  </header>
  {content}
</article>
{cta(f"Выпадет ли тебе {c['name']}?", "Задай свой вопрос в боте MyLineLife и получи расклад Таро прямо в Telegram.", f"seo_taro_{c['slug']}", "🎴 Сделать расклад")}
<nav class="pager" aria-label="Соседние карты">
  <a href="/taro/{prev['slug']}/">← {prev['name']}</a>
  <a href="{hub_url}">{hub_label}</a>
  <a href="/taro/{nxt['slug']}/">{nxt['name']} →</a>
</nav>
{faq_html(qa)}
{related}"""
    page(url, title, desc, body, [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], priority="0.8")


# 22.12.2026: свой текст хабов Таро, рун и мастей
for _u in ("/taro/", "/runy/", "/taro/kubki/", "/taro/mechi/", "/taro/pentakli/"):
    MODIFIED[_u] = "2026-12-22"
for _u in ("/taro/rasklad-na-3-karty/", "/taro/rasklad-na-novyy-god/", "/taro/arkan-po-date-rozhdeniya/", "/chislo-sudby-po-date-rozhdeniya/",
           "/matrica-sudby/", "/sovmestimost-po-date-rozhdeniya/", "/gadaniya-na-svyatki/"):
    MODIFIED[_u] = "2026-12-23"
MODIFIED["/gadaniya-na-svyatki/"] = "2026-12-31"
for _u in ("/matrica-sudby/", "/chislo-sudby-po-date-rozhdeniya/", "/sovmestimost-po-date-rozhdeniya/", "/taro/arkan-po-date-rozhdeniya/"):
    MODIFIED[_u] = "2027-01-02"
MODIFIED["/"] = "2026-12-20"


def tile(c, top):
    return f'<a class="card tile" href="/taro/{c["slug"]}/"><span class="tnum">{top}</span><h3>{c["name"]}</h3><p>{", ".join(c["kw"][:3])}</p></a>'


def tarot_pages():
    for i, c in enumerate(TAROT):
        card_page(c, TAROT, i, f"Старший аркан {c['num']}", [], "Другие старшие арканы", TAROT, "/taro/", "Все карты", c["num"])
    for s in SUITS:
        deck = [m for m in MINOR if m["suit"] == s["slug"]]
        hub = f"/taro/{s['slug']}/"
        for i, c in enumerate(deck):
            card_page(c, deck, i, f"Младший аркан · масть {s['gen']} · {s['element']}", [(s["name"], hub)],
                      f"Другие карты масти {s['gen']}", deck, hub, s["name"], {"Паж":"✦","Рыцарь":"♞","Королева":"♛","Король":"♚"}.get(c["num"], c["num"]))
        # хаб масти
        cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), (s["name"], hub)]
        qa = ([] if s['slug'] in SUIT_HUB else [(f"Что означает масть {s['gen']} в Таро?", s["intro"])]) + [
              (f"Сколько карт в масти {s['gen']}?", f"14 карт: от Туза до Десятки и четыре придворные карты — Паж, Рыцарь, Королева и Король {s['gen']}."),
              (f"Какой стихии соответствует масть {s['gen']}?", f"Стихия масти — {s['element'].lower()}. Её темы: {s['theme']}.")]
        qa += SUIT_DEEP.get(s['slug'], {}).get('faq', []) + SUIT_HUB.get(s['slug'], {}).get('faq', [])
        others = ''.join(f'<a class="chip" href="/taro/{o["slug"]}/">{o["name"]}</a>' for o in SUITS if o is not s)
        body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Младшие арканы · стихия: {s['element']}</div>
  <h1>Масть {s['gen']} в Таро: значение всех карт</h1>
  <p class="lead">{s['intro']}</p>
</section>
<section><h2>Все карты масти {s['gen']}</h2><div class="grid tiles">{''.join(tile(c, c['num'] if len(c['num']) < 3 or f'/taro/{s["slug"]}/' in GOOGLE_INDEX else '') for c in deck)}</div></section>
<section class="prose card"><h2>Числовые карты масти {s['gen']}</h2><p>{SUIT_X[s['slug']]['numbers']}</p></section>
<section class="prose card"><h2>Придворные карты масти {s['gen']}</h2><p>{SUIT_X[s['slug']]['courts']}</p></section>
<section class="prose card"><h2>Масть {s['gen']} в раскладе</h2><p>{SUIT_X[s['slug']]['spread']}</p></section>
{deep_html(SUIT_DEEP.get(s['slug']))}{deep_html(SUIT_HUB.get(s['slug']))}
{cta("Задай вопрос картам", "Расклад Таро на любовь, работу или выбор — в боте MyLineLife. Карта дня бесплатно каждый день.", f"seo_taro_{s['slug']}", "🎴 Сделать расклад")}
{faq_html(qa)}
<section><h2>Другие масти и старшие арканы</h2><div class="chips">{others}<a class="chip" href="/taro/">Старшие арканы</a></div></section>"""
        page(hub, f"Масть {s['gen']} в Таро: значение всех 14 карт — MyLineLife",
             f"Значение карт масти {s['gen']} в Таро: от Туза до Короля. Темы масти — {s['theme']}. Любовь, работа, совет.",
             body, [crumbs_ld(cr), faq_ld(qa), {"@type": "CollectionPage", "name": f"Масть {s['gen']}", "url": SITE + hub, "inLanguage": "ru"}],
             og_type="website", priority="0.8", freq="monthly")

    # главный хаб Таро
    url = "/taro/"
    cr = [("Главная", "/"), ("Значения карт Таро", url)]
    suits_html = ''.join(f"""<section id="{s['slug']}"><h2><a href="/taro/{s['slug']}/" class="h-link">Масть {s['gen']}</a></h2><p class="muted">{s['element']}: {s['theme']}</p>
<div class="grid tiles compact">{''.join(tile(c, c['num'] if len(c['num']) < 3 else '') for c in MINOR if c['suit']==s['slug'])}</div></section>""" for s in SUITS)
    qa = [("Сколько карт в колоде Таро?", "В классической колоде 78 карт: 22 старших аркана и 56 младших. Младшие арканы делятся на четыре масти: Жезлы, Кубки, Мечи и Пентакли."),
          ("Чем старшие арканы отличаются от младших?", "Старшие арканы описывают большие жизненные темы и этапы, а младшие — повседневные события, чувства и дела."),
          ("Как сделать расклад Таро онлайн?", "Открой бота @mylinelife_bot в Telegram, задай вопрос и выбери расклад. Карта дня — бесплатно каждый день.")] + TAROT_HUB["faq"]
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Справочник</div>
  <h1>Значение карт Таро: все 78 карт</h1>
  <p class="lead">Толкования всех карт колоды Таро: 22 старших аркана и 56 младших в четырёх мастях. Для каждой карты — прямое и перевёрнутое положение, любовь, работа, совет и ответ «да или нет».</p>
  <nav class="chips" aria-label="Разделы колоды"><a class="chip" href="#starshie-arkany">Старшие арканы</a>{''.join(f'<a class="chip" href="#{s["slug"]}">{s["name"]}</a>' for s in SUITS)}</nav>
  <div class="daily" id="daily"></div>
</section>
<section id="starshie-arkany"><h2>Старшие арканы</h2><p class="muted">Большие жизненные темы и этапы</p><div class="grid tiles compact">{''.join(tile(c, c['num']) for c in TAROT)}</div></section>
<section><h2>Расклады и расчёты онлайн</h2>
  <p class="chips list"><a class="chip" href="/taro/karta-dnya/">🎴 Карта дня Таро на сегодня →</a><a class="chip" href="/taro/da-ili-net/">🔮 Таро да или нет →</a><a class="chip" href="/taro/rasklad-na-novyy-god/">🎄 Расклад Таро на Новый год 2027 →</a><a class="chip" href="/gadaniya-na-svyatki/">❄️ Гадания на Святки и Новый год →</a><a class="chip" href="/taro/arkan-po-date-rozhdeniya/">🔢 Аркан по дате рождения →</a><a class="chip" href="/sovmestimost-po-date-rozhdeniya/">👩‍❤️‍👨 Совместимость по дате рождения →</a><a class="chip" href="/chislo-sudby-po-date-rozhdeniya/">✨ Число судьбы по дате рождения →</a><a class="chip" href="/matrica-sudby/">🔷 Матрица судьбы →</a><a class="chip" href="/taro/rasklad-na-3-karty/">🃏 Расклад Таро на 3 карты онлайн →</a></p>
</section>
{often_html([("Иерофант в отношениях", "/taro/ierofant/"), ("Умеренность в отношениях", "/taro/umerennost/"), ("Смерть — что чувствует мужчина", "/taro/smert/"), ("Шут в любви", "/taro/shut/"), ("Колесо Фортуны в отношениях", "/taro/koleso-fortuny/")])}
{cta("Задай свой вопрос картам", "Расклад Таро на любовь, работу или выбор — в боте MyLineLife. Карта дня бесплатно каждый день.", "seo_taro_hub", "🎴 Сделать расклад")}
{summary_table('Таблица: значение 22 старших арканов', ['№', 'Карта', 'Ключевые слова', 'Да или нет'], [(c['num'], f'<a href="/taro/{c["slug"]}/">{c["name"]}</a>', ', '.join(c['kw'][:3]), c['yesno']) for c in TAROT])}
{suits_html}
{deep_html(TAROT_HUB)}
{sources_html("taro")}
{faq_html(qa)}
{daily_script()}"""
    page(url, "Значение карт Таро: все 78 карт с толкованием — MyLineLife",
         "Справочник значений всех 78 карт Таро: старшие арканы и масти Жезлов, Кубков, Мечей и Пентаклей. Прямое и перевёрнутое положение, любовь, работа, «да или нет».",
         body, [crumbs_ld(cr), faq_ld(qa), {"@type": "CollectionPage", "name": "Значение карт Таро", "url": SITE + url, "inLanguage": "ru"}],
         og_type="website", priority="0.9", freq="weekly")

def daily_script():
    data = [{"s": c["slug"], "n": c["name"], "k": c["kw"][:3], "a": c["advice"]} for c in TAROT + MINOR]
    return """<script>
(function(){var C=%s;var el=document.getElementById('daily');if(!el)return;
var d=new Date();var seed=d.getFullYear()*1000+(d.getMonth()+1)*40+d.getDate();var c=C[(seed*7919)%%C.length];
el.innerHTML='<div class="daily-in"><div class="eyebrow">Карта дня · '+d.toLocaleDateString('ru-RU',{day:'numeric',month:'long'})+'</div><h3><a href="/taro/'+c.s+'/">'+c.n+'</a></h3><p>'+c.a+'</p><p class="note">'+c.k.join(' · ')+' — <a href="/taro/'+c.s+'/">читать значение</a></p></div>';
})();
</script>""".replace("BOT_DAILY_URL", bot("daily_result")) % json.dumps(data, ensure_ascii=False)


# ---------------- РУНЫ ----------------
RUNE_BY = {r["slug"]: r for r in RUNES}


# 7.12.2026: description под запросы, по которым руна уже в топ-10 Google
RUNE_DESC = {
    "algiz": "Руна Альгиз ᛉ — руна защиты и покровительства. Что она значит в прямом и перевёрнутом положении, в любви, как руна дня и в сочетаниях.",
    "eyvaz": "Руна Эйваз ᛇ (тис) — стойкость и переход через трудный этап. Значение в любви, работе и раскладе и почему у Эйваз нет перевёрнутого положения.",
    "mannaz": "Руна Манназ ᛗ — человек, его место среди людей и самопознание. Значение прямой и перевёрнутой Манназ, в отношениях и как руна дня.",
}


def rune_pages():
    n = len(RUNES)
    for i, r in enumerate(RUNES):
        url = f"/runy/{r['slug']}/"
        title = f"Руна {r['name']} ({r['sym']}): значение, перевёрнутая, в любви — MyLineLife"
        desc = RUNE_DESC.get(r["slug"]) or f"Значение руны {r['name']} {r['sym']} — «{r['meaning']}»: {', '.join(r['kw'][:3])}. Прямое{' и перевёрнутое' if r['rev'] else ''} положение, любовь, работа и совет руны."
        h1 = f"Руна {r['name']}: значение и толкование"
        prev = RUNES[(i - 1) % n]; nxt = RUNES[(i + 1) % n]
        revtxt = r["reversed"] or f"Руна {r['name']} симметрична и не имеет перевёрнутого положения: она читается одинаково, как бы ни легла."
        qa = [(f"Что означает руна {r['name']}?", r["general"]),
              (f"Что значит перевёрнутая руна {r['name']}?", revtxt),
              (f"Что означает руна {r['name']} в любви?", r["love"])]
        x = RUNE_X[r["slug"]]
        qa += [(f"Руна {r['name']}: да или нет?", x["yesno"]),
               (f"Как читать руну {r['name']} в раскладе?", x["spread"])]
        qa += RUNE_DEEP.get(r['slug'], {}).get('faq', [])
        rw = rework_of(url)
        if rw:
            qa = rw["faq"]
        combos_html = "".join(f'<li><a href="/runy/{cs}/">{RUNE_BY[cs]["sym"]} {RUNE_BY[cs]["name"]}</a> — {ct}</li>' for cs, ct in x["combos"])
        cr = [("Главная", "/"), ("Значения рун", "/runy/"), (r["name"], url)]
        others = ''.join(f'<a class="chip" href="/runy/{t["slug"]}/"><b>{t["sym"]}</b> {t["name"]}</a>' for t in RUNES if t is not r) + '<a class="chip" href="/runy/odin/">Пустая руна (руна Одина)</a>'
        lead = rw["lead"] if rw else r["general"]
        if rw:
            content = rework_meta(url) + "\n  " + rework_sections(rw)
            related = rework_related(rw) + '\n<p class="chips"><a class="chip more" href="/runy/">Все руны →</a><a class="chip more" href="/runy/runa-dnya/">Руна дня →</a><a class="chip more" href="/gadaniya-na-svyatki/">Гадания на Святки →</a></p>'
        else:
            content = f"""<p class="meta">Обновлено {mod_ru(url)} · Толкования составлены редакцией MyLineLife по классической традиции, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <div class="entry-grid">
    <section class="card"><h2>{'Перевёрнутая руна ' + r['name'] if r['rev'] else 'Перевёрнутое положение'}</h2><p>{revtxt}</p></section>
    <section class="card"><h2>Руна {r['name']} в любви</h2><p>{r['love']}</p></section>
    <section class="card"><h2>Руна {r['name']} в работе</h2><p>{r['work']}</p></section>
    <section class="card"><h2>Совет руны</h2><p>{r['advice']}</p></section>
  </div>
  <section class="prose card"><h2>Название и происхождение руны {r['name']}</h2><p>{x['origin']}</p></section>
  <section class="prose card"><h2>Руна {r['name']} в раскладе</h2><p>{x['spread']}</p></section>
  <section class="prose card"><h2>Сочетания руны {r['name']} с другими рунами</h2><ul class="combos">{combos_html}</ul></section>
  <section class="prose card"><h2>Руна {r['name']}: да или нет</h2><p>{x['yesno']}</p></section>
  <section class="prose card"><h2>Руна {r['name']} как руна дня: практика</h2><p>{PRACTICE[r['slug']]}</p></section>{deep_html(RUNE_DEEP.get(r['slug']))}
  <p class="muted">Толкование дано по традиции Старшего Футарка и носит развлекательный характер.</p>"""
            related = f"""<section><h2>Другие руны Футарка</h2><div class="chips">{others}</div></section>"""
        body = f"""{breadcrumbs(cr)}
<article class="entry">
  <header class="entry-head">
    <div class="sigil rune-sigil" aria-hidden="true">{r['sym']}</div>
    <div>
      <div class="eyebrow">Старший Футарк · Ætt {r['aett']} · звук «{r['lit']}»</div>
      <h1>{h1}</h1>
      <p class="lead">{lead}</p>
      <ul class="kw"><li>«{r['meaning']}»</li>{''.join(f'<li>{k}</li>' for k in r['kw'])}</ul>
    </div>
  </header>
  {content}
</article>
{cta(f"Какая руна выпадет тебе сегодня?", "Руна дня бесплатно каждый день и расклады на рунах — в боте MyLineLife.", f"seo_runa_{r['slug']}", "ᚠ Вытянуть руну")}
<nav class="pager" aria-label="Соседние руны">
  <a href="/runy/{prev['slug']}/">← {prev['name']}</a>
  <a href="/runy/">Все руны</a>
  <a href="/runy/runa-dnya/">Руна дня</a>
  <a href="/runy/{nxt['slug']}/">{nxt['name']} →</a>
</nav>
{faq_html(qa)}
{related}"""
        page(url, title, desc, body, [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], priority="0.8")

    # руна Одина (пустая)
    url = "/runy/odin/"
    cr = [("Главная", "/"), ("Значения рун", "/runy/"), ("Руна Одина", url)]
    qa = [("Что означает пустая руна?", "Пустую руну, или руну Одина, в современных наборах связывают с неизвестностью и судьбой, которая ещё не определена."),
          ("Есть ли пустая руна в Старшем Футарке?", "Нет. Её добавили в наборы в XX веке, в исторических рунических рядах её нет, поэтому многие гадающие её не используют."),
          ("Бывает ли пустая руна перевёрнутой?", "Нет. У гладкого камня нет верха и низа, поэтому положение не меняет толкования: смысл определяется соседними рунами и вопросом."),
          ("Что делать, если в раскладе выпала пустая руна?", "Не спешить с решением. Её трактуют как знак, что ситуация ещё не сложилась, и полезно подождать или собрать больше сведений."),
          ("Нужно ли покупать набор с пустой руной?", "Не обязательно. Все 24 руны Старшего Футарка работают без неё, а пустую можно просто отложить или оставить для личных ритуалов.")]
    body = f"""{breadcrumbs(cr)}
<article class="entry">
  <header class="entry-head">
    <div class="sigil rune-sigil" aria-hidden="true">◯</div>
    <div>
      <div class="eyebrow">Дополнительная руна</div>
      <h1>Пустая руна (руна Одина): значение</h1>
      <p class="lead">Пустая руна — гладкий камень без знака, который есть во многих современных наборах. Её называют руной Одина и связывают с неизвестностью, судьбой и тем, что пока не может быть открыто.</p>
      <ul class="kw"><li>неизвестность</li><li>судьба</li><li>доверие</li><li>чистый лист</li></ul>
    </div>
  </header>
  <p class="meta">Обновлено {mod_ru(url)} · Толкования составлены редакцией MyLineLife по классической традиции, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <div class="entry-grid">
    <section class="card"><h2>Откуда она взялась</h2><p>В исторических рунических рядах пустой руны нет: её добавили в XX веке. Поэтому одни гадающие убирают её из набора, а другие считают важным знаком.</p></section>
    <section class="card"><h2>Как её читают</h2><p>Если пустая руна выпала в раскладе, её трактуют как знак, что ответ пока скрыт, а исход зависит от решений, которые ещё не приняты.</p></section>
    <section class="card"><h2>Совет</h2><p>Отпусти желание всё контролировать. Ситуация ещё не сложилась, и в этом её свобода.</p></section>
  </div>
  <section class="prose card"><h2>Откуда пошло название «руна Одина»</h2><p>Пустую руну часто называют руной Одина, хотя в старых источниках такого обычая нет. Современное толкование популяризировали наборы и книги 1980-х годов, где её связывали с судьбой, неопределённостью и доверием к ходу событий. Поэтому на неё смотрят скорее как на дополнение к набору, чем как на часть исторического Старшего Футарка.</p></section>
  <section class="prose card"><h2>Как читать пустую руну в раскладе</h2><p>В раскладе на одну руну она подсказывает, что ответа пока нет: решение ещё не сформировано, обстоятельства могут измениться. В раскладе из нескольких рун её читают по соседям. Рядом с руной действия она говорит о том, что сначала стоит подождать, рядом с руной дара или радости — о том, что хороший исход придёт без усилий. Перевёрнутого положения у неё нет: у гладкого камня нет верха и низа.</p></section>
  <section class="prose card"><h2>Нужна ли пустая руна в наборе</h2><p>Это вопрос личного выбора. Одни гадающие оставляют её как «руну вопроса» и вытягивают, когда нужно проверить, не упущено ли что-то. Другие убирают, потому что считают, что 24 руны Старшего Футарка уже описывают любую ситуацию. Если сомневаетесь, попробуйте оба варианта и посмотрите, какой подходит вам.</p></section>
</article>
{cta("Вытяни свою руну дня", "Руна дня бесплатно каждый день — в боте MyLineLife.", "seo_runa_odin", "ᚠ Вытянуть руну")}
{faq_html(qa)}"""
    page(url, "Пустая руна (руна Одина): значение в раскладе — MyLineLife",
         "Что означает пустая руна Одина: откуда она взялась, как её трактуют в раскладе и стоит ли её использовать.",
         body, [article_ld("Пустая руна (руна Одина): значение", "Значение пустой руны Одина", url), crumbs_ld(cr), faq_ld(qa)], priority="0.6")

    # хаб
    url = "/runy/"
    cr = [("Главная", "/"), ("Значения рун", url)]
    groups = ""
    for aett in ["Фрейра", "Хеймдалля", "Тюра"]:
        tiles = ''.join(f'<a class="card tile rune-tile" href="/runy/{r["slug"]}/"><span class="rs">{r["sym"]}</span><h3>{r["name"]}</h3><p>{r["meaning"]}</p></a>' for r in RUNES if r["aett"] == aett)
        groups += f'<section><h2>Ætt {aett}</h2><div class="grid tiles rtiles">{tiles}</div></section>'
    qa = [("Сколько рун в Старшем Футарке?", "24 руны, разделённые на три группы по восемь — эттира: Фрейра, Хеймдалля и Тюра."),
          ("Какие руны не имеют перевёрнутого положения?", "Симметричные руны: Гебо, Хагалаз, Наутиз, Иса, Йера, Эйваз, Соулу, Ингуз и Дагаз. Они читаются одинаково в любом положении."),
          ("Как погадать на рунах онлайн?", "Открой бота @mylinelife_bot в Telegram: руна дня бесплатно, а также расклады на рунах на свой вопрос.")] + RUNES_HUB["faq"]
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Справочник</div>
  <h1>Значение рун Старшего Футарка</h1>
  <p class="lead">24 руны Старшего Футарка с толкованием: прямое и перевёрнутое положение, значение в любви и работе, совет руны. Руны разделены на три эттира по восемь знаков.</p>
</section>
<p class="chips"><a class="chip" href="/runy/runa-dnya/">ᚠ Руна дня на сегодня: гадание на рунах онлайн →</a></p>
{often_html([("Альгиз — руна защиты", "/runy/algiz/"), ("Эйваз", "/runy/eyvaz/"), ("Манназ", "/runy/mannaz/"), ("Феху перевёрнутая", "/runy/fehu/"), ("Уруз", "/runy/uruz/"), ("Ансуз", "/runy/ansuz/")])}
{groups}
<section><a class="card tile" href="/runy/odin/"><span class="rs">◯</span><h3>Пустая руна (руна Одина)</h3><p>Современное дополнение к набору</p></a></section>
{cta("Руна дня ждёт тебя", "Руна дня бесплатно каждый день и расклады на рунах — в боте MyLineLife.", "seo_runy_hub", "ᚠ Вытянуть руну")}
{summary_table('Таблица: значение всех 24 рун', ['Руна', 'Значение', 'Ключевые слова', 'Перевёрнутая'], [(f'<a href="/runy/{r["slug"]}/">{r["sym"]} {r["name"]}</a>', r['meaning'], ', '.join(r['kw'][:3]), first_sentence(r['reversed']) if r['rev'] else 'нет, руна симметрична') for r in RUNES])}
<section class="prose card"><h2>История Старшего Футарка</h2><p>{RUNES_HUB_X['history']}</p></section>
<section class="prose card"><h2>Три эттира и их смысл</h2><p>{RUNES_HUB_X['aetts']}</p></section>
<section class="prose card"><h2>Простые расклады на рунах</h2><p>{RUNES_HUB_X['spreads']}</p></section>
{deep_html(RUNES_HUB)}
<section class="prose card"><h2>Частые ошибки новичков</h2><p>{RUNES_HUB_X['mistakes']}</p></section>
{sources_html("runy")}
{faq_html(qa)}"""
    page(url, "Руны и их значение: все 24 руны Старшего Футарка | MyLineLife",
         "Руны и их значение: описание всех 24 рун Старшего Футарка, прямое и перевёрнутое положение, любовь, работа. Гадание на рунах онлайн и руна дня бесплатно.",
         body, [crumbs_ld(cr), faq_ld(qa), {"@type": "CollectionPage", "name": "Значение рун", "url": SITE + url, "inLanguage": "ru"}],
         og_type="website", priority="0.9", freq="weekly")


# ---------------- ХИРОМАНТИЯ ----------------
def palm_extra(p):
    x = PALM_X.get(p["slug"])
    if not x:
        return ""
    return (f'<section class="prose card"><h2>{p["name"]} и другие линии на ладони</h2><p>{x["relation"]}</p></section>'
            f'<section class="prose card"><h2>Типичные ошибки при чтении: {p["name"].lower()}</h2><p>{x["mistakes"]}</p></section>'
            + (f'<section class="prose card"><h2>Какую руку смотреть: {p["name"].lower()}</h2><p>{x["hands"]}</p></section>' if x.get("hands") else ""))


def sign_pages():
    for g in SIGNS:
        url = f"/hiromantiya/{g['slug']}/"
        cr = [("Главная", "/"), ("Хиромантия", "/hiromantiya/"), (g["h1"].split(":")[0], url)]
        secs = ''.join(f'<section class="prose card"><h2>{h}</h2><p>{t}</p></section>' for h, t in g["secs"])
        others = ''.join(f'<a class="chip" href="/hiromantiya/{o["slug"]}/">{o["name"]}</a>' for o in PALM)
        more = ''.join(f'<a class="chip" href="/hiromantiya/{o["slug"]}/">{o["h1"].split(":")[0]}</a>' for o in SIGNS if o is not g)
        body = f"""{breadcrumbs(cr)}
<article class="entry">
  <header class="entry-head">
    <div class="sigil palm-sigil">{palm_svg(g['base'])}</div>
    <div>
      <div class="eyebrow">Хиромантия</div>
      <h1>{g['h1']}</h1>
      <p class="lead">{g['lead']}</p>
    </div>
  </header>
  <p class="meta">Обновлено {mod_ru(url)} · Толкования составлены редакцией MyLineLife по классической традиции, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  {secs}
  <p class="muted">Хиромантия — традиция толкования линий руки, а не научный метод. Толкования приведены в развлекательных целях.</p>
</article>
{cta("Что говорят знаки на твоей ладони?", "Пришли фото ладони в бот MyLineLife и получи разбор линий и знаков прямо в Telegram.", f"seo_palm_{g['slug']}", "🖐 Прочитать мою ладонь")}
{faq_html(g['faq'])}
<section><h2>Другие линии и знаки</h2><div class="chips">{others}{more}</div></section>"""
        page(url, g["title"], g["desc"], body, [article_ld(g["h1"], g["desc"], url), crumbs_ld(cr), faq_ld(g["faq"])], priority="0.8")


# Свои описания для главных линий: у каждой — её реальные варианты, а не общий шаблон
PALM_DESC = {
    "liniya-zhizni": "Линия жизни: где проходит на ладони и что значит, если она длинная, короткая, с разрывом, идёт широкой дугой или прижата к большому пальцу. Схемы вариантов.",
    "liniya-serdca": "Линия сердца: что значит, если она заканчивается под указательным или средним пальцем, прямая, изогнута вверх или раздвоена. Схема для каждого варианта.",
    "liniya-golovy": "Линия головы (ума): где находится, что значит прямая, длинная или уходящая к запястью линия и почему важно, начинается ли она вместе с линией жизни.",
    "liniya-sudby": "Линия судьбы на ладони: что значит чёткая, прерывистая линия или её отсутствие и откуда она начинается — от линии жизни, у запястья или в центре ладони.",
    "liniya-braka": "Линия брака под мизинцем: где смотреть и на какой руке, как считать линии, что значат вилка, крест, остров и пересечение с линией сердца.",
}


def palm_pages():
    for p in PALM:
        url = f"/hiromantiya/{p['slug']}/"
        nm = f"{p['name']} ({PALM_ALIAS[p['slug']]})" if p['slug'] in PALM_ALIAS else p['name']
        title = f"{nm} на руке: значение, где находится, виды — MyLineLife"
        desc = PALM_DESC.get(p["slug"]) or f"{p['name']} на ладони: где находится и как её читать в хиромантии. Длинная, короткая, прерывистая, раздвоенная — значения с примерами."
        h1 = f"{nm} на руке: где находится и что означает"
        cr = [("Главная", "/"), ("Хиромантия", "/hiromantiya/"), (p["name"], url)]
        variants = ''.join(f'<section class="card">'
                           f'{variant_svg(p["slug"], i) if p["slug"] in PALM_VARIANT_PATHS else ""}<h3>{E(v)}</h3><p>{E(t)}</p></section>'
                           for i, (v, t) in enumerate(p["variants"]))
        others = ''.join(f'<a class="chip" href="/hiromantiya/{o["slug"]}/">{o["name"]}</a>' for o in PALM if o is not p)
        body = f"""{breadcrumbs(cr)}
<article class="entry">
  <header class="entry-head">
    <div class="sigil palm-sigil">{palm_svg(p['slug'])}</div>
    <div>
      <div class="eyebrow">Хиромантия</div>
      <h1>{h1}</h1>
      <p class="lead">{p['where']}</p>
    </div>
  </header>
  <p class="meta">Обновлено {mod_ru(url)} · Толкования составлены редакцией MyLineLife по классической традиции, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <section class="prose card"><h2>Что означает {p['name'].lower()}</h2><p>{p['general']}</p></section>
  <h2>Как читать {p['name'].lower().replace('линия','линию',1)}</h2>
  <div class="entry-grid">{variants}</div>
  {palm_extra(p)}
  <p class="muted">Хиромантия — традиция толкования линий руки, а не научный метод. Толкования приведены в развлекательных целях.</p>
</article>
{cta(f"Что говорит твоя {p['name'].lower()}?", "Пришли фото ладони в бот MyLineLife — и получи разбор линий прямо в Telegram.", f"seo_palm_{p['slug']}", "🖐 Прочитать мою ладонь")}
{deep_html(PALM_DEEP.get(p["slug"]))}
{faq_html(p["faq"] + PALM_DEEP.get(p["slug"], {}).get("faq", []))}
<section><h2>Другие линии на ладони</h2><div class="chips">{others}</div></section>
<section><h2>Знаки и особенности линий</h2><div class="chips">{''.join(f'<a class="chip" href="/hiromantiya/{o["slug"]}/">{o["h1"].split(":")[0]}</a>' for o in SIGNS)}</div></section>"""
        page(url, title, desc, body, [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(p["faq"] + PALM_DEEP.get(p["slug"], {}).get("faq", []))], priority="0.8")

    url = "/hiromantiya/"
    cr = [("Главная", "/"), ("Хиромантия", url)]
    tiles = ''.join(f'<a class="card tile" href="/hiromantiya/{p["slug"]}/"><span class="dot" style="background:{p["color"]}"></span><h3>{p["name"]}</h3><p>{first_sentence(p["general"])}</p></a>' for p in PALM_MAIN)
    minor_tiles = ''.join(f'<a class="card tile" href="/hiromantiya/{p["slug"]}/"><span class="dot" style="background:{p["color"]}"></span><h3>{p["name"]}</h3><p>{first_sentence(p["where"])}</p></a>' for p in PALM_MINOR)
    qa = [("Какую руку смотрят в хиромантии?", "Обычно смотрят ведущую руку: правую у правшей и левую у левшей. Вторую руку иногда читают как врождённые склонности."),
          ("Можно ли погадать по ладони по фото?", "Да. Пришли фото ладони в бот @mylinelife_bot: раскрытая ведущая рука, ровный свет, линии хорошо видны."),
          ("Меняются ли линии на руке?", "Да, со временем рисунок линий может меняться, поэтому ладонь стоит иногда разглядывать заново.")]
    qa += DAY_DEEP["hiromantiya"]["faq"]
    body = f"""{breadcrumbs(cr)}
<section class="hub-head with-art">
  <div>
    <div class="eyebrow">Справочник</div>
    <h1>Линии на руке и их значение: хиромантия</h1>
    <p class="lead">Хиромантия читает характер и склонности по рисунку ладони. Любой разбор начинается с четырёх главных линий: жизни, сердца, головы и судьбы. Выбери линию, чтобы узнать, где она находится и как её трактуют.</p>
  </div>
  <div class="hub-art">{palm_svg()}</div>
</section>
{often_html([("Раздвоенная линия сердца", "/hiromantiya/razdvoennaya-liniya-serdca/"), ("Линии головы и жизни начинаются вместе", "/hiromantiya/linii-golovy-i-zhizni-nachinayutsya-vmeste/"), ("Линия брака: на какой руке смотреть", "/hiromantiya/liniya-braka/")])}
<section><h2>Главные линии на руке</h2><div class="grid tiles g2">{tiles}</div></section>
<section><h2>Второстепенные линии</h2><div class="grid tiles g2">{minor_tiles}</div></section>
{summary_table("Таблица: линии на руке и их значение", ["Линия", "Где находится", "Что показывает"], [(f'<a href="/hiromantiya/{p["slug"]}/">{p["name"]}</a>', first_sentence(p["where"]), PALM_SHOWS[p["slug"]]) for p in PALM])}
<section><h2>Знаки и особенности линий</h2><div class="chips">{''.join(f'<a class="chip" href="/hiromantiya/{o["slug"]}/">{o["h1"].split(":")[0]}</a>' for o in SIGNS)}</div></section>
<section class="prose card">
  <h2>Как сфотографировать ладонь для гадания</h2>
  <ol>
    <li>Выбери ведущую руку: правую, если ты правша, левую — если левша.</li>
    <li>Раскрой ладонь, пальцы слегка разведи.</li>
    <li>Встань у окна или включи яркий ровный свет без резких теней.</li>
    <li>Держи телефон прямо над ладонью, чтобы она заняла почти весь кадр.</li>
    <li>Проверь, что линии чётко видны, и отправь фото в бот.</li>
  </ol>
</section>
{deep_html(DAY_DEEP["hiromantiya"])}
{sources_html("hiromantiya")}
{cta("Гадание по ладони по фото", "Пришли фото ладони в бот MyLineLife — и получи разбор основных линий прямо в Telegram.", "seo_palm_hub", "🖐 Прочитать мою ладонь")}
{faq_html(qa)}"""
    page(url, "Линии на руке и их значение: хиромантия по ладони | MyLineLife",
         "Хиромантия для начинающих: линия жизни, сердца, головы и судьбы — где находятся и что означают. Гадание по ладони по фото в Telegram.",
         body, [crumbs_ld(cr), faq_ld(qa), {"@type": "CollectionPage", "name": "Хиромантия", "url": SITE + url, "inLanguage": "ru"}],
         og_type="website", priority="0.9", freq="weekly")


def arkan_page():
    """Калькулятор аркана по дате рождения: аркан личности (день) и аркан судьбы (сумма цифр)."""
    url = "/taro/arkan-po-date-rozhdeniya/"
    MODIFIED.setdefault(url, "2026-11-08")
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), ("Аркан по дате рождения", url)]
    by_num = {n: TAROT[n % 22] for n in range(1, 23)}
    data = {n: {"n": c["name"], "s": c["slug"], "p": data_arkan.PERSON[n]} for n, c in by_num.items()}
    rows = "".join(f'<li><a href="/taro/{c["slug"]}/"><b>{n}</b> {c["name"]}</a> — {data_arkan.PERSON[n].split(" — ", 1)[1].split(".")[0]}.</li>' for n, c in by_num.items())
    secs = "".join(f'<section class="prose card"><h2>{h}</h2>' + "".join(f"<p>{x}</p>" for x in t.split("\n\n")) + "</section>" for h, t in data_arkan.SECTIONS)
    qa = data_arkan.FAQ
    h1 = "Аркан по дате рождения: рассчитать онлайн бесплатно"
    desc = "Рассчитать аркан по дате рождения онлайн бесплатно: аркан личности и аркан судьбы, значение 22 старших арканов, расчёт вручную и совместимость."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Таро · калькулятор · бесплатно</div>
  <h1>{h1}</h1>
  <p class="lead">Введи дату рождения, и калькулятор посчитает два аркана: аркан личности по дню рождения и аркан судьбы по всей дате. Ниже — что означает каждый из 22 старших арканов и как сделать расчёт самостоятельно.</p>
  <p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <form class="daily arkan-form" id="ark" onsubmit="return false">
    <label for="ark-d">Дата рождения</label>
    <input type="date" id="ark-d" class="ym-disable-keys ym-hide-content" min="1900-01-01" max="2027-12-31" required>
    <button class="btn btn-gold" type="submit">Рассчитать аркан</button>
    <div id="ark-out" aria-live="polite"></div>
  </form>
  <p class="calc-hint"><b>Как читать результат.</b> Аркан личности считают по числу рождения: он описывает характер и то, каким тебя видят другие. Аркан судьбы складывают из всех цифр даты, его читают как общую тему жизни. Если оба номера совпали, эта тема звучит сильнее. Нажми на название карты в результате, чтобы открыть полное толкование: в прямом и перевёрнутом положении, в любви и работе.</p>
</section>
{cta("Код судьбы по дате рождения", "В боте MyLineLife есть подробный разбор по дате рождения — «Код судьбы» — и проверка совместимости пары.", "seo_taro_arkan", "🔢 Узнать код судьбы")}
{secs}
<section class="prose card"><h2>Значение 22 старших арканов по дате рождения</h2><ul class="combos">{rows}</ul><p>Подробное толкование каждой карты — в прямом и перевёрнутом положении, в любви и работе — в <a href="/taro/">справочнике значений карт Таро</a>.</p><p>Нумерологическое число судьбы от 1 до 9 и мастер-числа считает отдельный калькулятор <a href="/chislo-sudby-po-date-rozhdeniya/">числа судьбы по дате рождения</a>. А подробную схему, где больше десятка точек, строит калькулятор <a href="/matrica-sudby/">матрицы судьбы</a>.</p></section>
{faq_html(qa)}
<script>
(function(){{var A={json.dumps(data, ensure_ascii=False)};var f=document.getElementById('ark'),o=document.getElementById('ark-out');
function r(n){{while(n>22)n-=22;return n}}
function card(t,n){{var c=A[n];return '<div class="daily-in"><div class="eyebrow">'+t+'</div><h3><a href="/taro/'+c.s+'/">'+n+'. '+c.n+'</a></h3><p>'+c.p+'</p></div>'}}
var B='';
f.addEventListener('submit',function(){{var v=document.getElementById('ark-d').value;if(!v)return;var p=v.split('-');var d=+p[2];
var s=v.replace(/\\D/g,'').split('').reduce(function(a,x){{return a+ +x}},0);
o.innerHTML=card('Аркан личности (по дню рождения)',r(d))+card('Аркан судьбы (сумма цифр даты: '+s+')',r(s))+B;
if(window.ym)ym(113777002,'reachGoal','arkan_calc');}});
}})();
</script>"""
    page(url, "Аркан по дате рождения: рассчитать онлайн бесплатно — MyLineLife", desc, body,
         [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], og_type="website", priority="0.9", freq="monthly")


def sudba_page():
    """Калькулятор числа судьбы по дате рождения (1–9 и мастер-числа 11, 22, 33), 11.12.2026."""
    url = "/chislo-sudby-po-date-rozhdeniya/"
    MODIFIED.setdefault(url, "2026-12-11")
    cr = [("Главная", "/"), ("Число судьбы по дате рождения", url)]
    N = data_sudba.NUMBERS
    data = {n: {"t": v["title"], "c": v["char"], "a": TAROT[v["arc"]]["name"], "s": TAROT[v["arc"]]["slug"]} for n, v in N.items()}
    blocks = "".join(
        f'<section class="prose card" id="n{n}"><h2>Число судьбы {n} — {v["title"]}</h2>'
        f'<p class="muted">{v["kw"]} · аркан Таро: <a href="/taro/{TAROT[v["arc"]]["slug"]}/">{TAROT[v["arc"]]["name"]}</a></p>'
        f'<p>{v["char"]}</p><p><b>В любви.</b> {v["love"]}</p><p><b>В работе.</b> {v["work"]}</p><p><b>Совет.</b> {v["tip"]}</p></section>'
        for n, v in N.items())
    secs = "".join(f'<section class="prose card"><h2>{h}</h2>' + "".join(f"<p>{x}</p>" for x in t.split("\n\n")) + "</section>" for h, t in data_sudba.SECTIONS)
    table = summary_table("Таблица: значение чисел судьбы", ["Число", "Тип", "Ключевые слова"],
                          [(f'<a href="#n{n}">{n}</a>', v["title"], v["kw"]) for n, v in N.items()])
    qa = data_sudba.FAQ
    h1 = "Число судьбы по дате рождения: рассчитать онлайн и расшифровка"
    desc = "Рассчитать число судьбы по дате рождения онлайн бесплатно: значение чисел от 1 до 9 и мастер-чисел 11, 22, 33 — характер, любовь, работа и совет."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Нумерология · калькулятор · бесплатно</div>
  <h1>{h1}</h1>
  <p class="lead">Введи дату рождения, и калькулятор посчитает число судьбы с полной цепочкой сложения. Ниже — подробная расшифровка каждого числа от 1 до 9 и мастер-чисел 11, 22 и 33: характер, отношения, работа и совет.</p>
  <p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <form class="daily arkan-form" id="sud" onsubmit="return false">
    <label for="sud-d">Дата рождения</label>
    <input type="date" id="sud-d" class="ym-disable-keys ym-hide-content" min="1900-01-01" max="2027-12-31" required>
    <button class="btn btn-gold" type="submit">Рассчитать число судьбы</button>
    <div id="sud-out" aria-live="polite"></div>
  </form>
  <p class="calc-hint"><b>Как читать результат.</b> Цепочка над результатом показывает каждый шаг сложения, её легко повторить на бумаге. Мастер-числа 11, 22 и 33 дальше не сокращают. Нажми на число в результате, чтобы перейти к полной расшифровке: там описаны любовь, работа и совет. Число показывает склонности, а как ими распорядиться, решаешь ты.</p>
</section>
{cta("Код судьбы в боте", "В боте MyLineLife — подробный разбор по дате рождения «Код судьбы», совместимость пары и расклады Таро.", "seo_sudba", "🔢 Узнать код судьбы")}
{secs.split('</section>', 1)[0]}</section>
{table}
{blocks}
{''.join(x + '</section>' for x in secs.split('</section>')[1:] if x.strip())}
{faq_html(qa)}
<script>
function sudba(v){{var d=v.replace(/\\D/g,'').split(''),n=d.reduce(function(a,x){{return a+ +x}},0),s=n,ch=[n];while(n>9&&n!==11&&n!==22&&n!==33){{n=String(n).split('').reduce(function(a,x){{return a+ +x}},0);ch.push(n)}}return {{n:n,s:s,ch:ch,d:d}}}}
(function(){{var A={json.dumps(data, ensure_ascii=False)};var f=document.getElementById('sud'),o=document.getElementById('sud-out');
f.addEventListener('submit',function(){{var v=document.getElementById('sud-d').value;if(!v)return;var p=v.split('-'),r=sudba(p[2]+p[1]+p[0]),c=A[r.n];
o.innerHTML='<div class="daily-in"><div class="eyebrow">'+r.d.join('+')+' = '+r.ch.join(' → ')+'</div><h3><a href="#n'+r.n+'">Число судьбы '+r.n+' — '+c.t+'</a></h3><p>'+c.c+'</p><p class="muted">Аркан Таро: <a href="/taro/'+c.s+'/">'+c.a+'</a></p></div>';
if(window.ym)ym(113777002,'reachGoal','sudba_calc');}});
}})();
</script>"""
    page(url, "Число судьбы по дате рождения: рассчитать онлайн бесплатно — MyLineLife", desc, body,
         [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], og_type="website", priority="0.9", freq="monthly")


def spread_page():
    """Онлайн-расклад Таро на 3 карты по теме (любовь / работа / общий вопрос), 22.12.2026."""
    url = "/taro/rasklad-na-3-karty/"
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), ("Расклад на 3 карты", url)]
    # карта: [slug, название, общее, перевёрнутое, любовь, работа] — по две фразы из справочника
    cards = [[c["slug"], c["name"]] + [two_sentences(c["general"]), two_sentences(c["reversed"], before=c["general"])] + [two_sentences(c[k], after=c["advice"]) for k in ("love", "work")] for c in TAROT + MINOR]
    topics = {k: v[1] for k, v in data_spread.TOPICS.items()}
    opts = "".join(f'<option value="{k}">{v[0]}</option>' for k, v in data_spread.TOPICS.items())
    para = lambda t: "".join(f"<p>{x}</p>" for x in t.split("\n\n"))
    secs = [f'<section class="prose card"><h2>{h}</h2>{para(t)}</section>' for h, t in data_spread.SECTIONS]
    schemes = "".join(f'<h3>{i}. {n}</h3><p><b>Позиции:</b> {" — ".join(pos)}.</p><p>{t}</p>' for i, (n, pos, t) in enumerate(data_spread.SCHEMES, 1))
    odds = "".join(f"<tr><td>{a}</td><td>≈ {b}</td></tr>" for a, b in data_spread.ODDS_ROWS)
    example = "".join(f"<h3>{n}</h3><p>{t}</p>" for (n, _, _), t in zip(data_spread.SCHEMES, data_spread.EXAMPLE))
    qa = data_spread.FAQ
    h1 = "Расклад Таро на 3 карты онлайн бесплатно"
    desc = "Расклад Таро на 3 карты онлайн бесплатно: прошлое, настоящее и вероятное продолжение. Темы любви и работы, перевёрнутые карты, схемы и разбор примера."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Таро · онлайн · бесплатно</div>
  <h1>{h1}</h1>
  <p class="lead">Выбери тему, подумай о своём вопросе и нажми кнопку. Из колоды в 78 карт выпадут три: прошлое, настоящее и вероятное продолжение. У каждой есть короткое толкование и ссылка на полное значение. Ниже описано, как задать вопрос и связать карты между собой.</p>
  <p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <form class="daily arkan-form" id="sp" onsubmit="return false">
    <label for="sp-t">Тема расклада</label>
    <select id="sp-t" style="font:inherit;padding:10px 12px;border-radius:10px;border:1px solid #3a2f5c;background:#1a1430;color:inherit;color-scheme:dark">{opts}</select>
    <button class="btn btn-gold" type="submit">Сделать расклад</button>
    <div id="sp-out" aria-live="polite"></div>
  </form>
  <p class="calc-hint"><b>Как читать результат.</b> Сначала посмотри на три карты вместе: есть ли среди них старшие арканы, повторяется ли масть. Потом прочитай позиции по порядку и свяжи их в одну историю. Третья карта показывает, куда всё идёт, если ничего не менять. Если ответ непонятен, не тяни карты заново: запиши расклад и вернись к нему через день.</p>
</section>
{cta("Расклад на твой вопрос в боте", "В боте MyLineLife расклад на три карты делается под твой вопрос о любви, работе или выборе: карты читаются вместе, в конце есть совет.", "seo_spread", "🃏 Сделать расклад в боте")}
{"".join(secs[:2])}
<section class="prose card"><h2>Схемы расклада на 3 карты</h2><p>{data_spread.SCHEMES_INTRO}</p>{schemes}</section>
<section class="prose card" id="primer"><h2>{data_spread.EXAMPLE_TITLE}</h2><p>{data_spread.EXAMPLE_INTRO}</p>{example}<p>{data_spread.EXAMPLE_OUTRO}</p></section>
{"".join(secs[2:])}
<section class="prose card"><h2>{data_spread.ODDS_TITLE}</h2><p>{data_spread.ODDS_INTRO}</p><div class="tbl"><table style="min-width:0"><thead><tr><th scope="col">Старших арканов в раскладе</th><th scope="col">Вероятность</th></tr></thead><tbody>{odds}</tbody></table></div><p>{data_spread.ODDS_OUTRO}</p></section>
<section class="prose card"><h2>Другие инструменты Таро</h2><p>Для подсказки на сутки есть <a href="/taro/karta-dnya/">карта дня</a>. Подвести итоги и наметить тему следующих двенадцати месяцев поможет <a href="/taro/rasklad-na-novyy-god/">расклад Таро на Новый год 2027</a>. Толкования всех карт в прямом и перевёрнутом положении собраны в <a href="/taro/">справочнике значений карт Таро</a>.</p></section>
{faq_html(qa)}
<script>
var TC={json.dumps(cards, ensure_ascii=False)};
function spread(rnd){{
var a=[],o=[],i,j,t;for(i=0;i<TC.length;i++)a.push(i);
for(i=0;i<3;i++){{j=i+Math.floor(rnd()*(TC.length-i));t=a[i];a[i]=a[j];a[j]=t;o.push({{i:a[i],s:TC[a[i]][0],r:rnd()<0.5}})}}
return o
}}
(function(){{var P={json.dumps(topics, ensure_ascii=False)},K={{general:2,love:4,work:5}};var f=document.getElementById('sp'),o=document.getElementById('sp-out');
f.addEventListener('submit',function(){{var tp=document.getElementById('sp-t').value;if(!P[tp])tp='general';
o.innerHTML=spread(Math.random).map(function(x,n){{var c=TC[x.i];return '<div class="daily-in"><div class="eyebrow">'+(n+1)+'. '+P[tp][n]+'</div><h3><a href="/taro/'+c[0]+'/">'+c[1]+'</a>'+(x.r?' · перевёрнутое положение':'')+'</h3><p>'+(x.r?c[3]:c[K[tp]])+'</p><p class="note"><a href="/taro/'+c[0]+'/">Полное значение карты →</a></p></div>'}}).join('');
if(window.ym)ym(113777002,'reachGoal','spread_calc');}});
}})();
</script>"""
    page(url, "Расклад Таро на 3 карты онлайн бесплатно — MyLineLife", desc, body,
         [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], og_type="website", priority="0.9", freq="monthly")


def matrica_page():
    """Калькулятор «Матрица судьбы» по дате рождения: 9 точек, 3 предназначения, 22 энергии в плюсе и минусе."""
    url = "/matrica-sudby/"
    MODIFIED.setdefault(url, "2026-12-20")
    cr = [("Главная", "/"), ("Матрица судьбы", url)]
    M = data_matrica
    arc = {n: TAROT[n % 22] for n in range(1, 23)}
    arc[8], arc[11] = TAROT[11], TAROT[8]  # в матрице 8 — Справедливость, 11 — Сила (порядок Марсельского Таро)
    data = {"e": {n: [arc[n]["name"], arc[n]["slug"], pl, mi] for n, (pl, mi) in M.ENERGY.items()},
            "pt": [[k, t, w] for k, t, w, _ in M.POINTS] + [[k, t, ""] for k, t, _ in M.PURPOSE]}
    points = "".join(f"<li><b>{k} — {t}</b> ({w}). {d}</li>" for k, t, w, d in M.POINTS)
    purpose = "".join(f"<li><b>{t}.</b> {d}</li>" for _, t, d in M.PURPOSE)
    energies = "".join(
        f'<h3 id="e{n}">{n}. <a href="/taro/{arc[n]["slug"]}/">{arc[n]["name"]}</a></h3>'
        f"<p><b>В плюсе:</b> {pl}</p><p><b>В минусе:</b> {mi}</p>"
        for n, (pl, mi) in M.ENERGY.items())
    secs = ["".join([f'<section class="prose card"><h2>{h}</h2>'] + [f"<p>{x}</p>" for x in t.split("\n\n")] + ["</section>"]) for h, t in M.SECTIONS]
    qa = M.FAQ
    h1 = "Матрица судьбы по дате рождения: рассчитать онлайн с расшифровкой"
    desc = "Рассчитать матрицу судьбы по дате рождения онлайн бесплатно: личные качества, таланты, деньги, кармический хвост, предназначение и 22 энергии в плюсе и минусе."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Матрица судьбы · калькулятор · бесплатно</div>
  <h1>{h1}</h1>
  <p class="lead">Матрица судьбы — схема из 22 энергий старших арканов Таро, которую строят по дате рождения. Введи дату, и калькулятор построит матрицу: личные качества, таланты, деньги, главную задачу, зону комфорта, кармический хвост и три предназначения. Для каждой точки — энергия старшего аркана в плюсе и в минусе.</p>
  <p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <form class="daily arkan-form" id="mtx" onsubmit="return false">
    <label for="mtx-d">Дата рождения</label>
    <input type="date" id="mtx-d" class="ym-disable-keys ym-hide-content" min="1900-01-01" max="2027-12-31" required>
    <button class="btn btn-gold" type="submit">Рассчитать матрицу</button>
    <div id="mtx-out" aria-live="polite"></div>
  </form>
  <p class="calc-hint"><b>Как читать результат.</b> На схеме подписаны пять главных точек: качества, таланты, деньги, главная задача и зона комфорта в центре. Начни с центра, это основная энергия характера. Потом сравни качества и таланты: первое видят другие, второе в методе считают природными способностями. Блок «в минусе» показывает, во что та же энергия превращается при перекосе.</p>
</section>
{cta("Разбор по дате рождения в боте", "В боте MyLineLife — «Код судьбы» по дате рождения, совместимость пары и расклады Таро.", "seo_matrica", "🔢 Узнать код судьбы")}
{secs[1]}
{secs[0]}
<section class="prose card"><h2>Что означают точки матрицы</h2><ul class="combos">{points}</ul><p>Из основных и угловых точек считают три предназначения:</p><ul class="combos">{purpose}</ul></section>
{secs[2]}
<section class="prose card"><h2>Расшифровка 22 энергий матрицы судьбы</h2>{energies}</section>
{secs[3]}
{secs[4]}
{secs[5]}
{faq_html(qa)}
<script>
function matrix(v){{var p=v.split('-'),q=function(x){{return String(x).split('').reduce(function(a,c){{return a+ +c}},0)}},r=function(n){{while(n>22)n=q(n);return n}};var A=r(+p[2]),B=r(+p[1]),C=r(q(p[0])),D=r(A+B+C),E=r(A+B+C+D),F=r(A+B),G=r(B+C),H=r(C+D),I=r(D+A),P=r(r(B+D)+r(A+C)),S=r(r(F+H)+r(G+I));return {{A:A,B:B,C:C,D:D,E:E,F:F,G:G,H:H,I:I,p:P,s:S,d:r(P+S),t:[r(D+E),r(r(D+E)+D),D]}}}}
(function(){{var X={json.dumps(data, ensure_ascii=False)};var f=document.getElementById('mtx'),o=document.getElementById('mtx-out');
function cap(x,y,s){{return '<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="12" fill="#b5abd1" stroke="#120d1f" stroke-width="5" paint-order="stroke">'+s+'</text>'}}
function dot(x,y,n,big){{return '<circle cx="'+x+'" cy="'+y+'" r="'+(big?17:13)+'" fill="#1c1630" stroke="#c9a45c" stroke-width="1.5"/><text x="'+x+'" y="'+(y+5)+'" text-anchor="middle" font-size="'+(big?15:12)+'" fill="#f3e6c4">'+n+'</text>'}}
f.addEventListener('submit',function(){{var v=document.getElementById('mtx-d').value;if(!v)return;var m=matrix(v);
var svg='<svg viewBox="-40 -14 320 278" width="340" height="295" role="img" aria-label="Схема матрицы судьбы" style="display:block;max-width:100%;height:auto;margin:12px auto"><g fill="none" stroke="#c9a45c" stroke-opacity=".5"><rect x="45" y="45" width="150" height="150"/><path d="M20 120 120 20 220 120 120 220Z"/></g>'+dot(20,120,m.A,1)+dot(120,20,m.B,1)+dot(220,120,m.C,1)+dot(120,220,m.D,1)+dot(120,120,m.E,1)+dot(45,45,m.F)+dot(195,45,m.G)+dot(195,195,m.H)+dot(45,195,m.I)+cap(20,154,'Качества')+cap(120,-3,'Таланты')+cap(220,154,'Деньги')+cap(120,254,'Главная задача')+cap(120,154,'Комфорт')+'</svg>';
var h=X.pt.map(function(t){{var n=m[t[0]],e=X.e[n];return '<div class="daily-in"><div class="eyebrow">'+t[1]+(t[2]?' · '+t[2]:'')+'</div><h3><a href="#e'+n+'">'+n+'. '+e[0]+'</a></h3><p><b>В плюсе:</b> '+e[2]+'</p><p><b>В минусе:</b> '+e[3]+'</p></div>'}}).join('');
h+='<div class="daily-in"><div class="eyebrow">Кармический хвост · три числа нижнего луча</div><h3>'+m.t.join('–')+'</h3><p>'+m.t.map(function(n){{return '<a href="#e'+n+'">'+n+'. '+X.e[n][0]+'</a>'}}).join(', ')+'. В методе их читают как задачи, которые важно освоить. На схеме отмечено только последнее число, это точка «Главная задача».</p></div>';
o.innerHTML=svg+h;if(window.ym)ym(113777002,'reachGoal','matrix_calc');}});
}})();
</script>"""
    page(url, "Матрица судьбы по дате рождения: рассчитать онлайн бесплатно — MyLineLife", desc, body,
         [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], og_type="website", priority="0.9", freq="monthly")


def llm_info_page():
    """Справка о MyLineLife (LLM Info): что такое проект и что умеет бот, со ссылками в функции бота."""
    url = "/llm-info/"
    MODIFIED.setdefault(url, "2026-11-09")
    cr = [("Главная", "/"), ("MyLineLife кратко", url)]
    feats = "".join(f'<li><b>{e} {t}</b> — {d}</li>' for src, e, t, d in data_llm.FEATURES)
    facts = "".join(f"<tr><th scope=\"row\">{k}</th><td>{v}</td></tr>" for k, v in data_llm.FACTS)
    how = "".join(f"<li>{x}</li>" for x in data_llm.HOW)
    site = "".join(f"<li>{a} — {d}</li>" for a, d in data_llm.SITE)
    h1 = "MyLineLife: гадание по ладони, Таро и руны в Telegram"
    desc = "MyLineLife — Telegram-бот @mylinelife_bot: гадание по ладони по фото, расклады Таро, руна дня, совместимость и код судьбы. Что умеет бот и как начать."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">О сервисе кратко</div>
  <h1>{h1}</h1>
  <p class="lead">{data_llm.SUMMARY}</p>
</section>
<section class="prose card"><h2>Что умеет бот MyLineLife</h2><ul class="combos">{feats}</ul></section>
<section class="prose card"><h2>Как начать</h2><ol>{how}</ol></section>
<section class="prose card"><h2>Справочник на сайте mylinelife.ru</h2><ul>{site}</ul></section>
<section class="card prose"><h2>MyLineLife в фактах</h2><div class="tbl"><table><tbody>{facts}</tbody></table></div></section>
<p><a class="btn btn-gold" href="{bot("llm_info")}">✨ Открыть бота MyLineLife</a></p>"""
    app = {"@type": "SoftwareApplication", "name": "MyLineLife", "alternateName": "@mylinelife_bot",
           "applicationCategory": "LifestyleApplication", "operatingSystem": "Telegram", "url": BOT,
           "inLanguage": "ru", "description": data_llm.SUMMARY,
           "featureList": [t for _, _, t, _ in data_llm.FEATURES],
           "publisher": {"@type": "Organization", "@id": SITE + "/#organization", "name": "MyLineLife", "url": SITE + "/"}}
    page(url, "MyLineLife: что умеет бот для гадания по ладони, Таро и рунам", desc, body,
         [crumbs_ld(cr), app], og_type="website", priority="0.6", freq="monthly")


def compat_page():
    """Калькулятор совместимости по дате рождения: числа судьбы партнёров и число пары (1–9)."""
    url = "/sovmestimost-po-date-rozhdeniya/"
    MODIFIED.setdefault(url, "2026-11-12")
    cr = [("Главная", "/"), ("Совместимость по дате рождения", url)]
    data = {"p": data_compat.PERSON, "c": {k: [t, d] for k, (t, d) in data_compat.PAIR.items()}}
    secs = "".join(f'<section class="prose card"><h2>{h}</h2>' + "".join(f"<p>{x}</p>" for x in t.split("\n\n")) + "</section>" for h, t in data_compat.SECTIONS)
    table = summary_table("Таблица: значение числа пары от 1 до 9", ["Число пары", "Союз", "Коротко"],
                          [(n, t, first_sentence(d)) for n, (t, d) in data_compat.PAIR.items()])
    persons = "".join(f"<li><b>{n}</b> — {t}</li>" for n, t in data_compat.PERSON.items())
    qa = data_compat.FAQ
    h1 = "Совместимость по дате рождения: рассчитать онлайн бесплатно"
    desc = "Рассчитать совместимость по дате рождения онлайн бесплатно: число судьбы каждого партнёра, число пары и расшифровка союза. Как посчитать вручную."
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Нумерология · калькулятор · бесплатно</div>
  <h1>{h1}</h1>
  <p class="lead">Введи даты рождения двух людей — калькулятор посчитает число судьбы каждого и число пары, а затем расскажет, на чём держится ваш союз и о чём стоит договориться.</p>
  <p class="meta">Обновлено {mod_ru(url)} · Редакция MyLineLife, <a href="/o-proekte/#metodika">как мы работаем</a></p>
  <form class="daily arkan-form" id="cmp" onsubmit="return false">
    <label for="cmp-a">Твоя дата рождения</label>
    <input type="date" id="cmp-a" class="ym-disable-keys ym-hide-content" min="1900-01-01" max="2027-12-31" required>
    <label for="cmp-b">Дата рождения партнёра</label>
    <input type="date" id="cmp-b" class="ym-disable-keys ym-hide-content" min="1900-01-01" max="2027-12-31" required>
    <button class="btn btn-gold" type="submit">Рассчитать совместимость</button>
    <div id="cmp-out" aria-live="polite"></div>
  </form>
  <p class="calc-hint"><b>Как читать результат.</b> Сначала прочитай описание каждого из вас, потом число пары: его получают сложением двух чисел судьбы. Плохих сочетаний в этом расчёте нет, у каждого числа есть сильная сторона и тема, о которой стоит договориться. Попробуй прочитать результат вместе и сравнить, с чем каждый согласен, а с чем нет.</p>
</section>
{cta("Подробная совместимость пары", "В боте MyLineLife — развёрнутый разбор совместимости: сильные стороны союза, точки напряжения и что помогает быть вместе.", "seo_compat_page", "💞 Проверить совместимость в боте")}
{secs}
{table}
<section class="prose card"><h2>Число судьбы: характер партнёра</h2><ul class="combos">{persons}</ul><p>Подробная расшифровка каждого числа, включая мастер-числа 11, 22 и 33, — на странице <a href="/chislo-sudby-po-date-rozhdeniya/">число судьбы по дате рождения</a>.</p></section>
{faq_html(qa)}
<script>
(function(){{var D={json.dumps(data, ensure_ascii=False)};
function red(n){{while(n>9)n=String(n).split('').reduce(function(a,x){{return a+ +x}},0);return n}}
function num(v){{return red(v.replace(/\\D/g,'').split('').reduce(function(a,x){{return a+ +x}},0))}}
var f=document.getElementById('cmp'),o=document.getElementById('cmp-out');
f.addEventListener('submit',function(){{var a=document.getElementById('cmp-a').value,b=document.getElementById('cmp-b').value;if(!a||!b)return;
var x=num(a),y=num(b),c=red(x+y),C=D.c[c];
o.innerHTML='<div class="daily-in"><div class="eyebrow">Твоё число судьбы: '+x+'</div><p>'+D.p[x]+'</p></div>'+
'<div class="daily-in"><div class="eyebrow">Число партнёра: '+y+'</div><p>'+D.p[y]+'</p></div>'+
'<div class="daily-in"><div class="eyebrow">Число пары: '+c+'</div><h3>'+C[0]+'</h3><p>'+C[1]+'</p>'+
'</div>';
if(window.ym)ym(113777002,'reachGoal','compat_calc');}});
}})();
</script>"""
    page(url, "Совместимость по дате рождения: рассчитать онлайн бесплатно — MyLineLife", desc, body,
         [article_ld(h1, desc, url), crumbs_ld(cr), faq_ld(qa)], og_type="website", priority="0.9", freq="monthly")


# ---------------- ГЛАВНАЯ ----------------
def home():
    qa = [("Как погадать по ладони по фото?", "Открой бота @mylinelife_bot в Telegram, нажми «Старт» и отправь фото ладони при хорошем освещении. Бот разберёт основные линии: жизни, сердца, головы и судьбы."),
          ("Это бесплатно?", "Карта дня и руна дня бесплатны каждый день. Подробные расклады и полный разбор ладони — платные."),
          ("Какую руку фотографировать?", "Ведущую: правую, если ты правша, и левую, если левша. Ладонь раскрыта, пальцы слегка разведены, свет ровный, без резких теней."),
          ("Что происходит с моим фото?", "Фото используется только для разбора ладони. Подробно — в политике обработки персональных данных на сайте."),]
    tarot_chips = ''.join(f'<a class="chip" href="/taro/{c["slug"]}/">{c["name"]}</a>' for c in TAROT[:12])
    rune_chips = ''.join(f'<a class="chip" href="/runy/{r["slug"]}/"><b>{r["sym"]}</b> {r["name"]}</a>' for r in RUNES[:12])
    body = f"""<section class="hero">
  <div>
    <div class="eyebrow">Хиромантия · Таро · Руны</div>
    <h1>Гадание по ладони по фото онлайн</h1>
    <p class="lead">Сфотографируй свою ладонь — и узнай, что говорят линии жизни, сердца и головы. Расклады Таро и руны прямо в Telegram. Карта дня и руна дня — бесплатно каждый день.</p>
    <div class="cta-row">
      <a class="btn btn-ghost" href="{CHANNEL}">Канал с картой дня</a>
      <a class="btn btn-ghost" href="{VK}">Мы ВКонтакте</a>
    </div>
    <p class="note">Без установки приложений — всё внутри Telegram.</p>
  </div>
  <div class="palm">{palm_svg()}</div>
</section>

<section class="daily-wrap"><div class="daily" id="daily"></div></section>

<section id="features">
  <div class="sec-head">
    <div class="eyebrow">Что умеет MyLineLife</div>
    <h2>Подсказка на каждый день</h2>
    <p>Четыре способа взглянуть на ситуацию по-новому. Начни с бесплатного — карты и руны дня.</p>
  </div>
  <div class="grid g4">
    <a class="card tile" href="/hiromantiya/"><div class="ico">🖐</div><h3>Ладонь по фото</h3><p>Разбор главных линий руки по одной фотографии: жизни, сердца, головы и судьбы.</p></a>
    <a class="card tile" href="/taro/"><div class="ico">🎴</div><h3>Расклады Таро</h3><p>Расклад на твой вопрос: отношения, работа, выбор между вариантами.</p></a>
    <a class="card tile" href="/runy/"><div class="ico">ᚠ</div><h3>Руны</h3><p>Руна-совет и расклады на рунах Старшего Футарка.</p></a>
    <div class="card"><div class="ico">☀️</div><h3>Карта и руна дня</h3><p>Каждый день — новая карта и руна с толкованием.</p><span class="free">Бесплатно</span></div>
  </div>
</section>

<section id="how">
  <div class="sec-head"><div class="eyebrow">Как это работает</div><h2>Три шага до разбора ладони</h2></div>
  <div class="grid g3">
    <div class="card step"><span class="n">1</span><h3>Открой бота</h3><p>Нажми кнопку на этой странице и «Старт» в Telegram. Сразу получишь карту дня в подарок.</p></div>
    <div class="card step"><span class="n">2</span><h3>Сфотографируй ладонь</h3><p>Ведущая рука, раскрытая ладонь, хороший свет. Линии должны быть хорошо видны.</p></div>
    <div class="card step"><span class="n">3</span><h3>Получи разбор</h3><p>Бот расскажет, что говорят линии твоей руки, и подскажет, на что обратить внимание.</p></div>
  </div>
</section>

<section id="lines">
  <div class="sec-head">
    <div class="eyebrow">Основы хиромантии</div>
    <h2>Главные линии на ладони</h2>
    <p>В хиромантии принято смотреть ведущую руку: правую у правшей и левую у левшей. Четыре линии, с которых начинается любой разбор:</p>
  </div>
  <div class="grid g2">{''.join(f'<a class="card tile" href="/hiromantiya/{p["slug"]}/"><span class="dot" style="background:{p["color"]}"></span><h3>{p["name"]}</h3><p>{p["where"]}</p></a>' for p in PALM_MAIN)}</div>
</section>

<section>
  <div class="sec-head"><div class="eyebrow">Справочник</div><h2>Значения карт Таро и рун</h2>
  <p>Толкования всех 78 карт Таро и 24 рун Старшего Футарка: прямое и перевёрнутое положение, любовь, работа, совет.</p></div>
  <div class="chips"><a class="chip" href="/taro/karta-dnya/">🎴 Карта дня Таро</a><a class="chip" href="/taro/da-ili-net/">🔮 Таро да или нет</a><a class="chip" href="/taro/rasklad-na-novyy-god/">🎄 Расклад на Новый год</a><a class="chip" href="/gadaniya-na-svyatki/">❄️ Гадания на Святки</a><a class="chip" href="/runy/runa-dnya/">ᚠ Руна дня</a><a class="chip" href="/taro/arkan-po-date-rozhdeniya/">🔢 Аркан по дате рождения</a><a class="chip" href="/sovmestimost-po-date-rozhdeniya/">👩‍❤️‍👨 Совместимость по дате рождения</a></div>
  <h3 class="sub">Карты Таро</h3><div class="chips">{tarot_chips}<a class="chip" href="/taro/zhezly/">Масть Жезлов</a><a class="chip" href="/taro/kubki/">Масть Кубков</a><a class="chip" href="/taro/mechi/">Масть Мечей</a><a class="chip" href="/taro/pentakli/">Масть Пентаклей</a><a class="chip more" href="/taro/">Все 78 карт →</a></div>
  <h3 class="sub">Руны</h3><div class="chips">{rune_chips}<a class="chip more" href="/runy/">Все руны →</a></div>
</section>

{faq_html(qa)}
{cta("Что скажет твоя ладонь?", "Открой бота — первая карта дня уже ждёт тебя.", "site_footer_cta", "🖐 Открыть MyLineLife в Telegram")}
{daily_script()}"""
    graph = [{"@type": "WebSite", "@id": SITE + "/#website", "name": "MyLineLife", "alternateName": ["LineLife", "mylinelife", "mylinelife.ru", "Лайнлайф"], "url": SITE + "/", "inLanguage": "ru", "publisher": {"@id": SITE + "/#organization"}},
             {"@type": "Organization", "@id": SITE + "/#organization", "name": "MyLineLife", "alternateName": ["LineLife", "mylinelife", "mylinelife.ru"], "url": SITE + "/", "logo": SITE + "/assets/icon-512.png",
              "sameAs": [BOT, CHANNEL, VK, PINTEREST, "https://dzen.ru/id/6ad4d6414cf8164d988038d2"]},
             faq_ld(qa)]
    page("/", "Гадание по ладони по фото онлайн, Таро и руны — MyLineLife",
         "Гадание по ладони по фото, на Таро и рунах онлайн бесплатно в Telegram: сфотографируй руку и узнай, что говорят линии. Карта дня и руна дня.",
         body, graph, og_type="website", priority="1.0", freq="daily")


def notfound():
    body = f"""<section class="hub-head" style="text-align:center;padding:60px 0">
  <div class="eyebrow">Ошибка 404</div>
  <h1>Эта страница затерялась среди звёзд</h1>
  <p class="lead" style="margin:16px auto 28px">Возможно, ссылка устарела. Загляни в справочники или открой бота.</p>
  <div class="cta-row" style="justify-content:center">
    <a class="btn btn-gold" href="/">На главную</a><a class="btn btn-ghost" href="/taro/">Карты Таро</a><a class="btn btn-ghost" href="/runy/">Руны</a>
  </div>
</section>"""
    page("/404.html", "Страница не найдена — MyLineLife", "Страница не найдена.", body, robots="noindex, follow", sitemap=False)



def privacy():
    url = "/privacy.html"
    cr = [("Главная", "/"), ("Политика конфиденциальности", url)]
    body = f"""{breadcrumbs(cr)}
<article class="prose legal">
<h1>Политика обработки персональных данных</h1>
<p class="muted">Редакция от 9 ноября 2026 года</p>

<h2>1. Общие положения</h2>
<p>Настоящая Политика определяет порядок обработки и защиты персональных данных пользователей Telegram-бота MyLineLife (@mylinelife_bot, далее — «Бот») и сайта {SITE} (далее — «Сайт») в соответствии с Федеральным законом от 27.07.2006 № 152-ФЗ «О персональных данных».</p>
<div class="card">
<p><strong>Оператор:</strong> Овчаренко Анастасия Дмитриевна, плательщик налога на профессиональный доход (самозанятый), ИНН 910236846388.<br>
<strong>Контакт для обращений:</strong> <a href="mailto:anikeevmaksim@yandex.ru">anikeevmaksim@yandex.ru</a></p>
</div>

<h2>2. Какие данные обрабатываются</h2>
<ul>
<li>идентификатор пользователя Telegram, имя и username, указанные в профиле Telegram;</li>
<li>фотографии ладони, которые пользователь сам отправляет в Бот;</li>
<li>текст вопросов и сообщений, отправленных в Бот;</li>
<li>сведения о покупках: дата, сумма, выбранная услуга, статус оплаты (данные банковских карт Оператор не получает — оплату обрабатывает платёжный сервис ЮKassa);</li>
<li>технические данные: дата первого запуска, настройки рассылки, источник перехода в Бот — метка ссылки, по которой пользователь открыл Бот (первый и последний источник с датой, а также факты запуска по метке).</li>
</ul>

<h2>3. Цели обработки</h2>
<ul>
<li>предоставление развлекательных услуг Бота: разбор ладони по фото, расклады Таро и рун, карта и руна дня;</li>
<li>приём оплаты и выдача чеков в соответствии с законодательством;</li>
<li>отправка ежедневной карты дня и уведомлений — только с согласия пользователя;</li>
<li>улучшение работы Бота и оценка эффективности каналов привлечения; результаты анализа источников используются только в агрегированном виде.</li>
</ul>

<h2>4. Правовые основания</h2>
<p>Обработка осуществляется на основании согласия пользователя, которое он даёт, начиная пользоваться Ботом и отправляя в него фотографию, а также для исполнения договора (оказания оплаченной услуги).</p>

<h2>5. Фотографии ладони</h2>
<p>Фотография ладони используется только для выполнения разбора и не сохраняется в Боте после получения результата.</p>

<h2>6. Хранение и защита данных</h2>
<p>Оператор принимает необходимые меры для защиты данных от неправомерного доступа, изменения, распространения и уничтожения. Данные хранятся, пока пользователь пользуется Ботом, и удаляются по его запросу, кроме сведений, которые Оператор обязан хранить по закону (например, о платежах).</p>

<h2>7. Передача третьим лицам</h2>
<p>Оператор не продаёт персональные данные и передаёт их третьим лицам только в объёме, необходимом для оказания услуг:</p>
<ul>
<li>техническим сервисам, которые обеспечивают работу Бота и формирование ответов;</li>
<li>платёжному сервису ЮKassa — для проведения оплаты;</li>
<li>сервису «Мой налог» — для формирования чеков;</li>
<li>в случаях, прямо предусмотренных законодательством РФ.</li>
</ul>
<p>Сайт использует сервис веб-аналитики «Яндекс Метрика» (ООО «Яндекс»): он собирает обезличенные данные о посещениях (страницы, источник перехода, тип устройства, действия на странице — прокрутка и клики, в том числе с помощью инструмента «Вебвизор») с помощью файлов cookie. Текст, вводимый в поля форм, не записывается. Отключить cookie можно в настройках браузера, отказаться от сбора данных — через <a href="https://yandex.ru/support/metrica/general/opt-out.html" rel="noopener">страницу отказа Яндекса</a>.</p>

<h2>8. Права пользователя</h2>
<p>Пользователь вправе получить сведения об обработке своих данных, потребовать их уточнения или удаления, отозвать согласие и отказаться от рассылки. Для этого достаточно написать на <a href="mailto:anikeevmaksim@yandex.ru">anikeevmaksim@yandex.ru</a> или отключить рассылку в настройках Бота. Запрос рассматривается в течение 10 рабочих дней.</p>

<h2>9. Возрастное ограничение</h2>
<p>Бот и Сайт предназначены для лиц старше 18 лет. Сервис носит развлекательный характер и не является предсказанием, медицинской, психологической, юридической или финансовой консультацией.</p>

<h2>10. Сайт</h2>
<p>Сайт не собирает персональные данные через формы. Хостинг Сайта предоставляет GitHub Pages, который может вести технические журналы посещений (IP-адрес, дата и время запроса).</p>

<h2>11. Изменения Политики</h2>
<p>Оператор может изменять Политику. Актуальная редакция всегда доступна по адресу {SITE}/privacy.html.</p>
</article>"""
    page(url, "Политика обработки персональных данных — MyLineLife",
         "Политика обработки персональных данных пользователей Telegram-бота MyLineLife (@mylinelife_bot) и сайта mylinelife.ru.",
         body, [crumbs_ld(cr)], og_type="website", priority="0.3", freq="yearly")


def yesno_page():
    url = "/taro/da-ili-net/"
    cards = TAROT + MINOR
    def grp(c):
        y = c["yesno"].lower()
        if y.startswith("да") or y.startswith("скорее да"): return "yes"
        if y.startswith("нет") and "да для" not in y or y.startswith("пока нет") or y.startswith("скорее нет"): return "no"
        return "maybe"
    G = {k: [c for c in cards if grp(c) == k] for k in ("yes", "no", "maybe")}
    def chips(lst):
        return ''.join(f'<a class="chip" href="/taro/{c["slug"]}/">{c["name"]} <b>· {c["yesno"].lower()}</b></a>' for c in lst)
    js = json.dumps([{"s": c["slug"], "n": c["name"], "y": c["yesno"], "g": grp(c)} for c in cards], ensure_ascii=False)
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), ("Таро да или нет", url)]
    qa = [("Как работает гадание Таро на «да или нет»?", "Сформулируй вопрос, на который можно ответить «да» или «нет», вытяни одну карту и посмотри её значение в такой трактовке. Одни карты читаются как «да», другие как «нет», а некоторые показывают, что ответ зависит от обстоятельств."),
          ("Как правильно задать вопрос картам?", "Вопрос должен быть конкретным и закрытым: «Получится ли у меня сменить работу в этом году?» вместо «Что меня ждёт?». Чем яснее вопрос, тем понятнее ответ."),
          ("Что делать, если выпала карта «пока неясно»?", "Такая карта говорит, что ситуация ещё не определилась. Уточни вопрос, дождись новых обстоятельств или сделай полный расклад — например, на три карты в боте MyLineLife."),
          ("Можно ли гадать на «да или нет» каждый день?", "Лучше не задавать один и тот же вопрос по несколько раз: каждый новый ответ только запутывает. Таро — повод задуматься, а не готовое решение.")]
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Таро онлайн · бесплатно</div>
  <h1>Таро да или нет: ответ по всем 78 картам</h1>
  <p class="lead">Задай картам вопрос, на который можно ответить «да» или «нет», и вытяни карту. Ниже — трактовка каждой карты колоды в такой формулировке: какие карты говорят «да», какие «нет», а какие просят подождать.</p>
  <div class="daily" id="yn"><button class="btn" id="yn-btn" type="button">🔮 Вытянуть карту</button><div id="yn-out" aria-live="polite"></div></div>
</section>
<section class="card prose">
  <h2>Как гадать на «да или нет»</h2>
  <p>Сформулируй вопрос, на который можно ответить одним словом. Спокойно подумай о нём и вытяни карту. Ответ зависит от значения карты: например, Солнце, Звезда или Туз Кубков в большинстве раскладов говорят «да», а Башня или Десятка Мечей — «нет». Если вопрос важный, одной карты мало, лучше сделать полный расклад.</p>
</section>
<section><h2>Карты, которые говорят «да»</h2><p class="muted">{len(G['yes'])} карт</p><div class="chips">{chips(G['yes'])}</div></section>
<section><h2>Карты, которые говорят «нет»</h2><p class="muted">{len(G['no'])} карт</p><div class="chips">{chips(G['no'])}</div></section>
<section><h2>Карты, где ответ неоднозначен</h2><p class="muted">{len(G['maybe'])} карт: ответ зависит от обстоятельств</p><div class="chips">{chips(G['maybe'])}</div></section>
{cta("Нужен точный ответ?", "Одна карта отвечает коротко. В боте MyLineLife можно сделать полный расклад Таро на свой вопрос, а карта дня бесплатна каждый день.", "seo_taro_yesno", "🎴 Сделать расклад")}
{faq_html(qa)}
<p class="muted">Не принимай по картам важные решения о здоровье, деньгах и безопасности.</p>
<script>
(function(){{var C={js};var b=document.getElementById('yn-btn'),o=document.getElementById('yn-out');if(!b)return;
var L={{yes:'Да',no:'Нет',maybe:'Не так просто'}};
b.addEventListener('click',function(){{var c=C[Math.floor(Math.random()*C.length)];
o.innerHTML='<div class="daily-in"><div class="eyebrow">Твоя карта</div><h3><a href="/taro/'+c.s+'/">'+c.n+'</a></h3><p class="big">'+L[c.g]+'</p><p class="muted">Трактовка: '+c.y.toLowerCase()+'</p></div>';}});
}})();
</script>"""
    title = "Таро да или нет онлайн: ответ по всем 78 картам — MyLineLife"
    desc = "Гадание Таро на «да или нет» онлайн бесплатно: вытяни карту и узнай ответ. Трактовка всех 78 карт — какие говорят «да», какие «нет», какие просят подождать."
    page(url, title, desc, body, [article_ld("Таро да или нет: ответ по всем 78 картам", desc, url), crumbs_ld(cr), faq_ld(qa)],
         og_type="article", priority="0.9", freq="monthly")


def day_pages():
    # --- карта дня ---
    url = "/taro/karta-dnya/"
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), ("Карта дня", url)]
    data = [{"s": c["slug"], "n": c["name"], "k": c["kw"][:3], "a": c["advice"], "l": c["love"], "w": c["work"]} for c in TAROT + MINOR]
    qa = [("Что такое карта дня в Таро?", "Карта дня — это одна карта, которую вытягивают утром как подсказку на предстоящий день. Она не предсказывает события, а показывает, на что стоит обратить внимание."),
          ("Как пользоваться картой дня?", "Утром спокойно подумай о предстоящем дне, нажми «Вытянуть карту» и прочитай значение. Вечером вспомни, как карта отозвалась в событиях дня. Новую карту в тот же день лучше не вытягивать: так подсказка остаётся честной."),
          ("Карта дня на сегодня бесплатно: где её получить?", "На этой странице карта дня доступна бесплатно и без регистрации. Каждый день новая карта выходит и в Telegram-канале @mylinelife_daily, а в боте @mylinelife_bot можно вытянуть свою карту дня."),
          ("Что значит перевёрнутая карта дня?", "Перевёрнутое положение смягчает или задерживает значение карты. Подробные трактовки каждой карты, в том числе перевёрнутой, есть в справочнике значений карт Таро.")]
    qa += DAY_DEEP["karta-dnya"]["faq"]
    chips = ''.join(f'<a class="chip" href="/taro/{c["slug"]}/">{c["name"]}</a>' for c in TAROT)
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Таро · бесплатно · на сегодня</div>
  <h1>Карта дня Таро на сегодня онлайн бесплатно</h1>
  <p class="lead">Одна карта Таро как подсказка на день: значение, совет и тема дня. Нажми кнопку, и мы вытянем карту. Она одинакова для всех в течение суток, а завтра будет новая.</p>
  <div class="daily" id="kd"></div>
</section>
<section class="card prose">
  <h2>Как читать карту дня</h2>
  <p>Прочитай ключевые слова карты и совет. Не ищи в карте точных событий: она показывает настроение дня и то, на что полезно обратить внимание. Если выпала сложная карта вроде Башни или Смерти, это не плохой знак: чаще она говорит о переменах и завершении старого.</p>
  <p>Хочешь узнать больше? Загляни в значение карты в любви, работе и в ответ «да или нет». Все 78 карт описаны в <a href="/taro/">справочнике значений карт Таро</a>, а быстрый ответ на вопрос даёт страница <a href="/taro/da-ili-net/">Таро да или нет</a>.</p>
</section>
{deep_html(DAY_DEEP["karta-dnya"])}
<section><h2>Значения карт дня: старшие арканы</h2><div class="chips">{chips}<a class="chip more" href="/taro/">Все 78 карт →</a></div></section>
{cta("Новая карта каждый день", "Подпишись на канал или открой бота: карта дня и руна дня там бесплатны, а полный расклад на свой вопрос можно сделать в боте MyLineLife.", "seo_taro_karta_dnya", "🎴 Получить карту дня")}
{faq_html(qa)}
<p>Если одной карты мало, сделай <a href="/taro/rasklad-na-3-karty/">расклад Таро на 3 карты онлайн</a>: прошлое, настоящее и вероятное продолжение по теме любви, работы или общего вопроса.</p>
<p class="muted">Карта дня не заменяет советов специалистов. Хотите карту дня на своём сайте? Возьмите <a href="/vidzhet-karta-dnya/">бесплатный виджет</a>.</p>
<script>
(function(){{var C={json.dumps(data, ensure_ascii=False)};var el=document.getElementById('kd');if(!el)return;
function show(){{var d=new Date();var seed=d.getFullYear()*1000+(d.getMonth()+1)*40+d.getDate();var c=C[(seed*7919)%C.length];
el.innerHTML='<div class="daily-in"><div class="eyebrow">Карта дня · '+d.toLocaleDateString('ru-RU',{{day:'numeric',month:'long'}})+'</div><h3><a href="/taro/'+c.s+'/">'+c.n+'</a></h3><p class="note">'+c.k.join(' · ')+'</p><p><b>Совет дня.</b> '+c.a+'</p><p><b>В любви.</b> '+c.l+'</p><p><b>В работе.</b> '+c.w+'</p><p class="note"><a href="/taro/'+c.s+'/">Полное значение карты →</a></p></div>';}}
el.innerHTML='<button class="btn" type="button" id="kd-btn">🔮 Вытянуть карту дня</button>';document.getElementById('kd-btn').addEventListener('click',show);
}})();
</script>"""
    desc = "Карта дня Таро на сегодня онлайн бесплатно: вытяни карту, прочитай значение, совет дня, толкование в любви и работе. Новая карта каждый день."
    page(url, "Карта дня Таро на сегодня онлайн бесплатно — MyLineLife", desc, body,
         [article_ld("Карта дня Таро на сегодня онлайн бесплатно", desc, url), crumbs_ld(cr), faq_ld(qa)],
         og_type="article", priority="0.9", freq="daily")

    # --- руна дня ---
    url = "/runy/runa-dnya/"
    cr = [("Главная", "/"), ("Значение рун", "/runy/"), ("Руна дня", url)]
    data = [{"s": r["slug"], "n": r["name"], "y": r["sym"], "k": r["kw"][:3], "a": r["advice"], "l": r["love"], "w": r["work"]} for r in RUNES]
    qa = [("Что такое руна дня?", "Руна дня — одна руна Старшего Футарка, которую вытягивают утром как подсказку на день. Она задаёт тему и настроение дня, а не предсказывает события."),
          ("Как гадать на руне дня?", "Спокойно настройся на день, нажми «Вытянуть руну» и прочитай значение. Вечером вспомни, как руна проявилась в событиях дня. Вытягивать новую руну в тот же день не нужно."),
          ("Руна дня на сегодня бесплатно: где получить?", "На этой странице руна дня доступна бесплатно и без регистрации. Каждый день новая руна выходит и в Telegram-канале @mylinelife_daily, а в боте @mylinelife_bot можно вытянуть свою руну дня."),
          ("Сколько рун в Старшем Футарке?", "В Старшем Футарке 24 руны, разделённые на три атта по 8 рун. Значение каждой описано в справочнике рун.")]
    qa += DAY_DEEP["runa-dnya"]["faq"]
    chips = ''.join(f'<a class="chip" href="/runy/{r["slug"]}/">{r["sym"]} {r["name"]}</a>' for r in RUNES)
    body = f"""{breadcrumbs(cr)}
<section class="hub-head">
  <div class="eyebrow">Руны · бесплатно · на сегодня</div>
  <h1>Руна дня на сегодня: гадание на рунах онлайн бесплатно</h1>
  <p class="lead">Одна руна Старшего Футарка как подсказка на день: значение, совет и тема дня. Нажми кнопку, и мы вытянем руну. В течение суток она одна для всех, а завтра будет новая.</p>
  <div class="daily" id="rd"></div>
</section>
<section class="card prose">
  <h2>Как читать руну дня</h2>
  <p>Прочитай ключевые слова руны и совет. Руны не обещают конкретных событий: они подсказывают, на чём лучше сосредоточиться. Если руна перевёрнутая или тяжёлая, как Хагалаз или Наутиз, это не приговор, а повод быть внимательнее и не торопиться.</p>
  <p>Значение всех 24 рун, в том числе перевёрнутых, описано в <a href="/runy/">справочнике рун Старшего Футарка</a>. Если интересуют карты, загляни на страницу <a href="/taro/karta-dnya/">карта дня Таро</a>.</p>
</section>
{deep_html(DAY_DEEP["runa-dnya"])}
<section><h2>Значения рун</h2><div class="chips">{chips}</div></section>
{cta("Новая руна каждый день", "Подпишись на канал или открой бота: руна дня и карта дня там бесплатны, а гадание на рунах на свой вопрос можно сделать в боте MyLineLife.", "seo_runa_dnya", "ᚠ Получить руну дня")}
{faq_html(qa)}

<script>
(function(){{var C={json.dumps(data, ensure_ascii=False)};var el=document.getElementById('rd');if(!el)return;
function show(){{var d=new Date();var seed=d.getFullYear()*1000+(d.getMonth()+1)*40+d.getDate();var c=C[(seed*104729+11)%C.length];
el.innerHTML='<div class="daily-in"><div class="eyebrow">Руна дня · '+d.toLocaleDateString('ru-RU',{{day:'numeric',month:'long'}})+'</div><h3><a href="/runy/'+c.s+'/">'+c.y+' '+c.n+'</a></h3><p class="note">'+c.k.join(' · ')+'</p><p><b>Совет дня.</b> '+c.a+'</p><p><b>В любви.</b> '+c.l+'</p><p><b>В работе.</b> '+c.w+'</p><p class="note"><a href="/runy/'+c.s+'/">Полное значение руны →</a></p></div>';}}
el.innerHTML='<button class="btn" type="button" id="rd-btn">ᚠ Вытянуть руну дня</button>';document.getElementById('rd-btn').addEventListener('click',show);
}})();
</script>"""
    desc = "Руна дня на сегодня онлайн бесплатно: вытяни руну Старшего Футарка, прочитай значение, совет дня, толкование в любви и работе. Новая руна каждый день."
    page(url, "Руна дня на сегодня: гадание на рунах онлайн — MyLineLife", desc, body,
         [article_ld("Руна дня на сегодня: гадание на рунах онлайн бесплатно", desc, url), crumbs_ld(cr), faq_ld(qa)],
         og_type="article", priority="0.9", freq="daily")


def about():
    url = "/o-proekte/"
    cr = [("Главная", "/"), ("О проекте", url)]
    body = f"""{breadcrumbs(cr)}
<article class="prose">
<section class="hub-head">
  <div class="eyebrow">О проекте</div>
  <h1>MyLineLife — гадание по ладони, Таро и руны в Telegram</h1>
  <p class="lead">MyLineLife — развлекательный проект о хиромантии, Таро и рунах. Он состоит из Telegram-бота @mylinelife_bot, канала с ежедневной картой @mylinelife_daily и этого сайта-справочника.</p>
</section>
<h2>Из чего состоит MyLineLife</h2>
<div class="grid g3">
  <div class="card"><h3>Бот</h3><p>Разбор ладони по фото, расклады Таро на свой вопрос и руны. Карта дня и руна дня — бесплатно.</p></div>
  <div class="card"><h3>Канал</h3><p>Каждый день — карта Таро, руна и гороскоп для всех знаков зодиака.</p><p><a href="{CHANNEL}">Подписаться →</a> · <a href="{VK}">Группа ВКонтакте →</a> · <a href="{PINTEREST}">Pinterest →</a></p></div>
  <div class="card"><h3>Справочник</h3><p>Значения всех 78 карт Таро, 24 рун Старшего Футарка и главных линий на ладони.</p><p><a href="/taro/">Перейти →</a></p></div>
</div>
<section class="card" id="metodika">
  <p><a href="/llm-info/">Что умеет бот MyLineLife — кратко →</a></p>
<h2>На чём основаны толкования</h2>
  <p>Значения карт Таро приведены по традиции колоды Райдера — Уэйта, руны — по Старшему Футарку, линии ладони — по классической европейской хиромантии. Все тексты на сайте написаны специально для MyLineLife.</p>
  <p>Мы не пугаем и не обещаем: каждое толкование — это повод посмотреть на ситуацию с новой стороны, а не прогноз будущего.</p>
  <h3>Как мы готовим материалы</h3>
  <ul>
    <li><b>Классическая основа.</b> Таро — по колоде Райдера — Уэйта (1909), руны — по Старшему Футарку, линии руки — по европейской хиромантии. Где традиции расходятся, так и пишем.</li>
    <li><b>Рисунок карты, а не пересказ.</b> Смысл каждой карты объясняем через её изображение: кто на ней, что держит, куда смотрит. Так значение легче понять и запомнить.</li>
    <li><b>Каждая страница отдельно.</b> Значение, перевёрнутое положение, любовь, работа, совет, ответ «да или нет», связи с соседними картами масти и вопросы, которые задают читатели.</li>
    <li><b>Свои схемы.</b> Схемы ладони и варианты линий рисуем сами, чтобы было видно, о какой линии речь.</li>
    <li><b>Ответ сразу.</b> Главное — в первых строках, подробности ниже.</li>
    <li><b>Обновляем.</b> Дополняем страницы новыми разделами, дата последнего обновления указана на каждой.</li>
    <li><b>Без запугивания.</b> Не делаем прогнозов о здоровье, деньгах и судьбе и не обещаем «точных предсказаний».</li>
  </ul>
</section>
<section class="card">
  <h2>Важно знать</h2>
  <p>MyLineLife — развлекательный сервис для людей старше 18 лет. Материалы сайта и бота не являются предсказанием, медицинской, психологической, юридической или финансовой консультацией. В сложных жизненных ситуациях обращайся к профильным специалистам.</p>
</section>
<section class="card">
  <h2>Кто делает проект</h2>
  <p>MyLineLife делает небольшая независимая команда: мы пишем справочник, поддерживаем Telegram-бота и канал и обновляем материалы. Мы не выдаём себя за экспертов и не обещаем предсказаний: наша задача — понятно и аккуратно пересказать классические традиции Таро, рун и хиромантии и сделать их удобными для ежедневного использования.</p>
  <p>Если нашли ошибку, неточность или хотите предложить тему, напишите нам, и мы исправим страницу.</p>
</section>
<section class="card">
  <h2>Контакты</h2>
  <p>Вопросы, предложения и сообщения об ошибках: напишите в Telegram-бот <a href="{bot('site_about_contact')}">@mylinelife_bot</a>, мы отвечаем в течение нескольких дней. Новости и карта дня: <a href="{CHANNEL}">@mylinelife_daily</a>. Обработка данных описана в <a href="/privacy.html">политике конфиденциальности</a>.</p>
</section>
</article>"""
    page(url, "О проекте MyLineLife: гадание по ладони, Таро и руны в Telegram",
         "MyLineLife — развлекательный проект о хиромантии, Таро и рунах: Telegram-бот, канал с картой дня и справочник значений. Контакты и принципы.",
         body, [crumbs_ld(cr), {"@type": "AboutPage", "name": "О проекте MyLineLife", "url": SITE + url, "inLanguage": "ru"},
          {"@type": "Organization", "@id": SITE + "/#organization", "name": "MyLineLife", "url": SITE + "/", "logo": SITE + "/assets/icon-512.png",
           "sameAs": [BOT, CHANNEL, VK, PINTEREST, "https://dzen.ru/id/6ad4d6414cf8164d988038d2", "https://yandex.ru/profile/169402066273"]}],
         og_type="website", priority="0.5", freq="yearly")


def contacts():
    url = "/kontakty/"
    cr = [("Главная", "/"), ("Контакты", url)]
    body = f"""{breadcrumbs(cr)}
<article class="prose">
<section class="hub-head">
  <div class="eyebrow">Контакты</div>
  <h1>Контакты MyLineLife</h1>
  <p class="lead">MyLineLife — независимый проект о хиромантии, Таро и рунах: справочник mylinelife.ru, Telegram-бот @mylinelife_bot и канал @mylinelife_daily. Проект делает Редакция MyLineLife.</p>
</section>
<section class="card">
  <h2>Где нас читать</h2>
  <ul>
    <li>Telegram-канал с картой недели: <a href="{CHANNEL}">@mylinelife_daily</a></li>
    <li>ВКонтакте: <a href="{VK}">vk.ru/mylinelife_daily</a></li>
    <li>Дзен: <a href="https://dzen.ru/id/6ad4d6414cf8164d988038d2">канал MyLineLife</a></li>
    <li>Teletype: <a href="https://teletype.in/@mylinelife">teletype.in/@mylinelife</a></li>
    <li>Одноклассники: <a href="https://ok.ru/group/70000061201664">группа MyLineLife</a></li>
    <li>Pinterest: <a href="{PINTEREST}">mylinelife_bot</a></li>
  </ul>
</section>
<section class="card">
  <h2>О сайте</h2>
  <p>Все тексты и схемы написаны и нарисованы для MyLineLife. На сайте нет рекламы, партнёрских ссылок и платного размещения. Подробнее о том, как мы готовим материалы, — на странице <a href="/o-proekte/">О проекте</a>.</p>
</section>
<section class="card">
  <h2>Как с нами связаться</h2>
  <ul>
    <li><b>Запросы о персональных данных:</b> адрес для обращений указан в <a href="/privacy.html">политике конфиденциальности</a>, срок ответа — 10 рабочих дней.</li>
    <li><b>Вопросы, предложения, ошибки на сайте:</b> напишите в Telegram-бот <a href="{bot('site_contacts')}">@mylinelife_bot</a>, отвечаем в течение нескольких дней.</li>
  </ul>
</section>
</article>"""
    page(url, "Контакты MyLineLife — как связаться с редакцией",
         "Контакты проекта MyLineLife: Telegram-бот @mylinelife_bot для вопросов и предложений, канал, ВКонтакте, Дзен, Teletype и Pinterest.",
         body, [crumbs_ld(cr), {"@type": "ContactPage", "name": "Контакты MyLineLife", "url": SITE + url, "inLanguage": "ru"}],
         og_type="website", priority="0.4", freq="yearly")


def newyear_page():
    """Расклад Таро на Новый год: 3 карты онлайн + схема на 12 месяцев (сезон: декабрь — 19 января)."""
    import data_newyear as N
    url = "/taro/rasklad-na-novyy-god/"
    cards = TAROT + MINOR
    js = json.dumps([{"s": c["slug"], "n": c["name"], "k": ", ".join(c["kw"][:3]), "a": first_sentence(c["advice"]), "r": first_sentence(c["reversed"])} for c in cards], ensure_ascii=False)
    pos = json.dumps(N.POSITIONS, ensure_ascii=False)
    cr = [("Главная", "/"), ("Значения карт Таро", "/taro/"), ("Расклад на Новый год", url)]
    steps = "".join(f'<section class="card"><h3>{E(h)}</h3><p>{E(x)}</p></section>' for h, x in N.TWELVE_STEPS)
    body = f"""{breadcrumbs(cr)}
<article>
<section class="hub-head">
  <div class="eyebrow">Таро онлайн · 2027</div>
  <h1>Расклад Таро на Новый год 2027</h1>
  <p class="lead">{E(N.LEAD)}</p>
  <div class="daily" id="ny"><button class="btn btn-gold" id="ny-btn" type="button">🎄 Разложить 3 карты</button><div id="ny-out" aria-live="polite"></div></div>
</section>
<section class="prose card"><h2>Онлайн-расклад на 3 карты</h2><p>{E(N.THREE_HOWTO)}</p></section>
{cta("Развёрнутый расклад на 2027 год", "В боте MyLineLife можно разложить карты на свой вопрос о новом годе и вернуться к раскладу позже.", "seo_taro_newyear", "🎴 Открыть бота")}
<section class="prose card"><h2>Расклад на 12 месяцев: как разложить и читать</h2><p>Большой вариант удобнее делать живой колодой. Понадобится 13 карт и полчаса тишины.</p></section>
<div class="entry-grid">{steps}</div>
<section class="prose card"><h2>Аркан 2027 года — Справедливость</h2><p>{E(N.ARKAN)} <a href="/taro/spravedlivost/">Значение карты Справедливость</a> · <a href="/taro/arkan-po-date-rozhdeniya/">рассчитать личный аркан</a>.</p></section>
<section class="prose card"><h2>Когда делать расклад</h2><p>{E(N.WHEN)} Народные гадания этих дней собраны на странице <a href="/gadaniya-na-svyatki/">гадания на Святки и Новый год</a>.</p></section>
<section class="prose card"><h2>Если нужен ответ на конкретный вопрос</h2><p>Для вопроса «да или нет» подойдёт <a href="/taro/da-ili-net/">одна карта</a>, для настроя на день — <a href="/taro/karta-dnya/">карта дня</a>. Значения всех 78 карт — в <a href="/taro/">справочнике Таро</a>.</p></section>
{faq_html(N.FAQ)}
<p class="muted">Расклад — повод подумать о планах. Решения о здоровье и деньгах принимай вместе со специалистами.</p>
</article>
<script>
(function(){{var C={js},P={pos};var b=document.getElementById('ny-btn'),o=document.getElementById('ny-out');if(!b)return;
b.addEventListener('click',function(){{var d=C.slice(),h='';for(var i=0;i<3;i++){{var c=d.splice(Math.floor(Math.random()*d.length),1)[0],rv=Math.random()<0.25;
h+='<div class="daily-in"><div class="eyebrow">'+P[i]+'</div><h3><a href="/taro/'+c.s+'/">'+c.n+(rv?' (перевёрнутая)':'')+'</a></h3><p class="muted">'+c.k+'</p><p>'+(rv?c.r:c.a)+'</p></div>';}}
o.innerHTML=h;b.textContent='🎄 Разложить заново';}});
}})();
</script>"""
    title = "Расклад Таро на Новый год 2027 онлайн: 3 карты и 12 месяцев"
    desc = "Расклад Таро на 2027 год онлайн бесплатно: вытяните 3 карты на тему года или разложите 12 по месяцам. Позиции, трактовки, аркан года Справедливость."
    page(url, title, desc, body, [article_ld("Расклад Таро на Новый год 2027", desc, url), crumbs_ld(cr), faq_ld(N.FAQ)],
         og_type="article", priority="0.9", freq="weekly")


def svyatki_page():
    """Сезонная страница к Святкам и Новому году (спрос в Яндексе: середина декабря — 19 января)."""
    import data_svyatki as S
    url = "/gadaniya-na-svyatki/"
    cr = [("Главная", "/"), ("Таро", "/taro/"), ("Гадания на Святки", url)]
    grid = lambda xs: '<div class="entry-grid">' + "".join(f'<section class="card"><h3>{E(h)}</h3><p>{E(x)}</p></section>' for h, x in xs) + "</div>"
    src = "".join(f'<li>{E(t)} <a href="{u}" rel="noopener" target="_blank">источник</a></li>' for t, u in S.SOURCES)
    body = f"""{breadcrumbs(cr)}
<article>
<section class="hub-head">
  <div class="eyebrow">Святки · Новый год</div>
  <h1>Гадания на Святки и Новый год</h1>
  <p class="lead">{E(S.LEAD)}</p>
</section>
{summary_table("Когда гадать: даты Святок 2027", ["Дата", "Что за день", "Чем известен"], S.DATES)}
<section class="prose card"><h2>Гадания на старый Новый год: ночь с 13 на 14 января</h2>{"".join(f"<p>{E(x)}</p>" for x in S.OLD_NEW_YEAR)}</section>
{grid(S.FOLK_OLD_NEW_YEAR)}
<section class="prose card"><h2>Гадания на Рождество: вечер 6 января</h2><p>{E(S.CHRISTMAS)}</p></section>
<section class="prose card"><h2>Гадания на суженого</h2><p>{E(S.LOVE_INTRO)}</p></section>
{grid(S.FOLK_LOVE)}
<section class="prose card"><h2>Гадания на судьбу и погоду</h2><p>{E(S.FATE_INTRO)}</p></section>
{grid(S.FOLK_FATE)}
<section class="prose card"><h2>Таро и руны как современное гадание</h2><p>Вместо воска и башмака сегодня часто раскладывают карты. Пошаговый <a href="/taro/rasklad-na-novyy-god/">расклад Таро на 2027 год онлайн</a> — на 3 карты и на 12 месяцев — вынесен на отдельную страницу.</p></section>
<section class="prose card"><h2>Аркан 2027 года</h2><p>{S.ARKAN_YEAR}</p></section>
<section class="prose card"><h2>Руна на новый год</h2><p>{S.RUNE_YEAR}</p></section>
<section class="prose card"><h2>Новогодние традиции и гадания</h2><p>{S.NEW_YEAR}</p></section>
<section class="prose card"><h2>Как относится к гаданиям церковь</h2><p>{E(S.CHURCH)}</p></section>
{cta("Расклад Таро в боте MyLineLife", "Вытяни карты на новый год в Telegram-боте: Таро, руны и разбор по дате рождения.", "seo_taro_svyatki")}
{faq_html(S.FAQ)}
<section class="prose card"><h2>Источники</h2><ol>{src}</ol></section>
</article>"""
    title = "Гадания на Святки и Новый год 2027: даты, способы, Таро"
    desc = "Гадания на Святки 2027: даты, Рождество и старый Новый год, гадания на суженого, на воске, башмак за ворота, расклад Таро, аркан и руна года."
    page(url, title, desc, body, [crumbs_ld(cr), article_ld(title, desc, url), faq_ld(S.FAQ)], priority="0.8", freq="weekly")


WIDGET_SRC = SITE + "/widget/karta-dnya.html"


def widget_files():
    """Виджет «Карта дня» для чужих сайтов: отдельный лёгкий HTML без счётчика и без индексации.
    Карта выбирается той же формулой, что на /taro/karta-dnya/, поэтому она одна для всех в течение суток."""
    data = [{"s": c["slug"], "n": c["name"], "k": c["kw"][:3], "a": c["advice"]} for c in TAROT + MINOR]
    utm = "?utm_source=widget&utm_medium=karta_dnya"
    html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, follow"><title>Карта дня Таро — виджет MyLineLife</title>
<style>
*{{box-sizing:border-box}}html,body{{margin:0;background:transparent;font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
.w{{max-width:420px;margin:0 auto;padding:16px 18px;border-radius:14px;background:linear-gradient(160deg,#241a3f,#15102a);color:#efe9ff;border:1px solid #3a2f63}}
.e{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#e7c46b;margin:0 0 6px}}
h2{{margin:0 0 6px;font:600 21px/1.2 Georgia,serif}}h2 a{{color:#fff;text-decoration:none}}
.k{{color:#c9bfe6;font-size:13px;margin:0 0 8px}}p{{margin:0 0 10px}}
.f{{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:#c9bfe6}}.f a{{color:#e7c46b}}
</style></head><body>
<div class="w" id="w"><p class="e">Карта дня Таро</p><h2>Загрузка…</h2></div>
<script>
(function(){{var C={json.dumps(data, ensure_ascii=False)};var d=new Date();
var seed=d.getFullYear()*1000+(d.getMonth()+1)*40+d.getDate();var c=C[(seed*7919)%C.length];
var u='{SITE}/taro/'+c.s+'/{utm}';
document.getElementById('w').innerHTML='<p class="e">Карта дня · '+d.toLocaleDateString('ru-RU',{{day:'numeric',month:'long'}})+'</p>'+
'<h2><a href="'+u+'" target="_blank" rel="noopener">'+c.n+'</a></h2><p class="k">'+c.k.join(' · ')+'</p><p>'+c.a+'</p>'+
'<div class="f"><a href="'+u+'" target="_blank" rel="noopener">Полное значение →</a><a href="{SITE}/taro/karta-dnya/{utm}" target="_blank" rel="noopener">MyLineLife</a></div>';
}})();
</script></body></html>"""
    os.makedirs(os.path.join(ROOT, "widget"), exist_ok=True)
    open(os.path.join(ROOT, "widget", "karta-dnya.html"), "w", encoding="utf8").write(html)


def widget_page():
    """Страница с бесплатным виджетом и кодом вставки."""
    url = "/vidzhet-karta-dnya/"
    cr = [("Главная", "/"), ("Карта дня", "/taro/karta-dnya/"), ("Виджет для сайта", url)]
    code = (f'<iframe src="{WIDGET_SRC}" width="100%" height="230" style="border:0;max-width:420px" '
            f'loading="lazy" title="Карта дня Таро"></iframe>\n'
            f'<p style="max-width:420px;font-size:13px">Карта дня Таро от <a href="{SITE}/taro/karta-dnya/" rel="nofollow">MyLineLife</a></p>')
    qa = [("Виджет бесплатный?", "Да, полностью бесплатный и без регистрации. Мы просим только оставить под ним подпись со ссылкой на MyLineLife."),
          ("Карта меняется сама?", "Да, каждый день в полночь по времени посетителя. В течение суток все видят одну и ту же карту — ту же, что на странице «Карта дня»."),
          ("Виджет собирает данные посетителей моего сайта?", "Нет. В виджете нет счётчиков, рекламы и cookie, он только показывает карту и ссылки на её значение."),
          ("Можно поменять размер?", "Да. Ширина подстраивается под блок, в котором стоит виджет (до 420 пикселей). Высоту можно менять параметром height, обычно хватает 250–300."),
          ("Куда можно вставить виджет?", "На любой сайт или блог, где можно добавить HTML-код с iframe: самописный сайт, WordPress, Tilda, конструкторы сайтов и личные страницы.")]
    body = f"""{breadcrumbs(cr)}
<article>
<section class="hub-head">
  <div class="eyebrow">Бесплатно · для сайтов и блогов</div>
  <h1>Виджет «Карта дня Таро» для сайта</h1>
  <p class="lead">Бесплатный виджет с картой дня Таро для вашего сайта или блога. Каждый день он сам показывает новую карту из 78: название, ключевые слова и совет дня, а по клику открывает полное значение карты.</p>
</section>
<section class="card prose"><h2>Как выглядит виджет</h2>
<iframe src="/widget/karta-dnya.html" width="100%" height="230" style="border:0;max-width:420px" loading="lazy" title="Карта дня Таро"></iframe>
<p>Карта одна для всех в течение суток и совпадает с картой на странице <a href="/taro/karta-dnya/">«Карта дня Таро»</a>. Значения всех карт описаны в <a href="/taro/">справочнике Таро</a>.</p></section>
<section class="card prose"><h2>Код для вставки</h2>
<p>Скопируйте код и вставьте его в HTML вашей страницы там, где должен быть виджет:</p>
<pre id="wcode" style="margin:14px 0 0;white-space:pre-wrap;word-break:break-all;font-size:13px;background:rgba(0,0,0,.25);padding:12px;border-radius:10px"><code>{E(code)}</code></pre>
<p style="margin:18px 0"><button class="btn" type="button" id="wcopy">Скопировать код</button></p>
<script>document.getElementById('wcopy').addEventListener('click',function(){{var b=this,c=document.getElementById('wcode');function ok(){{b.textContent='Скопировано ✓'}}
function alt(){{var s=getSelection(),r=document.createRange(),d=false;r.selectNodeContents(c);s.removeAllRanges();s.addRange(r);try{{d=document.execCommand('copy')}}catch(e){{}}if(d){{s.removeAllRanges();ok()}}else b.textContent='Код выделен, скопируйте его'}}
if(navigator.clipboard)navigator.clipboard.writeText(c.innerText).then(ok,alt);else alt()}});</script>
<p>Подпись со ссылкой на MyLineLife — единственное условие. Спасибо, что оставляете её: так мы можем делать виджет бесплатным.</p></section>
<section class="card prose"><h2>Как установить</h2>
<p><b>Обычный сайт.</b> Вставьте код в HTML-шаблон страницы, например в боковую колонку или под статьёй.</p>
<p><b>WordPress.</b> Добавьте на страницу или в виджеты блок «Произвольный HTML» и вставьте в него код.</p>
<p><b>Tilda.</b> Добавьте блок «HTML-код» (раздел «Другое») и вставьте код в его содержимое.</p>
<p><b>Другие конструкторы.</b> Ищите блок «HTML», «Embed» или «Вставка кода». Если конструктор не разрешает iframe, виджет на нём не заработает.</p></section>
{faq_html(qa)}
</article>"""
    title = "Виджет «Карта дня Таро» для сайта — бесплатно, MyLineLife"
    desc = "Бесплатный виджет «Карта дня Таро» для сайта или блога: новая карта каждый день, совет дня и ссылка на значение. Код вставки и инструкция для WordPress и Tilda."
    page(url, title, desc, body, [crumbs_ld(cr), article_ld(title, desc, url), faq_ld(qa)], priority="0.5", freq="monthly")


def sitemap():
    xs = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, pr, fr in pages:
        xs.append(f"  <url><loc>{SITE}{u}</loc><lastmod>{mod_iso(u)}</lastmod><changefreq>{fr}</changefreq><priority>{pr}</priority></url>")
    xs.append("</urlset>")
    write("/sitemap.xml", "\n".join(xs) + "\n")
    write("/CNAME", SITE.replace("https://", "") + "\n")
    write("/robots.txt", f"User-agent: *\nAllow: /\nDisallow: /404.html\n\nSitemap: {SITE}/sitemap.xml\n")


if __name__ == "__main__":
    home(); tarot_pages(); yesno_page(); arkan_page(); compat_page(); sudba_page(); matrica_page(); spread_page(); rune_pages(); day_pages(); palm_pages(); sign_pages(); notfound(); privacy(); about(); contacts(); svyatki_page(); newyear_page(); widget_files(); widget_page(); llm_info_page(); sitemap()
    print(len(pages), "pages")
