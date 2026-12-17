# Single source of truth for JobBot v5.17: profile, master CV, prompts, stop-rules, labels.
# Security: NEVER store passwords, API keys, or tokens here — use .env / Render Environment Variables.

APP_VERSION = "5.17"
PROFILE_VERSION = "2026-12-17-v3"

TASK_LABELS = {
    "ai_triage": "Перевірка Потоку (Flash → AI)",
    "ai_enrich": "Дописування описів і повних текстів",
    "ai_rewrite": "Переписування листа",
    "re_triage": "Переоцінка активних вакансій (AI)",
    "check_links": "Перевірка живих посилань і дублів",
    "flash_discover": "Google-пошук вакансій (Flash)",
    "submit": "Відправка відгуків (DOU)",
    "fill_form": "Автозаповнення зовнішньої форми",
    "tailor_cv": "Адаптація PDF-резюме під вакансію",
    "render_cv_pdf": "Перегенерація PDF після відкату",
    "self_improve": "Self-Check + Self-Improve аудит",
    "tg_test": "Тест Telegram-сповіщення",
    "backup": "Резервна копія",
}

HR_STAGES = [
    "Подано",
    "Очікую",
    "Скринінг",
    "Інтерв'ю",
    "Тестове",
    "Офер",
    "Відмова",
]

CANDIDATE_CONTACT = {
    "full_name_en": "Mykhailo Zakharov",
    "full_name_uk": "Михайло Захаров",
    "first_name_en": "Mykhailo",
    "last_name_en": "Zakharov",
    "first_name_uk": "Михайло",
    "last_name_uk": "Захаров",
    "email": "mihakiev@gmail.com",
    "phone": "+380635827171",
    "phone_short": "063-582-71-71",
    "city_uk": "Київ",
    "city_en": "Kyiv, Ukraine",
    "linkedin": "",
    "telegram": "",
    "salary_monthly_usd": "2500",
    "salary_annual_usd": "30000",
    "start_date": "Immediately",
    "work_model": "Hybrid",
    "hear_about": "Other",
}

# Verified factual master CV matching resume.pdf — AI may ONLY reorder/emphasize, NEVER fabricate facts.
MASTER_CV = {
    "name": "MYKHAILO ZAKHAROV",
    "headline": "Operations Manager & UAV Project Manager",
    "contact": {
        "phone": "063-582-71-71",
        "email": "mihakiev@gmail.com",
        "location": "Kyiv, Ukraine",
    },
    "summary": (
        "Operations Manager with 5 years of experience in process optimization, logistics, and UAV fleet management. "
        "Built and recently sold an agricultural heavy-UAV service business, bringing hands-on field operations experience, "
        "B2B/B2G contract delivery, and a working understanding of ArduPilot/Mission Planner. Focused on structuring daily operations, "
        "reducing costs, and leading cross-functional teams in Defense Tech, UAV, and AgriTech. Builds custom AI-assisted dashboards "
        "and workflow automations (Python, Playwright, LLM pipelines) to keep execution transparent."
    ),
    "education": [
        {
            "school": "Academy of Labour, Social Relations and Tourism",
            "years": "2025-2026",
            "field": "Public Management and Administration",
            "degree": "Master's Degree",
        },
        {
            "school": "Academy of Labour, Social Relations and Tourism",
            "years": "2021-2025",
            "field": "Law",
            "degree": "Bachelor",
        },
        {
            "school": "Interregional Academy of Personnel Management",
            "years": "2019-2023",
            "field": "Journalism",
            "degree": "Bachelor",
        },
        {
            "school": "Kyiv Polytechnic Institute (KPI)",
            "years": "2017-2021",
            "field": "Advertising & PR",
            "degree": "Coursework",
        },
    ],
    "competencies": [
        "Operations Management & Crisis Turnaround",
        "Team Coordination & Cross-Functional Leadership",
        "UAV Fleet Logistics & Hands-on Field Operations",
        "B2B & B2G Negotiations, Partnerships & Contracts",
        "AI Dashboards & Workflow Automation",
        "Hands-on Technical Troubleshooting",
        "Software: DJI Terra (Adv.), ArduPilot / Mission Planner (Basic), Python, Playwright, LLM Pipelines, Google Sheets",
    ],
    "experience": [
        {
            "id": "agrodrone",
            "role": "FOUNDER & OWNER (SOLD)",
            "company": "AgroDroneTech",
            "years": "2022-2026",
            "bullets": [
                "Built, scaled, and recently exited an agricultural heavy-drone service business covering 16,000+ hectares per season.",
                "Led B2B and B2G negotiations, commercial partnerships, and service contracts for private farms and state-owned institutions.",
                "Organized end-to-end logistics, field deployment, and daily maintenance workflows for heavy-lift drones (DJI Agras T30, T40, T50).",
                "Performed hands-on hardware troubleshooting and coordinated field repairs to minimize fleet downtime.",
                "Designed and outfitted custom enclosed utility trailers and auxiliary field equipment for heavy UAV operations.",
            ],
        },
        {
            "id": "litay",
            "role": "COO / CRISIS OPERATIONS MANAGER",
            "company": "Litay",
            "years": "2024-2025",
            "bullets": [
                "Hired as a crisis operational manager to turn around a loss-making business, bringing it to stable profitability within 6 months.",
                "Executed cost-optimization initiatives, reducing operational expenses by ~30% while maintaining service quality.",
                "Restructured core workflows and modernized UAV fleet operations, increasing team throughput and reliability.",
                "Coordinated a cross-functional team of 12 specialists, aligning daily execution with clear operational targets.",
            ],
        },
        {
            "id": "purple_west",
            "role": "REGIONAL MANAGER",
            "company": "Purple West NGO",
            "years": "2022-2023",
            "bullets": [
                "Coordinated complex evacuations, transportation, and logistics for over 5,000 civilians and military personnel.",
                "Managed crisis communications and partnerships with military units, local authorities, and international donors (Japan, Israel).",
                "Oversaw distribution of humanitarian aid, equipment supply, and housing logistics for evacuees.",
            ],
        },
        {
            "id": "itk",
            "role": "RAILWAY LOGISTICS SPECIALIST",
            "company": "ITK",
            "years": "2020-2022",
            "bullets": [
                "Managed incoming freight logistics requests and maintained operational tracking records.",
                "Prepared and verified shipping documentation and operational accounting for railway cargo.",
                "Supported daily coordination between carriers, clients, and internal operations teams.",
            ],
        },
    ],
}

