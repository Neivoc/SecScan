import subprocess
import requests
import shutil
import os
from .config_manager import ConfigManager
from pathlib import Path
from .utils import sanitize_filename
import re
from time import sleep
from .download_reports_selenium import download_selenium

config = ConfigManager()

from urllib.parse import quote_plus, quote

import logging

logger = logging.getLogger("KiuwanAnalyzer")

def find_git_executable():
    """Busca el ejecutable de git en PATH y rutas comunes."""
    git_path = shutil.which("git")
    if git_path:
        return git_path
        
    # Rutas comunes en Windows
    common_paths = [
        r"C:\Program Files\Git\bin\git.exe",
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Users\{}\AppData\Local\Programs\Git\bin\git.exe".format(os.environ.get("USERNAME", "")),
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            return path
            
    return "git" # Fallback a 'git' por si acaso

def clone_bitbucket_repo(workspace: str, repository: str, branch: str, dest_folder: str, username: str = None, password: str = None):

    """
    Clona un repositorio...
    """
    # Obtener ruta de git con auto-detección
    git_exec = find_git_executable()
    
    # Construir URL...

    # Usar formato de URL limpio para confiar en la autenticación del sistema (Credential Manager)
    url = f"https://bitbucket.org/{workspace}/{repository}.git"
    
    logger.info(f"Iniciando clonado: {workspace}/{repository} (Rama: {branch}) -> {dest_folder}")
    
    cmd = [
        git_exec, "clone", 
        "--branch", branch,
        url,
        dest_folder
    ]
    
    # Ejecutamos...
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        # Error específico cuando no encuentra el ejecutable git
        err_msg = f"No se encontró el ejecutable de Git: '{git_exec}'. Verifica la configuración."
        logger.error(err_msg)
        raise RuntimeError(err_msg)

    if result.returncode != 0:
        stderr = result.stderr or ""
        # Limpiar credenciales...
        if username and password:
           stderr = stderr.replace(password, "*****")
        
        logger.error(f"Error en git clone: {stderr}")

        if "Remote branch" in stderr and "not found" in stderr:
            raise RuntimeError(f"La rama '{branch}' no existe en el repositorio.")
        if "Authentication failed" in stderr or "403" in stderr:
            raise RuntimeError("Fallo de autenticación. Verifica tus credenciales.")
            
        raise RuntimeError(f"Error al clonar: {stderr}")
    
    logger.info("Clonado exitoso.")




def get_branches_containing_commit(workspace: str, repository: str, commit_hash: str, username: str, password: str) -> list[str]:
    """
    Busca ramas que contienen un commit específico.
    Estrategia:
    1. Obtener todas las ramas.
    2. Verificar si el commit es el HEAD de alguna rama.
    3. (Opcional/Futuro) Verificar ancestros si no es HEAD.
    Retorna lista de nombres de ramas.
    """
    try:
        # Usar filtrado nativo de la API de Bitbucket (Query param q)
        # Docs: https://developer.atlassian.com/cloud/bitbucket/rest/intro/#filtering
        base_url = f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repository}/refs/branches"
        query = f'target.hash="{commit_hash}"'
        
        # Requests maneja la codificación de parámteros params
        response = requests.get(
            base_url, 
            auth=(username, password),
            params={'q': query}
        )
        response.raise_for_status()
        data = response.json()
        
        branches = [value.get('name') for value in data.get('values', [])]
        return branches

    except Exception as e:
        logger.error(f"Error buscando ramas para commit {commit_hash}: {e}")
        return []

def data_diff_bitbucket(url: str):
    try:
        response = requests.get(
            url,
            auth=(str(config.get("bit_usr")), str(config.get("bit_psw"))),
            verify=False
        )
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Error en la solicitud HTTP a Bitbucket: {e}") from e
    except ValueError as e:
        raise RuntimeError(f"Error al decodificar la respuesta JSON: {e}") from e

    archives = data.get('values')
    paths = []
    for arch in archives:
        if arch.get('status') in ['modified', 'added', 'moved', 'renamed']:
            paths.append(Path(arch.get('new').get('path')))
    return paths



"""
PARA KIUWAN
"""

# Extensiones de archivos de código fuente soportados por Kiuwan SAST
KIUWAN_SUPPORTED_EXTENSIONS = {
    '.java', '.jsp', '.jspx', '.groovy', '.gvy', '.gy', '.gsh', '.kt', '.kts', '.scala',
    '.cs', '.vb', '.aspx', '.ascx', '.asmx', '.cshtml', '.vbhtml', '.xaml',
    '.js', '.jsx', '.ts', '.tsx', '.html', '.htm', '.css', '.scss', '.sass', '.less', '.vue', '.svelte',
    '.py', '.pyw',
    '.php', '.phtml', '.php3', '.php4', '.php5', '.php7', '.phps',
    '.c', '.h', '.cpp', '.cxx', '.cc', '.hpp', '.hxx', '.hh',
    '.m', '.mm', '.swift',
    '.rb', '.erb',
    '.go',
    '.rs',
    '.sh', '.bash', '.zsh', '.ps1', '.psm1', '.psd1', '.bat', '.cmd',
    '.sql', '.plsql', '.pls', '.pck', '.pkb', '.pks',
    '.abap',
    '.cob', '.cbl', '.cpy',
    '.rpg', '.rpgle',
    '.dart',
    '.r', '.R',
}

