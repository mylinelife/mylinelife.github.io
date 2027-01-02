#!/usr/bin/env python3
"""Проверка собранного сайта: python3 _src/check_site.py (из корня репозитория).
Падает с кодом 1, если есть проблема: битые внутренние ссылки, невалидный JSON-LD,
не 1 H1, повтор заголовков H2, мало текста на целевых страницах, неверный lastmod."""
import glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE = "https://mylinelife.ru"
# минимум слов на страницах, которые углубляем (путь -> порог)
MIN_WORDS = {
    **{f"runy/{s}": 850 for s in ("turisaz", "yera", "otala")},
    **{f"taro/{s}": 800 for s in ("troyka-zhezlov", "dvoyka-zhezlov", "desyatka-mechey", "desyatka-zhezlov")},
    "runy/runa-dnya": 700, "taro/karta-dnya": 700, "hiromantiya": 750,
    # пачка 11.11.2026
    **{f"taro/{s}": 850 for s in ("ierofant", "smert", "umerennost", "imperator", "sila")},
    **{f"runy/{s}": 850 for s in ("mannaz", "hagalaz", "dagaz", "nautiz")},
    "hiromantiya/liniya-braka": 750,
    "sovmestimost-po-date-rozhdeniya": 1000,
    # аудит 14.11.2026: ключевые страницы хиромантии и хабы мастей
    "hiromantiya/liniya-golovy": 800, "hiromantiya/liniya-sudby": 800,
    **{f"taro/{x}": 700 for x in ("zhezly", "kubki", "mechi", "pentakli")},
    # 15.11.2026: самые тонкие карты Пентаклей (были ~350 слов)
    **{f"taro/{s}-pentakley": 750 for s in ("troyka", "semerka", "vosmerka", "devyatka", "desyatka", "pazh", "korol")},
    # 17.11.2026: остальные карты Пентаклей
    **{f"taro/{s}-pentakley": 750 for s in ("tuz", "dvoyka", "chetverka", "pyaterka", "shesterka", "rycar", "koroleva")},
    # 20.11.2026: самые тонкие карты Мечей
    **{f"taro/{s}-mechey": 750 for s in ("pazh", "koroleva", "korol", "devyatka", "semerka", "troyka", "chetverka")},
    # 23.11.2026: самые тонкие карты Кубков
    **{f"taro/{s}-kubkov": 750 for s in ("koroleva", "rycar", "devyatka", "pazh", "korol", "semerka", "desyatka")},
    # 30.11.2026: самые тонкие карты Жезлов
    **{f"taro/{s}-zhezlov": 750 for s in ("korol", "shesterka", "rycar", "vosmerka", "koroleva", "pazh", "chetverka")},
    # 3.12.2026: оставшиеся карты Кубков
    **{f"taro/{s}-kubkov": 750 for s in ("tuz", "dvoyka", "troyka", "chetverka", "pyaterka", "shesterka", "vosmerka")},
    # 7.12.2026: оставшиеся карты Мечей (кроме страниц, что сейчас в индексе Google)
    **{f"taro/{s}-mechey": 750 for s in ("tuz", "dvoyka", "pyaterka", "shesterka", "vosmerka", "rycar")},
    # 9.12.2026: последние тонкие карты Жезлов (кроме страниц, что сейчас в индексе Google)
    **{f"taro/{s}-zhezlov": 750 for s in ("tuz", "pyaterka")},
    # 11.12.2026: калькулятор «Число судьбы» (новая страница, уникальный инструмент)
    "chislo-sudby-po-date-rozhdeniya": 1200,
    # 21.12.2026: калькулятор «Матрица судьбы»
    "matrica-sudby": 1600,
    # 22.12.2026: инструмент «Расклад Таро на 3 карты онлайн»
    "taro/rasklad-na-3-karty": 1300,
    # 24.11.2026: сезонная страница к Святкам и Новому году
    "gadaniya-na-svyatki": 1000,
    # 28.11.2026: страница бесплатного виджета «Карта дня»
    "vidzhet-karta-dnya": 400,
}
# страницы, правленные после 24.10: lastmod в sitemap должен быть новее общего
MODIFIED_AFTER_BASE = list(MIN_WORDS) + ["hiromantiya/liniya-serdca", "hiromantiya/liniya-zhizni", "runy/odin"]
# страницы с новым содержанием 22.12.2026: дата в sitemap должна совпадать
MODIFIED_2212 = [f"taro/{s}" for s in ("solnce", "zvezda", "mir", "sud", "otshelnik", "dyavol", "rycar-pentakley", "mag", "smert", "kubki")] + ["hiromantiya"]