PROFILE_BRIEF = (
    "Кандидат: Михайло Захаров (Київ / Київська обл. або віддалено; впевнена ділова англійська; очікування $2400–2500+).\n"
    "Реальний бекграунд (5 років операційного, проєктного управління, логістики та бізнесу):\n"
    "- Власний бізнес із важкими агродронами (AgroDroneTech, 2022-2026), який побудував із нуля та нещодавно ПРОДАВ — тепер 100% фокусується на фултайм у MilTech як найактуальнішому та найперспективнішому напрямку. "
    "Обробка понад 16 000 га/сезон на DJI Agras T30/T40/T50, польова логістика, ремонти й ТО дронів, проєктування та збірка спецпричепів, реальні B2B/B2G переговори й договори.\n"
    "- Кризовий операційний менеджер / COO (2024-2025): був найнятий саме як антикризовий управлінець, щоб підняти збиткову компанію — навів порядок у команді з 12 людей, скоротив витрати на ~30% і вивів бізнес у плюс за 6 місяців.\n"
    "- Наскрізний досвід у логістиці, перевезеннях і партнерствах через увесь шлях: залізничні перевезення (ITK, 2020-2022), кризова логістика й робота з військовими та міжнародними донорами з Японії й Ізраїлю у 2022-2023 (Purple West NGO), польова логістика у власному бізнесі.\n"
    "- Дотичність до Defense Tech із 2022: польові випробування БПЛА, ремонти DJI Mavic, постачання техніки військовим через БФ, базово ArduPilot/Mission Planner. "
    "ВАЖЛИВО: у кандидата НЕМАЄ досвіду комерційних продажів у MilTech, закритих оборонних угод під NDA, роботи з Brave1, АОЗ, DOT-Chain чи процедурами держзакупівель МОУ.\n"
    "- Сильні сторони: практик (багато робить своїми руками), класно координує людей, уміє вести перемовини й читати договори (з досвіду бізнесу), "
    "самостійно створює дашборди та робочі автоматизації через AI (Python, LLM, Telegram/веб-інструменти). Юридична освіта та магістратура з держуправління дали ширший кругозір і розуміння законів та процесів.\n\n"
    "ЦІЛЬОВІ РОЛІ (підходять):\n"
    "- Operations Manager / Head of Operations / COO / Crisis Ops Manager\n"
    "- Project / Program Manager (операційні, виробничі, бізнес-, логістичні, UAV / Hardware / R&D проєкти). "
    "ВАЖЛИВИЙ ПРИНЦИП ОЦІНКИ PM: дивись на СУКУПНІСТЬ вимог! Інструменти на кшталт Jira, Confluence, Notion, Asana можна швидко опанувати в процесі — НЕ відсікай вакансію лише через Jira. "
    "Відсікай тільки тоді, коли обов'язково вимагається вузький хардовий досвід, якого не підробиш і швидко не вивчиш (наприклад, 2+ роки управління розробкою ПЗ / Embedded C++ / firmware / PCB-дизайном).\n"
    "- Key Account Manager / Partnerships / Contract Manager / BDM у загальному B2B/B2G або AgriTech (теплі переговори, супровід контрактів, БЕЗ вимоги обов'язкового досвіду оборонних продажів чи холодних дзвінків).\n\n"
    "ЖОРСТКО НЕ ПІДХОДЯТЬ (relevant=false):\n"
    "- Суворий MilTech Sales / Defense BDM, де ОБОВ'ЯЗКОВІ: досвід продажів саме в MilTech/оборонці, самостійно закриті оборонні угоди (NDA) або знання оборонних закупівель (АОЗ / МОУ / військові частини)\n"
    "- Ролі, де ОБОВ'ЯЗКОВА інженерна освіта або глибокий досвід RF Engineer / Electronic Engineer / PCB / Embedded C++ / Firmware / Mechanical Design / Domain-Driven Design / розробка ПЗ\n"
    "- Холодні дзвінки, SDR, BDR, Outbound Sales, телемаркетинг\n"
    "- Чисті закупівлі (Procurement / Supply Chain / категорійний менеджер / тендерний спеціаліст)\n"
    "- Впровадження чи розвиток корпоративних ERP/SAP-систем (TacERP, SAP, Odoo, 1C) та бюрократичні держ-ІТ ролі (Міністерство оборони / Міноборони)\n"
    "- HR, рекрутинг, SMM, маркетинг, PR, бухгалтерія, фінанси, юристи, кібербезпека\n"
    "- Junior, асистент, офіс-менеджер, робітничі професії, агроном, охорона/безпека, директор великого заводу\n"
    "- Компанія DroneUA; інші міста України без віддаленої роботи."
)

