"""
MicroMonitor-RT — Real-Time System Monitor (SECURE BUILD)
Security patches applied:
  [FIX-01] Rate limiting on WebSocket connections (per IP)
  [FIX-02] WebSocket connection cap (DoS prevention)
  [FIX-03] API parameter validation (minutes clamped 1–60)
  [FIX-04] Security HTTP headers on every response (CSP, X-Frame, etc.)
  [FIX-05] /api/status strips raw boot epoch; exposes safe uptime_s
  [FIX-06] CORS locked to localhost only (no wildcard)
  [FIX-07] SQLite DB file permissions set to 0o600 on creation
  [FIX-08] Global exception handler — no tracebacks leak to clients
  [FIX-09] DB payload size guard before insert
  [FIX-10] Graceful handling of disk_io_counters() returning None
  [FIX-11] WebSocket origin header validation
  [FIX-12] TrustedHost middleware
"""

import asyncio
import json
import logging
import os
import platform
import sqlite3
import stat
import time
import urllib.request
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import psutil
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("MicroMonitor-RT")

BASE_DIR   = Path(__file__).parent
DB_PATH    = BASE_DIR / "data" / "metrics.db"
STATIC_DIR = BASE_DIR / "static"
INTERVAL   = 1.0
RETENTION  = 60 * 60
SYSTEM     = platform.system()

MAX_WS_CLIENTS       = 32
WS_RATE_LIMIT_COUNT  = 10
WS_RATE_LIMIT_WINDOW = 60
MAX_PAYLOAD_BYTES    = 16_384  # process list can exceed 4 KB

# Optional LibreHardwareMonitor / OpenHardwareMonitor JSON bridge (Windows temps).
# Disabled with MMRT_LHM_URL=off. Default points to LHM's built-in web server.
LHM_URL         = os.getenv("MMRT_LHM_URL", "http://localhost:8085/data.json").strip()
LHM_TIMEOUT_S   = 0.5   # short — failure must not stall the metrics loop
LHM_BACKOFF_S   = 30.0  # if LHM is offline, don't retry every second

# Defaults: loopback only. Operators can opt-in to LAN exposure via env vars
# without re-introducing the wildcards that the audit removed.
#   MMRT_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.42
#   MMRT_ALLOWED_ORIGINS=http://localhost:8000,http://192.168.1.42:8000
def _csv_env(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]

ALLOWED_HOSTS   = _csv_env("MMRT_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])
ALLOWED_ORIGINS = set(_csv_env("MMRT_ALLOWED_ORIGINS", [
    "http://localhost",      "http://127.0.0.1",
    "http://localhost:8000", "http://127.0.0.1:8000",
    "http://localhost:8080", "http://127.0.0.1:8080",
    "http://localhost:8088", "http://127.0.0.1:8088",
]))


# [FIX-04] Security headers
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"]  = "nosniff"
        response.headers["X-Frame-Options"]         = "DENY"
        response.headers["X-XSS-Protection"]        = "1; mode=block"
        response.headers["Referrer-Policy"]         = "no-referrer"
        response.headers["Cache-Control"]           = "no-store"
        response.headers["Permissions-Policy"]      = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; "
            "connect-src 'self' ws://localhost wss://localhost ws://127.0.0.1 wss://127.0.0.1; "
            "img-src 'self' data:; frame-ancestors 'none';"
        )
        return response


def db_connect() -> sqlite3.Connection:
    is_new = not DB_PATH.exists()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    if is_new:
        try:
            os.chmod(DB_PATH, stat.S_IRUSR | stat.S_IWUSR)  # [FIX-07] 0o600
        except OSError:
            pass
    return conn


