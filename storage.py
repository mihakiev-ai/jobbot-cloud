import json, os, threading, time
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from requests.adapters import HTTPAdapter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_TLS = threading.local()


def _session():
    s = getattr(_TLS, "session", None)
    if s is None:
        s = requests.Session()
        adapter = HTTPAdapter(pool_connections=8, pool_maxsize=16)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        _TLS.session = s
    return s


def now_kyiv():
    try:
        return datetime.now(ZoneInfo("Europe/Kyiv")).replace(tzinfo=None)
    except Exception:
        return datetime.now()


def now_hms():
    return now_kyiv().strftime("%H:%M:%S")


def now_ymd_hm():
    return now_kyiv().strftime("%Y-%m-%d %H:%M")


def now_ymd():
    return now_kyiv().strftime("%Y-%m-%d")


def load_dotenv():
    p = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv()


def _creds():
    url = (os.environ.get("UPSTASH_REDIS_REST_URL") or "").rstrip("/")
    tok = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or "").strip()
    return url, tok


def is_remote():
    u, t = _creds()
    return bool(u and t)


def _cmd(args, timeout=12):
    u, t = _creds()
    r = _session().post(u, headers={"Authorization": f"Bearer {t}"}, json=args, timeout=timeout)
    r.raise_for_status()
    return r.json().get("result")


def ping():
    if not is_remote():
        return False
    return _cmd(["PING"]) == "PONG"


def _local_path(key):
    mapping = {
        "jobs:miltech": "jobs_miltech.json",
        "jobs:agro": "jobs_agro.json",
        "seen": "seen_urls.json",
        "quota": "quota_state.json",
    }
    name = mapping.get(key, f"state_{key.replace(':', '_')}.json")
    return os.path.join(BASE_DIR, name)


def get_json(key, default):
    if is_remote():
        raw = _cmd(["GET", f"jobbot:{key}"])
        if raw is None:
            return default
        return json.loads(raw)
    p = _local_path(key)
    if not os.path.exists(p):
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def mget_json(keys_defaults):
    """Fetches multiple string JSON keys in 1 single Redis MGET roundtrip."""
    keys = list(keys_defaults.keys())
    if not keys:
        return {}
    if is_remote():
        raws = _cmd(["MGET"] + [f"jobbot:{k}" for k in keys], timeout=15)
        out = {}
        if not isinstance(raws, list):
            raws = [None] * len(keys)
        for k, raw in zip(keys, raws):
            if raw is None:
                out[k] = keys_defaults[k]
            else:
                try:
                    out[k] = json.loads(raw)
                except Exception:
                    out[k] = keys_defaults[k]
        return out
    return {k: get_json(k, d) for k, d in keys_defaults.items()}


def set_json(key, data, mirror_local=True):
    txt = json.dumps(data, ensure_ascii=False)
    remote = is_remote()
    if remote:
        _cmd(["SET", f"jobbot:{key}", txt])
    if (mirror_local or not remote) and not os.environ.get("CLOUD_MODE"):
        p = _local_path(key)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def get_web_pause_state(raw_info=None):
    info = get_json("web_paused", {"paused": False, "at": ""}) if raw_info is None else raw_info
    if not isinstance(info, dict):
        return {"paused": False, "at": ""}
    return {"paused": bool(info.get("paused", False)), "at": info.get("at", "")}


def is_web_paused():
    try:
        return get_web_pause_state()["paused"]
    except Exception:
        return False


def set_web_paused(paused):
    state = {"paused": bool(paused), "at": now_hms()}
    set_json("web_paused", state, mirror_local=False)
    return state


def get_queue():
    return get_json("queue", [])


def clear_queue():
    set_json("queue", [], mirror_local=False)
    clear_fast_queue()


def push_task(task_type, ws="miltech", payload=None, label="", priority=False):
    q = get_queue()
    task = {
        "id": f"t_{int(time.time() * 1000)}",
        "type": task_type,
        "ws": ws,
        "payload": payload or {},
        "label": label,
        "created_at": now_hms(),
        "created_ts": time.time(),
    }
    if priority:
        q.insert(0, task)
    else:
        q.append(task)
    set_json("queue", q, mirror_local=False)
    return task


def pop_task():
    q = get_queue()
    if not q:
        return None
    task = q.pop(0)
    set_json("queue", q, mirror_local=False)
    return task


# --- Fast-lane atomic queue for interactive user clicks (fill_form) ---
def push_fast_task(task_type, ws="miltech", payload=None, label=""):
    task = {
        "id": f"f_{int(time.time() * 1000)}",
        "type": task_type,
        "ws": ws,
        "payload": payload or {},
        "label": label,
        "created_at": now_hms(),
        "created_ts": time.time(),
    }
    if is_remote():
        _cmd(["RPUSH", "jobbot:fast_queue", json.dumps(task, ensure_ascii=False)], timeout=8)
    else:
        fq = get_json("fast_queue_local", [])
        fq.append(task)
        set_json("fast_queue_local", fq, mirror_local=True)
    return task


def pop_fast_task():
    if is_remote():
        raw = _cmd(["LPOP", "jobbot:fast_queue"], timeout=8)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None
    fq = get_json("fast_queue_local", [])
    if not fq:
        return None
    t = fq.pop(0)
    set_json("fast_queue_local", fq, mirror_local=True)
    return t