sys.path.insert(0, os.path.dirname(__file__))
from bot_links import check_start  # noqa: E402


# страницы, созданные позже запуска сайта: datePublished в разметке должен совпадать с реальной датой
PUBLISHED_AFTER_LAUNCH = {"gadaniya-na-svyatki": "2026-11-24", "taro/rasklad-na-3-karty": "2026-12-22",
                          "matrica-sudby": "2026-12-20", "chislo-sudby-po-date-rozhdeniya": "2026-12-11"}

# формулировки реальных запросов из Search Console, на которые страница должна отвечать прямо
REQUIRED_PHRASES = {
    "hiromantiya/razdvoennaya-liniya-serdca": ["на правой руке", "на левой руке", "двойная линия сердца"],
    "taro/troyka-zhezlov": ["Тройка Посохов"],
    "runy/otala": ["Отила"],
    # запросы GSC на 10–30 месте (7.12.2026)
    "hiromantiya/liniya-braka": ["количество браков", "на какой руке"],
    # 20.12.2026 реворк рун: уникальные факты вместо шаблона
    "runy/algiz": ["англосаксонской рунической поэме", "ᛦ", "Гримм", "22 декабря 2026"],
    "runy/eyvaz": ["Eoh", "ᛖ", "*īhaz", "22 декабря 2026"],
    # 22.12.2026: факты, проверенные по источникам (поэмы, надписи, Цезарь)
    "runy/fehu": ["Гуммарп", "ссорит родню", "22 декабря 2026"],
    "runy/uruz": ["Цезарь", "шлак", "морось", "22 декабря 2026"],
    "runy/ansuz": ["Линдхольм", "устье", "ᚩ", "22 декабря 2026"],
    # код вставки виджета: iframe с нашего сайта и видимая ссылка-подпись
    "vidzhet-karta-dnya": ["https://mylinelife.ru/widget/karta-dnya.html", "https://mylinelife.ru/taro/karta-dnya/"],
}

# description под реальный запрос из топ-10 GSC (7.12.2026): без шаблонного хвоста
DESC_MUST = {
    "runy/algiz": "защит", "runy/eyvaz": "Эйваз", "runy/mannaz": "Манназ",
    "hiromantiya/liniya-braka": "на какой руке",
}
DESC_TEMPLATE_TAIL = "любовь, работа и совет руны"

# страницы хиромантии, где у каждого варианта линии своя схема ладони
VARIANT_SVG = {"hiromantiya/liniya-serdca": 6, "hiromantiya/liniya-zhizni": 6}

# инструменты, на которые должна вести каждая страница (подвал) и контент главной
# 9.12.2026: перелинковка с хабов на страницы, которые ищут в Google и Яндексе
OFTEN = {
    "taro": ["/taro/ierofant/", "/taro/umerennost/", "/taro/smert/", "/taro/shut/", "/taro/koleso-fortuny/"],
    "runy": ["/runy/algiz/", "/runy/eyvaz/", "/runy/mannaz/", "/runy/fehu/", "/runy/uruz/", "/runy/ansuz/"],
    "hiromantiya": ["/hiromantiya/razdvoennaya-liniya-serdca/", "/hiromantiya/linii-golovy-i-zhizni-nachinayutsya-vmeste/", "/hiromantiya/liniya-braka/"],
}
# новая страница должна получать ссылки с близких по теме страниц (главную из индекса не трогаем)
LINKED_FROM = {"/chislo-sudby-po-date-rozhdeniya/": ["sovmestimost-po-date-rozhdeniya", "taro/arkan-po-date-rozhdeniya", "taro", "llm-info"],
               "/matrica-sudby/": ["chislo-sudby-po-date-rozhdeniya", "taro/arkan-po-date-rozhdeniya", "taro", "llm-info"],
               "/taro/rasklad-na-3-karty/": ["taro", "taro/karta-dnya", "llm-info"]}