def db_init(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS metrics (ts INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ts ON metrics(ts)")
    conn.commit()
    log.info("SQLite DB ready: %s", DB_PATH)


def db_insert(conn: sqlite3.Connection, ts: int, payload: str) -> None:
    if len(payload.encode()) > MAX_PAYLOAD_BYTES:  # [FIX-09]
        log.warning("Payload too large (%d bytes), skipping", len(payload.encode()))
        return
    conn.execute("INSERT OR REPLACE INTO metrics(ts, payload) VALUES (?, ?)", (ts, payload))
    conn.execute("DELETE FROM metrics WHERE ts < ?", (ts - RETENTION,))
    conn.commit()


def db_history(conn: sqlite3.Connection, minutes: int = 5) -> list[dict]:
    cutoff = int(time.time()) - (minutes * 60)
    rows   = conn.execute("SELECT payload FROM metrics WHERE ts >= ? ORDER BY ts ASC", (cutoff,)).fetchall()
    result = []
    for r in rows:
        try:
            result.append(json.loads(r[0]))
        except json.JSONDecodeError:
            log.warning("Corrupt DB row skipped")  # [FIX-08] no raw data to client
    return result


class MetricsCollector:
    def __init__(self):
        psutil.cpu_percent(interval=None, percpu=False)
        # Prime per-process cpu_percent baseline so the first snapshot
        # shows meaningful values instead of all 0.0% for one second.
        for p in psutil.process_iter(["cpu_percent"]):
            try:
                p.info  # touch to populate internal cache
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        self._last_net    = psutil.net_io_counters()
        self._last_net_ts = time.monotonic()
        self._disk_io     = psutil.disk_io_counters()   # [FIX-10] may be None
        self._disk_io_ts  = time.monotonic()
        self._lhm_skip_until = 0.0  # backoff when LHM is offline

    def _cpu(self) -> dict:
        freq = psutil.cpu_freq()
        return {"percent": psutil.cpu_percent(interval=None), "cores": psutil.cpu_count(logical=True), "freq_mhz": round(freq.current, 1) if freq else None}

    def _ram(self) -> dict:
        v = psutil.virtual_memory(); s = psutil.swap_memory()
        return {"total_gb": round(v.total/1e9,2), "used_gb": round(v.used/1e9,2), "percent": v.percent, "swap_percent": s.percent}

    def _disk(self) -> dict:
        usage = psutil.disk_usage("/")
        now   = time.monotonic()
        curr  = psutil.disk_io_counters()  # [FIX-10]
        read_mb_s = write_mb_s = 0.0
        if curr is not None and self._disk_io is not None:
            dt = now - self._disk_io_ts or 1e-6
            read_mb_s  = (curr.read_bytes  - self._disk_io.read_bytes)  / dt / 1e6
            write_mb_s = (curr.write_bytes - self._disk_io.write_bytes) / dt / 1e6
        self._disk_io = curr; self._disk_io_ts = now
        return {"total_gb": round(usage.total/1e9,2), "used_gb": round(usage.used/1e9,2), "percent": usage.percent,
                "read_mb_s": round(max(read_mb_s,0),2), "write_mb_s": round(max(write_mb_s,0),2)}

    def _net(self) -> dict:
        now = time.monotonic(); curr = psutil.net_io_counters()
        dt  = now - self._last_net_ts or 1e-6
        sent = (curr.bytes_sent - self._last_net.bytes_sent) / dt / 1e6
        recv = (curr.bytes_recv - self._last_net.bytes_recv) / dt / 1e6
        self._last_net = curr; self._last_net_ts = now
        return {"sent_mb_s": round(max(sent,0),3), "recv_mb_s": round(max(recv,0),3),
                "total_sent_gb": round(curr.bytes_sent/1e9,3), "total_recv_gb": round(curr.bytes_recv/1e9,3)}

    def _temps_lhm(self) -> dict | None:
        """Optional: read CPU temps from LibreHardwareMonitor / OpenHardwareMonitor
        local JSON web server. Returns None silently if LHM is not running."""
        if not LHM_URL or LHM_URL.lower() == "off":
            return None
        if time.monotonic() < self._lhm_skip_until:
            return None
        try:
            with urllib.request.urlopen(LHM_URL, timeout=LHM_TIMEOUT_S) as resp:
                data = json.load(resp)
        except Exception:
            self._lhm_skip_until = time.monotonic() + LHM_BACKOFF_S
            return None

        cpu_temps: list[float] = []

        def walk(node: dict, in_cpu: bool) -> None:
            text = str(node.get("Text") or "")
            here_cpu = in_cpu or "CPU" in text or "Processor" in text
            value = node.get("Value")
            if value and "°C" in str(value) and here_cpu:
                # LHM formats values like "45,5 °C" or "45.5 °C" depending on locale.
                try:
                    num = str(value).split("°")[0].strip().replace(",", ".")
                    cpu_temps.append(float(num))
                except (ValueError, IndexError):
                    pass
            for child in node.get("Children") or []:
                walk(child, here_cpu)

        try:
            walk(data, False)
        except Exception:
            return None

        if not cpu_temps:
            return None
        return {"avg_c": round(sum(cpu_temps) / len(cpu_temps), 1), "source": "LibreHardwareMonitor"}

    def _temps(self) -> dict | None:
        # [FIX-TEMP] Windows: psutil no tiene API de temperatura. Intenta LHM como puente opcional.
        if SYSTEM == "Windows":
            return self._temps_lhm()
        try:
            raw = psutil.sensors_temperatures()
            if not raw:
                return None
            for key in ("coretemp", "cpu_thermal", "k10temp", "acpitz", "cpu-thermal"):
                if key in raw:
                    entries = raw[key]
                    if entries:
                        return {"avg_c": round(sum(e.current for e in entries) / len(entries), 1), "source": key}
            # Fallback: primer sensor disponible con entradas válidas
            for key, entries in raw.items():
                if entries:
                    return {"avg_c": round(sum(e.current for e in entries) / len(entries), 1), "source": key}
            return None
        except Exception:
            return None  # [FIX-08]

    def _procs(self) -> list[dict]:
        """Top 20 procesos por CPU. Eficiente: un solo oneshot() por proceso."""
        procs = []
        attrs = ["pid", "name", "cpu_percent", "memory_info", "status", "num_threads"]
        for p in psutil.process_iter(attrs):
            try:
                info = p.info
                ram  = info["memory_info"]
                procs.append({
                    "pid":     info["pid"],
                    "name":    info["name"] or "—",
                    "cpu":     round(info["cpu_percent"] or 0.0, 1),
                    "ram_mb":  round(ram.rss / 1e6, 1) if ram else 0.0,
                    "status":  info["status"] or "?",
                    "threads": info["num_threads"] or 0,
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        # Ordenar por CPU desc, tomar top 20
        procs.sort(key=lambda x: x["cpu"], reverse=True)
        return procs[:20]

    def collect(self) -> dict:
        return {
            "ts":     int(time.time()),
            "iso":    datetime.now(timezone.utc).isoformat(),
            "system": SYSTEM,
            "cpu":    self._cpu(),
            "ram":    self._ram(),
            "disk":   self._disk(),
            "net":    self._net(),
            "temps":  self._temps(),
            "procs":  self._procs(),
        }


class ConnectionManager:
    def __init__(self):
        self._clients: set[WebSocket] = set()
        self._ip_ts: dict[str, list[float]] = defaultdict(list)

    def _rate_ok(self, ip: str) -> bool:  # [FIX-01]
        now = time.monotonic()
        recent = [t for t in self._ip_ts[ip] if now - t < WS_RATE_LIMIT_WINDOW]
        if len(recent) >= WS_RATE_LIMIT_COUNT:
            self._ip_ts[ip] = recent
            return False
        recent.append(now)
        self._ip_ts[ip] = recent
        # Drop stale buckets to prevent unbounded growth
        for stale_ip in [k for k, v in self._ip_ts.items() if not v]:
            del self._ip_ts[stale_ip]
        return True

    async def connect(self, ws: WebSocket) -> bool:
        if len(self._clients) >= MAX_WS_CLIENTS:  # [FIX-02]
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            log.warning("WS rejected: cap reached"); return False
        ip = ws.client.host if ws.client else "unknown"
        if not self._rate_ok(ip):
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
            log.warning("WS rejected: rate limit ip=%s", ip); return False
        await ws.accept()
        self._clients.add(ws)
        log.info("WS connected | ip=%s | total=%d", ip, len(self._clients))
        return True

    def disconnect(self, ws: WebSocket):
        self._clients.discard(ws)
        log.info("WS disconnected | total=%d", len(self._clients))

    async def broadcast(self, data: str):
        dead = []
        for ws in self._clients:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    @property
    def count(self) -> int:
        return len(self._clients)


collector = MetricsCollector()
manager   = ConnectionManager()


async def metrics_loop(db: sqlite3.Connection):
    log.info("Metrics loop started (interval=%ss)", INTERVAL)
    while True:
        t0 = time.monotonic()
        try:
            snapshot = await asyncio.to_thread(collector.collect)
            payload  = json.dumps(snapshot, separators=(",", ":"))
            await asyncio.to_thread(db_insert, db, snapshot["ts"], payload)
            if manager.count:
                await manager.broadcast(payload)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("metrics_loop iteration failed; continuing")
        await asyncio.sleep(max(0.0, INTERVAL - (time.monotonic() - t0)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = db_connect(); db_init(db); app.state.db = db
    task = asyncio.create_task(metrics_loop(db))
    log.info("MicroMonitor-RT started | OS=%s | Python=%s", SYSTEM, platform.python_version())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    db.close()
    log.info("MicroMonitor-RT stopped cleanly.")


app = FastAPI(
    title="MicroMonitor-RT", version="1.0.3-secure", lifespan=lifespan,
    docs_url=None, redoc_url=None, openapi_url=None,  # [FIX-08] no spec exposure
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)                              # [FIX-12]
app.add_middleware(CORSMiddleware,                                                                  # [FIX-06]
    allow_origins=sorted(ALLOWED_ORIGINS),
    allow_credentials=False, allow_methods=["GET"], allow_headers=[])
app.add_middleware(SecurityHeadersMiddleware)                                                       # [FIX-04]

STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", response_class=FileResponse)
async def root():
    return FileResponse(BASE_DIR / "index.html")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    origin = ws.headers.get("origin", "")                                        # [FIX-11]
    if origin and origin not in ALLOWED_ORIGINS:
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        log.warning("WS rejected: bad origin '%s'", origin); return

    if not await manager.connect(ws):
        return

    db: sqlite3.Connection = ws.app.state.db
    try:
        history = await asyncio.to_thread(db_history, db, minutes=5)
        if history:
            await ws.send_text(json.dumps({"type":"history","data":history}, separators=(",",":")))
    except Exception:
        log.warning("Failed to send history")

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        log.warning("WS receive failed", exc_info=True)
    finally:
        manager.disconnect(ws)


@app.get("/api/history")
async def api_history(minutes: int = 5):
    minutes = max(1, min(minutes, 60))                                           # [FIX-03]
    db: sqlite3.Connection = app.state.db
    data = await asyncio.to_thread(db_history, db, minutes=minutes)
    return {"count": len(data), "data": data}


@app.get("/api/status")
async def api_status():
    return {                                                                      # [FIX-05]
        "status":   "ok",
        "version":  app.version,
        "clients":  manager.count,
        "system":   SYSTEM,
        "uptime_s": round(time.time() - psutil.boot_time()),  # safe delta, not raw epoch
    }


@app.exception_handler(Exception)                                                # [FIX-08]
async def global_exc_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
