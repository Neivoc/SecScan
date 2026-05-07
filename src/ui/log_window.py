
import logging
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout
from PyQt5.QtCore import QObject, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QTextCursor

class LogSignal(QObject):
    log_record = pyqtSignal(str)

class QtLogHandler(logging.Handler):
    """
    Custom Logging Handler that emits a signal to update the UI.
    """
    def __init__(self):
        super().__init__()
        self.signal_emitter = LogSignal()

    def emit(self, record):
        msg = self.format(record)
        self.signal_emitter.log_record.emit(msg)

class LogWindow(QDialog):
    """
    Ventana flotante para ver logs en tiempo real.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📜 Registro de Eventos (Logs)")
        self.resize(700, 500)
        
        # Mantener ventana encima si se desea, o normal.
        # self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        
        layout = QVBoxLayout()
        
        # Area de texto (Solo lectura)
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                border: 1px solid #333;
            }
        """)
        layout.addWidget(self.text_edit)
        
        # Botones
        btn_layout = QHBoxLayout()
        
        self.clear_btn = QPushButton("🧹 Limpiar Logs")
        self.clear_btn.clicked.connect(self.clear_logs)
        btn_layout.addWidget(self.clear_btn)
        
        self.copy_btn = QPushButton("📋 Copiar Todo")
        self.copy_btn.clicked.connect(self.copy_logs)
        btn_layout.addWidget(self.copy_btn)
        
        self.close_btn = QPushButton("Cerrar")
        self.close_btn.clicked.connect(self.hide)
        btn_layout.addWidget(self.close_btn)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def append_log(self, text):
        """Agrega texto al log y hace scroll al final."""
        cursor = self.text_edit.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        # Colorear según nivel de log (simple)
        if "[ERROR]" in text or "Error" in text:
            color = "#f48771" # Rojo suave
        elif "[WARNING]" in text:
            color = "#cca700" # Amarillo oscuro
        elif "[SUCCESS]" in text or "Exito" in text:
            color = "#89d185" # Verde suave
        else:
            color = "#d4d4d4" # Gris claro
            
        html = f'<span style="color:{color};">{text}</span><br>'
        cursor.insertHtml(html)
        
        self.text_edit.setTextCursor(cursor)
        self.text_edit.ensureCursorVisible()

    def clear_logs(self):
        self.text_edit.clear()

    def copy_logs(self):
        self.text_edit.selectAll()
        self.text_edit.copy()
        # Deseleccionar
        cursor = self.text_edit.textCursor()
        cursor.clearSelection()
        self.text_edit.setTextCursor(cursor)

# Configuración global del logger para ser usado en todo el app
def setup_logger():
    logger = logging.getLogger("KiuwanAnalyzer")
    logger.setLevel(logging.DEBUG)
    
    # Formato
    formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
    
    # Handler para consola (por si acaso)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para UI (Qt)
    qt_handler = QtLogHandler()
    qt_handler.setFormatter(formatter)
    logger.addHandler(qt_handler)
    
    return logger, qt_handler