BANNED = {
    "runy/algiz": ["защищён(а)", "в северных поверьях"], "runy/dagaz": ["второй эттир"], "runy/hagalaz": ["второй эттир"],
    "runy/yera": ["я посеял", "я о нём забыл"], "runy/turisaz": ["что собирался сказать"],
    "runy/pert": ["скоро проявятся"], "runy/inguz": ["скоро будет освобождена"],
}
YANDEX_BUSINESS = "https://yandex.ru/profile/169402066273"
TOOLS = ["/taro/karta-dnya/", "/runy/runa-dnya/", "/taro/da-ili-net/", "/taro/arkan-po-date-rozhdeniya/", "/sovmestimost-po-date-rozhdeniya/"]


def path_points(d, steps=12):
    """Точки SVG-пути из команд M/L/C (абсолютные координаты), кривые Безье разбиты на отрезки."""
    nums = lambda t: [float(x) for x in re.findall(r"-?[\d.]+", t)]
    pts, cur = [], (0.0, 0.0)
    for cmd, args in re.findall(r"([MLC])([^MLC]*)", d):
        a = nums(args)
        if cmd in "ML":
            for i in range(0, len(a), 2):
                cur = (a[i], a[i + 1]); pts.append(cur)
        else:
            for i in range(0, len(a), 6):
                p0, p1, p2, p3 = cur, (a[i], a[i + 1]), (a[i + 2], a[i + 3]), (a[i + 4], a[i + 5])
                for k in range(1, steps + 1):
                    t = k / steps; u = 1 - t
                    pts.append(tuple(u**3 * p0[j] + 3 * u * u * t * p1[j] + 3 * u * t * t * p2[j] + t**3 * p3[j] for j in (0, 1)))
                cur = p3
    return pts


def inside(pt, poly):
    x, y, res = pt[0], pt[1], False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            res = not res
    return res


def near_edge(pt, poly, tol=1.5):
    """Точка на контуре с допуском: линии вроде линии сердца по задумке доходят до края ладони."""
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((pt[0] - x1) * dx + (pt[1] - y1) * dy) / (dx * dx + dy * dy or 1)))
        if (pt[0] - x1 - t * dx) ** 2 + (pt[1] - y1 - t * dy) ** 2 <= tol * tol:
            return True
    return False


def palm_lines_outside(h):
    """Линии на схемах ладони, которые выходят за контур руки (первый path в группе — контур)."""
    bad = []
    for svg in re.findall(r'<svg class="(?:palm-svg|variant-svg)[^"]*".*?</svg>', h, re.S):
        ds = re.findall(r'<path d="([^"]+)"', svg)
        if len(ds) < 2:
            continue
        hand = path_points(ds[0])
        bad += [d[:30] for d in ds[1:] if not all(inside(pt, hand) or near_edge(pt, hand) for pt in path_points(d))]
    return bad


BOT_HREF = re.compile(r'href=\\?["\']https://t\.me/mylinelife_bot')
MIN_WORDS_BEFORE_BOT = 100  # видимый текст основного блока до первой ссылки на бота


def bot_links_problems(name, h):
    """Требования Pinterest: страница не воронка в мессенджер. Одна ссылка на бота, перед ней содержательный текст,
    никаких редиректов в HTML."""
    errs = []
    n = len(BOT_HREF.findall(h))
    if n > 1:
        errs.append(f"{name}: ссылок на бота {n}, допустима одна")
    m = BOT_HREF.search(h)
    if m:
        main_start = h.find("<main")
        before = h[main_start:m.start()] if 0 <= main_start < m.start() else ""
        words = len(text_of(before).split())
        if words < MIN_WORDS_BEFORE_BOT:
            errs.append(f"{name}: перед кнопкой бота {words} слов текста (нужно от {MIN_WORDS_BEFORE_BOT})")
    if re.search(r'http-equiv=["\']refresh|location\.(replace|assign)\(|location\.href\s*=|window\.location\s*=', h, re.I):
        errs.append(f"{name}: в HTML есть редирект (meta refresh или JS)")
    return errs


# страницы, которые Google держит в индексе (22.12.2026): их HTML не меняем и в REWORKED не включаем
GOOGLE_INDEX = ["/"] + [f"/taro/{s}/" for s in (
    "spravedlivost", "da-ili-net", "zhezly", "korol-mechey", "semerka-zhezlov", "dvoyka-zhezlov", "chetverka-kubkov",
    "devyatka-zhezlov", "vlyublennye", "verhovnaya-zhrica", "luna", "shesterka-pentakley", "semerka-pentakley",
    "tuz-kubkov", "devyatka-kubkov", "semerka-mechey", "bashnya")] + [f"/runy/{s}/" for s in ("nautiz", "kenaz", "isa", "berkana", "teyvaz")]
