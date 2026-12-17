import base64, gzip, json, os, threading, time
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import config, cv_builder, notifier, scanner, storage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_HTML = os.path.join(BASE_DIR, "ui_v5.html")

DEFAULT_QUOTA = {
    "max_usage_pct": 60, "window_hours": 5, "window_capacity_est": 20,
    "request_timestamps": [], "cooldown_until": None, "auto_scan_hour": 8,
    "last_auto_scan_date": "", "last_scan_report": {}, "resume_workspaces": [],
}

LOCK = threading.Lock()
STATE_FLAGS = {"scan_miltech": False, "scan_agro": False, "ai_running": False, "send_running": False}


def _compute_quota_status(q_raw):
    q = dict(q_raw) if isinstance(q_raw, dict) else DEFAULT_QUOTA.copy()
    for k, v in DEFAULT_QUOTA.items():
        q.setdefault(k, v)
    now = storage.now_kyiv()
    win_h = int(q.get("window_hours", 5))
    cutoff = now - timedelta(hours=win_h)
    valid_ts = []
    for t in q.get("request_timestamps", []):
        try:
            if datetime.fromisoformat(t) > cutoff:
                valid_ts.append(t)
        except Exception:
            pass
    q["request_timestamps"] = valid_ts
    if q.get("cooldown_until"):
        try:
            if now >= datetime.fromisoformat(q["cooldown_until"]):
                q["cooldown_until"] = None
        except Exception:
            q["cooldown_until"] = None
    cap = max(2, int(q.get("window_capacity_est", 20)))
    pct = max(10, min(100, int(q.get("max_usage_pct", 60))))
    allowed = max(1, int(cap * (pct / 100.0)))
    used = len(valid_ts)
    next_slot = q.get("cooldown_until")
    if not next_slot and used >= allowed and valid_ts:
        next_slot = (min(datetime.fromisoformat(t) for t in valid_ts) + timedelta(hours=win_h, minutes=1)).isoformat()
    q.update({
        "used_5h": used, "allowed_5h": allowed,
        "can_use_ai": (q.get("cooldown_until") is None and used < allowed),
        "next_slot": next_slot,
    })
    return q


def get_quota_status():
    return _compute_quota_status(storage.get_json("quota", DEFAULT_QUOTA.copy()))


def _slim_jobs_for_ui(jobs):
    """Strips heavy unused blobs (full_desc of rejected cards, nested CV JSON dicts) on the fly to make /api/state ~5x smaller."""
    out = []
    for j in jobs or []:
        if not isinstance(j, dict):
            continue
        st = j.get("status")
        if st == "rejected":
            out.append({
                "id": j.get("id"),
                "status": st,
                "source": j.get("source"),
                "source_type": j.get("source_type"),
                "title": j.get("title"),
                "url": j.get("url"),
                "real_url": j.get("real_url"),
                "ai_score": j.get("ai_score"),
                "ai_summary": j.get("ai_summary"),
                "reject_reason": j.get("reject_reason", ""),
                "found_at": j.get("found_at"),
            })
        else:
            c = dict(j)
            if "cv_tailored_data" in c:
                c["cv_tailored_data"] = bool(c["cv_tailored_data"])
            if "cv_prev_data" in c:
                c["cv_prev_data"] = bool(c["cv_prev_data"])
            out.append(c)
    return out


def enqueue_unique(task_type, ws="miltech", payload=None):
    q = storage.get_queue()
    act = storage.get_active_task()
    if task_type in ("self_improve", "backup"):
        if any(t.get("type") == task_type for t in q):
            return False
        if act and not act.get("stale") and act.get("type") == task_type:
            return False
    elif task_type in ("ai_triage", "ai_enrich", "re_triage", "check_links", "flash_discover"):
        if any(t.get("type") == task_type and t.get("ws") == ws for t in q):
            return False
    storage.push_task(task_type, ws, payload or {}, label=config.TASK_LABELS.get(task_type, task_type))
    return True