def clear_fast_queue():
    if is_remote():
        try:
            _cmd(["DEL", "jobbot:fast_queue"], timeout=8)
        except Exception:
            pass
    else:
        set_json("fast_queue_local", [], mirror_local=True)


def set_active_task(info):
    set_json("active_task", info or {}, mirror_local=False)


def parse_active_task(info):
    if not isinstance(info, dict) or not info.get("id"):
        return None
    out = dict(info)
    ts = out.get("updated_ts") or out.get("started_ts") or 0
    if ts and (time.time() - ts) > 600:
        out["stale"] = True
    return out


def get_active_task():
    return parse_active_task(get_json("active_task", {}))


def add_history(entry):
    hist = get_json("history", [])
    hist.insert(0, entry)
    if len(hist) > 30:
        hist = hist[:30]
    set_json("history", hist, mirror_local=False)


def get_history():
    return get_json("history", [])


def append_log(msg):
    logs = get_json("log", [])
    logs.append(f"[{now_hms()}] {msg}")
    if len(logs) > 80:
        logs = logs[-80:]
    set_json("log", logs, mirror_local=False)


def get_logs():
    return get_json("log", [])


def touch_mac_ping(chrome_ok=None, flash_ok=None, agy_ok=None, tg_ok=None, ai_backend=None, note=""):
    prev = get_json("mac_ping", {})
    if not isinstance(prev, dict):
        prev = {}
    set_json("mac_ping", {
        "ts": time.time(),
        "at": now_hms(),
        "chrome_ok": prev.get("chrome_ok", False) if chrome_ok is None else bool(chrome_ok),
        "flash_ok": prev.get("flash_ok", False) if flash_ok is None else bool(flash_ok),
        "agy_ok": prev.get("agy_ok", False) if agy_ok is None else bool(agy_ok),
        "tg_ok": prev.get("tg_ok", False) if tg_ok is None else bool(tg_ok),
        "ai_backend": prev.get("ai_backend", "agy") if ai_backend is None else str(ai_backend),
        "note": note or prev.get("note", ""),
    }, mirror_local=False)


def parse_mac_status(info):
    if not isinstance(info, dict):
        info = {}
    ts = info.get("ts", 0)
    online = (time.time() - ts) < 180 if ts else False
    return {
        "online": online,
        "last_seen": info.get("at", ""),
        "chrome_ok": bool(info.get("chrome_ok", False)) if online else False,
        "flash_ok": bool(info.get("flash_ok", False)) if online else False,
        "agy_ok": bool(info.get("agy_ok", False)) if online else False,
        "tg_ok": bool(info.get("tg_ok", False)) if online else False,
        "ai_backend": info.get("ai_backend", "agy") if online else "",
        "note": info.get("note", ""),
    }


def get_mac_status():
    return parse_mac_status(get_json("mac_ping", {}))


def get_self_report():
    rep = get_json("self_report", {})
    return rep if isinstance(rep, dict) else {}


def set_self_report(rep):
    set_json("self_report", rep or {}, mirror_local=False)


def get_resumes_meta():
    m = get_json("resumes_meta", {"files": ["resume.pdf"], "default": "resume.pdf"})
    return m if isinstance(m, dict) else {"files": ["resume.pdf"], "default": "resume.pdf"}


def set_resumes_meta(meta):
    set_json("resumes_meta", meta or {"files": ["resume.pdf"], "default": "resume.pdf"}, mirror_local=False)


def get_reject_feedback():
    try:
        items = get_json("reject_feedback", [])
        return items if isinstance(items, list) else []
    except Exception:
        return []


def add_reject_feedback(ws, job_id, title, reason, source="", ai_score=""):
    reason = str(reason or "").strip()[:180]
    if not reason:
        return get_reject_feedback()
    items = get_reject_feedback()
    items = [x for x in items if not (isinstance(x, dict) and str(x.get("id")) == str(job_id) and x.get("ws") == ws)]
    items.insert(0, {
        "ws": ws,
        "id": str(job_id),
        "title": str(title or "")[:120],
        "source": str(source or "")[:50],
        "ai_score": str(ai_score or "")[:20],
        "reason": reason,
        "at": now_ymd_hm(),
    })
    if len(items) > 40:
        items = items[:40]
    set_json("reject_feedback", items, mirror_local=False)
    return items


def delete_reject_feedback(idx=None, clear_all=False):
    if clear_all:
        set_json("reject_feedback", [], mirror_local=False)
        return []
    items = get_reject_feedback()
    if idx is not None and 0 <= idx < len(items):
        items.pop(idx)
        set_json("reject_feedback", items, mirror_local=False)
    return items


def _cv_key(rel_path):
    clean = str(rel_path or "").strip().lstrip("/").replace("\\", "/")
    return f"cv_blob:{clean}"


def save_cv_blob(rel_path, b64_str):
    if not rel_path or not b64_str:
        return
    key = _cv_key(rel_path)
    if is_remote():
        _cmd(["SET", f"jobbot:{key}", b64_str])
    else:
        p = _local_path(key.replace("/", "_"))
        open(p, "w", encoding="utf-8").write(b64_str)


def get_cv_blob(rel_path):
    if not rel_path:
        return None
    key = _cv_key(rel_path)
    if is_remote():
        return _cmd(["GET", f"jobbot:{key}"])
    p = _local_path(key.replace("/", "_"))
    if os.path.exists(p):
        return open(p, "r", encoding="utf-8").read()
    return None