# заведомо неверные формулировки из аудита 21.12.2026
WRONG = {"taro/rycar-pentakley": "который не скачет", "taro/mag": "держит в руках все четыре стихии",
         "taro/smert": 'Со <a href="/taro/imperatrica/">', "taro/kubki": "в расчёте на эмоции"}
# партия 2 реворка (22.12.2026): FAQ без дословных повторов текста страницы
REWORK_BATCH2 = [f"/taro/{s}/" for s in ("imperatrica", "kolesnica", "koleso-fortuny", "poveshennyy", "mag", "shut")]
OLD_DISCLAIMERS = ("Ответ зависит от вопроса и соседних карт", "Значение карты в конкретном раскладе зависит",
                   "Толкования составлены редакцией", "Толкование дано по традиции")


def sentences(t):
    """Предложения от 5 слов без разметки, регистра и знаков: для поиска дословных повторов."""
    out = set()
    for block in re.split(r"</(?:p|h\d|li|summary|a|span)>", re.sub(r"<script.*?</script>", " ", t, flags=re.S)):
        for x in re.split(r"[.!?…]+", re.sub(r"<[^>]+>", "", block)):
            w = re.findall(r"[а-яёa-z0-9]+", x.lower())
            if len(w) >= 5:
                out.add(" ".join(w))
    return out


def rework_parts(h):
    """Свой текст страницы: статья без служебной строки, FAQ, блок связанных карт."""
    art = (re.search(r'<article class="entry">(.*?)</article>', h, re.S) or [0, ""])[1]
    art = re.sub(r'<p class="meta">.*?</p>', "", art, flags=re.S)
    faq = (re.search(r'<section class="faq">(.*?)</section>', h, re.S) or [0, ""])[1]
    rel = (re.search(r'<section[^>]*data-related[^>]*>(.*?)</section>', h, re.S) or [0, ""])[1]
    return art, faq, rel


def rework_problems(all_html):
    """Требования к переработанным страницам (build.REWORKED): нет повторов внутри страницы и между страницами."""
    from build import REWORKED, faq_html, faq_ld
    errs = []
    if faq_html([]) or faq_ld([]):
        errs.append("пустой FAQ выводит блок или разметку")
    errs += [f"{u}: страница из индекса Google попала в REWORKED" for u in REWORKED if u in GOOGLE_INDEX]
    for url in REWORK_BATCH2:
        art, faq, _ = rework_parts(all_html[url])
        if sentences(faq) & sentences(art):
            errs.append(f"{url}: FAQ дословно повторяет текст страницы")
    said = {u: sentences(" ".join(rework_parts(h))) for u, h in all_html.items()}
    heads = {}
    for url in REWORKED:
        h = all_html[url]
        art, faq, rel = rework_parts(h)
        errs += [f"{url}: FAQ повторяет текст выше: «{x}»" for x in sentences(faq) & sentences(art)]
        if bool(faq) != ('"FAQPage"' in h):
            errs.append(f"{url}: блок FAQ и разметка FAQPage не совпадают")
        errs += [f"{url}: старый дисклеймер «{d}»" for d in OLD_DISCLAIMERS if d in h]
        main = re.sub(r"<script.*?</script>", " ", (re.search(r"<main[^>]*>(.*?)</main>", h, re.S) or [0, ""])[1], flags=re.S)
        if main.count("развлекательн") != 1:
            errs.append(f"{url}: оговорка о развлекательном характере должна быть ровно одна")
        items = re.findall(r"<li>(.*?)</li>", rel, re.S)
        if not 4 <= len(items) <= 6:
            errs.append(f"{url}: связанных страниц {len(items)}, нужно 4-6")
        errs += [f"{url}: связь без пояснения «{text_of(x)}»" for x in items if len(text_of(x).split()) < 6]
        errs += [f"{url}: предложение есть и на {o}: «{x}»" for o in said if o != url for x in said[url] & said[o]]
        vy = re.findall(r"(?i)\b(?:вы|вас|вам|вами|ваш\w*)\b", text_of(art + faq + rel))
        if vy:
            errs.append(f"{url}: обращение на «вы»: {vy}")
        name = re.search(r'"nm">(.*?)<', h)
        heads[url] = [re.sub(re.escape(name[1]) if name else "$^", "X", x) for x in re.findall(r"<h2>(.*?)</h2>", art)]
    for i, a in enumerate(REWORKED):
        for b in REWORKED[i + 1:]:
            same = set(heads[a]) & set(heads[b])
            if len(same) > 5 or heads[a] == heads[b]:
                errs.append(f"{a} и {b}: одинаковая сетка разделов {sorted(same)}")
    return errs


