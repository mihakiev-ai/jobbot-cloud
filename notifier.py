import os, re
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _read_env_val(name):
    val = (os.environ.get(name) or "").strip().strip('"').strip("'")
    if val:
        return val
    env_p = os.path.join(BASE_DIR, ".env")
    if os.path.exists(env_p):
        for line in open(env_p, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if line.startswith(f"{name}="):
                v = line.split("=", 1)[1].strip().strip('"').strip("'")
                if v:
                    return v
    return ""


def get_tg_creds():
    return _read_env_val("TELEGRAM_BOT_TOKEN"), _read_env_val("TELEGRAM_CHAT_ID")


def is_configured():
    tok, cid = get_tg_creds()
    return bool(tok and cid)


def _esc_html(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def send_message(text, disable_preview=True):
    tok, cid = get_tg_creds()
    if not tok or not cid:
        return {"ok": False, "error": "Не задано TELEGRAM_BOT_TOKEN або TELEGRAM_CHAT_ID у .env"}
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            json={
                "chat_id": cid,
                "text": text[:4000],
                "parse_mode": "HTML",
                "disable_web_page_preview": disable_preview,
            },
            timeout=12,
        )
        if r.status_code == 200 and r.json().get("ok"):
            return {"ok": True, "error": ""}
        return {"ok": False, "error": f"HTTP {r.status_code}: {r.text[:160]}"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:140]}


def parse_score_num(score_str):
    m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10", str(score_str or ""))
    if m:
        return float(m.group(1))
    return 0.0


def notify_top_jobs(ws, jobs, min_score=8.0):
    """Sends Telegram pings for newly triaged high-scoring vacancies (not yet notified). Returns list of notified job IDs."""
    if not is_configured():
        return []
    dash_url = _read_env_val("CLOUD_URL") or "https://jobbot-cloud-bcfb.onrender.com"
    notified_ids = []
    for j in jobs:
        if j.get("tg_notified"):
            continue
        if j.get("status") not in ("ready_to_send", "external_pending"):
            continue
        sc = parse_score_num(j.get("ai_score"))
        if sc < min_score:
            continue
        title = _esc_html(j.get("title") or "Вакансія")
        src = _esc_html(j.get("source") or "")
        summary = _esc_html((j.get("ai_summary") or "")[:320])
        tips = _esc_html((j.get("ai_tips") or "")[:200])
        link = j.get("real_url") or j.get("url") or dash_url
        msg = (
            f"🔥 <b>Топ-вакансія [{ws.upper()}] — {j.get('ai_score')}</b>\n"
            f"<b>{title}</b>\n"
            f"<i>Джерело: {src}</i>\n\n"
            f"{summary}\n"
        )
        if tips:
            msg += f"\n💡 {tips}\n"
        msg += f'\n🔗 <a href="{_esc_html(link)}">Вакансія</a>  ·  📊 <a href="{_esc_html(dash_url)}">Дашборд</a>'
        res = send_message(msg)
        if res["ok"]:
            notified_ids.append(str(j["id"]))
    return notified_ids


def notify_daily_digest(report):
    if not is_configured() or not isinstance(report, dict):
        return {"ok": False, "error": "Telegram не налаштовано"}
    dash_url = _read_env_val("CLOUD_URL") or "https://jobbot-cloud-bcfb.onrender.com"
    lines = [f"🧠 <b>JobBot Daily Self-Check &amp; Self-Improve</b> ({_esc_html(report.get('generated_at',''))})"]

    health = report.get("health") or []
    if health:
        lines.append("\n<b>📡 Здоров'я системи:</b>")
        for h in health[:6]:
            lines.append(f"• {_esc_html(h)}")

    fups = report.get("followups") or []
    if fups:
        lines.append(f"\n<b>⏰ Нагадування (follow-up, {len(fups)}):</b>")
        for f in fups[:4]:
            lines.append(f"• {_esc_html(f.get('title','')[:65])} ({f.get('days',0)} дн.)")

    tips = report.get("suggestions") or []
    if tips:
        lines.append("\n<b>🚀 Пропозиції з покращення:</b>")
        for i, t in enumerate(tips[:5], 1):
            lines.append(f"{i}. {_esc_html(t)}")

    lines.append(f'\n📊 <a href="{_esc_html(dash_url)}">Відкрити дашборд</a>')
    return send_message("\n".join(lines))


def send_test_ping():
    return send_message("✅ <b>JobBot v5.0 підключено!</b>\nТепер сюди приходитимуть топові вакансії (8+/10) та щоденний дайджест Self-Check / Self-Improve.")
