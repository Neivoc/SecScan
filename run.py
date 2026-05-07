import sys
import os
import subprocess
import importlib.util

def check_and_install_dependencies():
    """
    Checks for required dependencies and installs them if missing.
    """
    required = ['PyQt5', 'requests', 'selenium']
    missing = []

    print("Checking dependencies...")
    for package in required:
        if importlib.util.find_spec(package) is None:
            missing.append(package)
    
    if missing:
        print(f"Missing dependencies found: {', '.join(missing)}")
        print("Installing dependencies from requirements.txt...")
        try:
            # Get the project root logic again for requirements path
            project_root = os.path.dirname(os.path.abspath(__file__))
            requirements_path = os.path.join(project_root, 'requirements.txt')
            
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", requirements_path])
            print("Dependencies installed successfully.")
        except subprocess.CalledProcessError as e:
            print(f"Error installing dependencies: {e}")
            input("Press Enter to exit...")
            sys.exit(1)
    else:
        print("All dependencies are satisfied.")

def main():
    """
    Main entry point to run the application.
    Sets up PYTHONPATH to include 'src' and launches src/main.py.
    """
    # Get the project root directory
    project_root = os.path.dirname(os.path.abspath(__file__))
    src_path = os.path.join(project_root, 'src')

    # Extend PYTHONPATH
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing_pythonpath}"

    print(f"Starting Kiuwan Analyzer from: {project_root}")
    print(f"Added to PYTHONPATH: {src_path}")

    # Check dependencies before launching
    check_and_install_dependencies()

    # Path to the main script
    main_script = os.path.join(src_path, 'main.py')

    # Run the application
    try:
        subprocess.run([sys.executable, main_script], env=env, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Application exited with error code {e.returncode}")
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\nApplication stopped by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
