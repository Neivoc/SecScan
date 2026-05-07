from selenium import webdriver
#from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path
import time
import shutil

from .config_manager import ConfigManager
from . import selector_kiuwan

def setup_driver(download_dir: Path = Path("")):
    """
    Configura y retorna un driver de Chrome en modo headless con la carpeta de descargas especificada.
    """
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--window-size=1920,1080")
    prefs = {
        "download.default_directory": str(download_dir.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def login(driver, login_url, username, password, username_selector, password_selector, submit_selector, wait_time=120):
    """
    Realiza el login en la plataforma usando los selectores y credenciales proporcionados.
    """
    driver.get(login_url)
    try:
        WebDriverWait(driver, wait_time).until(EC.presence_of_element_located((By.XPATH, username_selector)))
        driver.find_element(By.XPATH, username_selector).send_keys(username)
        driver.find_element(By.XPATH, password_selector).send_keys(password)
        driver.find_element(By.XPATH, submit_selector).click()
        WebDriverWait(driver, wait_time).until_not(EC.presence_of_element_located((By.XPATH, submit_selector)))
    except Exception as e:
        raise RuntimeError(f"Error durante el login: {e}")

def download_report(driver, steps, download_dir, dest_dir, wait_time=180): # Aumentado de 120 a 180
    """
    Navega por los pasos indicados y descarga el reporte PDF, moviéndolo a la carpeta destino.
    """
    pdfs = set(download_dir.glob("*.pdf"))
    try:
        print(f"[TIMER] Iniciando navegación para reporte hacia {dest_dir.name}...")
        start_nav = time.time()
        
        for i, step in enumerate(steps):
            try:
                # Wait for element to be clickable
                element = WebDriverWait(driver, wait_time).until(EC.element_to_be_clickable((By.XPATH, step)))
                # Si es el último paso (botón exportar/descargar), imprimir timestamp
                if i == len(steps) - 1:
                    print(f"[TIMER] Clic en botón de descarga (Paso {i+1}) a los {time.time() - start_nav:.2f}s")
                element.click()
            except Exception as e:
                print(f"[ERROR] Fallo en paso {i+1}: {e}")
                raise
            time.sleep(3) # Pequeña pausa entre clics
            
        print(f"[TIMER] Esperando que inicie la descarga (aparezca archivo)...")
        downloaded_report = wait_for_new_pdfs(download_dir, pdfs, timeout=600) # Timeout aumentado a 10 min
        
        if not downloaded_report:
            print("[WARN] No se detectó reporte descargado.")
            return
            
        safe_move(Path(downloaded_report), dest_dir)
        print(f"[SUCCESS] Reporte movido a: {dest_dir}")
        
    except Exception as e:
        raise RuntimeError(f"Error durante la descarga del reporte: {e}")

def wait_for_new_pdfs(download_dir: Path, before_set: set, timeout: int = 600, min_pdf_size: int = 10240):
    """
    Espera hasta que aparezca un nuevo PDF en el directorio de descargas y la descarga se haya completado.
    timeout: tiempo máximo de espera en segundos (Default: 600s = 10 min).
    min_pdf_size: tamaño mínimo esperado del PDF en bytes.
    """
    start_time = time.time()
    end_time = start_time + timeout
    
    # Tolerancia inicial: esperar explícitamente a que ALGO cambie (inicio de descarga)
    # A veces el navegador tarda en crear el archivo .crdownload
    print(f"[TIMER] Buscando nuevos archivos en {download_dir} (Timeout: {timeout}s)...")

    while time.time() < end_time:
        current_pdfs = set(download_dir.glob("*.pdf"))
        # Check for new finalized PDFs
        new = current_pdfs - before_set
        
        # Check for intermediate downloads
        crdownloads = list(download_dir.glob("*.crdownload"))
        tmp_files = list(download_dir.glob("*.tmp")) # A veces Chrome usa .tmp
        
        elapsed = time.time() - start_time
        
        if crdownloads or tmp_files:
            # Si hay archivos temporales, la descarga está en curso
            if int(elapsed) % 5 == 0: # Log cada 5s para no saturar
                print(f"[TIMER] Descarga en progreso ({elapsed:.1f}s)... Archivos temp: {[f.name for f in crdownloads + tmp_files]}")
            time.sleep(2)
            continue
        
        if new:
            # Se encontró un nuevo PDF finalizado
            pdf_file = max(new, key=lambda p: p.stat().st_mtime)
            
            # Verificar tamaño mínimo (evitar archivos corruptos/vacíos de 0 bytes)
            if pdf_file.stat().st_size < min_pdf_size:
                print(f"[TIMER] PDF detectado ({pdf_file.name}) pero tamaño {pdf_file.stat().st_size} < {min_pdf_size}. Esperando...")
                time.sleep(2)
                continue
                
            print(f"[TIMER] Reporte completado: {pdf_file.name} (Tamaño: {pdf_file.stat().st_size} bytes)")
            print(f"[TIMER] Tiempo total descarga: {elapsed:.2f} segundos.")
            return pdf_file

        # Si no hay ni .crdownload ni .pdf nuevo
        if elapsed < 20: 
            # Durante los primeros 20 segundos, ser pacientes y reportar
            if int(elapsed) % 2 == 0:
                print(f"[TIMER] Esperando inicio descarga... ({elapsed:.1f}s)")
        elif int(elapsed) % 10 == 0:
             print(f"[TIMER] Aún esperando inicio descarga... ({elapsed:.1f}s)")

        time.sleep(1)

    raise RuntimeError(f"Tiempo de espera agotado ({timeout}s). No se descargó el reporte.")


def safe_move(src: Path, dest_dir: Path):
    """
    Mueve el archivo src a dest_dir, evitando sobrescribir archivos existentes.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if dest.exists():
        base = src.stem
        suffix = src.suffix
        i = 1
        while True:
            candidate = dest_dir / f"{base}_{i}{suffix}"
            if not candidate.exists():
                dest = candidate
                break
            i += 1
    shutil.move(str(src), str(dest))

def download_selenium(analysis_url, download_base_path):
    """
    Descarga los reportes de análisis y vulnerabilidades usando Selenium.
    """
    config = ConfigManager()
    username = config.get("kiuwan_usr")
    password = config.get("kiuwan_psw")

    username_selector = selector_kiuwan.login_user
    password_selector = selector_kiuwan.login_pass
    submit_selector = selector_kiuwan.login_submit

    parent_dir = Path(download_base_path)

    reports = [
        {
            'report_dir': parent_dir / "Analisis de Codigo/Defectos",
            'selectors': [
                selector_kiuwan.def_page,
                selector_kiuwan.def_tab,
                selector_kiuwan.def_menu,
                selector_kiuwan.def_pdf
            ]
        },
        {
            'report_dir': parent_dir / "Seguridad de Codigo/Vulnerabilidades",
            'selectors': [
                selector_kiuwan.vul_page,
                selector_kiuwan.vul_tab,
                selector_kiuwan.vul_menu,
                selector_kiuwan.vul_pdf
            ]
        }
    ]

    driver = setup_driver(parent_dir)
    try:
        login(driver, analysis_url, username, password, username_selector, password_selector, submit_selector)
        for report in reports:
            download_report(driver, report['selectors'], parent_dir, report['report_dir'])
    except Exception as e:
        raise RuntimeError(f"Error con selenium: {e}")
    finally:
        driver.quit()
