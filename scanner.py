import os, re, urllib.parse
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import storage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
}

COMMON_STOP = (
    "підтримки sap", "sap (", "військовослужбовц", "sdr", "bdr", "igaming",
    "мерч-агенція", "droneua", "drone ua", "бухгалтер", "hr ", "hr-", "hr/",
    "рекрутер", "recruiter", "smm", "юрист", "юрисконсульт", "адвокат",
    "офіс-менеджер", "office manager", "помічник", "асистент", "assistant",
    "секретар", "стажер", "intern", "junior", "касир", "продавець",
    "мерчендайзер", "торговий представник", "кол-центр", "call-center",
    "телемаркет", "холодн", "outbound", "фізичної безпеки", "охоронець",
    "tacerp", "erp", "sap ", " sap", "odoo", "міністерство оборони", "міноборони"
)

AGRO_STOP = (
    "вантажник", "водій", "тракторист", "комбайнер", "механізатор",
    "слюсар", "електрик", "зварювальник", "токар", "фрезерувальник",
    "маляр", "тесляр", "будівельник", "різноробоч", "комірник", "кладовщик",
    "фасувальник", "пакувальник", "сторож", "кухар", "пекар",
    "прибиральн", "двірник", "мийник", "санітар", "ветлікар", "ветеринар",
    "зоотехнік", "тваринник", "пташниц", "свинар", "дояр", "агроном",
    "лаборант", "диспетчер", "експедитор", "оператор лінії", "оператор котельн",
    "оператор азс", "оператор пк", "оператор 1с", "економіст", "фінансист",
    "аудитор", "обліковець", "категорійний", "закупівель", "постачан",
    "тендерн", "маркетолог", "дизайнер", "копірайтер", "програміст",
    "розробник", "адміністратор", "супервайзер", "механік", "інженер-механік",
    "інженер з охорони", "охороні праці", "геодезист", "землевпорядник"
)

AGRO_ALLOW = (
    "менеджер", "керівник", "директор", "начальник", "голова", "лідер",
    "операційн", "проєкт", "проект", "комерційн", "розвитк", "партнер",
    "ключов", "регіональн", "бпла", "дрон", "агродрон", "uav", "drone",
    "manager", "head", "lead", "director", "coo", "operations", "project",
    "program", "bdm", "account", "commercial", "agritech"
)

MILTECH_TG_KEYWORDS = (
    "miltech", "дефтек", "deftech", "defense", "defence", "оборон",
    "бпла", "дрон", "uav", "fpv", "нрк", "реб", "рєр", "робототехн",
    "мілтек", "військов", "зсу", "brave1", "аоз"
)

OTHER_CITIES = (
    "львів", "одеса", "дніпро", "харків", "вінниця", "полтава", "черкаси",
    "тернопіль", "івано-франківськ", "запоріжжя", "миколаїв", "ужгород",
    "рівне", "луцьк", "житомир", "чернігів", "суми", "хмельницький",
    "кропивницький", "біла церква", "умань", "кременчук", "кам'янське"
)
OK_LOCATIONS = ("київ", "kyiv", "вишневе", "бровари", "бориспіль", "ірпінь", "буча", "віддалено", "remote", "україна")

FORM_HOSTS = (
    "tally.so", "docs.google.com/forms", "forms.gle", "typeform.com",
    "jobs.lever.co", "boards.greenhouse.io", "jobs.ashbyhq.com",
    "apply.workable.com", "smartrecruiters.com", "bamboohr.com",
    "hurma.work", "peopleforce.io", "cleverstaff.net", "airtable.com/app",
)


def get_jooble_key():
    return (os.environ.get("JOOBLE_API_KEY") or "").strip().strip('"').strip("'")


def load_seen():
    try:
        return set(storage.get_json("seen", []))
    except Exception:
        return set()


def save_seen(seen_set):
    storage.set_json("seen", sorted(seen_set))




DOU_URL_RE = re.compile(r"dou\.ua/jobs/companies/[^/?#]+/vacancies/(\d+)", re.I)


def extract_dou_vac_id(url):
    m = DOU_URL_RE.search(url or "")
    return m.group(1) if m else ""


