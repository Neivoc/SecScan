import sys
import os
import requests
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)

# Añadir src al path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from core.utils import detect_url_type, parse_bitbucket_url
from core.git_utils import get_branches_containing_commit

def test_url_parsing():
    print("\n--- Testing URL Parsing ---")
    urls = [
        "https://bitbucket.org/mi_workspace/mi-repo/commits/branch/develop",
        "https://bitbucket.org/mi_workspace/mi-repo/commits/e50ca30dab402f3e2428fb2761f398f11191c4c1",
        "https://bitbucket.org/mi_workspace/mi-repo/pull-requests/1"
    ]
    
    for url in urls:
        print(f"\nURL: {url}")
        dtype = detect_url_type(url)
        print(f"Detected Type: {dtype}")
        parsed = parse_bitbucket_url(url)
        print(f"Parsed: {parsed}")
        
        if dtype == "branch" and parsed.get("branch") == "develop":
            print("SUCCESS: Branch 'develop' extracted correctly.")
        elif dtype == "commit" and len(parsed.get("reference")) == 40:
             print("SUCCESS: Full Commit Hash extracted.")

def test_api_connectivity():
    print("\n--- Testing API Connectivity (Requires Credentials) ---")
    # Intentar obtener credenciales de config.json si existe
    try:
        from core.config_manager import ConfigManager
        config = ConfigManager()
        user = config.get("bit_usr")
        password = config.get("bit_psw")
        
        if user and password:
            print(f"Credentials found for user: {user}")
            # Test commit lookup — cambia estos valores por los de tu workspace
            workspace = "TU_WORKSPACE"
            repo = "tu-repositorio"
            commit = "e50ca30dab402f3e2428fb2761f398f11191c4c1"
            
            print(f"Testing get_branches_containing_commit for {repo} {commit}...")
            branches = get_branches_containing_commit(workspace, repo, commit, user, password)
            print(f"Branches found: {branches}")
        else:
            print("No credentials found in config.json. Skipping API test.")
    except Exception as e:
        print(f"Error testing API: {e}")

if __name__ == "__main__":
    test_url_parsing()
    test_api_connectivity()
