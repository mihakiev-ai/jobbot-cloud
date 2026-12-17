import asyncio, base64, html, os, re
import config, storage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESUMES_DIR = os.path.join(BASE_DIR, "resumes")
GENERATED_DIR = os.path.join(RESUMES_DIR, "generated")

_UA_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ye",
    "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "yi", "й": "y", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ь": "",
    "ю": "yu", "я": "ya", "ы": "y", "э": "e", "ё": "yo", "ъ": "",
}

UK_EDUCATION = [
    {
        "school": "Академія праці, соціальних відносин і туризму (АПСВТ)",
        "years": "2025-2026",
        "field": "Публічне управління та адміністрування",
        "degree": "Магістр",
    },
    {
        "school": "Академія праці, соціальних відносин і туризму (АПСВТ)",
        "years": "2021-2025",
        "field": "Право",
        "degree": "Бакалавр",
    },
    {
        "school": "Міжрегіональна Академія управління персоналом (МАУП)",
        "years": "2019-2023",
        "field": "Журналістика",
        "degree": "Бакалавр",
    },
    {
        "school": "КПІ ім. Ігоря Сікорського",
        "years": "2017-2021",
        "field": "Реклама та зв'язки з громадськістю",
        "degree": "Неповна вища",
    },
]


def _translit_slug(text, fallback=""):
    raw = (text or "").strip().lower()
    out = []
    for ch in raw:
        if ch in _UA_TRANSLIT:
            out.append(_UA_TRANSLIT[ch])
        elif ("a" <= ch <= "z") or ("0" <= ch <= "9"):
            out.append(ch)
        else:
            out.append("_")
    slug = re.sub(r"_+", "_", "".join(out)).strip("_")
    slug = slug[:28].strip("_")
    return slug or str(fallback or "job")


def list_available_resumes():
    """Lists main resume.pdf + any user-added PDFs in resumes/."""
    os.makedirs(RESUMES_DIR, exist_ok=True)
    os.makedirs(GENERATED_DIR, exist_ok=True)
    found = []
    main_p = os.path.join(BASE_DIR, "resume.pdf")
    if os.path.exists(main_p):
        found.append("resume.pdf")
    for fn in sorted(os.listdir(RESUMES_DIR)):
        if fn.lower().endswith(".pdf") and os.path.isfile(os.path.join(RESUMES_DIR, fn)):
            rel = f"resumes/{fn}"
            if rel not in found:
                found.append(rel)
    if not found:
        found.append("resume.pdf")
    return {"files": found, "default": found[0]}


def resolve_resume_path(rel_or_abs=""):
    if rel_or_abs:
        if os.path.isabs(rel_or_abs) and os.path.exists(rel_or_abs):
            return rel_or_abs
        cand = os.path.join(BASE_DIR, rel_or_abs)
        if os.path.exists(cand):
            return cand
    for fallback in (
        os.path.join(BASE_DIR, "resume.pdf"),
        os.path.join(RESUMES_DIR, "resume_main.pdf"),
    ):
        if os.path.exists(fallback):
            return fallback
    return os.path.join(BASE_DIR, "resume.pdf")


def sync_pdf_to_cloud(rel_path, abs_path=None):
    """Uploads PDF bytes (base64) into Redis so Cloud Dashboard can preview PDFs directly."""
    p = abs_path or resolve_resume_path(rel_path)
    if not p or not os.path.isfile(p):
        return False
    try:
        raw = open(p, "rb").read()
        if len(raw) > 2_500_000:
            return False
        b64 = base64.b64encode(raw).decode("ascii")
        storage.save_cv_blob(rel_path, b64)
        return True
    except Exception:
        return False


def sync_all_existing_pdfs():
    """Ensures base resume.pdf, resumes/*.pdf and recent generated CVs are viewable from the Cloud UI."""
    meta = list_available_resumes()
    for rel in meta.get("files") or []:
        sync_pdf_to_cloud(rel)
    if os.path.isdir(GENERATED_DIR):
        gen_files = sorted(
            [fn for fn in os.listdir(GENERATED_DIR) if fn.lower().endswith(".pdf")],
            key=lambda fn: os.path.getmtime(os.path.join(GENERATED_DIR, fn)),
            reverse=True,
        )[:25]
        for fn in gen_files:
            rel = f"resumes/generated/{fn}"
            sync_pdf_to_cloud(rel, os.path.join(GENERATED_DIR, fn))


