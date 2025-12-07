"""
Formal Methods Verifier - Main Entry Point with Welcome Screen
"""
import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from src.gui.main_window import MainWindow

def main():
    """Entry point for the application"""
    app = QApplication(sys.argv)

    # Welcome Screen Window
    welcome = QWidget()
    welcome.setWindowTitle("Welcome - Z3 Solver")
    welcome.setGeometry(200, 100, 1200, 700)

    layout = QVBoxLayout()

    # Z3 Solver Title
    title = QLabel("Z3 Solver")
    title.setAlignment(Qt.AlignCenter)
    title.setFont(QFont("Arial", 48, QFont.Bold))  # Bigger title

    # Start Button
    start_button = QPushButton("Start Verifier")
    start_button.setFont(QFont("Arial", 16))
    start_button.setFixedSize(220, 60)
    start_button.setStyleSheet("""
        QPushButton {
            background-color: #007acc;
            color: white;
            border-radius: 10px;
        }
        QPushButton:hover {
            background-color: #005c99;
        }
    """)
    start_button.setCursor(Qt.PointingHandCursor)

    # Layout setup
    layout.addStretch()
    layout.addWidget(title)
    layout.addSpacing(40)
    layout.addWidget(start_button, alignment=Qt.AlignCenter)
    layout.addStretch()

    welcome.setLayout(layout)
    welcome.show()

    # 👇 Persistent reference to main window
    def launch_main_window():
        welcome.close()
        main_window = MainWindow()
        main_window.show()
        # Keep reference alive by storing on app object
        app.main_window = main_window

    start_button.clicked.connect(launch_main_window)

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
