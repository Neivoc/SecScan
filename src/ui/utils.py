import re
from pathlib import Path
import os
from core.analysis import Analysis

def remove_duplicate_links(links):
    """Elimina duplicados manteniendo el orden."""
    seen = set()
    unique_links = []
    for l in links:
        if l not in seen:
            seen.add(l)
            unique_links.append(l)
    return unique_links

def sync_analyses(existing_analyses, links):
    """
    Sincroniza la lista de análisis con los enlaces actuales.
    - Elimina análisis que ya no están en los enlaces.
    - Agrega nuevos análisis para los enlaces nuevos.
    - MANTIENE el orden de los enlaces de entrada.
    """
    existing_dict = {a.url: a for a in existing_analyses}
    final_analyses = []
    
    # Iterar sobre los links en el orden de entrada
    for url in links:
        if url in existing_dict:
            final_analyses.append(existing_dict[url])
        else:
            final_analyses.append(Analysis(url))
            
    return final_analyses

def sanitize_HU(name):
    """
    Corrige la HU para que sea válida como nombre de carpeta.
    - Permite caracteres especiales: ñ, á, é, í, ó, ú, etc.
    - Reemplaza solo caracteres prohibidos en rutas: \ / : * ? " < > |
    - Reemplaza espacios interiores por guiones
    - Elimina espacios al inicio/fin
    - Limita la longitud a 100 caracteres
    """
    # Caracteres prohibidos en rutas: \ / : * ? " < > |
    forbidden = r'[\\\/:\*\?"<>\|]'
    # Reemplazar por guion bajo
    name = re.sub(forbidden, '_', name)
    # Reemplazar espacios interiores por guion (no guion bajo para que sea más legible)
    name = re.sub(r'\s+', '-', name.strip())
    # Limitar longitud
    max_length = 100
    if len(name) > max_length:
        name = name[:max_length]
    # En otros SO, solo "/" está prohibido
    if os.name != 'nt':
        name = name.replace('/', '_')
    return name

def get_next_correlative(parent: Path) -> int:
    """Obtiene el siguiente número correlativo para una carpeta en el directorio dado."""
    carpetas = [d for d in parent.iterdir() if d.is_dir()]
    correlativos = []
    for carpeta in carpetas:
        partes = carpeta.name.split("_", 2)
        if len(partes) == 3 and partes[0].isdigit():
            correlativos.append(int(partes[0]))
    return max(correlativos) + 1 if correlativos else 1

def get_type_str(analysis_type: str) -> str:
    """Devuelve el string de tipo para la carpeta según el tipo de análisis."""
    tipo = analysis_type.lower()
    if tipo == "pull-request":
        return "Pull Request"
    elif tipo == "commit":
        return "Commit"
    elif tipo == "branch":
        return "Branch"
    else:
        return tipo.capitalize() if tipo else "Unknown"

