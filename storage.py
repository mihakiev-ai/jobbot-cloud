import json, os, time
from datetime import datetime
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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
    if is_remote():
        _cmd(["SET", f"jobbot:{key}", txt])
    if mirror_local and not os.environ.get("CLOUD_MODE"):
        p = _local_path(key)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def get_queue():
    return get_json("queue", [])

def push_task(task_type, ws="miltech", payload=None):
    q = get_queue()
    task = {
        "id": f"t_{int(time.time() * 1000)}",
        "type": task_type,
        "ws": ws,
        "payload": payload or {},
        "created_at": datetime.now().strftime("%H:%M:%S"),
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

def append_log(msg):
    logs = get_json("log", [])
    logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
    if len(logs) > 50:
        logs = logs[-50:]
    set_json("log", logs, mirror_local=False)

def get_logs():
    return get_json("log", [])

def touch_mac_ping():
    set_json("mac_ping", {"ts": time.time(), "at": datetime.now().strftime("%H:%M:%S")}, mirror_local=False)

def get_mac_status():
    info = get_json("mac_ping", {})
    ts = info.get("ts", 0)
    online = (time.time() - ts) < 180 if ts else False
    return {"online": online, "last_seen": info.get("at", "")}
