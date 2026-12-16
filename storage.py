import json, os, time
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _now_kyiv():
    try:
        return datetime.now(ZoneInfo("Europe/Kyiv"))
    except Exception:
        return datetime.now()

def now_hms():
    return _now_kyiv().strftime("%H:%M:%S")

def now_ymd_hm():
    return _now_kyiv().strftime("%Y-%m-%d %H:%M")

def _load_dotenv():
    p = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(p):
        return
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_dotenv()

def _creds():
    url = (os.environ.get("UPSTASH_REDIS_REST_URL") or "").rstrip("/")
    tok = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or "").strip()
    return url, tok

def is_remote():
    u, t = _creds()
    return bool(u and t)

def _cmd(args, timeout=12):
    u, t = _creds()
    r = requests.post(u, headers={"Authorization": f"Bearer {t}"}, json=args, timeout=timeout)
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

def set_json(key, data, mirror_local=True):
    txt = json.dumps(data, ensure_ascii=False)
    remote = is_remote()
    if remote:
        _cmd(["SET", f"jobbot:{key}", txt])
    if (mirror_local or not remote) and not os.environ.get("CLOUD_MODE"):
        p = _local_path(key)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def get_web_pause_state():
    info = get_json("web_paused", {"paused": False, "at": ""})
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

def push_task(task_type, ws="miltech", payload=None, label=""):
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

def set_active_task(info):
    set_json("active_task", info or {}, mirror_local=False)

def get_active_task():
    info = get_json("active_task", {})
    if not info or not info.get("id"):
        return None
    ts = info.get("updated_ts") or info.get("started_ts") or 0
    if ts and (time.time() - ts) > 600:
        info["stale"] = True
    return info

def add_history(entry):
    hist = get_json("history", [])
    hist.insert(0, entry)
    if len(hist) > 25:
        hist = hist[:25]
    set_json("history", hist, mirror_local=False)

def get_history():
    return get_json("history", [])

def append_log(msg):
    logs = get_json("log", [])
    logs.append(f"[{now_hms()}] {msg}")
    if len(logs) > 60:
        logs = logs[-60:]
    set_json("log", logs, mirror_local=False)

def get_logs():
    return get_json("log", [])

def touch_mac_ping(chrome_ok=None, flash_ok=None, note=""):
    prev = get_json("mac_ping", {}) if (chrome_ok is None or flash_ok is None) else {}
    set_json("mac_ping", {
        "ts": time.time(),
        "at": now_hms(),
        "chrome_ok": prev.get("chrome_ok") if chrome_ok is None else bool(chrome_ok),
        "flash_ok": prev.get("flash_ok") if flash_ok is None else bool(flash_ok),
        "note": note,
    }, mirror_local=False)

def get_mac_status():
    info = get_json("mac_ping", {})
    ts = info.get("ts", 0)
    online = (time.time() - ts) < 180 if ts else False
    return {
        "online": online,
        "last_seen": info.get("at", ""),
        "chrome_ok": bool(info.get("chrome_ok", False)) if online else False,
        "flash_ok": bool(info.get("flash_ok", False)) if online else False,
        "note": info.get("note", ""),
    }