LETTER_RULES = (
    "ПРАВИЛА СУПРОВІДНОГО ЛИСТА (жива людська мова, індивідуально під кожну компанію на основі еталону кандидата):\n"
    "1. МОВА: Якщо опис вакансії АНГЛІЙСЬКОЮ — пиши СТРОГО АНГЛІЙСЬКОЮ (проста, впевнена, жива ділова англійська, 4-6 речень, у тому ж тоні, що еталон). "
    "Якщо опис українською — пиши живою розмовно-діловою українською (4-6 речень), як дорослий практик пише іншій людині, а не як чат-бот.\n"
    "2. ПОЧАТОК: українською завжди починай просто з «Вітаю!» (англійською — «Hi,» або «Hello,»). НІКОЛИ не пиши «Вітаю команду...», «Мене зацікавила вакансія...», «Бачу, вам потрібен...», 'I am thrilled/excited to apply', 'I am writing to express my interest'.\n"
    "3. ЕТАЛОН БАЗОВОГО ЛИСТА КАНДИДАТА (бери його за основу тону, ритму й подачі, адаптуючи середні 2-3 речення під конкретні задачі вакансії — НЕ копіюй сліпо слово в слово для нерелевантних ролей):\n"
    "   «Вітаю! Нещодавно продав власний бізнес із важкими агродронами, який побудував із нуля, і зараз хочу повністю сфокусуватись на фултайм-роботі у MilTech. "
    "Раніше мав проєктний досвід кризового операційного менеджера, де виводив збиткову компанію в плюс, тому синхронізація команд, зняття затримок і наведення ладу в процесах мені добре знайомі. "
    "За підходом я практик, звик вести кілька паралельних напрямів одночасно, вільно працюю із сучасними таск-трекерами, а для прозорого контролю задач сам збираю зручні дашборди та робочі автоматизації за допомогою AI. "
    "Завдяки практичному бекграунду з БПЛА та технікою швидко знаходжу спільну мову з виробничими командами. Резюме прикріпив. Буду радий зідзвонитись і обговорити деталі.»\n"
    "4. ІНДИВІДУАЛЬНА АДАПТАЦІЯ ПІД КОМПАНІЮ: витягни реальну суть задач саме цієї вакансії й комбінуй 2-3 найвлучніші факти з колоди кандидата (НЕ вивалюй всю біографію в один лист):\n"
    "   - Нещодавно продав власний бізнес із важкими агродронами, який побудував із нуля, і хоче повністю сфокусуватись на фултайм-роботі у MilTech (або в AgriTech для агро-вакансій).\n"
    "   - Мав проєктний досвід кризового операційного менеджера, де виводив збиткову компанію в плюс (синхронізація команд, зняття затримок, наведення ладу в процесах; НІКОЛИ не згадуй назву компанії «Літай» і уникай слабкого «мене наймали»).\n"
    "   - Практик: звик вести кілька паралельних напрямів, вільно працює із сучасними таск-трекерами, а для прозорого контролю задач сам збирає зручні дашборди та робочі автоматизації за допомогою AI.\n"
    "   - Практичний бекграунд із БПЛА, технікою та польовими випробуваннями, завдяки якому швидко знаходить спільну мову з виробничими командами (додавай, коли вакансія пов'язана з виробництвом, залізом, БПЛА або R&D).\n"
    "   - Наскрізний досвід у логістиці, перевезеннях і роботі з партнерами (від залізниці й волонтерки 22-го з міжнародними донорами до польової логістики власного бізнесу) — додавай під логістичні та партнерські ролі.\n"
    "   - Практична робота з договорами й B2G (з досвіду бізнесу, плюс юридична освіта й держуправління для ширшого розуміння процесів) — додавай під B2B/B2G та контрактні ролі.\n"
    "   - Впевнена англійська для робочої комунікації (НІКОЛИ не пиши літери «B2/C1», «Upper-Intermediate»).\n"
    "5. АНТИ-ШІ СТИЛЬ (КРИТИЧНО): НІКОЛИ не використовуй довгі тире «—» (став звичайну кому або крапку), НЕ пиши переліки цифр у дужках на кшталт «(12 людей, -30%, 6 місяців)», НЕ вживай канцеляризми («застосувати компетенції», «перезібрав процеси», «включно з розвитком технологічних рішень», 'leverage my skills', 'proven track record').\n"
    "6. ЧЕСНІСТЬ: КАТЕГОРИЧНО ЗАБОРОНЕНО вигадувати досвід із Brave1, АОЗ, DOT-Chain, закритими оборонними продажами під NDA, держзакупівлями МОУ, «річним контрактом», «сервісним центром», «керуванням інженерами», «пів року» або програмуванням.\n"
    "7. ФІНАЛ: короткий і впевнений, без зайвої невпевненості (укр: «Резюме прикріпив. Буду радий зідзвонитись і обговорити деталі.» / eng: «My resume is attached. Happy to jump on a quick call and discuss the details.»)."
)

