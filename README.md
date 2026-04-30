# MicroMonitor-RT

> Real-time system monitor — FastAPI + WebSocket + psutil + SQLite  
> Designed to run at **< 1% CPU** on a Raspberry Pi 5.  
> Hardened build (`v1.0.3-secure`): loopback by default, opt-in LAN exposure via env vars.

---

## Structure

```
MicroMonitor-RT/
├── main.py            ← FastAPI server + WebSocket + collector
├── index.html         ← Single-file frontend (Tailwind + Chart.js streaming)
├── requirements.txt
├── start.sh           ← Linux / WSL2 launcher
├── start.bat          ← Windows launcher
├── static/            ← (optional) extra assets
└── data/
    └── metrics.db     ← SQLite circular buffer (auto-created)
```

## Quick Start

### Linux / WSL2 / Raspberry Pi
```bash
bash start.sh                  # default: 127.0.0.1:8088
bash start.sh 127.0.0.1 9000   # custom port
```

### Windows (native)
```bat
start.bat                      # default: 127.0.0.1:8088
```

Then open **http://localhost:8088** in your browser.

> Default port is **8088** instead of 8000 because port 8000 is commonly held by other services on developer machines (Splunk, Django dev server, etc.). Pass any free port as the second argument to override.

### Exposing on the LAN (opt-in)
Default is loopback only. To accept connections from other devices on the same
network without weakening the host/origin filters, set:

```bash
export MMRT_ALLOWED_HOSTS="localhost,127.0.0.1,192.168.1.42"
export MMRT_ALLOWED_ORIGINS="http://localhost:8088,http://192.168.1.42:8088"
bash start.sh 0.0.0.0 8088
```

---

## API

| Endpoint          | Description                              |
|-------------------|------------------------------------------|
| `GET /`           | Dashboard (index.html)                   |
| `WS  /ws`         | WebSocket: 1 JSON snapshot/second        |
| `GET /api/history?minutes=5` | Last N minutes of metrics   |
| `GET /api/status` | Server status (version, clients, OS, uptime) |

### WebSocket JSON shape
```json
{
  "ts":     1718000000,
  "iso":    "2024-06-10T12:00:00+00:00",
  "system": "Linux",
  "cpu":    { "percent": 12.4, "cores": 4, "freq_mhz": 1800.0 },
  "ram":    { "total_gb": 8.0, "used_gb": 3.2, "percent": 40.0, "swap_percent": 0.0 },
  "disk":   { "total_gb": 64.0, "used_gb": 20.1, "percent": 31.4, "read_mb_s": 0.0, "write_mb_s": 0.12 },
  "net":    { "sent_mb_s": 0.02, "recv_mb_s": 0.15, "total_sent_gb": 1.2, "total_recv_gb": 4.5 },
  "temps":  { "avg_c": 48.2, "source": "cpu_thermal" }
}
```
`temps` is `null` on Windows unless [LibreHardwareMonitor](https://librehardwaremonitor.org/) is running with its Web Server enabled (see *Temperature Support* below).

---

## Design Decisions

| Decision | Rationale |
|---|---|
| `cpu_percent(interval=None)` | Non-blocking; cadence controlled by the loop, not psutil |
| `asyncio.to_thread()` for I/O | psutil calls never block the event loop |
| SQLite WAL mode | Concurrent reads without locking writes |
| Circular buffer (`ts < now - 3600`) | Disk usage capped at ~10 MB after 60 min |
| Single `index.html` | Zero build step; works offline after first load |
| chartjs-plugin-streaming | GPU-accelerated canvas scroll; no DOM reflows |

---

## Temperature Support

| Platform | Sensor key | Notes |
|---|---|---|
| Raspberry Pi (Linux) | `cpu_thermal` | Always available |
| Intel Linux | `coretemp` | Requires `lm-sensors` |
| AMD Linux | `k10temp` | Built-in |
| Windows | — | `psutil` has no temperature API; pill shows *"no disponible (Win)"* |
| Windows + LibreHardwareMonitor | `LibreHardwareMonitor` | Optional bridge — install LHM, enable *Options → Remote Web Server* (port 8085). Override URL with `MMRT_LHM_URL`, disable with `MMRT_LHM_URL=off`. |