def norm_role_company_key(title):
    """Normalized key ignoring source suffixes like '(TG @...)' or 'в Компанія, Київ'."""
    t = re.sub(r"\(tg\s+@[^)]+\)", " ", (title or "").lower())
    t = re.sub(r"[^a-zа-яіїєґ0-9]+", " ", t).strip()
    t = re.sub(r"\b(київ|kyiv|україна|віддалено|remote|в|у|на|dou|jooble|робота|вакансія|менеджер|manager)\b", " ", t)
    tokens = [w for w in re.split(r"\s+", t) if len(w) >= 2]
    # Keep first ~7 meaningful tokens in sorted/order-insensitive signature so title-vs-company order doesn't miss dupes
    uniq = sorted(set(tokens[:10]))
    return " ".join(uniq)[:80]

def norm_url(u):
    return (u or "").split("?")[0].split("#")[0].rstrip("/").lower()


def norm_title_key(title):
    t = re.sub(r"[^a-zа-яіїєґ0-9]+", " ", (title or "").lower()).strip()
    t = re.sub(r"\b(київ|kyiv|україна|віддалено|remote|в|у|на|dou)\b", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:75]


def strip_html(raw):
    if not raw:
        return ""
    if "<" in raw and ">" in raw:
        try:
            return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
        except Exception:
            pass
    return re.sub(r"\s+", " ", raw).strip()


def extract_job_id(nu, workspace, fallback_idx=0, ext_id=None):
    if ext_id:
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(ext_id))
        if clean_id:
            return clean_id
    mv = re.search(r"vacancy(\d+)", nu)
    if mv:
        return mv.group(1)
    ms = re.findall(r"\d{5,}", nu)
    if ms:
        return ms[-1]
    return f"{workspace[:3]}_{int(datetime.now().timestamp())}_{fallback_idx}"


def is_noise(title, workspace="miltech"):
    t = (title or "").lower().strip()
    if len(t) < 4:
        return True
    if any(w in t for w in COMMON_STOP):
        return True
    if any(c in t for c in OTHER_CITIES) and not any(ok in t for ok in OK_LOCATIONS):
        return True
    if workspace == "agro":
        if any(w in t for w in AGRO_STOP):
            return True
        if not any(w in t for w in AGRO_ALLOW):
            return True
    return False


def fetch_soup(url, timeout=12):
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")


def _extract_main_text(soup):
    for tag in soup.select("script, style, noscript, header, footer, nav, svg, iframe"):
        tag.decompose()
    selectors = (
        "div.b-vacancy", "div.l-vacancy", "div.vacancy-section",
        "div#job-description", "div.job-description", "article",
        "div.tgme_widget_message_text", "main", "body",
    )
    for sel in selectors:
        el = soup.select_one(sel)
        if el:
            txt = el.get_text("\n", strip=True)
            txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
            if len(txt) >= 180:
                return txt[:4500]
    return ""


def _find_apply_link(soup, base_url):
    best_form = ""
    for a in soup.select("a[href]"):
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        full = urllib.parse.urljoin(base_url, href)
        low = full.lower()
        txt = a.get_text(" ", strip=True).lower()
        if any(fh in low for fh in FORM_HOSTS):
            return full
        if any(k in txt for k in ("відгукнутись", "податись", "подати заявку", "заповнити форму", "apply now", "apply for")):
            if "jooble.org/away" in low or not best_form:
                best_form = full
    return best_form