# «Расклад на 3 карты»: обороты, снятые редактором, и слова, которые указывают пол читателя или партнёра
SPREAD_BANNED = re.compile(r"\b(?:он|его|ему|ним|нём)\b|приговор|Важно понимать|сердце расклада|золотая середина|\bпартнёр|\bне [^.!?—]{1,60}, а (?!не\b)", re.I)


def spread_text_problems(name, h):
    """Правки редактора, вероятности старших арканов, пример по трём схемам, разведение с новогодней страницей."""
    from math import comb
    errs = []
    head_h2 = lambda x: {re.sub(r"<[^>]+>", "", t).strip().lower() for t in re.findall(r"<(?:h[123]|summary)[^>]*>(.*?)</(?:h[123]|summary)>", x, re.S)}
    mainh = re.search(r"<main[^>]*>(.*?)</main>", h, re.S).group(1)
    txt = re.sub(r"\s+", " ", text_of(mainh))
    errs += [f"{name}: снятый редактором оборот «{m.group(0)}»" for m in SPREAD_BANNED.finditer(txt)]
    labels = json.loads(re.search(r"var P=(\{.*?\})", h).group(1))
    if any(v[2] != "Вероятное продолжение" for v in labels.values()):
        errs.append(f"{name}: третья позиция должна называться «Вероятное продолжение»")
    for c in json.loads(re.search(r"var TC=(\[.*?\]);", h, re.S).group(1)):
        for t in c[2:]:
            if len(re.findall(r"[.!?…](?=\s|$)", t)) != 2:
                errs.append(f"{name}: {c[0]}: в толковании не две фразы: «{t}»")
    total, none = comb(78, 3), comb(56, 3)
    one = 22 * comb(56, 2)
    for what, k in (("хотя бы один", total - none), ("два или три", total - none - one)):
        if not re.search(rf"{what}[^%]*?{round(100 * k / total)} ?%", txt, re.I):
            errs.append(f"{name}: нет вероятности «{what}» старших арканов ≈ {round(100 * k / total)}%")
    ex = (re.search(r'<section[^>]*id="primer"[^>]*>(.*?)</section>', h, re.S) or [0, ""])[1]
    if len(re.findall(r"<h3", ex)) != 3 or len(set(re.findall(r'href="/taro/([^"/]+)/"', ex))) != 3:
        errs.append(f"{name}: нет примера «три карты по трём схемам» (section id=primer)")
    ny = open(os.path.join(ROOT, "taro", "rasklad-na-novyy-god", "index.html"), encoding="utf8").read()
    if 'href="/taro/rasklad-na-novyy-god/"' not in mainh:
        errs.append(f"{name}: нет ссылки на новогодний расклад")
    same = (head_h2(mainh) & head_h2(re.search(r"<main[^>]*>(.*?)</main>", ny, re.S).group(1))) - {"частые вопросы"}
    if same:
        errs.append(f"{name}: заголовки совпадают с новогодней страницей: {same}")
    if any(re.search("нов(ый|ого) год", x) for x in head_h2(mainh)):
        errs.append(f"{name}: заголовок под запрос новогодней страницы")
    return errs


def run_js(prog):
    import subprocess
    return subprocess.run(["node"], input=prog, capture_output=True, text=True, encoding="utf-8").stdout.split()


