# 🔴 MicroMonitor-RT — Informe de Auditoría de Seguridad

**Fecha:** 2026-04-22  
**Auditor:** Penetration Tester / Security Architect  
**Versión auditada:** 1.0.0  
**Resultado:** 12 vulnerabilidades encontradas — corregidas en v1.0.1-secure;
endurecimiento adicional aplicado en v1.0.2-secure (ver "Hardening v1.0.2" más abajo)

---

## Resumen Ejecutivo

| Severidad   | Encontradas | Corregidas |
|-------------|-------------|------------|
| 🔴 CRÍTICA  | 2           | 2          |
| 🟠 ALTA     | 4           | 4          |
| 🟡 MEDIA    | 4           | 4          |
| 🔵 BAJA     | 2           | 2          |
| **TOTAL**   | **12**      | **12**     |

---

## Vulnerabilidades Detalladas

---

### [FIX-01] 🔴 CRÍTICA — Sin Rate Limiting en WebSocket

**Archivo:** `main.py` · `class ConnectionManager`  
**Tipo:** DoS / Resource Exhaustion  
**CVSS estimado:** 8.6

**Descripción:**  
El endpoint `/ws` aceptaba conexiones ilimitadas desde cualquier IP sin ningún control de frecuencia. Un atacante podía ejecutar un script como el siguiente:

```python
# PoC ataque (NO ejecutar)
import asyncio, websockets
async def flood():
    while True:
        await websockets.connect("ws://localhost:8000/ws")
asyncio.run(flood())
```

Esto agotaría los file descriptors del sistema operativo en segundos, tirando el servidor completamente.

**Fix aplicado** (v1.0.1, refinado en v1.0.2 — limpia buckets vacíos para evitar leak de memoria con muchas IPs distintas):
```python
WS_RATE_LIMIT_COUNT  = 10
WS_RATE_LIMIT_WINDOW = 60

def _rate_ok(self, ip: str) -> bool:
    now = time.monotonic()
    recent = [t for t in self._ip_ts[ip] if now - t < WS_RATE_LIMIT_WINDOW]
    if len(recent) >= WS_RATE_LIMIT_COUNT:
        self._ip_ts[ip] = recent
        return False
    recent.append(now)
    self._ip_ts[ip] = recent
    for stale_ip in [k for k, v in self._ip_ts.items() if not v]:
        del self._ip_ts[stale_ip]
    return True
```

---

### [FIX-02] 🔴 CRÍTICA — Sin Límite de Clientes WebSocket Concurrentes

**Archivo:** `main.py` · `ConnectionManager.connect()`  
**Tipo:** DoS / Memory Exhaustion  
**CVSS estimado:** 8.2

**Descripción:**  
Sin un cap global, 10,000 conexiones simultáneas consumirían toda la RAM disponible. En una Raspberry Pi con 4 GB, esto ocurre en minutos con una botnet mínima.

**Fix aplicado:**
```python
MAX_WS_CLIENTS = 32  # Cap duro global

if len(self._clients) >= MAX_WS_CLIENTS:
    await ws.close(code=status.WS_1008_POLICY_VIOLATION)
    return False
```

---

### [FIX-03] 🟠 ALTA — Parámetro `minutes` sin Validación (Inyección de Recursos)

**Archivo:** `main.py` · `GET /api/history?minutes=`  
**Tipo:** Resource Amplification / DoS  
**CVSS estimado:** 7.5

**Descripción:**  
El parámetro `minutes` se pasaba directamente a la query SQLite sin límite superior. Una petición maliciosa podía forzar lecturas masivas de la DB:

```
GET /api/history?minutes=999999999
GET /api/history?minutes=-1
```

El primero generaría una query que intenta leer años de datos; el segundo podría producir comportamientos indefinidos con el cálculo `cutoff = now - (minutes * 60)`.

**Fix aplicado:**
```python
minutes = max(1, min(minutes, 60))  # Clamped: 1 ≤ minutes ≤ 60
```

---

### [FIX-04] 🟠 ALTA — Ausencia Total de HTTP Security Headers

**Archivo:** `main.py` (middlewares)  
**Tipo:** XSS / Clickjacking / MIME Sniffing / Info Disclosure  
**CVSS estimado:** 7.1

**Descripción:**  
El servidor no emitía ninguna cabecera de seguridad. Esto permitía:

- **Clickjacking:** El dashboard podía ser embebido en un iframe malicioso (`X-Frame-Options` ausente).
- **MIME Sniffing:** El navegador podía re-interpretar tipos de contenido (`X-Content-Type-Options` ausente).
- **XSS amplificado:** Sin `Content-Security-Policy`, cualquier XSS podía cargar scripts externos.
- **Referrer leakage:** URLs internas se filtraban en cabeceras Referer.