# Extra hard-stop phrases checked inside FULL job descriptions (strictly unambiguous stops only)
FULL_DESC_HARD_STOPS = (
    "rf engineer", "радіочастотним інженером", "інженером-електронщиком",
    "electronic engineer", "pcb design", "embedded c++", "verilog", "fpga",
    "domain-driven design", "холодні дзвінки", "холодний пошук клієнтів",
    "tacerp", "інтеграція із sap", "інтеграція з sap", "впровадження erp",
    "erp-системи", "erp-систем", "sap erp", "odoo",
)


def _format_feedback_block(workspace, feedback):
    if not feedback or not isinstance(feedback, list):
        return ""
    relevant = [
        f for f in feedback
        if isinstance(f, dict)
        and (f.get("reason") or "").strip()
        and (not f.get("ws") or f.get("ws") == workspace)
    ][:12]
    if not relevant:
        return ""
    lines = []
    for f in relevant:
        title = (f.get("title") or "")[:90]
        reason = (f.get("reason") or "").strip()[:140]
        lines.append(f"- «{title}» -> причина відхилення: {reason}")
    return (
        "\nНЕЩОДАВНІ ВІДХИЛЕННЯ КАНДИДАТА (м'яке калібрування):\n"
        + "\n".join(lines)
        + "\nОБЕРЕЖНО: це орієнтир, а НЕ заборона на цілі категорії! Не відсікай сильні цільові вакансії "
        "(Operations Manager, UAV/Hardware PM, теплі B2B/B2G партнерства) лише через схожу назву; "
        "відхиляй тільки коли в новій вакансії реально повторюється вказана кандидатом проблема.\n"
    )