def enrich_job_page(url, timeout=12):
    """
    Follows redirects (including Jooble JDP -> real source / form), extracts full text,
    detects if the true source is DOU, and extracts direct apply/form URL + metadata.
    """
    out = {
        "real_url": url,
        "apply_url": "",
        "full_desc": "",
        "is_dou": False,
        "dou_id": "",
        "work_format": "",
        "has_booking": False,
    }
    if not url or not url.startswith("http"):
        return out
    try:
        r = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=timeout)
        final_u = r.url or url
        out["real_url"] = final_u
        soup = BeautifulSoup(r.text, "html.parser")

        # If still on Jooble JDP page, look for outbound redirect link to original job board / form
        if "jooble.org" in final_u.lower():
            outbound = ""
            for a in soup.select("a[href]"):
                href = (a.get("href") or "").strip()
                low = href.lower()
                txt = a.get_text(" ", strip=True).lower()
                if any(fh in low for fh in FORM_HOSTS):
                    outbound = href
                    break
                if any(m in low for m in ("/away", "dou.ua/jobs", "work.ua/jobs", "robota.ua/company", "djinni.co/jobs", "thelobbyx.com")):
                    outbound = urllib.parse.urljoin(final_u, href)
                    break
                if any(k in txt for k in ("відгукнутись", "перейти на сайт", "apply", "подати")):
                    outbound = urllib.parse.urljoin(final_u, href)
            if outbound:
                try:
                    r2 = requests.get(outbound, headers=HEADERS, allow_redirects=True, timeout=timeout)
                    if r2.status_code == 200 and r2.url and "jooble.org" not in r2.url.lower():
                        final_u = r2.url
                        out["real_url"] = final_u
                        soup = BeautifulSoup(r2.text, "html.parser")
                except Exception:
                    if "jooble.org" not in outbound.lower():
                        out["apply_url"] = outbound

        low_final = final_u.lower()
        if "dou.ua/jobs/" in low_final and "/vacancies/" in low_final:
            out["is_dou"] = True
            m = re.search(r"/vacancies/(\d+)", low_final)
            if m:
                out["dou_id"] = m.group(1)

        if any(fh in low_final for fh in FORM_HOSTS):
            out["apply_url"] = final_u
        else:
            found_apply = _find_apply_link(soup, final_u)
            if found_apply:
                out["apply_url"] = found_apply

        txt = _extract_main_text(soup)
        out["full_desc"] = txt

        low_txt = txt.lower()
        if any(k in low_txt for k in ("бронювання", "критично важливе підприємство", "критичність")):
            out["has_booking"] = True
        if any(k in low_txt for k in ("віддалено", "remote", "ремоут")):
            out["work_format"] = "Remote / Гібрид" if any(k in low_txt for k in ("гібрид", "hybrid", "офіс")) else "Remote"
        elif any(k in low_txt for k in ("гібрид", "hybrid")):
            out["work_format"] = "Гібрид"
        elif any(k in low_txt for k in ("офіс", "onsite", "on-site")):
            out["work_format"] = "Офіс"
    except Exception:
        pass
    return out


def scan_jooble(workspace="agro"):
    key = get_jooble_key()
    if not key:
        return []
    url = f"https://ua.jooble.org/api/{key}"
    queries = (
        [
            ("операційний менеджер агро", "Київ"),
            ("проєктний менеджер агро", "Київ"),
            ("агродрон БПЛА агро", "Україна"),
            ("менеджер розвитку сільгосптехніка", "Київ"),
        ]
        if workspace == "agro"
        else [
            ("operations project manager БПЛА miltech", "Київ"),
            ("business development defense UAV", "Київ"),
        ]
    )
    items, seen_u = [], set()
    for kw, loc in queries:
        try:
            r = requests.post(
                url,
                json={"keywords": kw, "location": loc, "page": "1"},
                headers={"Content-Type": "application/json"},
                timeout=12,
            )
            if r.status_code != 200:
                continue
            for j in r.json().get("jobs") or []:
                link = (j.get("link") or "").strip()
                if not link or link.lower() in seen_u:
                    continue
                seen_u.add(link.lower())
                title = strip_html(j.get("title") or "")
                comp = strip_html(j.get("company") or "")
                city = strip_html(j.get("location") or "")
                sal = strip_html(j.get("salary") or "")
                snip = strip_html(j.get("snippet") or "")
                if "droneua" in (comp + " " + title).lower():
                    continue
                full_title = title
                if comp and comp.lower() not in full_title.lower():
                    full_title = f"{full_title} в {comp}"
                if city and city.lower() not in full_title.lower():
                    full_title = f"{full_title}, {city}"
                if is_noise(full_title, workspace):
                    continue
                desc = (f"[{sal}] " if sal else "") + snip
                jid = f"jbl_{j.get('id')}" if j.get("id") is not None else None
                items.append({
                    "source": "Jooble API",
                    "source_type": "EXTERNAL",
                    "title": full_title[:150],
                    "url": link,
                    "desc": desc[:1000],
                    "ext_id": jid,
                })
        except Exception:
            continue
    return items