def render_cv_html(tailored=None, master_cv=None, preview=False):
    master = master_cv or config.MASTER_CV
    t = tailored if isinstance(tailored, dict) and tailored else {}
    lang = (t.get("lang") or "en").lower()
    is_uk = lang.startswith("uk")

    L = {
        "contact": "КОНТАКТИ" if is_uk else "CONTACT",
        "education": "ОСВІТА" if is_uk else "EDUCATION",
        "competencies": "КЛЮЧОВІ КОМПЕТЕНЦІЇ" if is_uk else "CORE COMPETENCIES",
        "summary": "ПРОФЕСІЙНИЙ ПРОФІЛЬ" if is_uk else "PROFESSIONAL SUMMARY",
        "experience": "ДОСВІД РОБОТИ" if is_uk else "WORK EXPERIENCE",
    }

    name = html.escape("МИХАЙЛО ЗАХАРОВ" if is_uk else master["name"])
    headline = html.escape(t.get("headline") or master["headline"])
    summary = html.escape(t.get("summary") or master["summary"])
    phone = html.escape(master["contact"]["phone"])
    email = html.escape(master["contact"]["email"])
    loc = html.escape("Київ, Україна" if is_uk else master["contact"].get("location", "Kyiv, Ukraine"))

    comps = t.get("competencies") or master["competencies"]
    comp_html = "".join(f"<li>{html.escape(str(c))}</li>" for c in comps[:8])

    edu_src = t.get("education") or (UK_EDUCATION if is_uk else master["education"])
    edu_html = ""
    for e in edu_src:
        if not isinstance(e, dict):
            continue
        edu_html += (
            f'<div class="edu-item">'
            f'<div class="edu-school">{html.escape(str(e.get("school","")))}</div>'
            f'<div class="edu-meta">{html.escape(str(e.get("years","")))} | {html.escape(str(e.get("field","")))}</div>'
            f'<div class="edu-deg">{html.escape(str(e.get("degree","")))}</div>'
            f'</div>'
        )

    exps = t.get("experience") or master["experience"]
    exp_html = ""
    for ex in exps[:5]:
        if not isinstance(ex, dict):
            continue
        bullets = "".join(f"<li>{html.escape(str(b))}</li>" for b in (ex.get("bullets") or [])[:5])
        role_s = html.escape(str(ex.get("role", "")))
        comp_s = html.escape(str(ex.get("company", "")))
        head_s = f"{role_s} | {comp_s}" if (role_s and comp_s) else (role_s or comp_s)
        exp_html += (
            f'<div class="exp-item">'
            f'<div class="exp-head">'
            f'<span class="exp-role">{head_s}</span>'
            f'<span class="exp-years">{html.escape(str(ex.get("years","")))}</span>'
            f'</div>'
            f'<ul class="exp-bullets">{bullets}</ul>'
            f'</div>'
        )

    preview_css = """
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: #0F172A; overflow: hidden;
  }
  .preview-stage {
    width: 100%; height: 100%; overflow-y: auto; overflow-x: hidden;
    display: flex; justify-content: center; align-items: flex-start;
    padding: 0;
  }
  .sheet-holder { position: relative; overflow: hidden; flex-shrink: 0; }
  .sheet {
    transform-origin: top left;
    box-shadow: 0 8px 28px rgba(0,0,0,.45);
  }
""" if preview else """
  @page { size: A4; margin: 0; }
  html, body { margin: 0; padding: 0; background: #ffffff; }
"""

    preview_js = """
<script>
(function(){
  const W = 794, H = 1123;
  function fit() {
    const holder = document.getElementById('holder');
    const sheet = document.getElementById('sheet');
    if (!holder || !sheet) return;
    const avail = Math.max(200, document.documentElement.clientWidth);
    const s = avail / W;
    sheet.style.transform = 'scale(' + s + ')';
    holder.style.width = Math.round(W * s) + 'px';
    const realH = Math.max(H, sheet.scrollHeight);
    holder.style.height = Math.round(realH * s) + 'px';
  }
  window.addEventListener('resize', fit);
  window.addEventListener('load', fit);
  fit();
})();
</script>""" if preview else ""

    sheet_inner = f"""
  <div class="sheet" id="sheet">
    <div class="top-bar"></div>
    <div class="wrap">
      <div class="left">
        <div class="sec-title">{L["contact"]}</div>
        <div class="contact-line">{phone}</div>
        <div class="contact-line">{email}</div>
        <div class="contact-line">{loc}</div>

        <div class="sec-title">{L["education"]}</div>
        {edu_html}

        <div class="sec-title">{L["competencies"]}</div>
        <ul class="comp-list">{comp_html}</ul>
      </div>
      <div class="right">
        <h1>{name}</h1>
        <div class="headline">{headline}</div>

        <div class="sec-title">{L["summary"]}</div>
        <p class="summary">{summary}</p>

        <div class="sec-title">{L["experience"]}</div>
        {exp_html}
      </div>
    </div>
  </div>"""

    body_content = f'<div class="preview-stage"><div class="sheet-holder" id="holder">{sheet_inner}</div></div>{preview_js}' if preview else sheet_inner

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  {preview_css}
  .sheet {{
    width: 794px; min-height: 1123px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #2c2a29; background: #ffffff; font-size: 12.2px; line-height: 1.38;
  }}
  .top-bar {{ height: 38px; background: #97A6B9; width: 100%; }}
  .wrap {{ display: flex; padding: 34px 38px 30px 38px; gap: 30px; }}
  .left {{ width: 32%; border-right: 1px solid #e2e8f0; padding-right: 22px; }}
  .right {{ width: 68%; }}
  h1 {{ font-size: 26px; font-weight: 800; letter-spacing: 0.6px; color: #241D19; line-height: 1.1; }}
  .headline {{ font-size: 14.5px; font-weight: 600; color: #546478; margin: 5px 0 14px; }}
  .sec-title {{
    font-size: 12.3px; font-weight: 800; letter-spacing: 0.8px; color: #353535;
    border-bottom: 1.5px solid #97A6B9; padding-bottom: 3px; margin: 15px 0 8px;
    text-transform: uppercase;
  }}
  .left .sec-title:first-child {{ margin-top: 2px; }}
  .contact-line {{ font-size: 11.8px; margin-bottom: 4px; color: #353535; word-break: break-word; }}
  .edu-item {{ margin-bottom: 9px; }}
  .edu-school {{ font-weight: 700; font-size: 11.2px; color: #241D19; }}
  .edu-meta {{ font-size: 10.7px; color: #555; }}
  .edu-deg {{ font-size: 10.7px; color: #546478; font-weight: 600; }}
  .comp-list {{ padding-left: 15px; font-size: 11.2px; }}
  .comp-list li {{ margin-bottom: 4px; }}
  .summary {{ font-size: 12px; color: #333; margin-bottom: 6px; text-align: left; }}
  .exp-item {{ margin-bottom: 11px; }}
  .exp-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-bottom: 3px; }}
  .exp-role {{ font-weight: 800; font-size: 12.2px; color: #241D19; }}
  .exp-years {{ font-size: 11px; font-weight: 600; color: #546478; white-space: nowrap; }}
  .exp-bullets {{ padding-left: 16px; font-size: 11.7px; }}
  .exp-bullets li {{ margin-bottom: 3.5px; }}
</style>
</head>
<body>
{body_content}
</body>
</html>"""


async def _html_to_pdf_async(html_str, out_pdf):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page(viewport={"width": 794, "height": 1123})
            await page.set_content(html_str, wait_until="networkidle")
            await page.pdf(path=out_pdf, format="A4", print_background=True, margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        finally:
            await browser.close()


def build_tailored_pdf(job_id, company_hint, tailored_data):
    os.makedirs(GENERATED_DIR, exist_ok=True)
    slug = _translit_slug(company_hint, fallback=str(job_id))
    tail_id = str(job_id)[-6:]
    fname = f"CV_{slug}_{tail_id}.pdf" if not slug.endswith(tail_id) else f"CV_{slug}.pdf"
    out_abs = os.path.join(GENERATED_DIR, fname)
    rel_path = f"resumes/generated/{fname}"
    html_str = render_cv_html(tailored_data, preview=False)
    asyncio.run(_html_to_pdf_async(html_str, out_abs))
    sync_pdf_to_cloud(rel_path, out_abs)
    return rel_path, out_abs