**Fix aplicado:** Middleware `SecurityHeadersMiddleware` inyecta en cada respuesta:
```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: no-referrer
Cache-Control: no-store
Permissions-Policy: geolocation=(), microphone=(), camera=()
Content-Security-Policy: default-src 'self'; script-src 'self' ... [whitelist estricto]
```

---

### [FIX-05] 🟠 ALTA — `/api/status` Expone Epoch de Boot del Sistema

**Archivo:** `main.py` · `api_status()`  
**Tipo:** Information Disclosure  
**CVSS estimado:** 6.5

**Descripción:**  
El endpoint devolvía:
```json
{ "uptime": 1718000000 }
```
Este timestamp Unix exacto del último boot es usado frecuentemente en fingerprinting de sistemas operativos y puede ayudar a correlacionar identidades de servidores o detectar si el sistema fue reiniciado recientemente (útil en ataques post-explotación).

**Fix aplicado:**
```python
"uptime_s": round(time.time() - psutil.boot_time())  # Delta seguro, no epoch absoluto
```

---

### [FIX-06] 🟠 ALTA — CORS Ausente (Implícitamente Wildcard)

**Archivo:** `main.py` (middlewares)  
**Tipo:** Cross-Origin Resource Sharing misconfiguration  
**CVSS estimado:** 6.8

**Descripción:**  
Sin middleware CORS explícito, FastAPI en algunos escenarios no bloquea peticiones cross-origin. Cualquier sitio web podría hacer fetch a `/api/history` desde el navegador de una víctima en red local y exfiltrar las métricas del sistema.

**Fix aplicado:**
```python
app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost", "http://localhost:8000",
                   "http://127.0.0.1", "http://127.0.0.1:8000"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=[],
)
```

---

### [FIX-07] 🟡 MEDIA — Permisos del Archivo SQLite Demasiado Abiertos

**Archivo:** `main.py` · `db_connect()`  
**Tipo:** Insecure File Permissions  
**CVSS estimado:** 5.5

**Descripción:**  
El archivo `data/metrics.db` se creaba con permisos `0o644` (lectura para todos los usuarios del sistema). En un servidor compartido, cualquier usuario local podía leer el historial completo de métricas.

**Fix aplicado:**
```python
os.chmod(DB_PATH, stat.S_IRUSR | stat.S_IWUSR)  # 0o600 — solo el propietario
```

---

### [FIX-08] 🟡 MEDIA — Excepciones Sin Manejar Filtran Stacktraces

**Archivo:** `main.py` (global)  
**Tipo:** Information Disclosure / Debug Exposure  
**CVSS estimado:** 5.3

**Descripción:**  
Sin un handler de excepciones global, FastAPI devolvía stacktraces completos al cliente en caso de error 500. Esto revelaba rutas absolutas del sistema de archivos, versiones de librerías y estructura interna del código.

También: `docs_url`, `redoc_url` y `openapi_url` estaban habilitados por defecto, exponiendo el esquema completo de la API.

**Fix aplicado:**
```python
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

@app.exception_handler(Exception)
async def global_exc_handler(request, exc):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
```

---

### [FIX-09] 🟡 MEDIA — Sin Límite de Tamaño en Payload SQLite

**Archivo:** `main.py` · `db_insert()`  
**Tipo:** Storage DoS / DB Corruption Risk  
**CVSS estimado:** 4.9

**Descripción:**  
Si una anomalía en `psutil` generaba un snapshot anormalmente grande (o si un atacante con acceso al proceso pudiera inyectar datos), la DB podría crecer sin control.

**Fix aplicado** (v1.0.2 elevó el límite a 16 KB tras observar que el payload con 20 procesos podía superar 4 KB y descartarse silenciosamente):
```python
MAX_PAYLOAD_BYTES = 16_384

if len(payload.encode()) > MAX_PAYLOAD_BYTES:
    log.warning("Payload too large, skipping")
    return
```

---

### [FIX-10] 🟡 MEDIA — `disk_io_counters()` Puede Retornar `None` (Crash en Contenedores)

**Archivo:** `main.py` · `MetricsCollector._disk()`  
**Tipo:** Unhandled None / Application Crash  
**CVSS estimado:** 5.0

**Descripción:**  
En entornos sin acceso a I/O de disco (contenedores Docker sin privilegios, algunas VMs), `psutil.disk_io_counters()` retorna `None`. El código original hacía aritmética directa sobre el resultado sin verificación, causando `AttributeError` y crash del loop de métricas.

```python
# Código vulnerable
curr = psutil.disk_io_counters()
read_mb_s = (curr.read_bytes - ...) / dt  # AttributeError si curr es None
```

**Fix aplicado:**
```python
curr = psutil.disk_io_counters()
read_mb_s = write_mb_s = 0.0
if curr is not None and self._disk_io is not None:
    read_mb_s  = (curr.read_bytes  - self._disk_io.read_bytes)  / dt / 1e6
    write_mb_s = (curr.write_bytes - self._disk_io.write_bytes) / dt / 1e6
```

---

