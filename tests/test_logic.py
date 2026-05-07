import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from ui.utils import sync_analyses, sanitize_HU
from core.analysis import Analysis
import logging

# Mock analysis to avoid real network calls if process_URL is called
# But Analysis.__init__ calls process_URL. 
# We rely on parse_bitbucket_url which is offline usually (regex).

def test_order():
    print("--- Testing Order ---")
    urls = [
        "https://bitbucket.org/w/r1",
        "https://bitbucket.org/w/r2",
        "https://bitbucket.org/w/r3"
    ]
    
    # Simulate existing analyses (different order or subset)
    existing = [Analysis("https://bitbucket.org/w/r2"), Analysis("https://bitbucket.org/w/r1")]
    
    print(f"Input Order: {urls}")
    print(f"Existing: {[a.url for a in existing]}")
    
    synced = sync_analyses(existing, urls)
    result_urls = [a.url for a in synced]
    print(f"Synced Result: {result_urls}")
    
    assert result_urls == urls, "Order mismatch!"
    print("Order OK!")

def test_repo_hu_format():
    print("\n--- Testing Repo_HU Format Logic ---")
    # Simulate logic from add_analysis_to_table
    
    cases = [
        # Test cases con URLs genéricas
        ("https://bitbucket.org/mi_workspace/mi-repo-orchestrator/commits/branch/develop", "branch", "develop", "mi-repo-orchestrator_develop_HU"),
        ("https://bitbucket.org/mi_workspace/mi-repo-orchestrator/src/feature-base/", "repository", "feature-base", "mi-repo-orchestrator_repo_HU"),
        ("https://bitbucket.org/mi_workspace/mi-repo-service/commits/e50ca30dab402f3e2428fb2761f398f11191c4c1", "commit", "e50ca30", "mi-repo-service_e50ca30_HU"),
        ("https://bitbucket.org/mi_workspace/mi-repo-service/pull-requests/1", "pull-request", "1", "mi-repo-service_1_HU"),
    ]
    
    for url, type_expected, ref_expected, str_expected in cases:
        ana = Analysis(url)
        print(f"URL: {url}")
        print(f"Type: {ana.analysis_type} | Ref: {ana.reference} | Branch: {ana.branch}")
        
        # Logic replication
        ref_part = "unknown"
        if ana.analysis_type == "commit":
             ref_part = ana.reference[:7] if ana.reference else "unknown"
        elif ana.analysis_type == "pull-request":
             ref_part = ana.reference if ana.reference else "unknown"
        elif ana.analysis_type == "branch":
             ref_part = ana.branch if ana.branch and ana.branch != "auto-detect" else "branch"
        elif ana.analysis_type == "repository":
             ref_part = "repo"
        elif ana.analysis_type == "local":
             ref_part = "local"
             
        repo_hu = f"{ana.repository}_{ref_part}_HU"
        print(f"Result: {repo_hu} | Expected: {str_expected}")
        
        if repo_hu != str_expected:
            print(f"FAIL: Expected {str_expected}, got {repo_hu}")
        else:
            print("PASS")

if __name__ == "__main__":
    try:
        test_order()
        test_repo_hu_format()
    except Exception as e:
        print(f"Error: {e}")
