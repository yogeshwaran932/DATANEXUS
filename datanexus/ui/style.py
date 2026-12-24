STYLE = """
QWidget { background: #111522; color: #dbe3f4; font-family: 'Segoe UI', 'Arial'; font-size: 13px; }
QMainWindow, QDialog { background: #111522; }
QFrame#sidebar { background: #171d2d; border-right: 1px solid #293146; }
QFrame#topbar { background: #171d2d; border-bottom: 1px solid #293146; }
QLabel#brand { color: #f3f0ff; font-size: 20px; font-weight: 800; }
QLabel#muted { color: #9ba8c2; font-size: 12px; }
QLabel#heading { color: #f2f3fa; font-size: 27px; font-weight: 700; }
QLabel#section { color: #a7b4ce; font-size: 11px; font-weight: 700; }
QLabel#chip { color: #a7e5cf; background: #19352f; border-radius: 9px; padding: 6px 10px; }
QLabel#stat { color: #c6b9ff; font-weight: 700; }
QPushButton { background: #252e42; border: 1px solid #35405a; border-radius: 6px; padding: 8px 12px; color: #e5eaf9; font-weight: 500; }
QPushButton:hover { background: #333d55; border-color: #786bc2; }
QPushButton:pressed { background: #423968; }
QPushButton:disabled { color: #65718c; background: #1b2232; border-color: #242e42; }
QPushButton#primary { background: #6954cb; border-color: #8972e6; color: white; font-weight: 700; }
QPushButton#primary:hover { background: #7862df; }
QPushButton#danger { color: #ffb6b6; border-color: #69434d; }
QPushButton#primary:disabled, QPushButton#danger:disabled { color: #65718c; background: #1b2232; border-color: #242e42; }
QLabel { background: transparent; }
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextEdit { background: #141927; border: 1px solid #374057; border-radius: 6px; padding: 7px 9px; selection-background-color: #604cb8; }
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: #9982ff; }
QPlainTextEdit { font-family: "Consolas", "DejaVu Sans Mono", monospace; }
QComboBox::drop-down { border: none; width: 23px; }
QTreeWidget, QListWidget, QTableWidget { background: #141927; border: 1px solid #2c354a; border-radius: 7px; alternate-background-color: #181f30; selection-background-color: #3d3766; selection-color: white; outline: none; }
QTreeWidget { border: none; background: #171d2d; }
QTreeWidget::item { padding: 7px; }
QListWidget::item { padding: 7px; }
QHeaderView::section { background: #20283a; color: #aebbd3; border: 0; border-right: 1px solid #2d3649; padding: 9px; font-weight: 600; }
QTableWidget { gridline-color: #252d40; }
QTabWidget::pane { border: 1px solid #30394e; border-radius: 7px; top: -1px; }
QTabBar::tab { color: #9faec7; background: #171d2d; padding: 11px 20px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #e9e0ff; border-bottom-color: #a68bff; }
QScrollBar:vertical { width: 11px; background: #151b29; margin: 0; }
QScrollBar:horizontal { height: 11px; background: #151b29; margin: 0; }
QScrollBar::handle { background: #434d65; border-radius: 5px; min-height: 25px; min-width: 25px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QToolTip { background: #272f42; color: white; border: 1px solid #596482; padding: 5px; }
QStatusBar { color: #a7b4ce; background: #171d2d; }
"""