### [FIX-11] 🔵 BAJA — Sin Validación del Header `Origin` en WebSocket

**Archivo:** `main.py` · `websocket_endpoint()`  
**Tipo:** Cross-Site WebSocket Hijacking (CSWSH)  
**CVSS estimado:** 4.3

**Descripción:**  
Sin validar el header `Origin`, una página web maliciosa podía establecer una conexión WebSocket al monitor desde el navegador de una víctima en la misma red, recibiendo el stream de métricas en tiempo real.

**Fix aplicado** (v1.0.2 reemplazó `startswith` por matching exacto: `startswith("http://localhost")` aceptaba `http://localhost.evil.com`, lo que abría el mismo CSWSH que se intentaba cerrar):
```python
origin = ws.headers.get("origin", "")
if origin and origin not in ALLOWED_ORIGINS:
    await ws.close(code=status.WS_1008_POLICY_VIOLATION)
    return
```

---

### [FIX-12] 🔵 BAJA — Sin Middleware `TrustedHost`

**Archivo:** `main.py` (middlewares)  
**Tipo:** HTTP Host Header Injection  
**CVSS estimado:** 3.7

**Descripción:**  
Sin validación del header `Host`, peticiones con cabeceras manipuladas (`Host: evil.com`) podían usarse para envenenar cachés de proxies reversos o generar URLs maliciosas en logs.

**Fix aplicado** (v1.0.2 retiró `"*"` y `"0.0.0.0"`: el wildcard anulaba completamente el filtro. La lista efectiva queda en loopback por defecto y se extiende vía `MMRT_ALLOWED_HOSTS` cuando se necesita acceso por LAN):
```python
ALLOWED_HOSTS = _csv_env("MMRT_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
```

---

## Tabla de Cambios por Archivo

| Archivo            | Líneas modificadas | Vulnerabilidades resueltas |
|--------------------|--------------------|---------------------------|
| `main.py`          | ~120 líneas        | FIX-01 a FIX-12 + hardening v1.0.2 |
| `index.html`       | versión en footer  | N/A (frontend sin vulns activas)   |
| `start.sh`/`start.bat` | bind por defecto a `127.0.0.1` | Coherente con CORS/TrustedHost |
| `requirements.txt` | quitada dependencia redundante `websockets` | — |

---

## Hardening v1.0.2 (post-auditoría, sobre los mismos archivos)

Defectos detectados al revisar el resultado de v1.0.1-secure y corregidos en v1.0.2:

| Punto | Defecto residual en v1.0.1 | Corrección en v1.0.2 |
|---|---|---|
| FIX-01 | `_ip_ts` crecía indefinidamente — leak de memoria con muchas IPs distintas | Buckets vacíos eliminados en cada chequeo |
| FIX-09 | `MAX_PAYLOAD_BYTES = 4_096` descartaba snapshots reales (20 procesos > 4 KB) | Elevado a 16 KB |
| FIX-11 | `origin.startswith("http://localhost")` aceptaba `http://localhost.evil.com` | Matching exacto contra el set |
| FIX-12 | `allowed_hosts=[..., "*"]` anulaba el middleware completo | Lista loopback + override vía `MMRT_ALLOWED_HOSTS` |
| Loop  | Una excepción puntual en `psutil` mataba el loop de métricas y dejaba el WS sin datos | `try/except` por iteración |
| WS    | `except (WebSocketDisconnect, Exception)` enmascaraba bugs reales | Excepciones logueadas; `disconnect` en `finally` |
| DB    | `chmod` se intentaba en cada conexión | Sólo al crear el archivo |

Bind por defecto en `start.sh` / `start.bat` cambiado a `127.0.0.1` para coincidir con la postura del CORS y del TrustedHost. Para acceso desde LAN (caso documentado del Raspberry Pi accedido desde móvil) se usan los env vars `MMRT_ALLOWED_HOSTS` y `MMRT_ALLOWED_ORIGINS` y se pasa el host explícito al script.

---

## Recomendaciones Adicionales (Post-Auditoría)

Estas mejoras van más allá del alcance del código actual pero se recomiendan para despliegue en redes no confiables:

1. **Autenticación:** Añadir token Bearer en el WebSocket y endpoints REST si el monitor se expone fuera de localhost.
2. **TLS:** Usar `uvicorn --ssl-keyfile --ssl-certfile` o poner Nginx/Caddy como reverse proxy con HTTPS.
3. **Firewall:** Limitar el puerto del monitor (`8088` por defecto) a IPs locales con `ufw allow from 192.168.0.0/24 to any port 8088`.
4. **Systemd hardening:** Usar `PrivateTmp=yes`, `NoNewPrivileges=yes`, `ProtectSystem=strict` en el unit file.
5. **Log rotation:** Configurar `logrotate` para `/logs/*.log` para evitar llenado de disco.

---

*Informe generado como parte de la auditoría de seguridad interna de MicroMonitor-RT v1.0.0*