def create_analysis_subfolders(parent_folder: Path, analyses, hu_sanitized: str):
    """Crea una subcarpeta para cada análisis dentro de parent_folder."""
    subfolders = []
    for analysis in analyses:
        # Formato: NRO_TYPE_HU (donde TYPE es simplificado)
        # Nombres de carpetas internas:
        # Repo:   NomRepo_repo_HU
        # Branch: NomRepo_branch_HU
        # PR:     NomRepo_RefPR_HU
        # Commit: NomRepo_RefCommit_HU
        
        nro = get_next_correlative(parent_folder)
        
        # Determinar sufijo interno según tipo
        analysis_type = getattr(analysis, "analysis_type", "").lower()
        repo_name = analysis.repository
        
        if analysis_type == "repository":
            type_str = "REPOSITORY"
            internal_suffix = "_repo_"
            ref_part = ""
        elif analysis_type == "branch":
            type_str = "BR"
            internal_suffix = "_branch_"
            ref_part = ""
        elif analysis_type == "pull-request":
            type_str = "PR"
            internal_suffix = "_"
            ref_part = f"{analysis.reference}_"
        elif analysis_type == "commit":
            type_str = "CM"
            internal_suffix = "_"
            # Truncate to 7 chars for folder name
            ref_part = f"{analysis.reference[:7]}_"
        else:
            type_str = "UNK"
            internal_suffix = "_"
            ref_part = "unk_"

        # Nombre de la subcarpeta CONTENEDORA (NRO_TYPE_HU)
        # Para PR y Commit, usamos la referencia en el nombre de la carpeta externa para diferenciar
        if analysis_type in ["pull-request"]:
             nombre_subcarpeta = f"{nro}_{type_str}_{analysis.reference}_{hu_sanitized}"
        elif analysis_type == "commit":
             # Use short hash for folder name
             nombre_subcarpeta = f"{nro}_{type_str}_{analysis.reference[:7]}_{hu_sanitized}"
        else:
             nombre_subcarpeta = f"{nro}_{type_str}_{hu_sanitized}"
             
        ruta_subcarpeta = parent_folder / nombre_subcarpeta
        ruta_subcarpeta.mkdir(exist_ok=False)
        
        # Guardamos el formato deseado para la carpeta INTERNA de análisis en el objeto Analysis
        # Esto se usará luego en analysis.py para crear la carpeta de análisis
        # Formato: {Repo}{internal_suffix}{Ref}{HU}
        # Ej Repo:   backend_repo_HU-1
        # Ej Branch: backend_branch_HU-1  
        # Ej PR:     backend_100_HU-1
        # Ej Commit: backend_e50ca30_HU-1
        
        analysis.custom_folder_name = f"{repo_name}{internal_suffix}{ref_part}{hu_sanitized}"
        
        subfolders.append(ruta_subcarpeta)
    return subfolders

def create_analysis_folder(parent_path, analyses, hu_sanitized):
    """
    Crea una carpeta en parent_path.
    - Si hay más de un análisis, crea una carpeta PACK y subcarpetas.
    - Si hay solo uno, crea la carpeta y define el nombre interno.
    """
    parent = Path(parent_path)
    if not parent.exists():
        raise FileNotFoundError(f"La carpeta base no existe: {parent}")

    nro = get_next_correlative(parent)

    if len(analyses) == 1:
        analysis = analyses[0]
        analysis_type = getattr(analysis, "analysis_type", "").lower()
        
        if analysis_type == "repository":
            type_str = "REPOSITORY"
            internal_suffix = "_repo_"
            ref_part = ""
        elif analysis_type == "branch":
            type_str = "BR"
            internal_suffix = "_branch_"
            ref_part = ""
        elif analysis_type == "pull-request":
            type_str = "PR"
            internal_suffix = "_"
            ref_part = f"{analysis.reference}_"
        elif analysis_type == "commit":
            type_str = "CM"
            internal_suffix = "_"
            # Truncate to 7 chars
            ref_part = f"{analysis.reference[:7]}_"
        else:
            type_str = "UNK"
            internal_suffix = "_"
            ref_part = "unk_"
            
        # Nombre carpeta externa
        if analysis_type in ["pull-request"]:
             nombre_carpeta = f"{nro}_{type_str}_{analysis.reference}_{hu_sanitized}"
        elif analysis_type == "commit":
             # Use short hash
             nombre_carpeta = f"{nro}_{type_str}_{analysis.reference[:7]}_{hu_sanitized}"
        else:
             nombre_carpeta = f"{nro}_{type_str}_{hu_sanitized}"
             
        ruta_carpeta = parent / nombre_carpeta
        ruta_carpeta.mkdir(exist_ok=False)
        
        # Definir nombre carpeta interna
        analysis.custom_folder_name = f"{analysis.repository}{internal_suffix}{ref_part}{hu_sanitized}"
        
        return nombre_carpeta, ruta_carpeta, []
    else:
        nombre_carpeta = f"{nro}_PACK_{hu_sanitized}"
        ruta_carpeta = parent / nombre_carpeta
        ruta_carpeta.mkdir(exist_ok=False)
        subcarpetas = create_analysis_subfolders(ruta_carpeta, analyses, hu_sanitized)
        return nombre_carpeta, ruta_carpeta, subcarpetas