def build_prefilter_prompt(workspace, pack, feedback=None):
    import json
    fb_block = _format_feedback_block(workspace, feedback)
    return (
        f"Ти швидкий первинний фільтр вакансій (напрям: {workspace.upper()}).\n"
        f"{PROFILE_BRIEF}\n"
        f"{fb_block}\n"
        "Завдання: оціни кожну вакансію. Якщо є сумнів — краще залиш keep=true (її перевірить сильніша модель після завантаження повного опису). "
        "Відсікай (keep=false) очевидне сміття, нецільові сфери, суто інженерні/програмістські ролі, суворий MilTech Sales із закритими угодами під NDA, холодні дзвінки/SDR, HR, закупівлі, бухгалтерію, Junior, охорону або інші міста без віддаленки.\n"
        "Поверни ТІЛЬКИ валідний JSON-масив без пояснень:\n"
        '[{"id":"...","keep":true,"reason":"коротко 5-10 слів українською"}]\n\n'
        f"ВАКАНСІЇ:\n{json.dumps(pack, ensure_ascii=False)}"
    )


def build_deep_triage_prompt(workspace, pack, mode="triage", feedback=None):
    import json
    fb_block = _format_feedback_block(workspace, feedback)
    if mode == "triage":
        extra_mode = (
            "Оціни кожну вакансію на основі ПОВНОГО тексту опису за актуальним профілем. "
            "Якщо обов'язкові вимоги вимагають суто інженерної освіти/RF/PCB/Embedded, холодних дзвінків, чистих закупівель, "
            "або обов'язкового досвіду продажів у MilTech із закритими оборонними угодами під NDA та держзакупівлями — став relevant=false! "
            "Для PM-ролей оцінюй сукупність вимог: Jira/Notion/Asana не є стопом, якщо сама суть ролі операційна/проєктна і реальна для кандидата."
        )
    elif mode == "re_triage":
        extra_mode = (
            "ПЕРЕОЦІНКА НАЯВНИХ ВАКАНСІЙ за оновленими правилами профілю та новим живим стилем листів. "
            "Перевір кожну вакансію чесно по ПОВНОМУ тексту: якщо вона не підходить за новими жорсткими правилами (наприклад, обов'язкові продажі в MilTech під NDA, вузька інженерка, чисті закупівлі) — став relevant=false. "
            "Для релевантних онови точну оцінку ai_score (1-10/10), коротку суть, ключові вимоги, практичні поради та напиши свіжий живий супровідний лист за правилами."
        )
    else:
        extra_mode = "Онови короткий опис, підказки, ключові вимоги і напиши живий лист за правилами (якщо порожній або режим переписування) для цих вакансій."
    return (
        f"Ти кар'єрний асистент для пошуку роботи (напрям: {workspace.upper()}).\n"
        f"{PROFILE_BRIEF}\n"
        f"{fb_block}\n"
        f"{LETTER_RULES}\n\n"
        f"ЗАВДАННЯ: {extra_mode}\n"
        "Поверни ТІЛЬКИ чистий валідний JSON-масив (без markdown-обгорток, без вступного тексту) з такими полями для КОЖНОГО id:\n"
        '[\n'
        '  {\n'
        '    "id": "точний id із входу",\n'
        '    "relevant": true або false,\n'
        '    "ai_score": "наприклад 8/10",\n'
        '    "ai_summary": "2-3 конкретні речення українською: суть ролі, команда/продукт, формат і локація",\n'
        '    "ai_requirements": ["3-5 коротких ключових вимог з опису українською"],\n'
        '    "ai_tips": "1-2 конкретні поради: чому сильний збіг або які ризики/нюанси уточнити",\n'
        '    "cv_tweak": true або false,\n'
        '    "cv_note": "що саме підсвітити в резюме під цю роль (або порожньо)",\n'
        '    "letter": "готовий живий лист МОВОЮ ВАКАНСІЇ без довгих тире і ШІ-штампів (порожньо, якщо relevant=false)"\n'
        '  }\n'
        ']\n\n'
        f"ВАКАНСІЇ:\n{json.dumps(pack, ensure_ascii=False)}"
    )