def apply_ai_items(ws, items):
    by_id = {str(x["id"]): x for x in items if isinstance(x, dict) and "id" in x}
    with LOCK:
        jobs = storage.get_json(f"jobs:{ws}", [])
        for j in jobs:
            p = by_id.get(str(j["id"]))
            if not p:
                continue
            if p.get("relevant") is False:
                j["status"] = "rejected"
            elif p.get("relevant") is True and j.get("status") in ("new_triage", "rejected", "needs_review"):
                j["status"] = "ready_to_send" if j.get("source_type") == "DOU" else "external_pending"
            for k in ("ai_score", "ai_summary", "ai_tips", "cv_note", "letter", "ai_requirements"):
                if p.get(k):
                    j[k] = p[k]
            if "cv_tweak" in p:
                j["cv_tweak"] = bool(p["cv_tweak"])
            j["profile_ver"] = config.PROFILE_VERSION
        storage.set_json(f"jobs:{ws}", jobs)


def _persist_job_fields_bg(w, jid, fields):
    def _w():
        try:
            with LOCK:
                jobs = storage.get_json(f"jobs:{w}", [])
                changed = False
                for j in jobs:
                    if str(j.get("id")) == str(jid):
                        for k, v in fields.items():
                            if v is not None and j.get(k) != v:
                                j[k] = v
                                changed = True
                        break
                if changed:
                    storage.set_json(f"jobs:{w}", jobs)
        except Exception:
            pass
    threading.Thread(target=_w, daemon=True).start()


def trigger_scan_bg(ws, auto_ai=True):
    key = f"scan_{ws}"
    if STATE_FLAGS.get(key):
        return

    def _w():
        STATE_FLAGS[key] = True
        try:
            storage.append_log(f"🔎 [{ws.upper()}] Хмара сканує джерела (DOU / Lobby X / TG / дошки)...")
            rep = scanner.run_scan(ws)
            with LOCK:
                q = get_quota_status()
                q.setdefault("last_scan_report", {})[ws] = rep
                storage.set_json("quota", q)
            src_info = ", ".join(f"{k}: {v}" for k, v in (rep.get("by_source") or {}).items())
            storage.append_log(f"📥 [{ws.upper()}] Знайдено {rep['scanned_raw']} ({src_info}) → нових у Потік: {rep['added']}")
            if auto_ai and rep["added"] > 0:
                if enqueue_unique("ai_triage", ws):
                    storage.append_log(f"⏳ [{ws.upper()}] Оцінку Потоку (Flash → Повні описи → AI) поставлено в чергу.")
        except Exception as e:
            storage.append_log(f"❌ Помилка сканера: {e}")
        finally:
            STATE_FLAGS[key] = False

    threading.Thread(target=_w, daemon=True).start()


