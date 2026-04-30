# 📦 MicroMonitor-RT — Guía de Instalación Completa

> Compatible con: **Linux (Debian/Ubuntu)** · **Raspberry Pi 4/5** · **Windows 11 (nativo)** · **Windows + WSL2**

---

## Índice

1. [Requisitos del Sistema](#1-requisitos-del-sistema)
2. [Linux / Debian / Ubuntu](#2-linux--debian--ubuntu)
3. [Raspberry Pi 4 y 5](#3-raspberry-pi-4-y-5)
4. [Windows 11 — Nativo](#4-windows-11--nativo)
5. [Windows 11 — WSL2](#5-windows-11--wsl2)
6. [Ejecutar como Servicio (arranque automático)](#6-ejecutar-como-servicio-arranque-automático)
7. [Verificación y Pruebas](#7-verificación-y-pruebas)
8. [Solución de Problemas](#8-solución-de-problemas)

---

## 1. Requisitos del Sistema

| Componente | Mínimo | Recomendado |
|---|---|---|
| Python | 3.10 | 3.11 o 3.12 |
| RAM libre | 64 MB | 128 MB |
| Disco libre | 50 MB | 100 MB |
| Red | localhost | localhost |
| Navegador | Chrome 90+ / Firefox 88+ | Última versión |

---

## 2. Linux / Debian / Ubuntu

### 2.1 — Instalar dependencias del sistema

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv git lm-sensors
```

> `lm-sensors` es necesario para leer temperaturas de CPU en Intel/AMD.

Activar detección de sensores (opcional pero recomendado):
```bash
sudo sensors-detect --auto
```

### 2.2 — Descomprimir el proyecto

```bash
unzip MicroMonitor-RT-SECURE.zip -d ~/MicroMonitor-RT
cd ~/MicroMonitor-RT/MicroMonitor-RT-secure
```

### 2.3 — Crear entorno virtual e instalar dependencias Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2.4 — Iniciar el servidor

```bash
bash start.sh
```

O manualmente con puerto personalizado:
```bash
uvicorn main:app --host 127.0.0.1 --port 8088 --log-level info
```

### 2.5 — Abrir el dashboard

Abre en tu navegador:
```
http://localhost:8088
```

---

## 3. Raspberry Pi 4 y 5

> Probado en **Raspberry Pi OS (Bookworm 64-bit)**.

### 3.1 — Actualizar el sistema

```bash
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

### 3.2 — Verificar versión de Python

```bash
python3 --version
# Debe mostrar Python 3.10 o superior
```

Si la versión es inferior a 3.10:
```bash
sudo apt install -y python3.11 python3.11-venv python3.11-pip
```

### 3.3 — Instalar dependencias

```bash
sudo apt install -y python3-venv python3-pip git
```

No es necesario instalar `lm-sensors` en Raspberry Pi. El sensor `cpu_thermal` está disponible de forma nativa.

### 3.4 — Descomprimir y preparar

```bash
unzip MicroMonitor-RT-SECURE.zip -d ~/MicroMonitor-RT
cd ~/MicroMonitor-RT/MicroMonitor-RT-secure
chmod +x start.sh
```

### 3.5 — Instalar dependencias Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.6 — Iniciar

```bash
bash start.sh
```

### 3.7 — Acceder desde otro dispositivo en la red local

Por defecto, el monitor sólo escucha en `127.0.0.1` y rechaza cualquier `Host` o `Origin` que no sea localhost (postura del build endurecido). Para exponerlo en la LAN hace falta:

1. Obtén la IP de la Raspberry Pi:
   ```bash
   hostname -I
   # Ejemplo: 192.168.1.42
   ```

2. Levanta el servicio indicando host y los `MMRT_ALLOWED_*`:
   ```bash
   export MMRT_ALLOWED_HOSTS="localhost,127.0.0.1,192.168.1.42"
   export MMRT_ALLOWED_ORIGINS="http://localhost:8088,http://192.168.1.42:8088"
   bash start.sh 0.0.0.0 8088
   ```

3. Desde cualquier PC o móvil en la misma red:
   ```
   http://192.168.1.42:8088
   ```

> ⚠️ Asegúrate de que el firewall no bloquea el puerto 8088:
> ```bash
> sudo ufw allow 8088/tcp
> ```

---

## 4. Windows 11 — Nativo

### 4.1 — Instalar Python

1. Descarga Python 3.11+ desde [python.org/downloads](https://python.org/downloads)
2. Durante la instalación, **marca la casilla** `Add Python to PATH`
3. Verifica en PowerShell:

```powershell
python --version
# Python 3.11.x
```

### 4.2 — Descomprimir el proyecto

Haz clic derecho en `MicroMonitor-RT-SECURE.zip` → **Extraer todo** → elige una carpeta, por ejemplo `C:\MicroMonitor-RT`

### 4.3 — Abrir terminal en la carpeta del proyecto

En el Explorador de Archivos, navega a `C:\MicroMonitor-RT\MicroMonitor-RT-secure`, luego en la barra de dirección escribe `cmd` y presiona Enter.

### 4.4 — Crear entorno virtual e instalar dependencias

```bat
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 4.5 — Iniciar

```bat
start.bat
```

O manualmente:
```bat
uvicorn main:app --host 127.0.0.1 --port 8088 --log-level info
```

### 4.6 — Abrir el dashboard

```
http://localhost:8088
```

> ℹ️ En Windows, el campo de temperatura aparece como **"no disponible (Win)"** porque `psutil` no implementa sensores en Windows. El resto de métricas funcionan con normalidad.

### 4.7 — (Opcional) Activar temperatura de CPU en Windows

MicroMonitor-RT puede leer la temperatura del procesador a través de **LibreHardwareMonitor**, que sí accede a los sensores ACPI / Super-I/O del hardware:

1. Descarga LibreHardwareMonitor desde <https://librehardwaremonitor.org/> y extráelo.
2. Ejecuta `LibreHardwareMonitor.exe` (admin recomendado para acceso completo a sensores).
3. Menú **Options → Remote Web Server → Run** (puerto por defecto **8085**).
4. Reinicia MicroMonitor-RT. La temperatura aparecerá automáticamente con la fuente `LibreHardwareMonitor`.

Variables de entorno opcionales:

| Variable | Default | Descripción |
|---|---|---|
| `MMRT_LHM_URL` | `http://localhost:8085/data.json` | URL del JSON de LibreHardwareMonitor. |
| `MMRT_LHM_URL=off` | — | Desactiva el puente LHM por completo. |

Si LHM no está corriendo, MicroMonitor-RT lo detecta y aplica un *back-off* de 30 s entre intentos — no afecta al rendimiento del bucle de métricas.

---

## 5. Windows 11 — WSL2

WSL2 (Windows Subsystem for Linux) permite correr MicroMonitor-RT en un entorno Linux real dentro de Windows.

### 5.1 — Instalar WSL2

Abre PowerShell **como Administrador**:
```powershell
wsl --install
```

Reinicia el equipo cuando se te pida. Esto instala Ubuntu por defecto.

### 5.2 — Configurar Ubuntu en WSL2

Al abrir Ubuntu por primera vez, crea tu usuario y contraseña. Luego:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv unzip
```

### 5.3 — Copiar el proyecto a WSL2

Desde PowerShell, copia el ZIP al home de WSL2:
```powershell
cp C:\Users\TuUsuario\Downloads\MicroMonitor-RT-SECURE.zip \\wsl$\Ubuntu\home\tu_usuario\
```

O desde dentro de Ubuntu, accede a tus archivos de Windows en `/mnt/c/`:
```bash
cp /mnt/c/Users/TuUsuario/Downloads/MicroMonitor-RT-SECURE.zip ~/
```

### 5.4 — Descomprimir e instalar

```bash
cd ~
unzip MicroMonitor-RT-SECURE.zip -d MicroMonitor-RT
cd MicroMonitor-RT/MicroMonitor-RT-secure

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 5.5 — Iniciar

```bash
bash start.sh
```

### 5.6 — Acceder al dashboard

WSL2 comparte la red con Windows, así que simplemente abre en tu navegador de Windows:
```
http://localhost:8088
```

---

## 6. Ejecutar como Servicio (arranque automático)

### Linux / Raspberry Pi — systemd

Crea el archivo de servicio:
```bash
sudo nano /etc/systemd/system/micromonitor.service
```

Contenido (ajusta las rutas según tu instalación):
```ini
[Unit]
Description=MicroMonitor-RT
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/MicroMonitor-RT/MicroMonitor-RT-secure
ExecStart=/home/pi/MicroMonitor-RT/MicroMonitor-RT-secure/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8088
Restart=always
RestartSec=5

# Hardening
PrivateTmp=yes
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/home/pi/MicroMonitor-RT/MicroMonitor-RT-secure/data

[Install]
WantedBy=multi-user.target
```

Activar e iniciar:
```bash
sudo systemctl daemon-reload
sudo systemctl enable micromonitor
sudo systemctl start micromonitor

# Verificar estado
sudo systemctl status micromonitor
```

Ver logs en tiempo real:
```bash
journalctl -u micromonitor -f
```

### Windows — Tarea Programada

En PowerShell como Administrador:
```powershell
$action  = New-ScheduledTaskAction -Execute "C:\MicroMonitor-RT\MicroMonitor-RT-secure\.venv\Scripts\uvicorn.exe" `
           -Argument "main:app --host 0.0.0.0 --port 8088" `
           -WorkingDirectory "C:\MicroMonitor-RT\MicroMonitor-RT-secure"

$trigger = New-ScheduledTaskTrigger -AtStartup

Register-ScheduledTask -TaskName "MicroMonitor-RT" -Action $action -Trigger $trigger -RunLevel Highest
```

---

## 7. Verificación y Pruebas

Una vez iniciado el servidor, verifica que todo funciona:

### Dashboard
```
http://localhost:8088
```
Debes ver los 4 gráficos actualizándose en tiempo real con datos de CPU, RAM, Disco y Red.

### API de estado
```
http://localhost:8088/api/status
```
Respuesta esperada:
```json
{
  "status": "ok",
  "clients": 0,
  "system": "Linux",
  "uptime_s": 3600
}
```

### Historial de métricas
```
http://localhost:8088/api/history?minutes=5
```

### WebSocket (desde consola del navegador)
Abre las DevTools (F12) → Consola y pega:
```javascript
const ws = new WebSocket("ws://localhost:8088/ws");
ws.onmessage = e => console.log(JSON.parse(e.data));
```
Debes ver un objeto JSON cada segundo.

---

## 8. Solución de Problemas

### `ModuleNotFoundError: No module named 'fastapi'`
El entorno virtual no está activado. Ejecuta:
```bash
source .venv/bin/activate   # Linux/Mac/WSL2
.venv\Scripts\activate      # Windows
```

### `Address already in use` (puerto 8088 ocupado)
Usa otro puerto:
```bash
uvicorn main:app --host 0.0.0.0 --port 8080
```

O libera el puerto:
```bash
# Linux
sudo lsof -ti:8088 | xargs kill -9
# Windows PowerShell
netstat -ano | findstr :8088
taskkill /PID <PID> /F
```

### No aparecen temperaturas (Linux)
```bash
sudo apt install -y lm-sensors
sudo sensors-detect --auto
sensors  # Debe listar sensores disponibles
```

### No aparecen temperaturas (Windows)
`psutil` no expone sensores en Windows. Sigue la sección **4.7** para activar
LibreHardwareMonitor como puente. Si LHM ya está corriendo y aún no se ve nada:

- Comprueba que el Web Server de LHM responde: abre <http://localhost:8085/data.json> en el navegador.
- Si usas otro puerto: `set MMRT_LHM_URL=http://localhost:PUERTO/data.json` antes de lanzar `start.bat`.
- Ejecuta LibreHardwareMonitor como administrador para que el sistema operativo le permita leer los sensores ACPI / Super-I/O.

### Dashboard conecta pero no muestra datos
Verifica que el WebSocket no está bloqueado:
- Desactiva extensiones del navegador tipo ad-blockers
- Prueba en modo incógnito

### `permission denied` al iniciar en Linux
```bash
chmod +x start.sh
```

### Raspberry Pi: proceso termina con OOM (sin memoria)
Activa swap si no está habilitado:
```bash
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile   # Cambia CONF_SWAPSIZE=100 a 512
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
```

---

*MicroMonitor-RT v1.0.1-secure · Guía de instalación*
