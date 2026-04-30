<div align="center">

# 🚀 MicroMonitor-RT

<img src="https://raw.githubusercontent.com/MikeUchiha122/micromonitor/main/docs/banner.png" alt="MicroMonitor-RT Banner" width="100%">

[![Version](https://img.shields.io/badge/📦_v1.0.3--secure-2ECC71?style=for-the-badge)](https://github.com/MikeUchiha122/micromonitor/releases)
[![License](https://img.shields.io/badge/⚖️_MIT_License-FFD700?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/🐍_Python_3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/⚡_FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Build Status](https://img.shields.io/badge/✅_Build_Passing-4CAF50?style=for-the-badge)](https://github.com/MikeUchiha122/micromonitor)
[![Security](https://img.shields.io/badge/🔒_Secure-A51C1C?style=for-the-badge)]()
[![Platform](https://img.shields.io/badge/🖥️_Linux_Windows_macOS-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MikeUchiha122/micromonitor)

**🔥 Monitoreo de Sistema en Tiempo Real de Alto Rendimiento 🔥**

*Plataforma ligera y segura para monitoreo continuo con consumo mínimo de recursos*

[Características](#-características) • [Instalación](#-instalación-rápida) • [Uso](#-inicio-rápido) • [API](#-api-endpoints) • [Documentación](INSTALACION.md) • [Seguridad](INFORME_SEGURIDAD.md)

</div>

---

## 🎯 ¿Por qué MicroMonitor-RT?

<table>
<tr>
<td width="50%">

### 💡 **Rendimiento Superior**
- ⚡ Ejecución al **< 1% CPU**
- 🎯 Optimizado para **Raspberry Pi 5**
- 🚀 Gráficos acelerados por GPU
- 💾 Uso de disco limitado (~10 MB)

</td>
<td width="50%">

### 🔐 **Seguridad por Diseño**
- 🛡️ Solo loopback por defecto
- ✅ Filtros de host y origen
- 🔒 Exposición LAN opt-in
- 🚨 Headers de seguridad incluidos

</td>
</tr>
<tr>
<td width="50%">

### 🌐 **Multiplataforma**
- 🐧 Linux / WSL2
- 🪟 Windows (nativo)
- 🍎 macOS
- 🍓 Raspberry Pi OS

</td>
<td width="50%">

### 🎨 **Tecnología Moderna**
- ⚡ FastAPI + WebSocket
- 📊 Chart.js Streaming
- 🎨 Tailwind CSS
- 💾 SQLite (modo WAL)

</td>
</tr>
</table>

---

## ✨ Características Principales

<div align="center">

| 🎯 Característica | 📝 Descripción | 🔥 Beneficio |
|:---:|:---|:---:|
| **⏱️ Tiempo Real** | WebSocket @ 1 Hz | Datos instantáneos |
| **📊 Visualización** | Chart.js Streaming | Gráficos fluidos |
| **💾 Persistencia** | SQLite Circular Buffer | Historial configurable |
| **🔐 Seguridad** | Host/Origin filtering | Acceso controlado |
| **📱 Responsive** | Single-file frontend | Funciona en móviles |
| **🎨 Temas** | Modo claro/oscuro | Adaptable |

</div>

---

## 📸 Capturas de Pantalla

<div align="center">

### 🎨 Dashboard Principal
*Próximamente: Agregar capturas aquí*

```
┌─────────────────────────────────────────────────────┐
│  📊 MicroMonitor-RT Dashboard                       │
├─────────────────────────────────────────────────────┤
│  📈 CPU: 12.4%  💾 RAM: 40.0%  🌡️ 48.2°C        │
│  ┌───────────────────────────────────────────────┐  │
│  │  [Gráfico en tiempo real de métricas]         │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

</div>

---

## 🚀 Instalación Rápida

<details>
<summary><b>🐧 Linux / WSL2 / Raspberry Pi</b></summary>

```bash
# Clonar repositorio
git clone https://github.com/MikeUchiha122/micromonitor.git
cd micromonitor

# Crear entorno virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
bash start.sh
```
</details>

<details>
<summary><b>🪟 Windows (Nativo)</b></summary>

```powershell
# Clonar repositorio
git clone https://github.com/MikeUchiha122/micromonitor.git
cd micromonitor

# Crear entorno virtual
python -m venv .venv
.venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
start.bat
```
</details>

---

## 🎮 Inicio Rápido

### 🖥️ Comandos Básicos

| 🎯 Plataforma | 💻 Comando | 🌐 Acceso |
|:---:|:---|:---:|
| **Linux/WSL2** | `bash start.sh` | `http://localhost:8088` |
| **Windows** | `start.bat` | `http://localhost:8088` |
| **Personalizado** | `bash start.sh 0.0.0.0 9000` | `http://IP:9000` |

> **💡 Tip**: El puerto por defecto es **8088** para evitar conflictos con servicios comunes (puerto 8000 suele estar ocupado por Splunk, Django, etc.)

---

## 🌐 Configuración de Red (LAN)

<details>
<summary><b>🔓 Exponer en la red local (Opcional)</b></summary>

```bash
# Configurar hosts permitidos
export MMRT_ALLOWED_HOSTS="localhost,127.0.0.1,192.168.1.42"

# Configurar orígenes permitidos
export MMRT_ALLOWED_ORIGINS="http://localhost:8088,http://192.168.1.42:8088"

# Iniciar escuchando en todas las interfaces
bash start.sh 0.0.0.0 8088
```
</details>

---

## 📡 API Endpoints

<div align="center">

### 🔌 Endpoints Disponibles

| 🛣️ Endpoint | 📋 Método | 📝 Descripción | 📊 Respuesta |
|:---:|:---:|:---|:---:|
| `/` | `GET` | Dashboard principal | HTML (index.html) |
| `/ws` | `WebSocket` | Streaming métricas | JSON 1x/seg |
| `/api/history` | `GET` | Historial métricas | JSON (últimos N min) |
| `/api/status` | `GET` | Estado servidor | JSON (info sistema) |

</div>

### 📦 Formato de Datos WebSocket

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

---

## 🏗️ Arquitectura y Diseño

<div align="center">

```mermaid
graph LR
    A[🖥️ Cliente Browser] -->|WebSocket| B[⚡ FastAPI Server]
    B -->|asyncio| C[📊 psutil Collector]
    C --> D[💾 SQLite WAL]
    B --> E[📈 Chart.js Streaming]
    D -->|History API| A
```

</div>

### 🎯 Decisiones de Diseño

| 🏗️ Componente | ⚙️ Implementación | 🎯 Justificación |
|:---:|:---|:---:|
| **CPU Monitoring** | `cpu_percent(interval=None)` | No bloqueante, control por loop |
| **Async I/O** | `asyncio.to_thread()` | psutil no bloquea event loop |
| **Database** | SQLite WAL mode | Lecturas concurrentes sin lock |
| **Data Retention** | Circular buffer (3600s) | ~10 MB máximo en disco |
| **Frontend** | Single HTML file | Sin build step, offline-ready |
| **Charts** | chartjs-plugin-streaming | GPU accelerated, sin reflow |

---

## 🌡️ Soporte de Temperatura

<div align="center">

| 🖥️ Plataforma | 🌡️ Sensor | 📝 Notas | ✅ Estado |
|:---:|:---:|:---|:---:|
| **🍓 Raspberry Pi** | `cpu_thermal` | Siempre disponible | ✅ Nativo |
| **🐧 Intel Linux** | `coretemp` | Requiere `lm-sensors` | ✅ Con drivers |
| **🐧 AMD Linux** | `k10temp` | Integrado | ✅ Nativo |
| **🪟 Windows** | — | psutil sin API temp | ⚠️ No disponible |
| **🪟 Win + LHM** | `LibreHardwareMonitor` | Requiere LHM Web Server | 🔧 Configurable |

</div>

<details>
<summary><b>⚙️ Configurar LibreHardwareMonitor (Windows)</b></summary>

1. Descargar [LibreHardwareMonitor](https://librehardwaremonitor.org/)
2. Ejecutar LHM como administrador
3. Habilitar: `Options → Remote Web Server` (puerto 8085)
4. Configurar URL en MicroMonitor:
   ```bash
   export MMRT_LHM_URL="http://localhost:8085"
   ```
5. Deshabilitar si es necesario:
   ```bash
   export MMRT_LHM_URL=off
   ```
</details>

---

## 📊 Métricas Monitoreadas

<div align="center">

| 📈 Categoría | 📋 Métricas | 🎯 Frecuencia |
|:---:|:---|:---:|
| **🖥️ CPU** | Uso %, núcleos, frecuencia | 1 Hz |
| **💾 RAM** | Total, usado, %, swap | 1 Hz |
| **💿 Disco** | Espacio, lectura/escritura | 1 Hz |
| **🌐 Red** | Envío/recibo MB/s | 1 Hz |
| **🌡️ Temp** | Temperatura promedio | 1 Hz |

</div>

---

## 🤝 Contribuir

<div align="center">

**¡Las contribuciones son bienvenidas! 🎉**

[![Contributions Welcome](https://img.shields.io/badge/💡_Contributions_Welcome-brightgreen?style=for-the-badge)](CONTRIBUTING.md)

</div>

### 📝 Pasos para contribuir:

```mermaid
graph TD
    A[🍴 Fork del repositorio] --> B[🌿 Crear rama feature]
    B --> C[✏️ Hacer cambios]
    C --> D[✅ Ejecutar tests]
    D --> E[📦 Commit cambios]
    E --> F[🚀 Push a tu fork]
    F --> G[🎉 Abrir Pull Request]
```

1. 🍴 **Fork** el proyecto
2. 🌿 Crea tu rama: `git checkout -b feature/AmazingFeature`
3. ✏️ Realiza tus cambios
4. ✅ Ejecuta: `python -m pytest tests/`
5. 📦 Commit: `git commit -m 'Add: AmazingFeature'`
6. 🚀 Push: `git push origin feature/AmazingFeature`
7. 🎉 Abre un **Pull Request**

---

## 📄 Licencia

<div align="center">

[![MIT License](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

Distribuido bajo la **Licencia MIT**. Ver [`LICENSE`](LICENSE) para más información.

</div>

---

## 📬 Contacto y Soporte

<div align="center">

| 📱 Canal | 🔗 Enlace |
|:---:|:---:|
| **👤 Autor** | MikeUchiha122 |
| **🐙 GitHub** | [@MikeUchiha122](https://github.com/MikeUchiha122) |
| **📁 Repositorio** | [MicroMonitor-RT](https://github.com/MikeUchiha122/micromonitor) |
| **🐛 Issues** | [Reportar Bug](https://github.com/MikeUchiha122/micromonitor/issues) |
| **💡 Features** | [Sugerir Mejora](https://github.com/MikeUchiha122/micromonitor/issues) |

</div>

---

## 🌟 Agradecimientos

<div align="center">

**Hecho con ❤️ y:**

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![psutil](https://img.shields.io/badge/psutil-3776AB?style=flat)](https://github.com/giampaolo/psutil)
[![Chart.js](https://img.shields.io/badge/Chart.js-FF6384?style=flat&logo=chart.js&logoColor=white)](https://www.chartjs.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)

</div>

---

<div align="center">

### 🚀 **MicroMonitor-RT** - Monitoreo profesional, ligero y seguro

<img src="https://img.shields.io/badge/⭐_¡Dale_una_estrella_si_te_gusta!-FFD700?style=for-the-badge" alt="Star this repo">

**© 2024 MikeUchiha122. Todos los derechos reservados.**

</div>
