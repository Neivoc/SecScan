from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTextEdit, QPushButton, QTableWidget, QTableWidgetItem, QLineEdit, QFileDialog, QMessageBox, QComboBox,
    QDialog, QCheckBox, QGroupBox, QSizePolicy, QScrollArea, QStatusBar, QHeaderView, QInputDialog
)
from PyQt5.QtCore import QTimer, pyqtSignal, Qt, QSize
from PyQt5.QtGui import QFont, QIcon, QPixmap
import threading
import logging
import os
import re
from core.config_manager import ConfigManager
from .utils import (
    remove_duplicate_links,
    sync_analyses,
    sanitize_HU,
    create_analysis_folder,
    get_type_str,
)
from core.utils import detect_url_type, get_pr_source_branch
from core.git_utils import get_branches_containing_commit
from core.analysis import Analysis

from .log_window import LogWindow, QtLogHandler
import logging


# ============================================================================
# DIÁLOGO MODAL DE CREDENCIALES - BUENAS PRÁCTICAS DE DISEÑO UI/UX
# ============================================================================

class CredentialsDialog(QDialog):
    """Diálogo modal para gestionar credenciales de Bitbucket.
    
    Características:
    - Diseño tipo login profesional
    - Validación en tiempo real
    - Checkbox "Recordar credenciales"
    - Persistencia automática
    - Buenas prácticas de UX/UI
    """
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("🔐 Credenciales de Usuario")
        self.resize(600, 530)
        self.setMinimumSize(550, 500)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QGroupBox {
                color: #333;
                border: 1px solid #ddd;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px 0 3px;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: #ffffff;
                color: #222;
                font-size: 13px;
                font-family: 'Segoe UI', 'Segoe UI Mono', 'Consolas', 'Courier New', monospace;
                outline: none;
                margin: 0;
            }
            QLineEdit:focus {
                border: 2px solid #0078d4;
                background-color: #f0f8ff;
            }
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton#saveBtn {
                background-color: #28a745;
                color: white;
                border: none;
            }
            QPushButton#saveBtn:hover {
                background-color: #218838;
            }
            QPushButton#saveBtn:pressed {
                background-color: #1e7e34;
            }
            QPushButton#cancelBtn {
                background-color: #6c757d;
                color: white;
                border: none;
            }
            QPushButton#cancelBtn:hover {
                background-color: #5a6268;
            }
            QCheckBox {
                color: #555;
                font-size: 11px;
            }
            QLabel {
                color: #333;
            }
            QLabel#titleLabel {
                font-size: 14px;
                font-weight: bold;
                color: #0078d4;
            }
            QLabel#helpLabel {
                font-size: 10px;
                color: #666;
                font-style: italic;
            }
        """)
        self._init_ui()
    
    def _init_ui(self):
        """Inicializa la interfaz del diálogo."""
        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Título
        title = QLabel("🔐 Credenciales")
        title.setObjectName("titleLabel")
        title.setFont(QFont("Arial", 13, QFont.Bold))
        layout.addWidget(title)
        
        # Descripción
        desc = QLabel("Ingresa tus credenciales de Bitbucket y Kiuwan")
        desc.setObjectName("helpLabel")
        layout.addWidget(desc)
        
        layout.addSpacing(8)
        
        # Contenedor de campos sin QGroupBox (diseño más limpio)
        fields_widget = QWidget()
        fields_layout = QVBoxLayout()
        fields_layout.setSpacing(10)
        fields_layout.setContentsMargins(0, 0, 0, 0)
        
        # Bitbucket
        bb_label = QLabel("📋 Bitbucket")
        bb_label.setStyleSheet("color: #0078d4; font-weight: bold; font-size: 11px; margin-top: 6px; margin-bottom: 4px;")
        fields_layout.addWidget(bb_label)
        
        user_label = QLabel("👤 Usuario o Email:")
        user_label.setStyleSheet("color: #333; font-weight: 600; font-size: 10px;")
        fields_layout.addWidget(user_label)
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("usuario@company.com o nombre_usuario")
        self.user_input.setMinimumHeight(40)
        self.user_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        fields_layout.addWidget(self.user_input)
        
        pass_label = QLabel("🔑 Contraseña o Token:")
        pass_label.setStyleSheet("color: #333; font-weight: 600; font-size: 10px; margin-top: 8px;")
        fields_layout.addWidget(pass_label)
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Contraseña o token de API")
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setMinimumHeight(40)
        self.pass_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.show_password_btn = QPushButton("👁")
        self.show_password_btn.setCheckable(True)
        self.show_password_btn.setToolTip("Mostrar/Ocultar contraseña")
        self.show_password_btn.setFixedSize(32, 32)
        self.show_password_btn.clicked.connect(self._toggle_password_visibility)
        pass_layout = QHBoxLayout()
        pass_layout.setSpacing(8)
        pass_layout.addWidget(self.pass_input)
        pass_layout.addWidget(self.show_password_btn)
        pass_layout.setStretch(0, 1)
        pass_layout.setStretch(1, 0)
        fields_layout.addLayout(pass_layout)
        
        # Kiuwan
        fields_layout.addSpacing(10)
        kiuwan_label = QLabel("📋 Kiuwan")
        kiuwan_label.setStyleSheet("color: #28a745; font-weight: bold; font-size: 11px; margin-top: 4px; margin-bottom: 4px;")
        fields_layout.addWidget(kiuwan_label)
        
        kiuwan_user_label = QLabel("👤 Usuario de Kiuwan:")
        kiuwan_user_label.setStyleSheet("color: #333; font-weight: 600; font-size: 10px;")
        fields_layout.addWidget(kiuwan_user_label)
        self.kiuwan_user_input = QLineEdit()
        self.kiuwan_user_input.setPlaceholderText("Usuario de Kiuwan")
        self.kiuwan_user_input.setMinimumHeight(40)
        self.kiuwan_user_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        fields_layout.addWidget(self.kiuwan_user_input)
        
        kiuwan_pass_label = QLabel("🔑 Contraseña de Kiuwan:")
        kiuwan_pass_label.setStyleSheet("color: #333; font-weight: 600; font-size: 10px; margin-top: 8px;")
        fields_layout.addWidget(kiuwan_pass_label)
        self.kiuwan_pass_input = QLineEdit()
        self.kiuwan_pass_input.setPlaceholderText("Contraseña de Kiuwan")
        self.kiuwan_pass_input.setEchoMode(QLineEdit.Password)
        self.kiuwan_pass_input.setMinimumHeight(40)
        self.kiuwan_pass_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.show_kiuwan_password_btn = QPushButton("👁")
        self.show_kiuwan_password_btn.setCheckable(True)
        self.show_kiuwan_password_btn.setToolTip("Mostrar/Ocultar contraseña")
        self.show_kiuwan_password_btn.setFixedSize(32, 32)
        kiuwan_pass_layout = QHBoxLayout()
        kiuwan_pass_layout.setSpacing(8)
        kiuwan_pass_layout.addWidget(self.kiuwan_pass_input)
        kiuwan_pass_layout.addWidget(self.show_kiuwan_password_btn)
        kiuwan_pass_layout.setStretch(0, 1)
        kiuwan_pass_layout.setStretch(1, 0)
        self.show_kiuwan_password_btn.clicked.connect(self._toggle_kiuwan_password_visibility)
        fields_layout.addLayout(kiuwan_pass_layout)
        
        # Checkbox recordar
        fields_layout.addSpacing(10)
        self.remember_checkbox = QCheckBox("✓ Recordar credenciales en este equipo")
        self.remember_checkbox.setChecked(True)
        self.remember_checkbox.setStyleSheet("color: #555; font-size: 10px;")
        fields_layout.addWidget(self.remember_checkbox)
        
        fields_widget.setLayout(fields_layout)
        layout.addWidget(fields_widget)
        
        layout.addSpacing(10)
        
        # Botones
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        
        self.save_btn = QPushButton("✅ Guardar Credenciales")
        self.save_btn.setObjectName("saveBtn")
        self.save_btn.clicked.connect(self._save_credentials)
        self.save_btn.setMinimumHeight(36)
        buttons_layout.addWidget(self.save_btn)
        
        self.cancel_btn = QPushButton("❌ Cancelar")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setMinimumHeight(36)
        buttons_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(buttons_layout)
        
        self.setLayout(layout)
    
    def _load_credentials(self):
        """Carga credenciales guardadas en los campos."""
        user = self.config.get("bit_usr")
        password = self.config.get("bit_psw")
        kiuwan_user = self.config.get("kiuwan_usr")
        kiuwan_pass = self.config.get("kiuwan_psw")
        if user:
            self.user_input.setText(user)
        if password:
            self.pass_input.setText(password)
        if kiuwan_user:
            self.kiuwan_user_input.setText(kiuwan_user)
        if kiuwan_pass:
            self.kiuwan_pass_input.setText(kiuwan_pass)
    
    def _save_credentials(self):
        """Guarda credenciales de Bitbucket y Kiuwan en config.json con validación."""
        user = self.user_input.text().strip()
        password = self.pass_input.text().strip()
        kiuwan_user = self.kiuwan_user_input.text().strip()
        kiuwan_pass = self.kiuwan_pass_input.text().strip()
        # Validación Bitbucket
        if not user:
            QMessageBox.warning(
                self,
                "⚠️ Campo Requerido",
                "Por favor, ingresa tu usuario o email de Bitbucket."
            )
            self.user_input.setFocus()
            return
        if not password:
            QMessageBox.warning(
                self,
                "⚠️ Campo Requerido",
                "Por favor, ingresa tu contraseña o token de API de Bitbucket."
            )
            self.pass_input.setFocus()
            return
        # Validación Kiuwan
        if not kiuwan_user:
            QMessageBox.warning(
                self,
                "⚠️ Campo Requerido",
                "Por favor, ingresa tu usuario de Kiuwan."
            )
            self.kiuwan_user_input.setFocus()
            return
        if not kiuwan_pass:
            QMessageBox.warning(
                self,
                "⚠️ Campo Requerido",
                "Por favor, ingresa tu contraseña de Kiuwan."
            )
            self.kiuwan_pass_input.setFocus()
            return
        # Guardar solo si "Recordar" está marcado
        if self.remember_checkbox.isChecked():
            self.config.set("bit_usr", user)
            self.config.set("bit_psw", password)
            self.config.set("kiuwan_usr", kiuwan_user)
            self.config.set("kiuwan_psw", kiuwan_pass)
            self.config.set("kiuwan_psw", kiuwan_pass)
            # Feedback sutil en lugar de popup
            if self.parent():
                self.parent().status_bar.showMessage("Credenciales guardadas correctamente.", 5000)
        else:
            if self.parent():
                self.parent().status_bar.showMessage(f"Credenciales temporales cargadas: {user}", 5000)

        self.accept()
    
    def get_credentials(self):
        """Retorna (usuario, contraseña) del diálogo."""
        return (self.user_input.text().strip(), self.pass_input.text().strip())

    def _toggle_password_visibility(self):
        if self.show_password_btn.isChecked():
            self.pass_input.setEchoMode(QLineEdit.Normal)
        else:
            self.pass_input.setEchoMode(QLineEdit.Password)

    def _toggle_kiuwan_password_visibility(self):
        if self.show_kiuwan_password_btn.isChecked():
            self.kiuwan_pass_input.setEchoMode(QLineEdit.Normal)
        else:
            self.kiuwan_pass_input.setEchoMode(QLineEdit.Password)

# ============================================================================
# FIN DEL DIÁLOGO MODAL
# ============================================================================

COLUMN = {
    "workspace": 0,
    "repository": 1,
    "repo_hu": 2, # Nueva columna
    "type": 3,
    "branch": 4,
    "status": 5,
    "obs": 6,
    "analysis_code": 7,
    "analysis_url": 8,
    "action": 9
}

class MainWindow(QMainWindow):
    analysis_threads_finished = pyqtSignal()
    scan_threads_finished = pyqtSignal()

    def _monitor_threads(self, threads):
        for t in threads:
            t.join()
        # Emitir la señal para activar el botón en el hilo principal
        self.analysis_threads_finished.emit()

    def _monitor_scan_threads(self, threads):
        for t in threads:
            t.join()
        self.scan_threads_finished.emit()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SecScan")
        self.resize(900, 520)
        self.setMinimumSize(600, 400)

        # ====== LOGO / ICONO ======
        logo_path = os.path.join(os.path.dirname(__file__), "secscan_logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))
            self._logo_path = logo_path
        else:
            self._logo_path = None

        qr = self.frameGeometry()
        cp = self.screen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())
        self.config = ConfigManager()
        self.parent_path = ""  # Carpeta persistente seleccionada
        self.kiuwan_path = "" # Inicializar variable de Kiuwan Path

        # ====== LOGGING INITIALIZATION ======
        self.logger = logging.getLogger("KiuwanAnalyzer")
        self.logger.setLevel(logging.DEBUG)
        
        # Formato
        formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')

        # Handler para UI
        self.log_handler = QtLogHandler()
        self.log_handler.setFormatter(formatter)
        self.logger.addHandler(self.log_handler)

        self.log_window = LogWindow(self)
        self.log_handler.signal_emitter.log_record.connect(self.log_window.append_log)
        
        self.logger.info("═" * 50)
        self.logger.info("SecScan - Herramienta de Análisis SAST")
        self.logger.info("Autores: Jeremias Neira, Luis Roque")
        self.logger.info("═" * 50)
        self.logger.info("Aplicación iniciada. Sistema de logs activo.")

        self._init_ui()
        self.check_git_installed() # Verificar Git al inicio
        self.analysis_row_map = {}  # url -> row

        self.analyses = []
        self._last_status_map = {}  # url -> status
        
        # Conexiones adicionales de tabla
        self.status_table.cellChanged.connect(self.on_cell_changed)
        self._block_cell_signal = False  # Para evitar recursión en cellChanged

        # Cargar configuraciones en UI
        self.load_parent_path()
        if self.parent_path:
            try:
                self.folder_path_display.setText(self.parent_path)
            except AttributeError:
                pass # Puede que folder_path_display ya no exista o sea diferente
            
        self.load_kiuwan_path()
        if self.kiuwan_path:
            self.kiuwan_path_display.setText(self.kiuwan_path)
        else:
             self.logger.warning("No se ha configurado la ruta de Kiuwan (agent.cmd).")
        
        # Timer para actualizar estados
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.check_analysis_status_updates)
        self.status_timer.start(500)  # cada 500 ms

        # Conectar la señal al método que activa el botón
        self.analysis_threads_finished.connect(self.enable_analyze_btn)
        
        # Conectar la señal del escáner finalizado a la reactivación de la UI
        self.scan_threads_finished.connect(self.on_all_scans_finished)

    def enable_analyze_btn(self):
        self.analyze_btn.setEnabled(True)

    def _init_ui(self):
        # Crear ScrollArea principal para pantallas pequeñas
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.NoFrame) # Estilo limpio

        content_widget = QWidget()
        main_layout = QVBoxLayout()
        # Margenes para que no quede pegado al borde del scroll
        main_layout.setContentsMargins(10, 10, 10, 10) 


        # ====== HEADER CON LOGO Y AUTORES ======
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)

        # Logo
        if self._logo_path:
            logo_label = QLabel()
            pixmap = QPixmap(self._logo_path).scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label.setPixmap(pixmap)
            logo_label.setFixedSize(52, 52)
            header_layout.addWidget(logo_label)

        # Título y autores
        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)
        app_title = QLabel("SecScan")
        app_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0078d4;")
        title_layout.addWidget(app_title)
        authors_label = QLabel("por Jeremias Neira & Luis Roque")
        authors_label.setStyleSheet("font-size: 10px; color: #888; font-style: italic;")
        title_layout.addWidget(authors_label)
        header_layout.addLayout(title_layout)

        header_layout.addStretch()

        # ====== BOTÓN DE CREDENCIALES ======
        self.credentials_btn = QPushButton("🔐 Configurar Credenciales")
        self.credentials_btn.setMaximumWidth(200)
        self.credentials_btn.setProperty("class", "PrimaryButton")
        self.credentials_btn.clicked.connect(self._open_credentials_dialog)
        header_layout.addWidget(self.credentials_btn)

        main_layout.addLayout(header_layout)
        main_layout.addSpacing(5)
        
        # Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # Botón de logs sutil en el status bar (esquina derecha)
        self.log_btn = QPushButton("Ver Logs")
        self.log_btn.setToolTip("Ver Registros y Errores")
        # Estilo sutil: borde suave, texto pequeño
        self.log_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #666;
                font-size: 11px;
                padding: 2px 8px;
                border: 1px solid #ddd;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
                color: #333;
                border-color: #bbb;
            }
        """)
        self.log_btn.clicked.connect(self.log_window.show)
        self.status_bar.addPermanentWidget(self.log_btn)


        # ====== CONFIGURACIÓN ======
        config_label = QLabel("CONFIGURACIÓN")
        config_label.setProperty("class", "ActionLabel")
        main_layout.addWidget(config_label)


        # Carpeta para análisis (EDITABLE)
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("📁 Carpeta de análisis:"))
        self.folder_path_display = QLineEdit()
        self.folder_path_display.setPlaceholderText("Ruta donde guardar los análisis... (editable)")
        # NO setReadOnly - es editable
        folder_layout.addWidget(self.folder_path_display)
        self.select_folder_btn = QPushButton("🔍")
        self.select_folder_btn.setFixedWidth(40)
        self.select_folder_btn.setToolTip("Abrir diálogo para seleccionar carpeta")
        self.select_folder_btn.clicked.connect(self.select_analysis_folder)
        save_folder_btn = QPushButton("💾")
        save_folder_btn.setFixedWidth(40)
        save_folder_btn.setToolTip("Guardar ruta")
        save_folder_btn.clicked.connect(self.save_parent_path)
        folder_layout.addWidget(self.select_folder_btn)
        folder_layout.addWidget(save_folder_btn)
        main_layout.addLayout(folder_layout)

        # Binario de Kiuwan (EDITABLE)


        kiuwan_layout = QHBoxLayout()
        kiuwan_layout.addWidget(QLabel("🔧 Binario Kiuwan:"))
        self.kiuwan_path_display = QLineEdit()
        self.kiuwan_path_display.setPlaceholderText("Ruta al agente (ej: C:/KiuwanLocalAnalyzer/bin/agent.cmd)")
        self.kiuwan_path_display.setToolTip("Selecciona el archivo ejecutable 'agent.cmd' de tu instalación de Kiuwan Local Analyzer.")
        # NO setReadOnly - es editable
        kiuwan_layout.addWidget(self.kiuwan_path_display)
        self.select_kiuwan_btn = QPushButton("🔍")
        self.select_kiuwan_btn.setFixedWidth(40)
        self.select_kiuwan_btn.setToolTip("Abrir diálogo para seleccionar ejecutable")
        self.select_kiuwan_btn.clicked.connect(self.select_kiuwan_cli)
        save_kiuwan_btn = QPushButton("💾")
        save_kiuwan_btn.setFixedWidth(40)
        save_kiuwan_btn.setToolTip("Guardar ruta")
        save_kiuwan_btn.clicked.connect(self.save_kiuwan_path)
        kiuwan_layout.addWidget(self.select_kiuwan_btn)
        kiuwan_layout.addWidget(save_kiuwan_btn)
        main_layout.addLayout(kiuwan_layout)
        # Removed duplicate addLayout call


        main_layout.addSpacing(10)

        # Acciones Superiores
        top_actions_layout = QHBoxLayout()
        self.add_local_btn = QPushButton("📂 Escanear Carpeta Local")
        self.add_local_btn.setProperty("class", "PrimaryButton") 
        self.add_local_btn.clicked.connect(self.select_local_folder)
        # Añadir al layout alineado a la izquierda (o derecha si prefiere)
        top_actions_layout.addWidget(self.add_local_btn)
        top_actions_layout.addStretch() 
        main_layout.addLayout(top_actions_layout)

        # ====== ENTRADA DE DATOS ======
        input_label = QLabel("DATOS DE ENTRADA")
        input_label.setProperty("class", "ActionLabel")
        main_layout.addWidget(input_label)


        # Historia de Usuario
        hu_label = QLabel("Historia de Usuario (HU):")

        self.hu_input = QLineEdit()
        self.hu_input.setPlaceholderText("Ej: HU-123, FEATURE-456")
        main_layout.addWidget(hu_label)
        main_layout.addWidget(self.hu_input)

        # Enlaces
        links_label = QLabel("URLs a escanear (una por línea):")

        self.links_input = QTextEdit()
        self.links_input.setPlaceholderText(
            "Ejemplos:\n"
            "https://bitbucket.org/workspace/repo\n"
            "https://bitbucket.org/workspace/repo/pull-requests/123\n"
            "https://bitbucket.org/workspace/repo/commits/abc123\n"
            "https://bitbucket.org/workspace/repo/branch/feature-x"
        )
        # Permitir solo texto plano (sin formato rich text)
        self.links_input.setAcceptRichText(False)
        self.links_input.setMaximumHeight(120)
        main_layout.addWidget(links_label)
        main_layout.addWidget(self.links_input)

        # Botones de control
        buttons_layout = QHBoxLayout()
        
        self.load_btn = QPushButton("Cargar URLs")
        self.load_btn.setProperty("class", "PrimaryButton")
        self.load_btn.clicked.connect(self.on_load_links)
        buttons_layout.addWidget(self.load_btn)
        
        # Eliminado botón "Obtener ramas" por solicitud del usuario
        
        self.process_links_btn = QPushButton("Preparar archivos")
        self.process_links_btn.setProperty("class", "PrimaryButton")
        self.process_links_btn.setEnabled(False)
        self.process_links_btn.clicked.connect(self.on_process_links)
        buttons_layout.addWidget(self.process_links_btn)
        
        self.analyze_btn = QPushButton("Escanear Kiuwan")
        self.analyze_btn.setProperty("class", "PrimaryButton")
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.clicked.connect(self.on_analyze)
        buttons_layout.addWidget(self.analyze_btn)

        main_layout.addLayout(buttons_layout)

        main_layout.addSpacing(10)

        # Progreso/Estado (Tabla)
        status_label = QLabel("ESTADO DE LOS ANÁLISIS")
        status_label.setProperty("class", "ActionLabel")
        main_layout.addWidget(status_label)


        
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(10)
        self.status_table.setAlternatingRowColors(True)
        self.status_table.setHorizontalHeaderLabels([
            "Workspace", "Repositorio", "Repo_HU", "Tipo", "Rama / Ref", "Estado", "Observaciones", "Cod. Kiuwan", "URL Kiuwan", "Acción"
        ])
        
        # Ajustar anchos
        header = self.status_table.horizontalHeader()
        header.setSectionResizeMode(COLUMN["workspace"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["repository"], QHeaderView.Stretch)
        header.setSectionResizeMode(COLUMN["repo_hu"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["type"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["branch"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["status"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["obs"], QHeaderView.Stretch)
        header.setSectionResizeMode(COLUMN["analysis_code"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["analysis_url"], QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COLUMN["action"], QHeaderView.Fixed)
        self.status_table.setColumnWidth(COLUMN["action"], 60)
        
        # Ocultar columnas por defecto
        self.status_table.setColumnHidden(COLUMN["analysis_code"], True)
        self.status_table.setColumnHidden(COLUMN["analysis_url"], True)

        main_layout.addWidget(self.status_table)
        
        # Finalizar setup del ScrollArea
        content_widget.setLayout(main_layout)
        scroll_area.setWidget(content_widget)
        self.setCentralWidget(scroll_area)

    def select_local_folder(self):
        """Abre un diálogo para seleccionar una carpeta local y la agrega como análisis"""
        try:
            folder = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta para Análisis")
            if not folder:
                return

            folder_name = os.path.basename(folder)
            
            # Buscar HU en el nombre de la carpeta (ej. TD-9414, HU-123)
            # Regex: letras mayúsculas o minúsculas seguidas de un guión y números al final o cerca del final
            hu_match = re.search(r'([a-zA-Z]+-\d+)(?:[^a-zA-Z0-9]|$)', folder_name)
            
            hu = ""
            if hu_match:
                hu = hu_match.group(1).upper()
                final_repo_name = folder_name
            else:
                # Mostrar diálogo para ingresar HU
                text, ok = QInputDialog.getText(self, 'Historia de Usuario (HU)', 
                                                f'La carpeta "{folder_name}" no parece contener un HU válido.\n'
                                                'Por favor, ingresa el número de la HU asociada (ej: TD-1234):')
                if ok and text.strip():
                    hu = text.strip().upper()
                    # Si no tenía HU, le concatenamos el HU al final del nombre
                    final_repo_name = f"{folder_name}_Local_{hu}"
                else:
                    QMessageBox.warning(self, "Operación Cancelada", "Se requiere un HU para poder agregar la carpeta local.")
                    return

            # Crear URL simulada para local
            local_url = f"local://{folder}"
            
            # Verificar si ya existe
            if local_url in self.analysis_row_map:
                QMessageBox.warning(self, "Advertencia", "Esta carpeta ya está en la lista.")
                return

            analysis = Analysis(local_url, hu=hu)
            analysis.custom_folder_name = final_repo_name
            
            self.analyses.append(analysis)
            
            # Agregar a la tabla
            self.add_analysis_to_table(analysis)
            
            # Actualizar estado de botones
            self.update_buttons_state()
            
        except Exception as e:
            self.logger.error(f"Error al seleccionar carpeta local: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Ocurrió un error al agregar la carpeta local:\n{str(e)}")

    def add_analysis_to_table(self, analysis):
        """
        Agrega una fila a la tabla para el análisis dado.
        """
        row = self.status_table.rowCount()
        self.status_table.insertRow(row)

        # Workspace
        workspace_item = QTableWidgetItem(str(analysis.workspace))
        workspace_item.setToolTip(str(analysis.workspace))
        self.status_table.setItem(row, COLUMN["workspace"], workspace_item)
        
        # Repository (Editable)
        repo_item = QTableWidgetItem(str(analysis.repository))
        repo_item.setToolTip(str(analysis.repository))
        repo_item.setFlags(repo_item.flags() | Qt.ItemIsEditable) 
        self.status_table.setItem(row, COLUMN["repository"], repo_item)
        
        # Repo_HU (Calculated)
        # Formato: REPO_(commitcorto/branc/repo/NumerodePR)_HU
        ref_part = "unknown"
        if analysis.analysis_type == "commit":
             display_ref = analysis.reference[:7] if analysis.reference else ""
             ref_part = display_ref # Use truncated ref for HU name
             type_str = f"Commit ({display_ref})"
             type_item = QTableWidgetItem(type_str)
             type_item.setToolTip(type_str)
             self.status_table.setItem(row, COLUMN["type"], type_item)
        elif analysis.analysis_type == "pull-request":
             ref_part = analysis.reference if analysis.reference else "unknown"
        elif analysis.analysis_type == "branch":
             ref_part = analysis.branch if analysis.branch and analysis.branch != "auto-detect" else "branch"
        elif analysis.analysis_type == "repository":
             ref_part = "repo"
        elif analysis.analysis_type == "local":
             ref_part = "local"
             
        hu_val = self.hu_input.text().strip()
        hu_sanitized = sanitize_HU(hu_val) if hu_val else "HU"
        
        if analysis.analysis_type == "local" and analysis.custom_folder_name:
            repo_hu_str = analysis.custom_folder_name
        else:
            repo_hu_str = f"{analysis.repository}_{ref_part}_{hu_sanitized}"
            
        repo_hu_item = QTableWidgetItem(repo_hu_str)
        repo_hu_item.setToolTip(repo_hu_str)
        if analysis.analysis_type == "local":
            repo_hu_item.setFlags(repo_hu_item.flags() | Qt.ItemIsEditable)
        else:
            repo_hu_item.setFlags(repo_hu_item.flags() & ~Qt.ItemIsEditable)
        self.status_table.setItem(row, COLUMN["repo_hu"], repo_hu_item)

        # Type
        type_str = get_type_str(analysis.analysis_type)
        type_item = QTableWidgetItem(type_str)
        type_item.setToolTip(type_str)
        type_item.setFlags(type_item.flags() & ~Qt.ItemIsEditable)
        self.status_table.setItem(row, COLUMN["type"], type_item)
        
        # Branch (Editable)
        # If branch is "auto-detect", show empty string or "auto-detect" depending on preference.
        # User said "yo quiero que alli este el nombre de la rama".
        # If we successfully parsed it from URL (e.g. src/branch), it should be set.
        branch_val = str(analysis.branch) if analysis.branch and analysis.branch != "auto-detect" else ""
        if not branch_val and analysis.branch == "auto-detect":
             # Keep it empty to encourage user input or waiting for auto-fill?
             # User said "dice 'auto-detect' porque sale eso asi". He hates it.
             pass 
             
        branch_item = QTableWidgetItem(branch_val)
        branch_item.setToolTip(branch_val)
        branch_item.setFlags(branch_item.flags() | Qt.ItemIsEditable)
        self.status_table.setItem(row, COLUMN["branch"], branch_item)
        
        # Status
        state_item = QTableWidgetItem(analysis.get_status())
        state_item.setToolTip(analysis.get_status())
        state_item.setFlags(state_item.flags() & ~Qt.ItemIsEditable)
        self.status_table.setItem(row, COLUMN["status"], state_item)
        
        # Obs
        obs_str = str(analysis.obs) if analysis.obs else ""
        obs_item = QTableWidgetItem(obs_str)
        obs_item.setToolTip(obs_str)
        obs_item.setFlags(obs_item.flags() & ~Qt.ItemIsEditable)
        self.status_table.setItem(row, COLUMN["obs"], obs_item)
        
        # Acción - Botón Eliminar
        action_button = QPushButton("🗑️")
        action_button.setToolTip("Eliminar análisis")
        action_button.setStyleSheet("QPushButton { font-size: 14px; border: none; background-color: transparent; } QPushButton:hover { color: red; }")
        action_button.clicked.connect(lambda _, u=analysis.url: self.delete_analysis_row(u))
        
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.addWidget(action_button)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(0, 0, 0, 0)
        self.status_table.setCellWidget(row, COLUMN["action"], widget)
        
        self.analysis_row_map[analysis.url] = row

    def delete_analysis_row(self, url):
        row = self.analysis_row_map.get(url)
        if row is None: return

        reply = QMessageBox.question(self, 'Confirmar eliminación', 
                                    '¿Estás seguro de que deseas eliminar este escaneo de la lista?',
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # Remover fila de la vista
            self.status_table.removeRow(row)
            
            # Remover del modelo
            self.analyses = [a for a in self.analyses if a.url != url]
            
            # Reestructurar el mapa de filas
            self.analysis_row_map.clear()
            for r, analysis in enumerate(self.analyses):
                self.analysis_row_map[analysis.url] = r
                
            # Actualizar botones
            self.update_buttons_state()

    def on_load_links(self):
        hu = self.hu_input.text().strip()
        hu_sanitized = sanitize_HU(hu)
        self.hu_input.setText(hu_sanitized)
        links_text = self.links_input.toPlainText().strip()
        links_raw = []
        for l in links_text.splitlines():
            clean = l.strip()
            if clean:
                # Normalizar: quitar slash final para evitar duplicados "url" vs "url/"
                links_raw.append(clean.rstrip('/'))

        # Eliminar duplicados manteniendo el orden
        links = remove_duplicate_links(links_raw)
        self.links_input.setText('\n'.join(links))

        # Validaciones adicionales
        if not hu:
            QMessageBox.warning(self, "❌ Error", "Debes especificar la Historia de Usuario (HU) antes de continuar.")
            return
        if not links:
            QMessageBox.warning(self, "❌ Error", "Debes ingresar al menos una URL antes de continuar.")
            return

        # Validar formato de URLs
        invalid_links = []
        for link in links:
            if detect_url_type(link) == "unknown":
                invalid_links.append(link)
        
        if invalid_links:
            msg = "Las siguientes URLs no son válidas (deben ser de Bitbucket):\n\n"
            msg += "\n".join(invalid_links)
            QMessageBox.warning(self, "❌ Error", msg)
            return

        # Validar que exista carpeta de análisis
        if not self.parent_path:
            QMessageBox.warning(self, "⚠️ Configuración pendiente", "Debes configurar la carpeta de análisis primero.")
            return
        
        # Validar que exista Kiuwan
        if not self.kiuwan_path:
            QMessageBox.warning(self, "⚠️ Configuración pendiente", "Debes configurar la ruta de Kiuwan primero.")
            return

        self._block_cell_signal = True

        # 1. Sincronizar análisis (agrega nuevos, quita viejos)
        # Esto evita "duplicados" de objetos Analysis, pero debemos asegurar que la TABLA se limpie
        self.analyses = sync_analyses(self.analyses, links)
        
        # Limpiar mapa de filas y tabla para reconstruir desde cero (más seguro anti-duplicados visuales)
        self.analysis_row_map = {}
        self.status_table.setRowCount(0)
        
        detected_count = {}
        
        has_auto_resolvable = False

        for analysis in self.analyses:
            # Si el análisis ya tiene branch definido (por edición manual previa) y no es "auto-detect", mantenerlo.
            if not analysis.branch or analysis.branch == "auto-detect":
                 if analysis.analysis_type == "branch":
                      # El branch viene en la URL misma
                      res = parse_bitbucket_url(analysis.url)
                      if res.get("branch"):
                           analysis.branch = res.get("branch")
                 elif analysis.analysis_type == "pull-request":
                      # Se intentará resolver via API
                      has_auto_resolvable = True
                 elif analysis.analysis_type == "commit":
                      # Commit: Intenta resolver rama via API
                      has_auto_resolvable = True

            self.add_analysis_to_table(analysis)
            detected_count[analysis.analysis_type] = detected_count.get(analysis.analysis_type, 0) + 1

        self.update_buttons_state()
        self._block_cell_signal = False

        # Mostrar resumen en status bar y log
        summary_log = f"URLs detectadas: {sum(detected_count.values())}. "
        for url_type, count in detected_count.items():
            if count > 0:
                summary_log += f"{url_type}: {count} | "
        
        self.logger.info(summary_log)
        self.status_bar.showMessage(f"Análisis cargados: {sum(detected_count.values())} URLs procesadas.", 8000)

        # Intentar resolver ramas automáticamente ahora para PRs
        if has_auto_resolvable:
             # Disparar en timer para no bloquear renderizado inmediato
             QTimer.singleShot(100, self.on_auto_get_pr_branches)

    def update_buttons_state(self):
        # Lógica centralizada para habilitar botones
        all_branches = self.all_branches_specified()
        self.process_links_btn.setEnabled(all_branches and len(self.analyses) > 0)
        
        # Analyze btn solo si hay análisis listos (status DONE de diff/files)
        # Por simplicidad, se habilita tras finalizar correción de preparación
        # Se maneja enable en signal de threads

    def _check_and_get_credentials(self):
        """
        Verifica si hay credenciales configuradas. Si no, abre el diálogo.
        Retorna (user, pass) o (None, None) si el usuario cancela.
        """
        user = self.config.get("bit_usr")
        password = self.config.get("bit_psw")

        if not user or not password:
            dialog = CredentialsDialog(self.config, parent=self)
            if dialog.exec_() == QDialog.Accepted:
                user, password = dialog.get_credentials()
            else:
                return None, None
        return user, password

    def on_auto_get_pr_branches(self):
        """
        Intenta obtener la rama origen para PRs y el repo/branch para Commits.
        """
        # Verificar credenciales primero
        bit_usr, bit_psw = self._check_and_get_credentials()
        if not bit_usr or not bit_psw:
            QMessageBox.warning(self, "Credenciales", "Se requieren credenciales de Bitbucket para obtener ramas automáticamente.")
            return

        self.status_bar.showMessage("Obteniendo información de ramas...", 3000)
        
        # Bloquear señales para evitar actualizaciones masivas
        self._block_cell_signal = True
        
        try:
            successfully_obtained = 0
            failed = []
            
            for analysis in self.analyses:
                # Solo procesar si no tiene branch ya definido MANUALMENTE (o es auto-detect/unknown)
                if not analysis.branch or analysis.branch in ["auto-detect", "unknown"]:
                    result_branch = None
                    
                    if analysis.analysis_type == "pull-request":
                        # Llamada a API
                        self.logger.info(f"Resolviendo PR: {analysis.repository} #{analysis.reference}")
                        result_branch = get_pr_source_branch(analysis.workspace, analysis.repository, analysis.reference, bit_usr, bit_psw)
                        self.logger.info(f"Resultado PR: {result_branch}")
                        
                    elif analysis.analysis_type == "commit":
                         # Intentar obtener ramas que contienen el commit
                         self.logger.info(f"Resolviendo Commit: {analysis.repository} {analysis.reference}")
                         branches = get_branches_containing_commit(
                             analysis.workspace, 
                             analysis.repository, 
                             analysis.reference, 
                             bit_usr, 
                             bit_psw
                         )
                         self.logger.info(f"Ramas encontradas para commit {analysis.reference}: {branches}")
                         if branches:
                             # Prioridad de ramas: develop > main > master > feature/*
                             priority_branches = ["develop", "main", "master"]
                             selected_branch = None
                         
                             # 1. Buscar coincidencia exacta con prioridades
                             for pb in priority_branches:
                                 if pb in branches:
                                     selected_branch = pb
                                     break
                         
                             # 2. Si no, buscar alguna feature/*
                             if not selected_branch:
                                 for b in branches:
                                     if b.startswith("feature/"):
                                         selected_branch = b
                                         break
                         
                             # 3. Default: la primera de la lista
                             if not selected_branch:
                                 selected_branch = branches[0]
                             
                             result_branch = selected_branch

                    if result_branch:
                        analysis.set_branch(result_branch)
                        successfully_obtained += 1
                        
                        # Actualizar tabla
                        idx = self.analysis_row_map.get(analysis.url)
                        if idx is not None:
                             item = QTableWidgetItem(result_branch)
                             item.setFlags(item.flags() | Qt.ItemIsEditable) 
                             self.status_table.setItem(idx, COLUMN["branch"], item)
                    else:
                        if analysis.analysis_type in ["pull-request"]:
                             failed.append(analysis.repository)

            self._block_cell_signal = False
            
            msg = f"Se obtuvieron {successfully_obtained} ramas."
            if failed:
                msg += f" No se pudieron resolver {len(failed)} items."
            
            self.status_bar.showMessage(msg, 5000)
            
            self.update_buttons_state()
                
        except Exception as e:
            self._block_cell_signal = False
            # No mostramos popup crítico para no interrumpir el flujo de carga masiva
            self.logger.error(f"Fallo en on_auto_get_pr_branches: {e}", exc_info=True)
            self.status_bar.showMessage("Error obteniendo algunas ramas. Revisa los logs.", 5000)

    def check_analysis_status_updates(self):
        try:
            # Recorre los análisis y actualiza la tabla si el status cambió
            # Detectar si ALGUN análisis falló para reactivar botones
            any_error = False
            all_finished_prep = True # Si todos terminaron preparación (bien o mal)
            
            for analysis in self.analyses:
                url = getattr(analysis, "url", None)
                if url is None:
                    continue
                
                current_status = analysis.get_status()
                
                # Check for error
                if current_status == "Error":
                    any_error = True
                
                # Check if preparation still running (Naive check: status not in waiting/clone/files...)
                # Mejor: Si status es CLONE o FILES, está corriendo.
                if current_status in ["Clonando repositorio", "Obteniendo archivos", "Creando carpetas", "Pendiente"]:
                    all_finished_prep = False
                    
                last_status = self._last_status_map.get(url, None)
                if current_status != last_status:
                    # Actualizar la celda de estado en la tabla
                    row = self.analysis_row_map.get(url, None)
                    if row is not None:
                        state_item = QTableWidgetItem(current_status)
                        state_item.setToolTip(current_status)
                        state_item.setFlags(state_item.flags() & ~Qt.ItemIsEditable)
                        self._block_cell_signal = True
                        self.status_table.setItem(row, COLUMN["status"], state_item)

                        if current_status in ["Analisis terminado", "Descargando reportes", "Reportes listos"] and analysis.analysis_code:
                            code_item = QTableWidgetItem(str(analysis.analysis_code))
                            code_item.setToolTip(str(analysis.analysis_code))
                            code_item.setFlags(code_item.flags() & ~Qt.ItemIsEditable)
                            self.status_table.setItem(row, COLUMN["analysis_code"], code_item)
                            self.status_table.setColumnHidden(COLUMN["analysis_code"], False)

                            url_str = str(analysis.analysis_url) if analysis.analysis_url else ""
                            url_item = QTableWidgetItem(url_str)
                            url_item.setToolTip(url_str)
                            url_item.setFlags(url_item.flags() & ~Qt.ItemIsEditable)
                            self.status_table.setItem(row, COLUMN["analysis_url"], url_item)
                            self.status_table.setColumnHidden(COLUMN["analysis_url"], False)
                            
                        if current_status == "Error" and analysis.obs:
                            obs_item = QTableWidgetItem(str(analysis.obs))
                            obs_item.setToolTip(str(analysis.obs))
                            obs_item.setFlags(obs_item.flags() & ~Qt.ItemIsEditable)
                            self.status_table.setItem(row, COLUMN["obs"], obs_item)
                        
                        self._block_cell_signal = False
                    self._last_status_map[url] = current_status
            
            # Lógica de reactivación ante errores
            # Si ya no hay nada corriendo Y hubo algún error, reactivar 'Preparar archivos'
            # para que el usuario pueda corregir y reintentar.
            if all_finished_prep and any_error:
               # Solo reactivar si estaba desactivado (para no flashear)
               if not self.process_links_btn.isEnabled() and self.all_branches_specified():
                   self.process_links_btn.setEnabled(True)
                   self.load_btn.setEnabled(True)
                   self.hu_input.setEnabled(True)
                   self.links_input.setEnabled(True)
                   self.status_bar.showMessage("Se detectaron errores. Puedes corregir, eliminar elementos, o reintentar 'Preparar archivos'.", 8000)
        except Exception as e:
            self.logger.error(f"Error actualizando la interfaz desde el timer: {str(e)}", exc_info=True)

    def all_branches_specified(self):
        return all(getattr(a, "branch", None) not in (None, "", "auto-detect", "unknown") for a in self.analyses)

    def on_process_links(self):
        if not self.all_branches_specified():
            QMessageBox.warning(self, "⚠️ Campos incompletos", 
                "Todos los análisis deben tener su rama especificada para continuar.")
            return
            
        # Verificar credenciales antes de empezar (para el clonado)
        bit_usr, bit_psw = self._check_and_get_credentials()
        if not bit_usr or not bit_psw:
            return
        
        # Desactivar inputs para evitar cambios durante el proceso
        self.hu_input.setEnabled(False)
        self.links_input.setEnabled(False)
        self.folder_path_display.setEnabled(False)
        self.select_folder_btn.setEnabled(False)
        self.load_btn.setEnabled(False)
        self.process_links_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)

        # Crear carpeta usando función utilitaria
        hu_sanitized = sanitize_HU(self.hu_input.text().strip())
        try:
            nombre_carpeta, ruta_carpeta, subcarpetas = create_analysis_folder(self.parent_path, self.analyses, hu_sanitized)
            # Asignar base_path a cada analysis usando método de Analysis
            if not subcarpetas:
                # Solo un análisis
                if self.analyses:
                    self.analyses[0].set_paths(ruta_carpeta, hu=hu_sanitized)
            else:
                # Varios análisis
                for analysis, sub_path in zip(self.analyses, subcarpetas):
                    analysis.set_paths(sub_path, hu=hu_sanitized)
            
            # Mostrar la RUTA ABSOLUTA COMPLETA para verificación del usuario
            full_path = ruta_carpeta.resolve()
            
            # Feedback inmediato en status bar
            self.status_bar.showMessage(f"Carpetas creadas en {full_path}. Iniciando preparación...", 5000)
            
            # Iniciar Hilos de Preparación (Clonado/Copia)
            self.run_preparation_threads(bit_usr, bit_psw)

        except FileExistsError:
            ret = QMessageBox.question(self, "⚠️ Carpeta Existente", 
                "La carpeta de análisis ya existe. ¿Deseas usarla y continuar?\n"
                "(Se intentará actualizar/reusar lo que haya)",
                QMessageBox.Yes | QMessageBox.No)
                
            if ret == QMessageBox.Yes:
                 # Intentamos proceder con los paths actuales (esperamos que coincidan)
                 # Reconstruimos paths manualmente si es necesario o asumimos que structure es standard.
                 # Para simplificar, si el usuario dice SI, intentamos avanzar.
                 # Pero necesitamos setear paths en objetos analysis.
                 # Como create_analysis_folder falló al final (mkdir), quizas podamos re-checkear estructura.
                 # Por simplicidad: Abortar con mensaje.
                 QMessageBox.information(self, "Info", "Por favor verifica la carpeta manualmente o cambia la HU.")
                 self.restore_ui_state()
            else:
                 self.restore_ui_state()
                 
        except Exception as e:
            self.logger.error(f"Error preparando carpetas: {e}", exc_info=True)
            QMessageBox.critical(self, "❌ Error Crítico", f"Ocurrió un error al preparar los archivos:\n{str(e)}")
            self.restore_ui_state()

    def run_preparation_threads(self, bit_usr, bit_psw):
        """Inicia los hilos de preparación (clonado, copia) para cada análisis."""
        self._analysis_threads = []
        for analysis in self.analyses:
            # Pasar credenciales al proceso de análisis
            t = threading.Thread(target=analysis.process, args=(bit_usr, bit_psw), daemon=True)
            self._analysis_threads.append(t)
            t.start()

        # Lanzar un hilo monitor para activar el botón solo cuando todos los hilos terminen
        threading.Thread(
            target=lambda: self._monitor_threads(self._analysis_threads),
            daemon=True
        ).start()

    def restore_ui_state(self):
        """Reactiva la UI en caso de error o cancelación."""
        self.hu_input.setEnabled(True)
        self.links_input.setEnabled(True)
        self.folder_path_display.setEnabled(True)
        self.select_folder_btn.setEnabled(True)
        self.load_btn.setEnabled(True)
        
        # IMPORTANTE: No reactivar process_links_btn aquí directamente si queremos obligar a corregir.
        # Pero la lógica de update_buttons_state lo manejará.
        self.update_buttons_state()

        # Hacer la columna "branch" editable nuevamente si es necesario?
        # No, restore_ui_state se llama cuando falla la preparación final.
        # Si falla, el usuario quizas quiera cambiar el branch.
        for row in range(self.status_table.rowCount()):
             item = self.status_table.item(row, COLUMN["branch"])
             if item is not None:
                 item.setFlags(item.flags() | Qt.ItemIsEditable)

        self.status_bar.showMessage("Listo para reintentar.", 5000)

    def on_analyze(self):
        self.analyze_btn.setEnabled(False)
        self.kiuwan_path_display.setEnabled(False)
        self.select_kiuwan_btn.setEnabled(False)

        self._analyze_threads = []
        for analysis in self.analyses:
            if analysis.get_status() != "Error":
                t = threading.Thread(target=analysis.analyze, daemon=True)
                self._analyze_threads.append(t)
                t.start()
        
        if self._analyze_threads:
            # Monitorear análisis de Kiuwan
            threading.Thread(
                target=lambda: self._monitor_scan_threads(self._analyze_threads),
                daemon=True
            ).start()
        else:
            # No se ejecutó ninguno (todos están en error)
            self.on_all_scans_finished()

    def on_all_scans_finished(self):
        self.status_bar.showMessage("Todos los análisis finalizados. Ya puedes lanzar un nuevo escaneo.", 8000)
        self.restore_ui_state()
        self.kiuwan_path_display.setEnabled(True)
        self.select_kiuwan_btn.setEnabled(True)

    def on_cell_changed(self, row, column):
        if self._block_cell_signal:
            return
            
        url = None
        # Buscar url por fila
        for u, r in self.analysis_row_map.items():
            if r == row:
                url = u
                break
                
        if not url:
            return

        # Edición en columna Branch
        if column == COLUMN["branch"]:
            branch_item = self.status_table.item(row, COLUMN["branch"]) # type: ignore
            branch_value = branch_item.text() if branch_item else ""
            
            for analysis in self.analyses:
                if analysis.url == url:
                    analysis.set_branch(branch_value)
                    # Si el valor en la celda difiere del valor final, actualizar la celda
                    if branch_item is not None and branch_item.text() != analysis.branch:
                        self._block_cell_signal = True
                        branch_item.setText(analysis.branch)
                        self._block_cell_signal = False
                    
                    # Actualizar columna Repo_HU dinámicamente, excepto si es local (ya que el usuario puede editarlo)
                    if analysis.analysis_type != "local":
                        ref_part = "unknown"
                        if analysis.analysis_type == "commit":
                             ref_part = analysis.reference[:7] if analysis.reference else "unknown"
                        elif analysis.analysis_type == "pull-request":
                             ref_part = analysis.reference if analysis.reference else "unknown"
                        elif analysis.analysis_type == "branch":
                             ref_part = analysis.branch if analysis.branch and analysis.branch != "auto-detect" else "branch"
                        elif analysis.analysis_type == "repository":
                             ref_part = "repo"
                             
                        hu_val = self.hu_input.text().strip()
                        hu_sanitized = sanitize_HU(hu_val) if hu_val else "HU"
                        new_repo_hu = f"{analysis.repository}_{ref_part}_{hu_sanitized}"
                        
                        repo_hu_item = self.status_table.item(row, COLUMN["repo_hu"])
                        if repo_hu_item:
                            self._block_cell_signal = True
                            repo_hu_item.setText(new_repo_hu)
                            self._block_cell_signal = False

                    break
                    
            # Verificar si todos los branches están especificados después de editar
            if self.all_branches_specified():
                self.process_links_btn.setEnabled(True)
            else:
                self.process_links_btn.setEnabled(False)

        # Edición en columna Repo_HU (solo permitida para locales)
        elif column == COLUMN["repo_hu"]:
            repo_hu_item = self.status_table.item(row, COLUMN["repo_hu"])
            if repo_hu_item:
                new_value = repo_hu_item.text().strip()
                for analysis in self.analyses:
                    if analysis.url == url and analysis.analysis_type == "local":
                        analysis.custom_folder_name = new_value
                        break

    def select_analysis_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, 
            "📁 Seleccionar carpeta para guardar análisis",
            self.parent_path if self.parent_path else ""
        )
        if folder:
            self.folder_path_display.setText(folder)
            self.save_parent_path()

    def save_parent_path(self):
        """Guarda la ruta de carpeta de análisis"""
        path = self.folder_path_display.text().strip()
        if not path:
            QMessageBox.warning(self, "⚠️ Error", "La carpeta de análisis no puede estar vacía")
            return
        try:
            self.parent_path = path
            self.config.set("parent_path", self.parent_path)
            QMessageBox.information(self, "✅ Guardado", f"Carpeta de análisis configurada:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "⚠️ Error", f"No se pudo guardar la carpeta:\n{str(e)}")

    def load_parent_path(self):


        try:
            path = self.config.get("parent_path")
            self.parent_path = path if path is not None else ""
        except Exception as e:
            self.parent_path = ""

    def select_kiuwan_cli(self):
        file, _ = QFileDialog.getOpenFileName(
            self, 
            "🔧 Seleccionar ejecutable de Kiuwan (agent.cmd o agent.sh)",
            self.kiuwan_path if self.kiuwan_path else "",
            "Executables (*.cmd *.sh);;All Files (*)"
        )
        if file:
            self.kiuwan_path_display.setText(file)
            self.save_kiuwan_path()
    
    def save_kiuwan_path(self):
        """Guarda la ruta de Kiuwan"""
        path = self.kiuwan_path_display.text().strip()
        if not path:
            QMessageBox.warning(self, "⚠️ Error", "La ruta de Kiuwan no puede estar vacía")
            return
        try:
            self.kiuwan_path = path
            self.config.set("kiuwan_cli", self.kiuwan_path)
            QMessageBox.information(self, "✅ Guardado", f"Kiuwan configurado:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "⚠️ Error", f"No se pudo guardar la ruta de Kiuwan:\n{str(e)}")
    
    def load_kiuwan_path(self):
        try:
            path = self.config.get("kiuwan_cli")
            self.kiuwan_path = path if path is not None else ""
        except Exception as e:
            self.kiuwan_path = ""

    def check_git_installed(self):
        """Verifica si git está instalado y accesible."""
        import shutil
        git_path = shutil.which("git")
        
        if not git_path:
             # Intentar buscar en rutas comunes de Windows si no está en el PATH
             common_paths = [
                 r"C:\Program Files\Git\bin\git.exe",
                 r"C:\Program Files\Git\cmd\git.exe",
                 r"C:\Users\{}\AppData\Local\Programs\Git\bin\git.exe".format(os.environ.get("USERNAME", "")),
             ]
             for path in common_paths:
                 if os.path.exists(path):
                     # Encontrado en ruta común, agregarlo al PATH del proceso actual para que subprocess lo encuentre
                     os.environ["PATH"] += os.pathsep + os.path.dirname(path)
                     git_path = path
                     self.logger.info(f"Git encontrado en ruta alternativa: {git_path}")
                     break
        
        if not git_path:
            QMessageBox.critical(
                self, 
                "❌ Git no encontrado", 
                "No se encontró 'git' instalado en el sistema.\n\n"
                "Esta aplicación necesita Git para clonar los repositorios.\n"
                "Por favor, instala Git y asegúrate de agregarlo al PATH, o reinicia la aplicación si ya lo instalaste."
            )
            self.logger.critical("Git no encontrado en el sistema.")

    def _open_credentials_dialog(self):

        """Abre el diálogo modal de credenciales.
        
        Se ejecuta cuando el usuario hace clic en "🔐 Configurar Credenciales".
        El diálogo es modal y gestiona toda la validación y persistencia.
        """
        dialog = CredentialsDialog(self.config, parent=self)
        result = dialog.exec_()
        
        if result == QDialog.Accepted:
            # Si el usuario guarda credenciales, se guardan en config.json
            # No necesitamos hacer nada aquí, el diálogo ya lo manejó
            pass