def scan_telegram_miltech():
    channels = [("miltech_jobs_ua", False), ("lobbyx", True)]
    items, seen_u = [], set()
    for ch, require_miltech_kw in channels:
        try:
            soup = fetch_soup(f"https://t.me/s/{ch}", timeout=12)
            wraps = soup.select("div.tgme_widget_message_wrap")[-20:]
            for w in reversed(wraps):
                a_date = w.select_one("a.tgme_widget_message_date")
                txt_el = w.select_one("div.tgme_widget_message_text")
                if not a_date or not txt_el:
                    continue
                href = (a_date.get("href") or "").strip()
                if not href or href.lower() in seen_u:
                    continue
                apply_link = _find_apply_link(txt_el, href)
                for br in txt_el.select("br"):
                    br.replace_with("\n")
                raw_text = txt_el.get_text("\n", strip=True)
                if len(raw_text) < 70:
                    continue
                low_text = raw_text.lower()
                if require_miltech_kw and not any(k in low_text for k in MILTECH_TG_KEYWORDS):
                    continue
                lines = [ln.strip() for ln in raw_text.splitlines() if len(ln.strip()) >= 5]
                if not lines:
                    continue
                headline = re.sub(r"^[#\s\W_]+", "", lines[0]).strip()
                if len(headline) < 6 and len(lines) > 1:
                    headline = lines[1]
                full_title = f"{headline[:115]} (TG @{ch})"
                if is_noise(full_title, "miltech"):
                    continue
                seen_u.add(href.lower())
                m_post = re.search(r"/(\d+)$", href)
                ext_id = f"tg_{ch[:4]}_{m_post.group(1)}" if m_post else None
                items.append({
                    "source": f"TG @{ch}",
                    "source_type": "EXTERNAL",
                    "title": full_title,
                    "url": href,
                    "apply_url": apply_link,
                    "desc": re.sub(r"\s+", " ", raw_text)[:1200],
                    "full_desc": raw_text[:4000],
                    "ext_id": ext_id,
                })
        except Exception:
            continue
    return items


def scan_dou_deftech():
    items = []
    for li in fetch_soup("https://deftech.dou.ua/jobs/").select("li.l-vacancy"):
        a = li.select_one("a.vt")
        if not a:
            continue
        comp = li.select_one("a.company")
        city = li.select_one("span.cities")
        desc = li.select_one("div.sh-info")
        full = f"{a.get_text(' ', strip=True)} в {comp.get_text(strip=True) if comp else ''}, {city.get_text(strip=True) if city else ''}".strip(", ")
        items.append({"source": "DOU DefTech", "source_type": "DOU", "title": full, "url": a["href"], "desc": desc.get_text(" ", strip=True) if desc else ""})
    return items


def scan_lobbyx():
    items, seen_u = [], set()
    urls = (
        "https://thelobbyx.com/category/simple/miltech/",
        "https://thelobbyx.com/digest/current-vacancies/",
    )
    for url in urls:
        try:
            soup = fetch_soup(url, timeout=12)
            for a in soup.select("a[href*='/tor/']"):
                href = (a.get("href") or "").strip()
                title = a.get_text(" ", strip=True)
                if len(title) < 6 or "всі вакансії" in title.lower():
                    continue
                full_u = urllib.parse.urljoin("https://thelobbyx.com", href)
                if full_u in seen_u:
                    continue
                seen_u.add(full_u)
                items.append({"source": "Lobby X", "source_type": "EXTERNAL", "title": title[:150], "url": full_u, "desc": ""})
            if items:
                break
        except Exception:
            continue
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
            if q.startswith("http"):
                url = q
            else:
                slug = urllib.parse.quote(q.strip().replace(" ", "+"), safe="+")
                url = f"https://www.work.ua/jobs-kyiv-{slug}/"
            for card in fetch_soup(url, timeout=12).select("div.job-link, div.card.job-link"):
                a = card.select_one("h2 a")
                if not a:
                    continue
                u = urllib.parse.urljoin("https://www.work.ua", a["href"])
                if u in seen_u:
                    continue
                seen_u.add(u)
                comp_el = card.select_one("div.mt-xs span.strong-600, span.strong-600")
                comp = comp_el.get_text(" ", strip=True) if comp_el else ""
                title = a.get_text(" ", strip=True)
                if comp and comp.lower() not in title.lower():
                    title = f"{title} в {comp}"
                desc = card.select_one("p")
                items.append({"source": label, "source_type": "EXTERNAL", "title": title[:150], "url": u, "desc": desc.get_text(" ", strip=True) if desc else ""})
        except Exception:
            continue
    return items