def daily_loop():
    while True:
        try:
            now = storage.now_kyiv()
            today = now.strftime("%Y-%m-%d")
            q = get_quota_status()
            if now.hour == int(q.get("auto_scan_hour", 8)) and now.minute < 5 and q.get("last_auto_scan_date") != today:
                q["last_auto_scan_date"] = today
                storage.set_json("quota", q)
                trigger_scan_bg("miltech", auto_ai=True)
                trigger_scan_bg("agro", auto_ai=True)
        except Exception:
            pass
        time.sleep(45)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, ctype, data, extra_headers=None, allow_gzip=False):
        raw = data if isinstance(data, bytes) else data.encode("utf-8")
        headers = dict(extra_headers or {})
        if allow_gzip and len(raw) > 2048 and "gzip" in (self.headers.get("Accept-Encoding") or "").lower():
            raw = gzip.compress(raw, compresslevel=5)
            headers["Content-Encoding"] = "gzip"
            headers["Vary"] = "Accept-Encoding"
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _auth(self, require_admin=False):
        au = os.environ.get("ADMIN_USER", "miha")
        ap = os.environ.get("ADMIN_PASS", "")
        gu = os.environ.get("GUEST_USER", "guest")
        gp = os.environ.get("GUEST_PASS", "")
        if not ap:
            return "admin"
        hdr = self.headers.get("Authorization") or ""
        role = None
        if hdr.startswith("Basic "):
            try:
                u, pw = base64.b64decode(hdr.split(" ", 1)[1]).decode("utf-8").split(":", 1)
                if u == au and pw == ap:
                    role = "admin"
                elif gp and u == gu and pw == gp:
                    role = "guest"
            except Exception:
                pass
        if not role:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="JobBot"')
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Потрібен вхід".encode("utf-8"))
            return None
        if require_admin and role != "admin":
            self._send(403, "application/json; charset=utf-8", '{"ok":false,"error":"Режим перегляду"}')
            return None
        return role

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send(200, "text/plain", f"ok v{config.APP_VERSION}")
            return
        role = self._auth(require_admin=False)
        if not role:
            return
        ws = parse_qs(parsed.query).get("ws", ["miltech"])[0]
        if parsed.path == "/":
            self._send(200, "text/html; charset=utf-8", open(UI_HTML, "r", encoding="utf-8").read(), allow_gzip=True)
        elif parsed.path == "/api/state":
            # Single batched MGET call instead of 11 separate sequential Redis requests!
            batch = storage.mget_json({
                "mac_ping": {},
                "queue": [],
                "active_task": {},
                "web_paused": {"paused": False, "at": ""},
                f"jobs:{ws}": [],
                "quota": DEFAULT_QUOTA.copy(),
                "log": [],
                "history": [],
                "self_report": {},
                "resumes_meta": {"files": ["resume.pdf"], "default": "resume.pdf"},
                "reject_feedback": [],
            })
            mac = storage.parse_mac_status(batch["mac_ping"])
            q_list = batch["queue"] if isinstance(batch["queue"], list) else []
            active = storage.parse_active_task(batch["active_task"])
            wp = storage.get_web_pause_state(batch["web_paused"])
            mac["queue_len"] = len(q_list)
            flags = dict(STATE_FLAGS)
            if active and not active.get("stale"):
                t = str(active.get("type", ""))
                if t in ("submit", "fill_form"):
                    flags["send_running"] = True
                elif t.startswith(("ai_", "re_", "check_", "flash_", "tailor_", "self_")):
                    flags["ai_running"] = True
            res = {
                "version": config.APP_VERSION,
                "profile_version": config.PROFILE_VERSION,
                "jobs": _slim_jobs_for_ui(batch[f"jobs:{ws}"]),
                "quota": _compute_quota_status(batch["quota"]),
                "flags": flags,
                "log": batch["log"] if isinstance(batch["log"], list) else [],
                "cloud": True,
                "role": role,
                "mac": mac,
                "tg_ok": bool(notifier.is_configured() or mac.get("tg_ok")),
                "web_paused": wp["paused"],
                "web_paused_at": wp["at"],
                "queue": q_list,
                "active_task": active,
                "history": batch["history"] if isinstance(batch["history"], list) else [],
                "self_report": batch["self_report"] if isinstance(batch["self_report"], dict) else {},
                "resumes": batch["resumes_meta"] if isinstance(batch["resumes_meta"], dict) else {"files": ["resume.pdf"], "default": "resume.pdf"},
                "hr_stages": config.HR_STAGES,
                "reject_feedback": batch["reject_feedback"] if isinstance(batch["reject_feedback"], list) else [],
            }
            self._send(200, "application/json; charset=utf-8", json.dumps(res, ensure_ascii=False), {"Cache-Control": "no-store"}, allow_gzip=True)
        elif parsed.path == "/api/cv_html":
            qs = parse_qs(parsed.query)
            jid = (qs.get("id", [""])[0] or "").strip()
            preview = (qs.get("preview", ["1"])[0] != "0")
            jobs = storage.get_json(f"jobs:{ws}", [])
            target = next((j for j in jobs if str(j.get("id")) == jid), None) if jid else None
            cv_data = (target.get("cv_tailored_data") if target else None) or None
            html_doc = cv_builder.render_cv_html(cv_data, config.MASTER_CV, preview=preview)
            self._send(200, "text/html; charset=utf-8", html_doc, {"Cache-Control": "no-store"})
        elif parsed.path == "/api/cv_view":
            rel = (parse_qs(parsed.query).get("file", [""])[0] or "").strip().lstrip("/")
            if not rel or ".." in rel or not rel.lower().endswith(".pdf"):
                self._send(400, "text/plain; charset=utf-8", "Некоректне ім'я PDF файлу")
                return
            pdf_bytes = None
            b64 = storage.get_cv_blob(rel)
            if b64:
                try:
                    pdf_bytes = base64.b64decode(b64)
                except Exception:
                    pdf_bytes = None
            if not pdf_bytes:
                local_p = os.path.join(BASE_DIR, rel)
                if os.path.isfile(local_p):
                    pdf_bytes = open(local_p, "rb").read()
            if not pdf_bytes:
                self._send(
                    404,
                    "text/html; charset=utf-8",
                    "<html><body style='background:#0B1120;color:#F1F5F9;font-family:sans-serif;padding:24px;'>"
                    "<h3>PDF ще не синхронізовано з Mac</h3>"
                    "<p>Зачекай кілька секунд після запуску Mac-кур'єра або натисни «✨ Адаптувати CV» ще раз — файл одразу з'явиться тут для перегляду.</p>"
                    "</body></html>",
                )
                return
            fname = os.path.basename(rel)
            self._send(
                200,
                "application/pdf",
                pdf_bytes,
                {"Content-Disposition": f'inline; filename="{fname}"', "Cache-Control": "no-store"},
            )
        elif parsed.path == "/api/download_audit":
            jobs = storage.get_json(f"jobs:{ws}", [])
            out = [
                {
                    "id": j.get("id"), "status": j.get("status"), "source": j.get("source"),
                    "title": j.get("title"), "score": j.get("ai_score"), "summary": j.get("ai_summary"),
                    "reject_reason": j.get("reject_reason", ""),
                    "cv_tweak": j.get("cv_tweak", False), "desc": (j.get("full_desc") or j.get("desc") or "")[:400],
                }
                for j in jobs if j.get("status") not in ("sent", "already_applied")
            ]
            self._send(
                200, "text/plain; charset=utf-8",
                json.dumps(out, ensure_ascii=False, indent=2),
                {"Content-Disposition": f'attachment; filename="{ws}_audit.txt"'},
            )
        else:
            self._send(404, "text/plain", "Not found")

    def do_POST(self):
        if not self._auth(require_admin=True):
            return
        parsed = urlparse(self.path)
        ws = parse_qs(parsed.query).get("ws", ["miltech"])[0]
        raw_len = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(raw_len).decode("utf-8") or "{}") if raw_len else {}
        resp = {"ok": True}

        if parsed.path == "/api/scan":
            trigger_scan_bg(ws, auto_ai=True)
        elif parsed.path == "/api/web_pause":
            paused = bool(body.get("paused", not storage.is_web_paused()))
            st = storage.set_web_paused(paused)
            storage.append_log("⏸ AI-паузу увімкнено вручну." if paused else "▶️ AI-паузу знято — бот продовжує.")
            resp = {"ok": True, "web_paused": st["paused"], "at": st["at"]}
        elif parsed.path == "/api/flash_discover":
            if enqueue_unique("flash_discover", ws):
                storage.append_log(f"🌐 [{ws.upper()}] Google-пошук через Flash додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/ai_triage":
            if enqueue_unique("ai_triage", ws):
                storage.append_log(f"⏳ [{ws.upper()}] Перевірку Потоку додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/ai_enrich":
            if enqueue_unique("ai_enrich", ws):
                storage.append_log(f"⏳ [{ws.upper()}] Дописування повних описів додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/check_links":
            if enqueue_unique("check_links", ws):
                storage.append_log(f"🔗 [{ws.upper()}] Перевірку живих посилань і дублів додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/re_triage":
            scope = body.get("scope") or "outdated"
            rewrite_letters = bool(body.get("rewrite_letters", scope == "all"))
            if enqueue_unique("re_triage", ws, {"scope": scope, "rewrite_letters": rewrite_letters}):
                lbl = "всіх активних + листів" if scope == "all" else "застарілих/неоцінених"
                storage.append_log(f"♻️ [{ws.upper()}] Переоцінку {lbl} додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/ai_rewrite":
            storage.push_task("ai_rewrite", body.get("ws", ws), {"id": body.get("id", "")}, label=config.TASK_LABELS["ai_rewrite"])
            storage.append_log("⏳ Переписування листа додано в чергу.")
        elif parsed.path == "/api/tailor_cv":
            prompt_txt = str(body.get("prompt") or "").strip()[:600]
            keep_cur = bool(body.get("keep_current", bool(prompt_txt)))
            lbl = f"Правка CV: {prompt_txt[:28]}" if prompt_txt else config.TASK_LABELS["tailor_cv"]
            storage.push_task(
                "tailor_cv",
                body.get("ws", ws),
                {"id": body.get("id", ""), "prompt": prompt_txt, "keep_current": keep_cur},
                label=lbl,
            )
            storage.append_log(f"✨ {'Правку CV за промптом' if prompt_txt else 'Генерацію адаптованого CV'} додано в чергу для Mac.")
        elif parsed.path == "/api/cv_rollback":
            w = body.get("ws", ws)
            jid = str(body.get("id", ""))
            ok_rb = False
            with LOCK:
                jobs = storage.get_json(f"jobs:{w}", [])
                for j in jobs:
                    if str(j.get("id")) == jid and j.get("cv_prev_data"):
                        prev = j["cv_prev_data"]
                        j["cv_prev_data"] = j.get("cv_tailored_data")
                        j["cv_tailored_data"] = prev
                        j["cv_rev"] = int(j.get("cv_rev") or 0) + 1
                        j["cv_tailored_changes"] = ["↩ Повернуто попередню версію резюме"]
                        ok_rb = True
                        break
                if ok_rb:
                    storage.set_json(f"jobs:{w}", jobs)
            if ok_rb:
                storage.push_task("render_cv_pdf", w, {"id": jid}, label=config.TASK_LABELS["render_cv_pdf"])
                storage.append_log("↩ Резюме відкочено до попередньої версії (PDF перезбирається на Mac).")
            resp = {"ok": ok_rb}
        elif parsed.path == "/api/fill_form":
            w = body.get("ws", ws)
            jid = str(body.get("id", ""))
            task_payload = {"id": jid}
            save_fields = {}
            if "letter" in body and body["letter"] is not None:
                task_payload["letter"] = str(body["letter"])
                save_fields["letter"] = str(body["letter"])
            if body.get("selected_resume"):
                task_payload["selected_resume"] = str(body["selected_resume"])
                save_fields["selected_resume"] = str(body["selected_resume"])
            # Atomic 1-call push to fast_queue so Mac opens Chrome immediately (even if AI is busy!)
            storage.push_fast_task("fill_form", w, task_payload, label=config.TASK_LABELS["fill_form"])
            if save_fields:
                _persist_job_fields_bg(w, jid, save_fields)
            threading.Thread(
                target=lambda: storage.append_log("⚡ Автозаповнення форми передано на Mac (швидкий канал)."),
                daemon=True,
            ).start()
        elif parsed.path == "/api/self_improve":
            if enqueue_unique("self_improve", ws, {"send_telegram": bool(body.get("send_telegram", False))}):
                storage.append_log("🧠 Аудит Self-Check + Self-Improve додано в чергу.")
            else:
                resp = {"ok": True, "already_queued": True}
        elif parsed.path == "/api/tg_test":
            if notifier.is_configured():
                resp = notifier.send_test_ping()
            else:
                storage.push_task("tg_test", ws, {}, label=config.TASK_LABELS["tg_test"])
                storage.append_log("📨 Запит на тестове Telegram-сповіщення передано на Mac.")
                resp = {"ok": True, "queued": True}
        elif parsed.path == "/api/submit":
            ids = body.get("ids", [])
            if ids:
                storage.push_task("submit", body.get("ws", ws), {"ids": ids}, label=f"Відправка {len(ids)} відгук(ів)", priority=True)
                storage.append_log(f"⏳ У чергу для Mac додано відправку {len(ids)} відгук(ів).")
        elif parsed.path == "/api/backup":
            enqueue_unique("backup", ws)
            storage.append_log("⏳ Запит на резервну копію додано в чергу.")
            resp = {"ok": True, "queued": True}
        elif parsed.path == "/api/queue/clear":
            storage.clear_queue()
            storage.append_log("🧹 Чергу очікування очищено вручну.")
        elif parsed.path == "/api/queue/clear_stale":
            storage.set_active_task(None)
            storage.append_log("🧹 Скинуто завислий статус задачі.")
        elif parsed.path == "/api/queue/retry":
            ttype = body.get("type")
            tws = body.get("ws", ws)
            tpay = body.get("payload") or {}
            if ttype:
                storage.push_task(ttype, tws, tpay, label=f"Повтор: {config.TASK_LABELS.get(ttype, ttype)}")
                storage.append_log(f"↻ [{tws.upper()}] Повторний запуск: {config.TASK_LABELS.get(ttype, ttype)}")
        elif parsed.path == "/api/feedback/delete":
            if body.get("clear_all"):
                fb = storage.delete_reject_feedback(clear_all=True)
            else:
                idx = body.get("idx")
                fb = storage.delete_reject_feedback(idx=int(idx) if idx is not None else None)
            resp = {"ok": True, "reject_feedback": fb}
        elif parsed.path == "/api/export_audit":
            resp = {"ok": True, "download_url": f"/api/download_audit?ws={ws}"}
        elif parsed.path == "/api/quota":
            with LOCK:
                q = get_quota_status()
                if "max_usage_pct" in body:
                    q["max_usage_pct"] = max(10, min(100, int(body["max_usage_pct"])))
                storage.set_json("quota", q)
        elif parsed.path == "/api/update":
            w = body.get("ws", "miltech")
            feedback_job = None
            with LOCK:
                jobs = storage.get_json(f"jobs:{w}", [])
                for j in jobs:
                    if str(j["id"]) == str(body.get("id")):
                        for k in ("status", "letter", "user_answer", "hr_stage", "selected_resume", "notes", "reject_reason"):
                            if k in body:
                                j[k] = body[k]
                        if body.get("status") == "sent":
                            j["applied_at"] = j.get("applied_at") or storage.now_ymd_hm()
                            j["hr_stage"] = j.get("hr_stage") or "Подано"
                        if body.get("status") == "rejected":
                            j["rejected_at"] = storage.now_ymd_hm()
                            reason = str(body.get("reject_reason") or "").strip()
                            if reason:
                                feedback_job = (w, j.get("id"), j.get("title"), reason, j.get("source", ""), j.get("ai_score", ""))
                storage.set_json(f"jobs:{w}", jobs)
            if feedback_job:
                try:
                    storage.add_reject_feedback(*feedback_job)
                except Exception:
                    pass
        elif parsed.path == "/api/import_ai":
            apply_ai_items(body.get("ws", "miltech"), body.get("items", []))
        elif parsed.path == "/api/focus":
            resp = {"ok": True, "open_url": body.get("url", "")}

        self._send(200, "application/json; charset=utf-8", json.dumps(resp, ensure_ascii=False))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    threading.Thread(target=daily_loop, daemon=True).start()
    print(f"☁️ JobBot Cloud v{config.APP_VERSION} запущено на порті {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
