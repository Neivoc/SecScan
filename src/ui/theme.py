
# Valid modern LIGHT theme using Qt Style Sheets (QSS)
# Colors:
# Background: #FFFFFF (White)
# Surface: #F3F3F3 (Light Gray)
# Text: #000000 (Black) / #333333 (Dark Gray)
# Border: #CCCCCC
# Accent: #0078D4 (Standard Blue) instead of previous Cream/Purple

LIGHT_THEME_QSS = """
/* General Window */
QMainWindow, QDialog, QWidget {
    background-color: #FAFAFA;
    color: #2D2D2D;
    font-family: "Segoe UI", "Roboto", "Helvetica Neue", Arial, sans-serif;
    font-size: 10pt;
}

/* ScrollBars */
QScrollBar:vertical {
    border: none;
    background: #F0F0F0;
    width: 10px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #CDCDCD;
    min-height: 20px;
    border-radius: 5px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* GroupBox */
QGroupBox {
    border: 1px solid #E0E0E0;
    border-radius: 6px;
    margin-top: 20px;
    font-weight: 600;
    color: #4A4A4A;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    left: 10px;
}

/* Inputs (LineEdit, TextEdit, PlainTextEdit) */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 4px;
    color: #1F2937;
    padding: 6px 10px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #2563EB; /* Blue accent on focus */
    background-color: #FFFFFF;
}

/* Labels */
QLabel {
    color: #374151;
}

/* Buttons */
QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 4px;
    color: #374151;
    padding: 6px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #F3F4F6;
    border-color: #9CA3AF;
}
QPushButton:pressed {
    background-color: #E5E7EB;
    border-color: #2563EB;
}
QPushButton:disabled {
    background-color: #F3F4F6;
    color: #9CA3AF;
    border-color: #E5E7EB;
}


/* ComboBox */
QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 4px;
    padding: 6px 10px;
    min-width: 6em;
    color: #1F2937;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left-width: 0px;
    border-top-right-radius: 3px;
    border-bottom-right-radius: 3px;
}

/* TableWidget */
QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    gridline-color: #F3F4F6;
    selection-background-color: #EFF6FF;
    selection-color: #1E3A8A;
    color: #374151;
    alternate-background-color: #F9FAFB;
}
QTableWidget::item {
    padding: 4px;
}
QHeaderView::section {
    background-color: #F9FAFB;
    color: #4B5563;
    padding: 6px;
    border: none;
    border-bottom: 2px solid #E5E7EB;
    border-right: 1px solid #F3F4F6;
    font-weight: 600;
}
QTableCornerButton::section {
    background-color: #F9FAFB;
    border: 0px;
}

/* StatusBar */
QStatusBar {
    background-color: #FFFFFF; 
    color: #4B5563;
    border-top: 1px solid #E5E7EB;
}
QStatusBar QLabel {
    color: #4B5563;
}


/* Custom Classes */
.PrimaryButton {
    background-color: #0078D4; /* Windows Blue */
    color: #FFFFFF; /* Texto blanco en botón activo */
    border: none;
}


.PrimaryButton:hover {
    background-color: #1084D9;
}
.PrimaryButton:pressed {
    background-color: #006CBD;
}

.ActionLabel {
    color: #000000;
    font-weight: bold;
    font-size: 11pt;
    margin-bottom: 5px;
}

"""

def apply_theme(app):
    app.setStyleSheet(LIGHT_THEME_QSS)