def build_cv_tailor_prompt(job, master_cv, user_prompt="", current_cv=None):
    import json
    up = (user_prompt or "").strip()

    if up and isinstance(current_cv, dict) and current_cv.get("experience"):
        mode_block = (
            "РЕЖИМ ТОЧКОВОЇ ПРАВКИ (користувач переглянув CURRENT_CV і просить конкретні зміни):\n"
            f"ЗАПИТ КОРИСТУВАЧА: «{up}»\n"
            "- Виконай саме те, що просить користувач, спираючись на CURRENT_CV як на базу.\n"
            "- Збережи все інше з CURRENT_CV, чого користувач не просив змінювати.\n"
            "- Якщо користувач просить змінити мову (наприклад, на англійську чи українську) — переклади ВСІ поля (headline, summary, competencies, role, bullets) якісною живою мовою.\n"
            "- Заборонено вигадувати нові компанії, роки чи фейковий досвід — усі факти мають відповідати MASTER_CV.\n"
        )
        cur_block = f"\nCURRENT_CV (поточна версія, яку редагуємо):\n{json.dumps(current_cv, ensure_ascii=False)}\n"
    else:
        extra_req = f"\nДОДАТКОВІ ПОБАЖАННЯ КОРИСТУВАЧА (ОБОВ'ЯЗКОВО ВИКОНАЙ): «{up}»\n" if up else ""
        mode_block = (
            "РЕЖИМ АДАПТАЦІЇ ПІД ВАКАНСІЮ:\n"
            "- Перестав акценти, підніми найрелевантніші буліти вгору, переформулюй існуючі досягнення ближче до задач вакансії.\n"
            "- Якщо мова вакансії українська — пиши українською (якщо користувач не попросив інакше); якщо англійська — англійською.\n"
            f"{extra_req}"
        )
        cur_block = ""

    return (
        "Ти сильний кар'єрний редактор резюме (ATS + живий рекрутер).\n"
        f"{mode_block}\n"
        "ЖОРСТКІ ПРАВИЛА ЯКОСТІ ТА 1 СТОРІНКИ A4:\n"
        "1. ЧЕСНІСТЬ: ЗАБОРОНЕНО вигадувати компанії, роки, цифри, посади або інструменти, яких немає у MASTER_CV (жодних Brave1, АОЗ, DOT-Chain, оборонних продажів під NDA, програмування C++ чи керівництва R&D-інженерами).\n"
        "2. АНТИ-ШІ СТИЛЬ: пиши конкретно, сухо і по ділу, як сильний практик. ЗАБОРОНЕНО воду і штампи ('results-driven', 'dynamic leader', 'proven track record', 'synergy', 'leverage', 'висококваліфікований', 'цілеспрямований', 'ефективна комунікація'). Без довгих тире «—».\n"
        "3. ЖОРСТКИЙ ЛІМІТ НА 1 СТОРІНКУ A4:\n"
        "   - headline: 3-6 слів.\n"
        "   - summary: максимум 3 короткі речення (40-55 слів).\n"
        "   - competencies: 6-7 коротких пунктів (по 3-6 слів).\n"
        "   - experience: до 4 місць роботи, по 3 (максимум 4) короткі буліти на кожне місце (кожен буліт до 16-20 слів, з реальними цифрами там, де вони є).\n"
        "4. НІКОЛИ не пиши 'B2/C1' — пиши 'Fluent Business English' або 'Впевнена ділова англійська'.\n\n"
        "Поверни ТІЛЬКИ валідний JSON-об'єкт (без markdown-обгорток):\n"
        '{\n'
        '  "lang": "en" або "uk",\n'
        '  "headline": "підзаголовок під посаду (3-6 слів)",\n'
        '  "summary": "короткий профіль (до 3 речень, строго на реальних фактах)",\n'
        '  "competencies": ["6-7 коротких релевантних компетенцій"],\n'
        '  "experience": [\n'
        '    {"role": "...", "company": "...", "years": "...", "bullets": ["3-4 короткі сильні буліти"]}\n'
        '  ],\n'
        '  "changes_uk": ["2-4 короткі пункти українською: що саме змінив у цій версії"]\n'
        '}\n\n'
        f"ВАКАНСІЯ:\nTitle: {job.get('title','')}\nSummary: {job.get('ai_summary','')}\nCV note: {job.get('cv_note','')}\n"
        f"Full description:\n{(job.get('full_desc') or job.get('desc') or '')[:2800]}\n"
        f"{cur_block}\n"
        f"MASTER_CV (джерело правди):\n{json.dumps(master_cv, ensure_ascii=False)}"
    )
