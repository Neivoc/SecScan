import shutil
import urllib.parse
from pathlib import Path
import re
import requests
from typing import Dict, Optional

def detect_url_type(url: str) -> str:
    """
    Detecta el tipo de URL de Bitbucket.
    Retorna: 'repository', 'pull-request', 'commit', 'branch' o 'unknown'
    """
    if "pull-requests" in url:
        return "pull-request"
    elif "/commits/branch/" in url:
        return "branch"  # Special case: commits/branch/name -> treat as branch
    elif "/src/" in url:
        # e.g. /src/feature-base/ 
        # User wants this to be "repository" with specific branch.
        return "repository"
    elif "/branch/" in url:
        return "branch"
    elif "commits/" in url:
        return "commit"
    elif url.startswith("local://") or  (len(url) > 3 and url[1] == ':' and (url[2] == '\\' or url[2] == '/')):
        return "local"
    else:
        # Si es una URL simple sin /commits, /branch ni /pull-requests
        # e.g. https://bitbucket.org/Workspace/repo/
        pattern = r"https://bitbucket\.org/[^/]+/[^/]+/?.*$" # Permitir suffix
        if re.match(pattern, url.rstrip("/")):
            return "repository"
    return "unknown"

def parse_bitbucket_url(url: str) -> Dict[str, Optional[str]]:
    """
    Parsea una URL de Bitbucket y extrae workspace, repository, analysis_type, reference y branch.
    """
    url_type = detect_url_type(url)
    
    # Expresiones regulares para los diferentes tipos
    patterns = {
        "pull-request": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/pull-requests/(?P<reference>[^/]+)",
        # Support /commits/branch/BRANCH_NAME
        "branch_commits": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/commits/branch/(?P<branch>.+)",
        # Support /src/BRANCH_NAME
        "branch_src": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/src/(?P<branch>.+)\/?",
        # Standard branch
        "branch_std": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/branch/(?P<branch>.+)",
        # Commit
        "commit": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/commits/(?P<reference>[^/]+)",
        # Repository root
        "repository": r"https://bitbucket\.org/(?P<workspace>[^/]+)/(?P<repository>[^/]+)/?$",
    }
    
    if url_type == "local":
        # ... (local logic unchanged) ...
        path_str = url.replace("local://", "")
        if not path_str: path_str = url
        p = Path(path_str)
        repo_name = p.name
        return {
            "workspace": "LOCAL",
            "repository": repo_name,
            "analysis_type": "local",
            "reference": str(p),
            "branch": "local"
        }

    # Intentar matching con patrones según el tipo detectado
    match = None
    clean_url = url.rstrip('/')

    if url_type == "branch":
        # Probar variantes de branch en orden
        for pid in ["branch_commits", "branch_src", "branch_std"]:
            pattern = patterns.get(pid)
            if pattern:
                match = re.match(pattern, clean_url)
                if match:
                    break
    elif url_type == "commit":
         match = re.match(patterns["commit"], clean_url)
    elif url_type == "pull-request":
         match = re.match(patterns["pull-request"], clean_url)
    elif url_type == "repository":
         # Para repository, puede ser raiz o src (con branch).
         # Intentamos primero ver si es un src pattern
         match = re.match(patterns["branch_src"], clean_url)
         if not match:
             match = re.match(patterns["repository"], clean_url)
             
    if match:
        groups = match.groupdict()
        ref = groups.get("reference")
        
        # LOGIC: Return full reference (hash/PR id). 
        # Truncation for folder/display will be handled in business logic.
        pass
            
        return {
            "workspace": groups.get("workspace"),
            "repository": groups.get("repository"),
            "analysis_type": url_type,
            "reference": ref,
            "branch": groups.get("branch"),
        }
    
    return {
        "workspace": None,
        "repository": None,
        "analysis_type": "unknown",
        "reference": None,
        "branch": None,
    }

def get_pr_source_branch(workspace: str, repository: str, pr_number: str, username: str, password: str) -> Optional[str]:
    """
    Obtiene la rama de origen de un PR desde la API de Bitbucket.
    
    Args:
        workspace: Workspace de Bitbucket
        repository: Nombre del repositorio
        pr_number: Número del PR
        username: Usuario de Bitbucket
        password: Contraseña o token de Bitbucket
    
    Returns:
        Nombre de la rama de origen o None si hay error
    """
    try:
        url = f"https://api.bitbucket.org/2.0/repositories/{workspace}/{repository}/pullrequests/{pr_number}"
        response = requests.get(url, auth=(username, password), timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            source_branch = data.get("source", {}).get("branch", {}).get("name")
            return source_branch
        else:
             print(f"Error API PR {pr_number}: Status {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Error obteniendo rama de PR: {e}")
    
    return None

def fix_branch_encoding(branch):
    """
    Corrige branch si está codificado como URL.
    Mantiene caracteres especiales como ñ, tildes, etc.
    """
    if branch:
        return urllib.parse.unquote(branch)
    return branch

def sanitize_branch_name(branch):
    """
    Sanitiza el nombre de branch según las políticas de Bitbucket/Git.
    - Permite caracteres especiales: ñ, á, é, í, ó, ú, etc.
    - Reemplaza solo caracteres prohibidos específicos: ~ ^ : ? * [ \ @ { }
    - Elimina espacios al inicio/fin
    - Elimina puntos al final y doble punto
    - Elimina barras al inicio/fin y secuencias "//"
    - Limita longitud a 100 caracteres
    """
    # Eliminar espacios al inicio/fin
    branch = branch.strip()
    
    # Reemplazar espacios interiores por guion
    branch = re.sub(r'\s+', '-', branch)
    
    # Reemplazar caracteres PROHIBIDOS por git/bitbucket por guion bajo
    # ~ ^ : ? * [ \ @ { }
    forbidden = r'[~^:\?\*\[\\\@\{\}]'
    branch = re.sub(forbidden, '_', branch)
    
    # Eliminar doble punto
    branch = branch.replace('..', '_')
    
    # Eliminar barras al inicio/fin
    branch = branch.strip('/')
    
    # Eliminar secuencias "//" 
    branch = re.sub(r'/+', '/', branch)
    
    # Eliminar punto al final
    if branch.endswith('.'):
        branch = branch[:-1]
    
    # Si el nombre es "." o "..", reemplazar por guion bajo
    if branch in ['.', '..']:
        branch = '_'
    
    # Limitar longitud
    max_length = 100
    if len(branch) > max_length:
        branch = branch[:max_length]
    
    return branch

def sanitize_path(path_str: str) -> str:
    """
    Sanitiza una ruta de archivo/carpeta permitiendo caracteres especiales.
    - Mantiene: ñ, á, é, í, ó, ú y otros caracteres Unicode
    - Reemplaza solo caracteres no permitidos en rutas: < > : " | ? *
    """
    if not path_str:
        return path_str
    
    # Reemplazar caracteres prohibidos en nombres de archivo/ruta
    # < > : " | ? *
    forbidden = r'[<>:"|?*]'
    sanitized = re.sub(forbidden, '_', path_str)
    
    return sanitized

def copy(org, dst):
    shutil.copy2(org, dst)

def sanitize_filename(filename):
    """
    Sanitiza el nombre de archivo para evitar caracteres inválidos.
    Permite caracteres especiales como ñ, tildes, etc.
    Reemplaza solo: \ / : * ? " < > |
    """
    return re.sub(r'[\\/:*?"<>|]', '_', filename)