def spread_problems(name, h):
    """Расклад на 3 карты: чистая функция spread(rnd) на данных TC (78 карт) даёт 3 разные карты с живыми slug."""
    import subprocess
    data = re.search(r"var TC=(\[.*?\]);", h, re.S)
    fn = re.search(r"function spread\(rnd\)\{.*?\n\}", h, re.S)
    if not data or not fn:
        return [f"{name}: нет данных TC или функции spread(rnd)"]
    errs = []
    if "reachGoal','spread_calc'" not in h:
        errs.append(f"{name}: нет цели Метрики spread_calc")
    tc = json.loads(data.group(1))
    if len(tc) != 78 or len({c[0] for c in tc}) != 78:
        errs.append(f"{name}: в TC {len(tc)} карт, нужно 78 разных")
    errs += [f"{name}: карта {c[0]} без страницы" for c in tc if not exists(f"/taro/{c[0]}/")]
    rnds = ["function(){return 0}", "function(){return 0.9999}", "Math.random"] + ["Math.random"] * 200
    prog = data.group(0) + fn.group(0) + "".join(f";console.log(JSON.stringify(spread({r})))" for r in rnds)
    out = run_js(prog)
    if len(out) != len(rnds):
        return errs + [f"{name}: spread(rnd) не отработал ({len(out)} из {len(rnds)})"]
    slugs, revs = {c[0] for c in tc}, set()
    for o in map(json.loads, out):
        if len(o) != 3 or len({x["s"] for x in o}) != 3 or any(x["s"] not in slugs for x in o):
            errs.append(f"{name}: spread дал не 3 разные карты: {o}")
            break
        revs |= {x["r"] for x in o}
    if revs != {True, False}:
        errs.append(f"{name}: нет и прямых, и перевёрнутых карт ({revs})")
    return errs


def text_of(h):
    h = re.sub(r"<script.*?</script>|<style.*?</style>", " ", h, flags=re.S)
    return re.sub(r"<[^>]+>", " ", h)


def pages():
    for p in glob.glob(os.path.join(ROOT, "**", "index.html"), recursive=True):
        if "/_src/" in p or "/assets/" in p:
            continue
        yield os.path.relpath(os.path.dirname(p), ROOT).replace("\\", "/").replace(".", "") or "", p


def exists(path):
    path = path.split("#")[0].split("?")[0]
    if path.startswith(SITE):
        path = path[len(SITE):]
    if not path.startswith("/"):
        return True
    fs = os.path.join(ROOT, path.lstrip("/"))
    return os.path.isfile(fs) or os.path.isfile(os.path.join(fs, "index.html"))