def scan_robota_ua_agro():
    items, seen_u = [], set()
    kws = [
        "операційний менеджер агро", "проєктний менеджер агро", "керівник напрямку агро",
        "агродрон", "бпла агро", "сільгосптехніка менеджер", "agritech manager",
        "key account агро", "комерційний директор агро", "менеджер з розвитку агро",
    ]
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
                full_title = f"{doc.get('name', '')} в {comp}".strip()
                if is_noise(full_title, "agro"):
                    continue
                items.append({"source": "Robota.ua", "source_type": "EXTERNAL", "title": full_title, "url": u, "desc": doc.get("shortDescription", "")})
        except Exception:
            continue
    return items


def scan_agrorobota():
    items, seen_u = [], set()
    urls = (
        "https://agrorobota.com.ua/jobs/kiivska-oblast",
        "https://agrorobota.com.ua/jobs",
    )
    for url in urls:
        try:
            soup = fetch_soup(url, timeout=12)
            for a in soup.select("a[href*='/vacancy/'], a[href*='/job/'], a[href*='/jobs/']"):
                href = (a.get("href") or "").strip()
                title = a.get_text(" ", strip=True)
                if len(title) < 6 or not re.search(r"\d", href):
                    continue
                full_u = urllib.parse.urljoin("https://agrorobota.com.ua", href)
                if full_u in seen_u:
                    continue
                if is_noise(title, "agro"):
                    continue
                seen_u.add(full_u)
                items.append({"source": "AgroRobota", "source_type": "EXTERNAL", "title": title[:150], "url": full_u, "desc": ""})
            if items:
                break
        except Exception:
            continue
    return items


