import json, os, re, urllib.parse
from datetime import datetime
import requests, storage
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEEN_FILE = os.path.join(BASE_DIR, "seen_urls.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
}

STOP_WORDS = (
    "junior", "intern", "стажер", "бухгалтер", "smm", "таргетолог", "дизайнер",
    "рекрутер", "recruiter", "hr ", "hrbp", "people partner", "c&b", "компенсацій та пільг",
    "talent sourcer", "sourcer", "talent pool", "e-learning", "legal counsel",
    "тракторист", "комбайнер", "механізатор", "водій", "охоронець", "прибиральн",
    "кухар", "слюсар", "зварювальник", "верстатник", "токар", "ветеринар", "зоотехнік",
    "c++", "embedded", "firmware", "devops", "qa ", "тестувальник", "pcb", "схемотехнік",
    "data engineer", "robotics engineer", "uav engineer", "system engineer", "software engineer",
    "конструктор", "test pilot", "пілот", "technical writer", "technical lead", "tech lead",
    "frontend", "backend", "fullstack", "mobile app", "підтримки sap", "sap (",
    "військовослужбовц", "sdr", "bdr", "igaming", "мерч-агенція", "droneua", "drone ua"
)

OTHER_CITIES = (
    "львів", "одеса", "дніпро", "харків", "вінниця", "полтава", "черкаси",
    "тернопіль", "івано-франківськ", "запоріжжя", "миколаїв", "ужгород",
    "рівне", "луцьк", "житомир", "чернігів", "суми", "хмельницький", "кропивницький"
)
OK_LOCATIONS = ("київ", "kyiv", "вишневе", "бровари", "бориспіль", "ірпінь", "буча", "віддалено", "remote", "україна")

TOP_AGRO_CAREERS = [
    ("Astarta", "https://astartaholding.com/career/"),
    ("Landfarming", "https://landfarming.com.ua/"),
    ("Eridon", "https://www.eridon.ua/"),
    ("Kernel", "https://careers.kernel.ua/vacancies"),
    ("MHP", "https://careers.mhp.com.ua/vacancies"),
    ("Continental Farmers", "https://cfg.com.ua/careers/"),
    ("Укрпромінвест-Агро", "https://upi-agro.com.ua/career"),
]

def load_seen():
    try:
        return set(storage.get_json("seen", []))
    except Exception:
        return set()

def save_seen(seen_set):
    storage.set_json("seen", sorted(seen_set))

def norm_url(u):
    return (u or "").split("?")[0].split("#")[0].rstrip("/").lower()

def is_noise(title):
    t = (title or "").lower()
    if any(w in t for w in STOP_WORDS):
        return True
    if any(c in t for c in OTHER_CITIES) and not any(ok in t for ok in OK_LOCATIONS):
        return True
    return False

def fetch_soup(url, timeout=12):
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def scan_dou_deftech():
    items = []
    for li in fetch_soup("https://deftech.dou.ua/jobs/").select("li.l-vacancy"):
        a = li.select_one("a.vt")
        if not a:
            continue
        comp, city, desc = li.select_one("a.company"), li.select_one("span.cities"), li.select_one("div.sh-info")
        full = f"{a.get_text(' ', strip=True)} в {comp.get_text(strip=True) if comp else ''}, {city.get_text(strip=True) if city else ''}".strip(", ")
        items.append({"source": "DOU DefTech", "source_type": "DOU", "title": full, "url": a["href"], "desc": desc.get_text(" ", strip=True) if desc else ""})
    return items

def scan_lobbyx():
    items = []
    for a in fetch_soup("https://thelobbyx.com/vacancies/?sphere=miltech").select("a[href*='/tor/'], a[href*='/vacancies/']"):
        href, title = a.get("href", ""), a.get_text(" ", strip=True)
        if len(title) < 6 or "всі вакансії" in title.lower():
            continue
        items.append({"source": "Lobby X", "source_type": "EXTERNAL", "title": title, "url": urllib.parse.urljoin("https://thelobbyx.com", href), "desc": ""})
    return items

def scan_djinni_miltech():
    items, seen_u = [], set()
    for kw in ("miltech", "defense", "uav"):
        try:
            for a in fetch_soup(f"https://djinni.co/jobs/?keywords={kw}", timeout=12).select("a.job-item__title-link, a[href*='/jobs/']"):
                href = a.get("href", "")
                if not re.search(r"/jobs/\d+", href):
                    continue
                u = urllib.parse.urljoin("https://djinni.co", href)
                if u in seen_u:
                    continue
                seen_u.add(u)
                items.append({"source": "Djinni", "source_type": "EXTERNAL", "title": a.get_text(" ", strip=True), "url": u, "desc": ""})
        except Exception:
            continue
    return items

def scan_work_ua(queries, label="Work.ua"):
    items, seen_u = [], set()
    qlist = [queries] if isinstance(queries, str) else queries
    for q in qlist:
        try:
            slug = urllib.parse.quote(q.strip().replace(" ", "+"), safe="+")
            soup = fetch_soup(f"https://www.work.ua/jobs-kyiv-{slug}/", timeout=12)
            for card in soup.select("div.job-link, div.card.job-link"):
                a = card.select_one("h2 a")
                if not a:
                    continue
                u = urllib.parse.urljoin("https://www.work.ua", a["href"])
                if u in seen_u:
                    continue
                seen_u.add(u)
                c_el = card.select_one("div.mt-xs span.strong-600, span.strong-600")
                comp = c_el.get_text(" ", strip=True) if c_el else ""
                title = a.get_text(" ", strip=True)
                if comp and comp.lower() not in title.lower():
                    title = f"{title} в {comp}"
                desc = card.select_one("p")
                items.append({"source": label, "source_type": "EXTERNAL", "title": title, "url": u, "desc": desc.get_text(" ", strip=True) if desc else ""})
        except Exception:
            continue
    return items

