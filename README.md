# 🔒 SecScan — Automatización de Análisis SAST con Kiuwan

Herramienta de escritorio (GUI) que automatiza el flujo completo de análisis estático de código (SAST) sobre repositorios de Bitbucket utilizando **Kiuwan Local Analyzer**. Permite escanear repositorios, Pull Requests, commits y branches desde una interfaz intuitiva construida con PyQt5.

---

## 🎯 ¿Cuándo usar SecScan?

Esta herramienta está diseñada para equipos de **Application Security (AppSec)** que necesitan ejecutar escaneos SAST manuales bajo demanda, incluso cuando la organización ya cuenta con Kiuwan integrado en su pipeline CI/CD.

**¿Por qué los desarrolladores solicitan escaneos manuales si ya existe un pipeline?** Existen varios escenarios reales donde el escaneo automatizado del pipeline no es suficiente:

- **Validación pre-merge**: Un desarrollador quiere verificar que su PR o commit no introduce nuevas vulnerabilidades *antes* de hacer merge, sin esperar a que el pipeline completo se ejecute.
- **Escaneo selectivo (diff-based)**: El pipeline escanea todo el repositorio. SecScan permite escanear únicamente los archivos modificados de un commit o PR específico, lo que es mucho más rápido y enfocado.
- **Branches de feature no integradas**: Ramas de desarrollo que aún no están en el flujo del pipeline y necesitan ser evaluadas por seguridad.
- **Hotfixes y análisis urgentes**: Cambios críticos que necesitan validación de seguridad inmediata con reportes generados al instante.
- **Fallos o demoras en el pipeline**: Cuando el pipeline falla, está saturado o los resultados no son accesibles fácilmente.
- **Carpetas locales**: Código fuente que no está en Bitbucket o que se necesita escanear directamente desde el disco local.

---

## 🌟 Características Principales

- **Detección automática de tipo de URL**: Reconoce si la URL de Bitbucket corresponde a un repositorio, Pull Request, commit o branch, y ajusta el flujo de forma automática.
- **Obtención automática de ramas**: Para Pull Requests, consulta la API de Bitbucket para detectar la rama origen. Para commits, busca en qué rama(s) se encuentra.
- **Clonado y extracción de archivos**: Clona el repositorio, obtiene el diff (archivos modificados/agregados) y los prepara para el escaneo.
- **Escaneo SAST con Kiuwan**: Ejecuta Kiuwan Local Analyzer sobre los archivos extraídos y captura el código y la URL del análisis generado.
- **Descarga automática de reportes**: Descarga reportes de análisis de código y seguridad (PDF y CSV) mediante la API de Kiuwan y Selenium (headless Chrome).
- **Escaneo de carpetas locales**: Permite escanear una carpeta local directamente sin necesidad de clonar desde Bitbucket.
- **Persistencia de configuración**: Guarda credenciales y rutas de configuración en `config.json` para reutilizar entre sesiones.
- **Soporte Unicode completo**: Caracteres especiales (ñ, á, é, í, ó, ú) permitidos en todos los campos, rutas y contraseñas.

---

## 🛠️ Prerrequisitos del Sistema
### 💻 Sistemas Operativos
> **Sistema operativo:** Desarrollado y validado en **Windows 10/11**. Compatible con Linux y macOS, aunque no ha sido verificado en estos entornos.

### 📋 Software Requerido

Antes de instalar y ejecutar SecScan, asegúrate de tener lo siguiente configurado en tu máquina:

| Prerrequisito | Descripción | ¿Cómo verificar? |
|---|---|---|
| **Python 3.8+** | Necesario para ejecutar la interfaz y toda la lógica de la aplicación. | `python --version` |
| **Git** | Debe estar instalado y disponible en el PATH. Se utiliza para clonar repositorios de Bitbucket. | `git --version` |
| **Java JDK 8+** | Requerido por Kiuwan Local Analyzer para ejecutar los escaneos SAST. Sin Java, Kiuwan no funciona. | `java -version` |
| **Kiuwan Local Analyzer** | Descárgalo desde la plataforma de Kiuwan. Necesitarás la ruta al ejecutable `agent.cmd` (Windows) o `agent.sh` (Linux/Mac). | Verificar que el archivo exista en disco. |
| **Cuenta de Kiuwan** | Usuario y contraseña de Kiuwan con permisos para crear análisis y descargar reportes vía API. | Intentar login en [kiuwan.com](https://www.kiuwan.com) |
| **Cuenta de Bitbucket** | Acceso a los repositorios objetivo. Se necesita un usuario/correo electrónico de Bitbucket. | Login en [bitbucket.org](https://bitbucket.org) |
| **App Password de Bitbucket** | Token de API (App Password) para autenticación con la API de Bitbucket. **No uses tu contraseña principal**; genera un App Password desde *Bitbucket > Personal Settings > App Passwords* con permisos de lectura de repositorios y pull requests. | [Guía de App Passwords](https://support.atlassian.com/bitbucket-cloud/docs/app-passwords/) |
| **Google Chrome** | Necesario para la descarga automática de reportes PDF vía Selenium (se ejecuta en modo headless). | `google-chrome --version` |

---

## 🚀 Inicio Rápido

### 1. Clonar el repositorio
```bash
git clone <URL_DEL_REPOSITORIO>
cd SecScan
```

### 2. Ejecutar la aplicación
La forma **recomendada** es usar `run.py`, que verifica e instala automáticamente las dependencias de Python:
```bash
python run.py
```

> *Alternativamente, si prefieres instalar las dependencias de forma manual:*
> ```bash
> pip install -r requirements.txt
> python src/main.py
> ```

### 3. Configurar credenciales
Al abrir la aplicación, haz clic en el botón **🔐 Configurar Credenciales** para ingresar:
- **Bitbucket**: Email de tu cuenta + App Password (token de API).
- **Kiuwan**: Usuario + Contraseña de la plataforma Kiuwan.

Las credenciales se guardan en el archivo `config.json` si marcas la opción "Recordar credenciales". 

> 💡 **Nota de Seguridad**: El proyecto incluye un archivo `config.example.json` de referencia. La primera vez que guardes tu configuración en la interfaz gráfica, se generará tu `config.json` real automáticamente. Este archivo local está ignorado por Git para evitar que subas credenciales reales por accidente.

### 4. Configurar rutas
En la sección **CONFIGURACIÓN** de la interfaz:
- **📁 Carpeta de análisis**: Ruta donde se guardarán los clonados, archivos extraídos y reportes. Puedes escribirla directamente o usar el botón 🔍 para seleccionarla. Haz clic en 💾 para guardar.
- **🔧 Binario Kiuwan**: Ruta al ejecutable de Kiuwan Local Analyzer (`agent.cmd` o `agent.sh`). Selecciónalo con 🔍 y guarda con 💾.

### 5. Escanear repositorios

```
1. Ingresa un identificador de Historia de Usuario (HU) en el campo correspondiente.
2. Pega las URLs de Bitbucket (una por línea) en el campo de URLs.
3. Haz clic en "Cargar URLs"        → Detecta el tipo de cada URL y muestra la tabla.
4. Si alguna rama no se detectó automáticamente, edítala manualmente en la columna "Rama / Ref" de la tabla (es la rama que se clonará).
5. Haz clic en "Preparar archivos"  → Clona repositorios, obtiene ramas y extrae archivos.
6. Haz clic en "Escanear Kiuwan"    → Ejecuta el análisis SAST y descarga reportes.
```

También puedes escanear una **carpeta local** directamente con el botón **📂 Escanear Carpeta Local**.

---

## 🎯 Tipos de URL Soportados

| Tipo | Ejemplo de URL | Rama |
|---|---|---|
| **Repositorio** | `https://bitbucket.org/workspace/repo` | Manual (default: `main`) |
| **Pull Request** | `https://bitbucket.org/workspace/repo/pull-requests/123` | Automática (API de Bitbucket) |
| **Commit** | `https://bitbucket.org/workspace/repo/commits/abc123def` | Automática o manual |
| **Branch** | `https://bitbucket.org/workspace/repo/branch/feature-x` | Automática (extraída de URL) |
| **Carpeta Local** | Seleccionada desde el explorador de archivos | N/A |

---

## 📁 Estructura del Proyecto

```
SecScan/
├── run.py                               # Punto de entrada recomendado (verifica dependencias)
├── config.json                          # Configuración local (credenciales y rutas) — NO se sube a Git
├── requirements.txt                     # Dependencias de Python
├── README.md                            # Este archivo
├── src/
│   ├── main.py                          # Punto de entrada alternativo (sin verificación de deps)
│   ├── core/
│   │   ├── analysis.py                  # Clase Analysis: lógica principal de cada escaneo
│   │   ├── config_manager.py            # Lectura/escritura de config.json
│   │   ├── git_utils.py                 # Clonado Git, llamadas a API de Kiuwan, descarga de reportes
│   │   ├── utils.py                     # Parseo de URLs de Bitbucket, sanitización de rutas
│   │   ├── download_reports_selenium.py # Descarga de reportes PDF via Selenium (headless Chrome)
│   │   ├── selector_kiuwan.py           # Selectores XPath para la navegación en Kiuwan (Selenium)
│   │   └── formatos/                    # Plantillas Excel para reportes (Inventario, Reporte Kiuwan)
│   └── ui/
│       ├── main_window.py               # Ventana principal PyQt5 (interfaz completa)
│       ├── log_window.py                # Ventana de logs en tiempo real
│       ├── theme.py                     # Tema visual de la aplicación
│       └── utils.py                     # Utilidades de UI (sincronización, carpetas, correlativos)
├── scripts/                             # Scripts auxiliares de desarrollo y depuración
└── tests/
    └── test_logic.py                    # Tests unitarios
```

---

## 🔐 Seguridad

> ⚠️ **Importante**: Las credenciales se almacenan en texto plano en `config.json`.

### Recomendaciones:
- ✅ El archivo `config.json` está incluido en `.gitignore` y **nunca** debe subirse al repositorio.
- ✅ Usa **App Passwords** de Bitbucket en lugar de tu contraseña principal.
- ✅ Revisa los permisos de archivo de `config.json` en tu sistema operativo.
- ✅ No compartas el archivo `config.json` con otros usuarios.

---

## ✅ Validaciones Automáticas

La aplicación valida automáticamente antes de proceder:

- Historia de Usuario (HU) especificada.
- Al menos una URL ingresada.
- Carpeta de análisis configurada y existente.
- Ruta de Kiuwan Local Analyzer configurada.
- Todas las ramas especificadas antes de procesar.
- Git instalado y accesible en el sistema.
- Caracteres especiales en rutas y contraseñas.

---

## 🐛 Solución de Problemas

| Problema | Causa probable | Solución |
|---|---|---|
| `No se encontró el ejecutable de Git` | Git no está instalado o no está en el PATH. | Instala Git y verifica con `git --version`. |
| `No se encontró el ejecutable de Kiuwan` | La ruta al `agent.cmd`/`agent.sh` es incorrecta. | Verifica y actualiza la ruta en la configuración de la app. |
| `La rama 'X' no existe en el repositorio` | La rama especificada no se encontró en Bitbucket. | Edita la rama en la tabla de análisis. |
| `Fallo de autenticación` (Git clone) | Credenciales de Bitbucket incorrectas. | Regenera tu App Password en Bitbucket y actualízalo en la app. |
| `Error de autenticación con Kiuwan` | Usuario/contraseña de Kiuwan incorrectos. | Verifica credenciales de Kiuwan en el diálogo de configuración. |
| `Kiuwan no encontró archivos analizables` | Los archivos no corresponden a tecnologías soportadas por Kiuwan. | Revisa que el repositorio contenga código fuente (no solo configs/binarios). |
| `Error con Selenium` / Reportes no descargan | Problema conocido: uno de los reportes PDF del portal de Kiuwan falla frecuentemente al descargarse vía Selenium. Rara vez se descarga con éxito. | Es un comportamiento recurrente del portal de Kiuwan. Si el resto de reportes se descargaron correctamente, puedes descargar ese PDF manualmente desde el portal. |
| `Error con Selenium: cannot find Chrome binary` / `session not created` | Google Chrome no está instalado en el sistema, o hay incompatibilidad entre la versión de Chrome y ChromeDriver. | Instala o actualiza Google Chrome. Selenium 4+ gestiona ChromeDriver automáticamente, pero el navegador Chrome debe estar instalado. |
| `No se pudo conectar con el servidor de Kiuwan` | Sin conectividad a Internet o proxy bloqueando. | Verifica tu conexión y la configuración de proxy. |

---

## ⚠️ Limitaciones Conocidas

- **Solo Bitbucket**: Actualmente SecScan solo soporta repositorios alojados en **Bitbucket Cloud**. No es compatible con GitHub, GitLab ni Bitbucket Server (on-premise).
- **Solo Kiuwan**: El motor de escaneo SAST utilizado es exclusivamente Kiuwan Local Analyzer. No soporta otras herramientas SAST.
- **Credenciales en texto plano**: Las credenciales se almacenan sin cifrado en `config.json`. No es apto para entornos compartidos sin control de acceso al equipo.
- **Dependencia de Chrome**: La descarga de ciertos reportes PDF requiere Google Chrome instalado (Selenium headless).

---

## 🚀 Roadmap

### ✅ Implementado
- [x] Detección automática de tipos de URL
- [x] Interfaz intuitiva con flujo paso a paso
- [x] Obtención automática de ramas desde API de Bitbucket
- [x] Persistencia de configuración entre sesiones
- [x] Soporte de caracteres especiales (Unicode completo)
- [x] Escaneo de carpetas locales
- [x] Descarga automática de reportes (API + Selenium)
- [x] Sistema de logs en tiempo real

### 🔄 Próximas Versiones
- [ ] Encriptación de credenciales en config.json
- [ ] Historial de análisis anteriores
- [ ] Exportación de reportes consolidados (PDF, Excel)
- [ ] Notificaciones en tiempo real del estado de análisis
- [ ] Soporte para herramientas SAST adicionales

---

## 📄 Licencia

Herramienta de uso interno para automatización de análisis de seguridad de código.

---

**¡Listo para escanear! 🚀**