def add_external_items(workspace, raw_items):
    """
    Adds scanned items while giving strict priority to DOU:
    - If a Jooble/external item points to a DOU URL or matches an existing DOU vacancy (by ID, URL, or role/company),
      skip it so DOU remains the single canonical record.
    - If a new DOU item arrives and an earlier Jooble/external duplicate is still in 'new_triage',
      remove/reject that external duplicate in favor of DOU.
    """
    removed_ext_dups = 0
    jobs = storage.get_json(f"jobs:{workspace}", [])
    seen = load_seen()

    dou_ids = set()
    all_urls = set()
    dou_keys = set()
    any_keys = set()

    for j in jobs:
        for u_field in ("url", "real_url", "apply_url"):
            u_val = j.get(u_field, "")
            if u_val:
                nu_existing = norm_url(u_val)
                all_urls.add(nu_existing)
                seen.add(nu_existing)
                did = extract_dou_vac_id(u_val)
                if did:
                    dou_ids.add(did)
        if j.get("source_type") == "DOU" and str(j.get("id", "")).isdigit():
            dou_ids.add(str(j["id"]))
        tk = norm_title_key(j.get("title", ""))
        rk = norm_role_company_key(j.get("title", ""))
        if len(tk) >= 12:
            any_keys.add(tk)
            if j.get("source_type") == "DOU":
                dou_keys.add(tk)
        if len(rk) >= 8 and j.get("source_type") == "DOU":
            dou_keys.add(rk)

    # First pass: if any incoming item is DOU, mark any pending non-DOU duplicate with same role/company for removal
    incoming_dou_keys = set()
    for item in raw_items or []:
        if item.get("source_type") == "DOU" or extract_dou_vac_id(item.get("url", "")):
            rk = norm_role_company_key(item.get("title", ""))
            tk = norm_title_key(item.get("title", ""))
            if len(rk) >= 8:
                incoming_dou_keys.add(rk)
            if len(tk) >= 12:
                incoming_dou_keys.add(tk)

    removed_ext_dups = 0
    if incoming_dou_keys:
        filtered_jobs = []
        for j in jobs:
            if j.get("source_type") != "DOU" and j.get("status") == "new_triage":
                rk = norm_role_company_key(j.get("title", ""))
                tk = norm_title_key(j.get("title", ""))
                if (len(rk) >= 8 and rk in incoming_dou_keys) or (len(tk) >= 12 and tk in incoming_dou_keys):
                    removed_ext_dups += 1
                    continue
            filtered_jobs.append(j)
        if removed_ext_dups:
            jobs = filtered_jobs

    added, skipped_dou_dup, now_str = 0, 0, storage.now_ymd_hm()
    for item in raw_items or []:
        raw_u = (item.get("url") or "").strip()
        nu = norm_url(raw_u)
        if not nu:
            continue

        is_jooble = "jooble" in (item.get("source") or "").lower() or "jooble.org" in nu
        item_dou_id = extract_dou_vac_id(raw_u)
        is_dou_item = item.get("source_type") == "DOU" or bool(item_dou_id)
        title = item.get("title", "")
        rk = norm_role_company_key(title)
        tk = norm_title_key(title)

        # Strict DOU priority: if non-DOU (especially Jooble) matches an existing DOU vacancy, drop it
        if not is_dou_item:
            if item_dou_id and item_dou_id in dou_ids:
                seen.add(nu)
                skipped_dou_dup += 1
                continue
            if (len(rk) >= 8 and rk in dou_keys) or (len(tk) >= 12 and tk in dou_keys):
                seen.add(nu)
                skipped_dou_dup += 1
                continue
            if is_jooble and len(rk) >= 8 and any(
                (norm_role_company_key(ej.get("title", "")) == rk and len(rk) >= 8)
                for ej in jobs
            ):
                seen.add(nu)
                skipped_dou_dup += 1
                continue

        if nu in seen or nu in all_urls:
            continue
        if is_noise(title, workspace):
            seen.add(nu)
            continue
        if len(tk) >= 12 and tk in any_keys:
            seen.add(nu)
            continue

        seen.add(nu)
        all_urls.add(nu)
        if len(tk) >= 12:
            any_keys.add(tk)
            if is_dou_item:
                dou_keys.add(tk)
        if len(rk) >= 8 and is_dou_item:
            dou_keys.add(rk)

        jid = item_dou_id or extract_job_id(nu, workspace, added, ext_id=item.get("ext_id"))
        if is_dou_item:
            dou_ids.add(str(jid))

        jobs.insert(0, {
            "id": str(jid),
            "workspace": workspace,
            "source": "DOU DefTech" if is_dou_item else item.get("source", "Google + Flash"),
            "source_type": "DOU" if is_dou_item else item.get("source_type", "EXTERNAL"),
            "title": title,
            "url": item.get("url", ""),
            "real_url": item.get("url", "") if is_dou_item else item.get("real_url", ""),
            "apply_url": item.get("apply_url", ""),
            "status": "new_triage",
            "has_file": False,
            "verified": False,
            "found_at": now_str,
            "ai_score": "",
            "ai_summary": "",
            "ai_requirements": [],
            "ai_tips": "",
            "cv_tweak": False,
            "cv_note": "",
            "question_for_user": "",
            "user_answer": "",
            "letter": "",
            "desc": (item.get("desc", "") or "")[:1200],
            "full_desc": (item.get("full_desc", "") or "")[:4500],
        })
        added += 1

    if added:
        storage.set_json(f"jobs:{workspace}", jobs)
    save_seen(seen)
    return added


def run_scan(workspace="miltech"):
    if workspace == "miltech":
        tasks = [
            ("DOU DefTech", scan_dou_deftech),
            ("Lobby X", scan_lobbyx),
            ("TG MilTech", scan_telegram_miltech),
            ("Djinni", scan_djinni_miltech),
            ("Work.ua", lambda: scan_work_ua(["бпла", "miltech"])),
            ("Jooble API", lambda: scan_jooble("miltech")),
        ]
    else:
        tasks = [
            ("Robota.ua", scan_robota_ua_agro),
            ("Work.ua Агро", lambda: scan_work_ua(["https://www.work.ua/jobs-kyiv-agriculture/", "https://www.work.ua/jobs-kyiv-agriculture/?page=2", "агродрон", "сільгосптехніка", "агро менеджер"], "Work.ua")),
            ("AgroRobota", scan_agrorobota),
            ("Jooble API", lambda: scan_jooble("agro")),
        ]

    raw, errors, by_source = [], [], {}
    for name, fn in tasks:
        try:
            res = fn()
            clean_res = [x for x in res if not is_noise(x.get("title", ""), workspace)]
            by_source[name] = len(clean_res)
            raw.extend(clean_res)
        except Exception as e:
            by_source[name] = 0
            errors.append(f"{name}: {str(e)[:70]}")

    added = add_external_items(workspace, raw)
    now_str = storage.now_ymd_hm()
    return {"workspace": workspace, "scanned_raw": len(raw), "added": added, "by_source": by_source, "errors": errors, "time": now_str}