def check_source_files(analysis_dir: Path):
    """
    Verifica si el directorio contiene archivos de código fuente soportados por Kiuwan.
    Retorna (has_source, total_files, source_files, non_source_files).
    """
    total_files = []
    source_files = []
    non_source_files = []

    for f in analysis_dir.rglob('*'):
        if f.is_file():
            total_files.append(f.name)
            ext = f.suffix.lower()
            if ext in KIUWAN_SUPPORTED_EXTENSIONS:
                source_files.append(f.name)
            else:
                non_source_files.append(f.name)

    has_source = len(source_files) > 0
    return has_source, total_files, source_files, non_source_files


def send_to_kiuwan(analysis_dir: Path, app_name: str="MI_APLICACION_KIUWAN", label: str=None):
    """
    Ejecuta el análisis de Kiuwan CLI en el directorio especificado.
    Captura stdout y stderr de Kiuwan para interpretar errores descriptivos.
    Retorna la URL y el código del análisis, o un error con el mensaje real de Kiuwan.
    """
    kiuwanCLI = config.get("kiuwan_cli")
    target_label = label if label else analysis_dir.name
    cmd = [kiuwanCLI, "-s", str(analysis_dir), "-n", app_name, "-as", "baseline", "-l", target_label]
    try:
        output = subprocess.run(cmd, capture_output=True, text=True)

        stdout = output.stdout or ""
        stderr = output.stderr or ""
        full_output = stdout + "\n" + stderr

        # Registrar la salida completa de Kiuwan en logs para diagnóstico
        if stdout.strip():
            logger.debug(f"Kiuwan stdout:\n{stdout}")
        if stderr.strip():
            logger.debug(f"Kiuwan stderr:\n{stderr}")

        # Si Kiuwan terminó con error, interpretar la salida
        if output.returncode != 0:
            kiuwan_msg = _parse_kiuwan_output(full_output, output.returncode, analysis_dir)
            raise RuntimeError(kiuwan_msg)

        # Kiuwan terminó OK (returncode 0), extraer URL y código
        return get_url_code(stdout, full_output, analysis_dir)

    except RuntimeError:
        raise
    except FileNotFoundError:
        raise RuntimeError(
            f"No se encontró el ejecutable de Kiuwan: '{kiuwanCLI}'. "
            f"Verifica la ruta del binario en la configuración."
        )
    except Exception as e:
        raise RuntimeError(f"Fallo al ejecutar Kiuwan: {e}")


def _parse_kiuwan_output(full_output: str, returncode: int, analysis_dir: Path = None) -> str:
    """
    Interpreta la salida real de Kiuwan CLI y genera un mensaje
    descriptivo en español para el usuario.
    Si recibe analysis_dir, puede generar sugerencias extra.
    """
    output_lower = full_output.lower()

    # --- Kiuwan no encontró archivos analizables ---
    is_no_files_error = any(kw in output_lower for kw in [
        "no files to analyze",
        "no supported files",
        "no technology",
        "0 files analyzed",
        "no analyzable files",
        "nothing to analyze",
        "no source files",
        "no files were found",
        "supported technology was found",
    ])

    # Kiuwan suele devolver código 18 cuando falla por no tener archivos analizables válidos.
    if is_no_files_error or returncode == 18:
        sugerencia = ""
        is_actually_no_files = is_no_files_error
        
        if analysis_dir:
            has_source, total_files, source_files, non_source_files = check_source_files(analysis_dir)
            if not has_source:
                is_actually_no_files = True
                if total_files:
                    sample_files = non_source_files[:5]
                    extras = f" (y {len(non_source_files) - 5} más)" if len(non_source_files) > 5 else ""
                    file_list = ", ".join(sample_files) + extras
                    sugerencia = f"\n\nSugerencia: Se detectaron archivos no soportados como {file_list}. SecScan actualmente suele escanear código fuente, los archivos de configuración/compilados suelen ser ignorados."
                else:
                    sugerencia = "\n\nSugerencia: La carpeta de análisis está vacía."
        
        if is_actually_no_files:
            base_msg = (
                "Kiuwan no encontró archivos de código fuente analizables. "
                "Los archivos en esta carpeta no corresponden a tecnologías "
                "soportadas por Kiuwan."
            )
            return base_msg + sugerencia

    # --- Error de autenticación ---
    if any(kw in output_lower for kw in ["401", "unauthorized", "authentication failed"]):
        return (
            "Error de autenticación con Kiuwan. "
            "Verifica las credenciales de Kiuwan en la configuración."
        )

    # --- Error de conexión ---
    if any(kw in output_lower for kw in ["connection refused", "timeout", "unreachable", "could not connect"]):
        return (
            "No se pudo conectar con el servidor de Kiuwan. "
            "Verifica tu conexión a Internet."
        )

    # --- Error genérico: mostrar las últimas líneas relevantes de Kiuwan ---
    # Filtrar el "ruido" de Java (versión, HotSpot VM, stack traces internos)
    lines = []
    for l in full_output.splitlines():
        l_str = l.strip()
        if not l_str: continue
        if l_str.startswith("at com.optimyth."): continue
        if l_str.startswith("java version"): continue
        if l_str.startswith("Java(TM) SE Runtime"): continue
        if l_str.startswith("Java HotSpot"): continue
        if "[KiuwanLocalAnalyzer.jar" in l_str: continue
        lines.append(l_str)

    # Tomar las últimas líneas como contexto
    tail = lines[-6:] if len(lines) >= 6 else lines
    tail_text = "\n".join(tail)

    return (
        f"Kiuwan finalizó con error (código {returncode}). "
        f"Respuesta de Kiuwan:\n{tail_text}"
    )