def main():
    errs, titles, desc_tails, all_html = [], {}, {}, {}
    for rel, p in pages():
        h = open(p, encoding="utf8").read()
        name = rel or "/"
        all_html[f"/{rel}/" if rel else "/"] = h
        if rel in WRONG and WRONG[rel] in h:
            errs.append(f"{name}: ошибка в тексте «{WRONG[rel]}»")
        if rel == "hiromantiya" and re.search(r'class="card tile"[^>]*>(?:(?!</a>).)*…</p></a>', h, re.S):
            errs.append(f"{name}: текст плитки обрывается многоточием")
        if len(re.findall(r"<h1[ >]", h)) != 1:
            errs.append(f"{name}: H1 не один")
        t = re.search(r"<title>(.*?)</title>", h, re.S)
        if not t or t.group(1) in titles:
            errs.append(f"{name}: title пустой или повторяется ({titles.get(t.group(1)) if t else ''})")
        elif t:
            titles[t.group(1)] = name
        if t and len(t.group(1)) > 70:
            errs.append(f"{name}: title {len(t.group(1))} симв. (макс. 70)")
        d = re.search(r'<meta name="description" content="([^"]*)"', h)
        if not d or not 70 <= len(d.group(1)) <= 160:
            errs.append(f"{name}: description {len(d.group(1)) if d else 0} симв. (нужно 70–160)")
        if d and ":" in d.group(1):
            if rel in DESC_MUST and (DESC_MUST[rel].lower() not in d.group(1).lower() or DESC_TEMPLATE_TAIL in d.group(1)):
                errs.append(f"{name}: description не переписан под запрос")
            desc_tails.setdefault(d.group(1).split(":", 1)[1].strip()[:60], []).append(name)
        indexable = "noindex" not in (re.search(r'<meta name="robots" content="([^"]*)"', h) or [0, ""])[1]
        if indexable and "max-image-preview:large" not in h:
            errs.append(f"{name}: нет max-image-preview:large в meta robots")
        mainh = (re.search(r"<main[^>]*>(.*?)</main>", h, re.S) or [0, h])[1]
        lv = [int(x) for x in re.findall(r"<h([1-6])[ >]", mainh)]
        if any(b - a > 1 for a, b in zip(lv, lv[1:])):
            errs.append(f"{name}: пропуск уровня заголовков {lv[:6]}")
        for tool in TOOLS:
            if indexable and f'href="{tool}"' not in h and name.strip("/") != tool.strip("/"):
                errs.append(f"{name}: нет ссылки на инструмент {tool}")
        if name == "/":
            for tool in TOOLS:
                if f'href="{tool}"' not in mainh:
                    errs.append(f"/: в контенте главной нет ссылки на {tool}")
        h2 = re.findall(r"<h2[^>]*>(.*?)</h2>", h, re.S)
        for d in {x for x in h2 if h2.count(x) > 1}:
            errs.append(f"{name}: повтор H2 «{d}»")
        for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                ldj = json.loads(m)
            except ValueError as e:
                errs.append(f"{name}: битый JSON-LD ({e})")
                continue
            # одна сущность бренда на весь сайт: Organization «MyLineLife» и WebSite с общим @id
            for o in re.findall(r'\{"@type": "(?:Organization|WebSite)", (?:"@id": "[^"]*", )?"name": "MyLineLife"', m):
                want = SITE + ("/#website" if "WebSite" in o else "/#organization")
                if f'"@id": "{want}"' not in o:
                    errs.append(f"{name}: у {o.split(chr(34))[3]} MyLineLife нет @id {want}")
        if rel in OFTEN:
            blk = (re.search(r'<section[^>]*data-often[^>]*>(.*?)</section>', h, re.S) or [0, ""])[1]
            if "Часто ищут" not in blk or any(f'href="{u}"' not in blk for u in OFTEN[rel]):
                errs.append(f"{name}: нет блока «Часто ищут» со всеми ссылками")
        for target, sources in LINKED_FROM.items():
            if rel in sources and f'href="{target}"' not in h:
                errs.append(f"{name}: нет ссылки на {target}")
        if rel == "chislo-sudby-po-date-rozhdeniya":
            js = (re.search(r"function sudba\(v\)\{.*?\}\}", h, re.S) or [""])[0]
            if not js:
                errs.append(f"{name}: нет функции расчёта sudba(v)")
            else:
                import subprocess
                cases = {"1995-08-14": "1|37", "1990-11-29": "5|32", "1991-08-10": "11|29", "1985-12-31": "3|30", "1990-01-11": "22|22"}
                prog = js + ";" + "".join(f'console.log(JSON.stringify(sudba("{d}")));' for d in cases)
                out = run_js(prog)
                for (d, want), got in zip(cases.items(), out + [""] * len(cases)):
                    g = json.loads(got) if got else {}
                    if f'{g.get("n")}|{g.get("s")}' != want:
                        errs.append(f"{name}: sudba({d}) = {got}, ждали {want}")
        if rel == "taro/rasklad-na-3-karty":
            errs += spread_problems(name, h) + spread_text_problems(name, h)
        if rel == "matrica-sudby":
            if not re.search(r'id="e8">8\. <a href="/taro/spravedlivost/"', h) or not re.search(r'id="e11">11\. <a href="/taro/sila/"', h):
                errs.append(f"{name}: в матрице 8 должно быть Справедливостью, 11 — Силой")
            js = (re.search(r"function matrix\(v\)\{.*?\}\}", h, re.S) or [""])[0]
            if not js:
                errs.append(f"{name}: нет функции расчёта matrix(v)")
            else:
                import subprocess
                # A,B,C,D,E | F,G,H,I | личное, социальное, духовное
                cases = {"1995-08-14": "14,8,6,10,11|22,14,16,6|11,4,15|21,4,10",
                         "1990-11-29": "11,11,19,5,10|22,3,6,16|19,11,3|15,20,5",
                         "2000-12-22": "22,12,2,9,9|7,14,11,4|9,9,18|18,9,9"}
                prog = js + ";" + "".join(f'console.log(JSON.stringify(matrix("{d}")));' for d in cases)
                out = run_js(prog)
                for (d, want), got in zip(cases.items(), out + [""] * len(cases)):
                    g = json.loads(got) if got else {}
                    have = "|".join(",".join(str(g.get(k)) for k in ks) for ks in ("ABCDE", "FGHI", ("p", "s", "d"))) + "|" + ",".join(map(str, g.get("t", [])))
                    if have != want:
                        errs.append(f"{name}: matrix({d}) = {have}, ждали {want}")
        if rel == "o-proekte" and not re.search(r'"@type": "Organization"[^<]*' + re.escape(YANDEX_BUSINESS), h):
            errs.append(f"{name}: нет Organization с профилем Яндекс Бизнеса в sameAs")
        # 22.12.2026: ошибки из контент-аудита не должны вернуться
        for bad in BANNED.get(rel, []):
            if bad in h:
                errs.append(f"{name}: осталась ошибочная фраза «{bad}»")
        nojs = re.sub(r"<script.*?</script>", " ", h, flags=re.S)
        for href in set(re.findall(r'href="(/[^"#?]*|https://mylinelife\.ru/[^"#?]*)', nojs)):
            last = href.rstrip().rsplit("/", 1)[-1]
            if last and "." not in last:  # GitHub Pages отдаст 301 на адрес со слэшем
                errs.append(f"{name}: внутренняя ссылка без слэша на конце (будет редирект) {href}")
        for href in set(re.findall(r'href="([^"]+)"', nojs)):
            if (href.startswith("/") or href.startswith(SITE)) and not exists(href):
                errs.append(f"{name}: битая ссылка {href}")
        for pl in set(re.findall(r"t\.me/mylinelife_bot\?start=([^\"'& <]+)", h)):
            e = check_start(pl)
            if e:
                errs.append(f"{name}: ссылка на бота start={pl}: {e}")
        if rel in VARIANT_SVG:
            n = len(re.findall(r'<svg class="variant-svg"[^>]*role="img" aria-label="[^"]{10,}"', h))
            if n != VARIANT_SVG[rel]:
                errs.append(f"{name}: схем вариантов {n}, нужно {VARIANT_SVG[rel]}")
        for d in set(palm_lines_outside(h)):
            errs.append(f"{name}: линия на схеме ладони выходит за контур ({d}…)")
        for ph in REQUIRED_PHRASES.get(rel, []):
            if ph.lower() not in text_of(h).lower():
                errs.append(f"{name}: нет формулировки запроса «{ph}»")
        for m in re.finditer(r'"@type": "Article".*?"author": (\{[^}]*\})', h, re.S):
            if '"Редакция MyLineLife"' not in m.group(1) or "/o-proekte/" not in m.group(1):
                errs.append(f"{name}: автор в разметке не «Редакция MyLineLife» со ссылкой на /o-proekte/")
        if rel in PUBLISHED_AFTER_LAUNCH and f'"datePublished": "{PUBLISHED_AFTER_LAUNCH[rel]}"' not in h:
            errs.append(f"{name}: datePublished не {PUBLISHED_AFTER_LAUNCH[rel]}")
        errs += bot_links_problems(name, h)
        need = MIN_WORDS.get(rel)
        if need:
            n = len(text_of(h).split())
            if n < need:
                errs.append(f"{name}: {n} слов, нужно не меньше {need}")
    errs += rework_problems(all_html)
    for tail, names in desc_tails.items():
        if len(names) > 2:  # шаблонное описание: отличается только словом до двоеточия
            errs.append(f"одинаковое описание у {len(names)} страниц ({', '.join(sorted(names)[:3])}…): «{tail}»")
    for rel in MIN_WORDS:  # страница из списка должна существовать
        if not os.path.isfile(os.path.join(ROOT, rel, "index.html")):
            errs.append(f"{rel}: страницы нет")
    w = os.path.join(ROOT, "widget", "karta-dnya.html")  # виджет для чужих сайтов: без счётчика, не в индексе
    if not os.path.isfile(w):
        errs.append("widget/karta-dnya.html: файла нет")
    else:
        wh = open(w, encoding="utf8").read()
        if "noindex" not in wh or "mc.yandex" in wh or "metrika" in wh.lower():
            errs.append("widget/karta-dnya.html: нужен noindex и нельзя подключать Метрику")
    sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf8").read()
    base = re.search(r"<lastmod>(.*?)</lastmod>", sm).group(1)
    for rel in MODIFIED_AFTER_BASE:
        m = re.search(rf"<loc>{SITE}/{rel}/</loc><lastmod>(.*?)</lastmod>", sm)
        if not m or m.group(1) <= "2026-10-24":
            errs.append(f"{rel}: lastmod в sitemap не обновлён ({m.group(1) if m else 'нет'})")
    for rel in MODIFIED_2212:
        got = re.search(rf"<loc>{re.escape(SITE)}/{rel}/</loc><lastmod>([\d-]+)</lastmod>", sm)
        if not got or got[1] < "2026-12-22":
            errs.append(f"{rel}: lastmod раньше 2026-12-22")
    print("\n".join(errs) or "OK")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