def scan_robota_ua_agro():
    items, seen_u = [], set()
    kws = ["агро менеджер", "агродрон", "операційний менеджер агро", "Астарта", "Ерідон", "Landfarming", "Кернел", "МХП"]
    for kw in kws:
        try:
            r = requests.get("https://api.rabota.ua/vacancy/search", params={"keyWords": kw, "cityId": 1, "count": 20}, headers=HEADERS, timeout=10)
            if r.status_code != 200:
                continue
            for doc in r.json().get("documents", []):
                u = f"https://robota.ua/company{doc.get('notebookId', 0)}/vacancy{doc.get('id')}"
                if u in seen_u:
                    continue
                seen_u.add(u)
                comp = doc.get("companyName", "")
                if "droneua" in comp.lower():
                    continue
                items.append({"source": "Robota.ua", "source_type": "EXTERNAL", "title": f"{doc.get('name', '')} в {comp}".strip(), "url": u, "desc": doc.get("shortDescription", "")})
        except Exception:
            continue
    return items

def scan_agrorobota():
    items = []
    for url in ("https://agrorobota.com.ua/vacancies?region=kyiv", "https://agrorobota.com.ua/vacancies"):
        try:
            for a in fetch_soup(url, timeout=10).select("a[href*='/vacancy/'], a[href*='/vacancies/']"):
                href, title = a.get("href", ""), a.get_text(" ", strip=True)
                if len(title) < 6 or not re.search(r"\d", href):
                    continue
                items.append({"source": "AgroRobota", "source_type": "EXTERNAL", "title": title, "url": urllib.parse.urljoin("https://agrorobota.com.ua", href), "desc": ""})
            if items:
                break
        except Exception:
            continue
    return items

def scan_top_agro_sites():
    items = []
    role_kw = ("менеджер", "керівник", "операційн", "проєкт", "проект", "продаж", "комерційн", "бпла", "дрон", "manager", "lead", "head", "operations", "bdm")
    for comp_name, url in TOP_AGRO_CAREERS:
        try:
            for a in fetch_soup(url, timeout=10).select("a[href]"):
                href, txt = a.get("href", ""), a.get_text(" ", strip=True)
                if not (8 <= len(txt) <= 120):
                    continue
                if any(k in href.lower() for k in ("vacanc", "job", "career", "position")) and any(r in txt.lower() for r in role_kw):
                    items.append({"source": f"Сайт: {comp_name}", "source_type": "EXTERNAL", "title": f"{txt} ({comp_name})", "url": urllib.parse.urljoin(url, href), "desc": ""})
        except Exception:
            continue
    return items

def run_scan(workspace="miltech"):
    jobs = storage.get_json(f"jobs:{workspace}", [])
    seen = load_seen()
    for j in jobs:
        seen.add(norm_url(j.get("url", "")))
    agro_q = ["агро менеджер", "агро операційний", "агродрон", "Астарта", "Ерідон", "Landfarming", "МХП", "Kernel"]
    tasks = (
        [("DOU DefTech", scan_dou_deftech), ("Lobby X", scan_lobbyx), ("Djinni", scan_djinni_miltech), ("Work.ua", lambda: scan_work_ua(["бпла", "miltech"]))]
        if workspace == "miltech" else
        [("Work.ua Агро", lambda: scan_work_ua(agro_q, "Work.ua")), ("Robota.ua", scan_robota_ua_agro), ("AgroRobota", scan_agrorobota), ("Топ агро", scan_top_agro_sites)]
    )
    raw, errors, by_source = [], [], {}
    for name, fn in tasks:
        try:
            res = fn()
            by_source[name] = len(res)
            raw.extend(res)
        except Exception as e:
            by_source[name] = 0
            errors.append(f"{name}: {str(e)[:70]}")
    added, now_str = 0, datetime.now().strftime("%Y-%m-%d %H:%M")
    for item in raw:
        nu = norm_url(item["url"])
        if not nu or nu in seen:
            continue
        if is_noise(item["title"]):
            seen.add(nu)
            continue
        seen.add(nu)
        mv = re.search(r"vacancy(\d+)", nu)
        ms = re.findall(r"\d{5,}", nu)
        jid = mv.group(1) if mv else (ms[-1] if ms else f"{workspace[:3]}_{int(datetime.now().timestamp())}_{added}")
        jobs.insert(0, {
            "id": str(jid), "workspace": workspace, "source": item["source"], "source_type": item["source_type"],
            "title": item["title"], "url": item["url"], "status": "new_triage", "has_file": False, "verified": False,
            "found_at": now_str, "ai_score": "", "ai_summary": "", "ai_tips": "", "cv_tweak": False, "cv_note": "",
            "question_for_user": "", "user_answer": "", "letter": "", "desc": item.get("desc", "")[:1000],
        })
        added += 1
    storage.set_json(f"jobs:{workspace}", jobs)
    save_seen(seen)
    return {"workspace": workspace, "scanned_raw": len(raw), "added": added, "by_source": by_source, "errors": errors, "time": now_str}
