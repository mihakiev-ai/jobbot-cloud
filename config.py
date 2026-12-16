# Single source of truth for JobBot v5.0: profile, master CV, prompts, stop-rules, labels.

APP_VERSION = "5.0"

TASK_LABELS = {
    "ai_triage": "Перевірка Потоку (Flash → AI)",
    "ai_enrich": "Дописування описів і повних текстів",
    "ai_rewrite": "Переписування листа",
    "flash_discover": "Google-пошук вакансій (Flash)",
    "submit": "Відправка відгуків (DOU)",
    "fill_form": "Автозаповнення зовнішньої форми",
    "tailor_cv": "Адаптація PDF-резюме під вакансію",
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
        "As the founder of an agricultural drone business, I bring hands-on field operations experience, B2B/B2G contract delivery, "
        "and a working understanding of ArduPilot/Mission Planner. Focused on structuring daily operations, reducing costs, "
        "and leading cross-functional teams in Defense Tech, UAV, and AgriTech. Built custom AI-assisted automation pipelines "
        "(Python, Playwright, LLM workflows, Google Sheets) to streamline operational reporting."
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
        "Operations Management & Process Optimization",
        "Team Leadership & Cross-Functional Coordination",
        "UAV Fleet Logistics & Field Operations",
        "B2B & B2G Stakeholder Relations & Contracts",
        "AI Integration & Workflow Automation",
        "Hands-on Technical Troubleshooting",
        "Software: DJI Terra (Adv.), ArduPilot / Mission Planner (Basic), Python, Playwright, LLM Pipelines, Google Sheets",
    ],
    "experience": [
        {
            "id": "agrodrone",
            "role": "FOUNDER & OWNER",
            "company": "AgroDroneTech",
            "years": "2022-2026",
            "bullets": [
                "Built and scaled an agricultural drone service business from scratch, covering 16,000+ hectares per season.",
                "Managed B2B and B2G commercial partnerships and crop spraying contracts for private farms and state-owned enterprises.",
                "Organized logistics, field deployment, and daily maintenance workflows for heavy-lift drones (DJI Agras T30, T40, T50).",
                "Performed hands-on hardware troubleshooting and coordinated field repairs to minimize fleet downtime.",
                "Designed and outfitted custom enclosed utility trailers and auxiliary field equipment for heavy UAV operations.",
            ],
        },
        {
            "id": "litay",
            "role": "COO (CHIEF OPERATING OFFICER)",
            "company": "Litay",
            "years": "2024-2025",
            "bullets": [
                "Directed a comprehensive operational turnaround, bringing the business from loss-making to profitability within 6 months.",
                "Executed cost-optimization initiatives, reducing operational expenses by ~30% while maintaining service quality.",
                "Restructured core workflows and modernized UAV fleet operations, increasing team throughput and reliability.",
                "Managed a cross-functional team of 12 specialists, aligning daily execution with company targets.",
            ],
        },
        {
            "id": "purple_west",
            "role": "REGIONAL MANAGER",
            "company": "Purple West NGO",
            "years": "2022-2023",
            "bullets": [
                "Coordinated complex evacuations and logistics for over 5,000 civilians and military personnel.",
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
    "Кандидат: Михайло Захаров (Київ / Київська обл. або віддалено; вільно володіє діловою англійською; очікування $2400+).\n"
    "Досвід (5 років операційного та проєктного управління):\n"
    "- COO у «Літай» (2024-2025): команда 12 людей, скорочення операційних витрат на ~30%, вивід бізнесу в прибуток за 6 місяців.\n"
    "- Засновник AgroDroneTech (2022-2026): важкі БПЛА DJI Agras T30/T40/T50 (>16 000 га/сезон), B2B та B2G контракти, польова логістика, "
    "організація ремонтів і ТО дронів, проєктування і збірка спецпричепів та польового обладнання під важкі БПЛА.\n"
    "- Defense Tech із 2022: польові випробування БПЛА, постачання техніки військовим, розуміння ринку Brave1/АОЗ/DOT-Chain, базово ArduPilot/Mission Planner.\n"
    "- Регіональний менеджер Purple West NGO (2022-2023): логістика та координація з військовими й міжнародними донорами (Японія, Ізраїль).\n"
    "- Спеціаліст із залізничної логістики ITK (2020-2022). Освіта: юрист (бакалавр) + магістратура держуправління (АПСВТ). "
    "Практичний досвід AI-автоматизації робочих процесів (Python, LLM-пайплайни).\n\n"
    "ЦІЛЬОВІ РОЛІ (підходять):\n"
    "- Operations Manager / Head of Operations / COO\n"
    "- Project / Program Manager (R&D, Hardware, UAV, AgriTech, виробничі або бізнес-проєкти) — БЕЗ вимоги глибокого інженерного бекграунду\n"
    "- Key Account Manager / BDM / Partnerships / Technical Sales (теплі B2B/B2G партнерства, контракти)\n\n"
    "ЖОРСТКО НЕ ПІДХОДЯТЬ (relevant=false):\n"
    "- Ролі, де у вимогах ОБОВ'ЯЗКОВА інженерна освіта або досвід RF Engineer / Electronic Engineer / PCB / Embedded C++ / Hardware Design / Mechanical Design / Systems Engineer (глибокий) / Domain-Driven Design\n"
    "- Холодні дзвінки, SDR, BDR, Outbound Sales, телемаркетинг\n"
    "- Чисті закупівлі (Procurement / Supply Chain / категорійний менеджер / тендерний спеціаліст)\n"
    "- Впровадження чи розвиток корпоративних ERP/SAP-систем (TacERP, SAP, Odoo, 1C) та бюрократичні держ-ІТ ролі (Міністерство оборони / Міноборони)\n"
    "- HR, рекрутинг, SMM, маркетинг, PR, бухгалтерія, фінанси, юристи, кібербезпека\n"
    "- Junior, асистент, офіс-менеджер, робітничі професії, агроном, охорона/безпека, директор великого заводу\n"
    "- Компанія DroneUA; інші міста України без віддаленої роботи."
)

LETTER_RULES = (
    "ПРАВИЛА СУПРОВІДНОГО ЛИСТА (дотримуватись жорстко):\n"
    "1. Жива, природна ділова українська від першої особи (3-5 речень) без ШІ-штампів і канцеляризмів.\n"
    "2. НЕ переказуй всю біографію — обери 2-3 найсильніші факти, які б'ють точно в задачі саме цієї вакансії.\n"
    "3. Починай просто: «Добрий день!» або «Вітаю!» і одразу до суті.\n"
    "4. ПРО АНГЛІЙСЬКУ: НІКОЛИ не пиши літери рівнів на кшталт «B2/C1», «B2-C1», «Upper-Intermediate/Advanced». "
    "Якщо для ролі важлива англійська, пиши природно без літер, наприклад: «Вільно володію діловою англійською, тож зможу без бар'єрів координувати проєкти...».\n"
    "5. ЗАБОРОНЕНІ ШТАМПИ: «Вітаю команду...», «Мене зацікавила вакансія...», «готовий застосувати свої компетенції...», "
    "«включно з розвитком технологічних рішень», «допомагають ефективно вести...».\n"
    "6. ЗАБОРОНЕНІ СЛОВА: «річний контракт», «сервісний центр», «керування інженерами», «пів року».\n"
    "7. Завершуй спокійно в 1 коротке речення (наприклад: «Резюме додав, буду радий обговорити деталі.»)."
)

# Extra hard-stop phrases checked inside FULL job descriptions (not just titles)
FULL_DESC_HARD_STOPS = (
    "rf engineer", "радіочастотним інженером", "інженером-електронщиком",
    "electronic engineer", "pcb design", "embedded c++", "verilog", "fpga",
    "domain-driven design", "холодні дзвінки", "холодний пошук клієнтів",
    "tacerp", "інтеграція із sap", "інтеграція з sap", "впровадження erp",
    "erp-системи", "erp-систем", "sap erp", "odoo",
)


def build_prefilter_prompt(workspace, pack):
    import json
    return (
        f"Ти швидкий первинний фільтр вакансій (напрям: {workspace.upper()}).\n"
        f"{PROFILE_BRIEF}\n\n"
        "Завдання: оціни кожну вакансію. Якщо є сумнів — краще залиш keep=true (її перевірить сильніша модель після завантаження повного опису). "
        "Відсікай (keep=false) очевидне сміття, нецільові сфери, суто інженерні/програмістські ролі, холодні дзвінки/SDR, HR, закупівлі, бухгалтерію, Junior, охорону або інші міста без віддаленки.\n"
        "Поверни ТІЛЬКИ валідний JSON-масив без пояснень:\n"
        '[{"id":"...","keep":true,"reason":"коротко 5-10 слів українською"}]\n\n'
        f"ВАКАНСІЇ:\n{json.dumps(pack, ensure_ascii=False)}"
    )


def build_deep_triage_prompt(workspace, pack, mode="triage"):
    import json
    extra_mode = (
        "Оціни кожну вакансію на основі ПОВНОГО тексту опису (якщо в описі вимагається суто інженерна освіта, RF/PCB/Embedded інженерія, холодні дзвінки чи закупівлі — став relevant=false!)."
        if mode == "triage"
        else "Онови короткий опис, підказки, ключові вимоги і лист (якщо порожній або режим переписування) для цих вакансій."
    )
    return (
        f"Ти кар'єрний асистент для пошуку роботи (напрям: {workspace.upper()}).\n"
        f"{PROFILE_BRIEF}\n\n"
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
        '    "letter": "готовий лист українською (або порожньо, якщо relevant=false)"\n'
        '  }\n'
        ']\n\n'
        f"ВАКАНСІЇ:\n{json.dumps(pack, ensure_ascii=False)}"
    )


def build_cv_tailor_prompt(job, master_cv):
    import json
    return (
        "Ти професійний кар'єрний редактор резюме (ATS + живий рекрутер).\n"
        "КРИТИЧНЕ ПРАВИЛО: ЗАБОРОНЕНО вигадувати нові компанії, роки, цифри, посади або інструменти, яких немає у MASTER_CV! "
        "Ти можеш ТІЛЬКИ переставляти акценти, переформульовувати існуючі досягнення ближче до мови вакансії, "
        "піднімати найрелевантніші буліти вгору та прибирати зайве, щоб резюме ідеально вмістилося на 1 сторінку A4.\n"
        "Мова резюме: англійська (якщо заголовок/опис вакансії переважно англійською або це міжнародний DefTech) або українська — обирай ту, яка природніша під цю вакансію (за замовчуванням English, як у базовому CV).\n"
        "Ніколи не пиши 'B2/C1' — якщо згадуєш англійську, пиши 'Fluent Business English'.\n\n"
        "Поверни ТІЛЬКИ валідний JSON-об'єкт:\n"
        '{\n'
        '  "lang": "en" або "uk",\n'
        '  "headline": "адаптований підзаголовок під посаду (3-7 слів)",\n'
        '  "summary": "адаптований професійний профіль (3-4 речення, строго на реальних фактах)",\n'
        '  "competencies": ["6-7 найрелевантніших компетенцій з MASTER_CV у пріоритетному порядку"],\n'
        '  "experience": [\n'
        '    {"role": "...", "company": "...", "years": "...", "bullets": ["3-4 найсильніші буліти"]}\n'
        '  ],\n'
        '  "changes_uk": ["3-4 короткі пункти українською: що саме змінив під цю вакансію"]\n'
        '}\n\n'
        f"ВАКАНСІЯ:\nTitle: {job.get('title','')}\nSummary: {job.get('ai_summary','')}\nCV note: {job.get('cv_note','')}\n"
        f"Full description:\n{(job.get('full_desc') or job.get('desc') or '')[:3200]}\n\n"
        f"MASTER_CV:\n{json.dumps(master_cv, ensure_ascii=False)}"
    )
