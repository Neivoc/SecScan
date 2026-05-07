from enum import Enum
from typing import Optional, List, Union
from pathlib import Path
import datetime
from .utils import (
    fix_branch_encoding,
    sanitize_branch_name,
    copy,
    parse_bitbucket_url,
    get_pr_source_branch,
    detect_url_type,
    sanitize_path
)
from core.git_utils import clone_bitbucket_repo, data_diff_bitbucket, get_branches_containing_commit
from .git_utils import (
    send_to_kiuwan,
    download_reports
)
import logging

logger = logging.getLogger("KiuwanAnalyzer")

class AnalysisStatus(Enum):
    WAITING = "Pendiente"
    DIR = "Creando carpetas"
    DIR_DONE = "Carpetas creadas"
    CLONE = "Clonando repositorio"
    CLONE_DONE = "Repositorio clonado"
    FILES = "Obteniendo archivos"
    FILES_DONE = "Archivos obtenidos"
    ANALYZE = "Listo para analisis"
    ANALYZE_DONE = "Analisis terminado"
    DOWNLOAD = "Descargando reportes"
    DOWNLOAD_DONE = "Reportes listos"
    ERROR = "Error"

class Analysis:
    def __init__(
        self,
        url: str,
        hu: Optional[str] = None,
        base_path: Optional[Union[str, Path]] = None,
        clone_path: Optional[Union[str, Path]] = None,
        analysis_path: Optional[Union[str, Path]] = None,
        report_paths: Optional[List[Path]] = None,
        analysis_code: Optional[str] = None,
        analysis_url: Optional[str] = None,
        diff_paths: Optional[List[str]] = None,
    ):
        self.url = url
        self.hu = hu
        self.base_path = Path(base_path) if base_path is not None else None
        self.clone_path = Path(clone_path) if clone_path is not None else None
        self.analysis_path = Path(analysis_path) if analysis_path is not None else None
        self.report_paths = report_paths if report_paths is not None else []
        self.analysis_code = analysis_code
        self.analysis_url = analysis_url

        self.process_URL()
        self.diff_paths = diff_paths if diff_paths is not None else []

        self.status = AnalysisStatus.WAITING
        self.obs: Optional[str] = None
        self.started_at: Optional[datetime.datetime] = datetime.datetime.now()
        self.completed_at: Optional[datetime.datetime] = None
        
        # Nuevo campo para el nombre de carpeta personalizado definido en utils.py
        self.custom_folder_name: Optional[str] = None
        
        logger.debug(f"Análisis inicializado para: {self.repository} (Rama: {self.branch or 'Pendiente'})")


    def process_URL(self):
        """
        Asigna una nueva URL al análisis y procesa la URL para extraer
        workspace, repository, reference, analysis_type y branch.
        
        Para cada tipo:
        - Repository: manda URL del repo, branch será especificado manualmente
        - Pull-Request: extrae información del PR y obtiene rama de origen
        - Commit: extrae información del commit, branch será especificado manualmente
        """
        try:
            parsed = parse_bitbucket_url(self.url)
            self.workspace = parsed["workspace"]
            self.repository = parsed["repository"]
            self.analysis_type = parsed["analysis_type"]
            self.reference = parsed["reference"]  # PR number o commit hash
            
            # Inicializar branch según el tipo
            if self.analysis_type == "pull-request":
                # Para PR, la rama será obtenida automáticamente
                self.branch = "auto-detect"  # Placeholder hasta obtener la rama real
            elif self.analysis_type == "repository":
                # Para repositorio, la rama puede venir en la URL (src/branch) o ser default
                if parsed.get("branch"):
                     self.branch = parsed.get("branch")
                else:
                     self.branch = "main"  # Default, será editable
            elif self.analysis_type == "branch":
                # Para branch explícito (incluyendo commits/branch/), la rama viene en la URL
                if parsed.get("branch"):
                     self.branch = parsed.get("branch")
                else:
                     self.branch = "auto-detect"
            elif self.analysis_type == "local":
                 self.branch = "local"
            else:
                # Para commit, la rama será obtenida automáticamente
                self.branch = "auto-detect"  # Placeholder hasta obtener la rama real
                
        except Exception as e:
            self.set_error(str(e))
            raise

    def set_branch(self, branch: str):
        """
        Establece la rama de forma manual.
        """
        self.branch = fix_branch_encoding(branch)

    def get_source_branch_from_pr(self, username: str, password: str) -> Optional[str]:
        """
        Para PRs, obtiene automáticamente la rama de origen desde la API de Bitbucket.
        """
        if self.analysis_type == "pull-request" and self.reference:
            try:
                source_branch = get_pr_source_branch(
                    self.workspace,
                    self.repository,
                    self.reference,
                    username,
                    password
                )
                if source_branch:
                    self.branch = fix_branch_encoding(source_branch)
                    return source_branch
            except Exception as e:
                self.set_error(f"Error obteniendo rama de PR: {str(e)}")
        return None

    def resolve_commit_branch(self, username: str, password: str) -> Optional[str]:
        """
        Para Commits, intenta determinar la rama:
        1. Busca si el commit es HEAD de alguna rama.
        2. (Futuro) Busca si pertenece a un PR y usa su source branch.
        3. Si no encuentra, sugiere 'main'.
        """
        if self.analysis_type == "commit" and self.reference:
            try:
                branches = get_branches_containing_commit(
                    self.workspace,
                    self.repository,
                    self.reference,
                    username,
                    password
                )
                
                if branches:
                    # Si hay coincidencias exacta (HEAD), usamos la primera
                    found = branches[0]
                    self.branch = fix_branch_encoding(found)
                    return found
                
                # Si no es HEAD de nada, podriamos intentar ver si es parte de un PR...
                # Pero la API de buscar PR por commit es compleja/no directa v2.
                # Por ahora, fallback a main o dejar que el usuario edite.
                
                # Estrategia de fallback: main
                # self.branch = "main"
                # return "main"
                return None # Dejar en auto-detect/unknown para que UI avise
                
            except Exception as e:
                self.set_error(f"Error resolviendo rama de commit: {str(e)}")
        return None

    def set_paths(self, base_path, hu=None):
        """
        Asigna las rutas base, clone, analysis y report al análisis.
        Permite caracteres especiales como ñ, tildes, etc. en las rutas.
        """
        try:
            # No sanitizar la ruta base completa, ya que es una ruta absoluta existente
            # sanitize_path rompería los ':' de la unidad (C:)
            self.base_path = Path(base_path)
            
            if hu is not None:
                self.hu = hu
            
            # Crear nombre principal manteniendo caracteres especiales
            # Si se definió un custom_folder_name en utils.py, usarlo. Si no, usar lógica por defecto.
            if self.custom_folder_name:
                main_name = sanitize_path(self.custom_folder_name)
            else:
                ref_str = str(self.reference)
                # Si es commit (sha1, 40 chars), acortar a 7. Si es PR (números), dejar igual.
                if len(ref_str) == 40 and self.analysis_type == "commit":
                     ref_str = ref_str[:7]
                
                main_name = f"{self.repository}_{ref_str}_{self.hu}"
                main_name = sanitize_path(main_name)
            
            self.clone_path = self.base_path / str(self.repository)
            self.analysis_path = self.base_path / main_name

            self.report_paths.append(self.base_path / "Kiuwan")
            self.report_paths.append(self.report_paths[0] / f"Analisis-Kiuwan_{main_name}")
            self.report_paths.append(self.report_paths[1] / "Analisis de Codigo/Resumen")
            self.report_paths.append(self.report_paths[1] / "Analisis de Codigo/Defectos")
            self.report_paths.append(self.report_paths[1] / "Seguridad de Codigo/Resumen")
            self.report_paths.append(self.report_paths[1] / "Seguridad de Codigo/Vulnerabilidades")
        except Exception as e:
            self.set_error(str(e))
            raise

    def copy_formats(self):
        formats_path = Path(__file__).parent / "formatos"
        report_path = formats_path / "Reporte Kiuwan.xlsx"
        inventory_path = formats_path / "Inventario de vulnerabilidades.xlsx"
        copy(report_path, self.report_paths[0] / report_path.name)
        copy(inventory_path, self.report_paths[1] / inventory_path.name)

    def create_folders(self):
        """
        Crea las carpetas necesarias para el análisis.
        """
        self.status = AnalysisStatus.DIR
        try:
            # Crear carpeta de análisis
            if not self.analysis_path.exists():
                logger.info(f"Creando carpeta de análisis: {self.analysis_path}")
                self.analysis_path.mkdir(parents=True, exist_ok=True)

            # Crear carpeta de clonado
            if not self.clone_path.exists():
                logger.debug(f"Creando carpeta de clonado: {self.clone_path}")
                self.clone_path.mkdir(parents=True, exist_ok=True)
            
            if self.report_paths:
                for path in self.report_paths:
                    path.mkdir(parents=True, exist_ok=True)
            self.copy_formats()
            self.status = AnalysisStatus.DIR_DONE
            logger.info("Carpetas creadas correctamente.")
        except Exception as e:
            err_msg = f"Error creando carpetas: {str(e)}"
            logger.error(err_msg, exc_info=True)
            self.set_error(err_msg)
            raise

    def clone_repository(self, username: str = None, password: str = None):
        """
        Clona el repositorio especificado en la URL dentro de clone_path,
        utilizando la rama indicada en self.branch.

        Requiere que clone_path y branch estén definidos.
        """
        self.status = AnalysisStatus.CLONE
        try:
            pass_len = len(password) if password else 0
            logger.info(f"Iniciando clonado de repositorio: {self.repository} -> {self.branch} | User: {username} | PassLen: {pass_len}")
            clone_bitbucket_repo(
                self.workspace, # type: ignore
                self.repository, # type: ignore
                self.branch, # type: ignore
                str(self.clone_path),
                username,
                password
            )

            self.status = AnalysisStatus.CLONE_DONE
            logger.info(f"Clonado finalizado exitosamente: {self.repository}")
        except Exception as e:
            logger.error(f"Fallo en clonado de {self.repository}: {str(e)}", exc_info=True)
            self.set_error(str(e))
            raise

    def get_diff_paths(self):
        """
        Determina y almacena en self.diff_paths los archivos que deben ser analizados.
        - Si el análisis es de tipo 'commit' o 'pull-request', obtiene los archivos modificados/agregados.
        - Si el análisis es de tipo 'branch', obtiene todos los archivos del repositorio.

        Requiere que clone_path y analysis_type estén definidos.
        """
        assert self.clone_path is not None

        try:
            match self.analysis_type:
                case "branch" | "repository":
                    self.diff_paths = [Path(file.relative_to(self.clone_path)) for file in self.clone_path.rglob('*') if file.is_file()]
                    return
                case "commit":
                    url = f"https://api.bitbucket.org/2.0/repositories/{self.workspace}/{self.repository}/diffstat/{self.reference}"
                    self.diff_paths = data_diff_bitbucket(url)
                    return
                case "pull-request":
                    url = f"https://api.bitbucket.org/2.0/repositories/{self.workspace}/{self.repository}/pullrequests/{self.reference}/diffstat"
                    self.diff_paths = data_diff_bitbucket(url)
                    return
        except Exception as e:
            self.set_error(str(e))
            raise

    def copy_analysis_files(self):
        """
        Copia en analysis_path todos los archivos listados en self.diff_paths
        
        Si es LOCAL: Copia todo el contenido de la carpeta referencia
        """
        # assert self.clone_path is not None # Ya no es estricto para local/repo que actua distinto
        assert self.analysis_path is not None
        try:
            self.status = AnalysisStatus.FILES
            
            if self.analysis_type == "local":
                 # Para local, reference tiene la ruta origen
                 source_path = Path(self.reference)
                 if not source_path.exists():
                     raise RuntimeError(f"La carpeta local no existe: {source_path}")
                 
                 # YA NO COPIAR ARCHIVOS, Kiuwan escaneará la carpeta original directamente
                 logger.info(f"Omitiendo copia de archivos para carpeta local: {source_path}")
                 self.status = AnalysisStatus.FILES_DONE
                 return

            self.get_diff_paths()
            for p in self.diff_paths:
                src = self.clone_path / p
                # Generar destino con enumeración si ya existe un archivo con el mismo nombre
                original_name = p.name  # type: ignore
                stem = Path(original_name).stem
                suffix = Path(original_name).suffix
                candidate_name = original_name
                counter = 1
                dst = self.analysis_path / candidate_name
                while dst.exists():
                    candidate_name = f"{stem}_{counter}{suffix}"
                    dst = self.analysis_path / candidate_name
                    counter += 1

                if src.exists():
                    copy(src, dst)
                else:
                    raise RuntimeError(f"Archivo no encontrado: {src}")
            self.status = AnalysisStatus.FILES_DONE
        except Exception as e:
            self.set_error(str(e))
            raise

    def send_kiuwan_analysis(self):
        """
        Ejecuta la CLI de Kiuwan para realizar el análisis de código en analysis_path.
        Almacena el resultado y/o el estado del análisis.

        Requiere que analysis_path esté definido.
        """
        assert self.analysis_path is not None
        self.status = AnalysisStatus.ANALYZE
        try:
            if self.analysis_type == "local":
                scan_target = Path(self.reference)
                logger.info(f"Iniciando escaneo Kiuwan in-place para ruta local: {scan_target} (Label: {self.analysis_path.name})")
            else:
                scan_target = self.analysis_path
                logger.info(f"Iniciando escaneo Kiuwan para: {scan_target.name}")
                
            self.analysis_url, self.analysis_code = send_to_kiuwan(scan_target, app_name="MI_APLICACION_KIUWAN", label=self.analysis_path.name)
            self.status = AnalysisStatus.ANALYZE_DONE
            logger.info(f"Escaneo completado: {self.repository} -> Código: {self.analysis_code}")
        except RuntimeError as e:
            # Preservar el mensaje descriptivo de send_to_kiuwan
            logger.warning(f"Escaneo no completado para {self.repository}: {str(e)}")
            self.set_error(str(e))
            raise
        except Exception as e:
            self.set_error(str(e))
            raise

    def download_analysis(self):
        """
        Descarga los reportes generados por el análisis de Kiuwan y los almacena en report_path.

        Requiere que report_path esté definido.
        """
        self.status = AnalysisStatus.DOWNLOAD
        try:
            download_reports(self.report_paths[1],self.analysis_code,self.analysis_url)
            self.status = AnalysisStatus.DOWNLOAD_DONE
        except Exception as e:
            self.set_error(str(e))
            raise

    def set_branch(self, branch):
        """
        Actualiza el branch y, si corresponde, la referencia.
        """
        try:
            self.branch = sanitize_branch_name(branch)
            if self.analysis_type == "branch":
                self.reference = branch
        except Exception as e:
            self.set_error(str(e))
            raise

    def set_error(self, error_msg: str):
        """
        Marca el análisis como error y guarda el mensaje.

        Args:
            error_msg (str): Mensaje de error.
        """
        self.status = AnalysisStatus.ERROR
        self.obs = error_msg
        self.completed_at: Optional[datetime.datetime] = datetime.datetime.now()

    def process(self, username: str = None, password: str = None):
        try:
            msg = f"Iniciando proceso completo para: {self.url}"
            logger.info(msg)
            
            self.create_folders()
            
            if self.analysis_type == "local":
                logger.info("Análisis local: Omitiendo clonado normal.")
                # Para local, el 'clonado' es conceptualmente copiar la carpeta origen
                # Esto se maneja en copy_analysis_files
            else:
                self.clone_repository(username, password)
            
            self.copy_analysis_files()

        except Exception as e:
            logger.critical(f"Proceso detenido por error crítico en {self.repository}", exc_info=True)
            raise RuntimeError("Fallo en el procesamiento") from e

        
    def analyze(self):
        try:
            self.send_kiuwan_analysis()
            self.download_analysis()
            self.completed_at: Optional[datetime.datetime] = datetime.datetime.now()
        except Exception as e:
            raise RuntimeError("Fallo en el analisis") from e

    def get_status(self):
        """
        Devuelve la descripción legible del estado actual del análisis.
        """
        if isinstance(self.status, AnalysisStatus):
            return self.status.value
        return "Estado desconocido"
