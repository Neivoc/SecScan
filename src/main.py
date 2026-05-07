import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.theme import apply_theme

import logging

def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    app = QApplication(sys.argv)
    apply_theme(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

# Ejemplos de URLs soportadas:
# https://bitbucket.org/mi_workspace/mi-repo/commits/a19b89e264323
# https://bitbucket.org/mi_workspace/mi-repo/pull-requests/135
# https://bitbucket.org/mi_workspace/mi-repo/branch/develop