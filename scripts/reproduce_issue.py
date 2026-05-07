import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from core.utils import detect_url_type, parse_bitbucket_url

url = "https://bitbucket.org/mi_workspace/mi-repo/commits/branch/develop"
print(f"Testing URL: {url}")

try:
    type_detected = detect_url_type(url)
    print(f"Detected Type: {type_detected}")
    
    parsed = parse_bitbucket_url(url)
    print(f"Parsed Data: {parsed}")
    
    if type_detected == "branch" and parsed.get("branch") == "develop":
        print("SUCCESS: Correctly parsed.")
    else:
        print("FAILURE: Incorrect parsing.")

except Exception as e:
    print(f"ERROR: {e}")