def get_url_code(stdout: str, full_output: str = "", analysis_dir: Path = None):
    """
    Procesa la salida del análisis y extrae la URL y el código.
    Si no los encuentra, muestra la respuesta real de Kiuwan.
    """
    url = None
    codigo = None

    patron_url = re.compile(r'Analysis results URL:\s+(https://\S+)', re.IGNORECASE)
    patron_codigo = re.compile(r'Analysis created in Kiuwan with code:\s+([a-zA-Z0-9\-]+)$', re.IGNORECASE)

    for linea in stdout.splitlines():
        if url is None:
            match_url = patron_url.search(linea)
            if match_url:
                url = match_url.group(1).strip()
        if codigo is None:
            match_codigo = patron_codigo.search(linea)
            if match_codigo:
                codigo = match_codigo.group(1).strip()
        if url and codigo:
            break

    if url and codigo:
        return url, codigo

    # No se encontró URL/código — interpretar la salida de Kiuwan
    combined = full_output if full_output else stdout
    kiuwan_msg = _parse_kiuwan_output(combined, returncode=0, analysis_dir=analysis_dir)
    raise RuntimeError(kiuwan_msg)
    
"""
DESCARGAR REPORTES
"""
reports = [
    {
        'endpoint': "/applications/analysis/security/summary/export",
        'path': "Seguridad de Codigo/Resumen",
        'filetype': "pdf"
    },
    {
        'endpoint': "/applications/analysis/vulnerabilities/export",
        'path': "Seguridad de Codigo/Vulnerabilidades",
        'filetype': "csv"
    },
    {
        'endpoint': "/applications/analysis/summary/export",
        'path': "Analisis de Codigo/Resumen",
        'filetype': "pdf"
    },
    {
        'endpoint': "/applications/analysis/defects/export",
        'path': "Analisis de Codigo/Defectos",
        'filetype': "csv"

    }
]

def get_filename_from_cd(content_disposition):
    """
    Extrae el nombre de archivo del header Content-Disposition.
    """
    if not content_disposition:
        return None
    fname = re.findall('filename="?([^\'";]+)"?', content_disposition)
    return sanitize_filename(fname[0]) if fname else None

def download_report_from_api(api_url: str, code: str, save_folder: Path, filetype: str):
    """
    Descarga un reporte desde la API de Kiuwan.
    """
    APPLICATION_NAME = "MI_APLICACION_KIUWAN"
    params = {"application": APPLICATION_NAME, "code": code}
    try:
        response = requests.get(
            api_url,
            params=params,
            stream=True,
            auth=(str(config.get("kiuwan_usr")), str(config.get("kiuwan_psw")))
        )
        content_disposition = response.headers.get('Content-Disposition', '')
        if response.status_code == 200:
            save_folder = Path(save_folder)
            save_folder.mkdir(parents=True, exist_ok=True)

            filename = get_filename_from_cd(content_disposition)
            if not filename:
                #print("No se encontró el nombre del archivo en la cabecera. Usando nombre por defecto.")
                filename = f"Reporte_descargado.{filetype}"

            file_path = save_folder / filename

            with file_path.open('wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            #print(f"Reporte descargado: {file_path.name}")
            return True
        else:
            #print(f"Error en la descarga. Código de estado: {response.status_code}")
            return False
    except Exception as e:
        raise RuntimeError(f"Error al descargar el reporte: {e}")

def download_retry(api_url: str, code: str, save_folder: Path, filetype: str, max_retries=4, wait_sec=2):
    """
    Reintenta la descarga de un reporte hasta max_retries veces.
    """
    for attempt in range(max_retries):
        if download_report_from_api(api_url, code, save_folder, filetype):
            return
        # print(f"Reintentando descarga ({attempt+1}/{max_retries})...")
        sleep(wait_sec)
    raise Exception(f"No se pudo obtener el recurso después de {max_retries} intentos.")

def download_reports(parent, code, url):
    """
    Descarga todos los reportes definidos y ejecuta la descarga vía Selenium.
    """
    API_BASE = "https://api.kiuwan.com"
    for report in reports:
        api_url = f"{API_BASE}{report['endpoint']}"
        path = parent / report['path']
        filetype = report['filetype']
        download_retry(api_url, code, path, filetype)

    download_selenium(url, parent)