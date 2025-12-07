"""
Main window module for the formal methods verifier GUI.
"""

import sys
import os
from PyQt5.QtWidgets import (QMainWindow, QApplication, QTabWidget, QWidget,
                           QVBoxLayout, QHBoxLayout, QAction, QMessageBox,
                           QFileDialog, QToolBar, QStatusBar, QLabel)
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtCore import Qt, pyqtSignal

from src.gui.verification_tab import VerificationTab
from src.gui.equivalence_tab import EquivalenceTab
import logging

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """
    Main application window for the formal methods verifier.
    """
    
    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        
        # Configure window
        self.setWindowTitle("Formal Methods Verifier")
        self.setMinimumSize(1200, 800)
        
        # Set up the central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.verification_tab = VerificationTab()
        self.equivalence_tab = EquivalenceTab()
        
        # Add tabs to the widget
        self.tab_widget.addTab(self.verification_tab, "Verification Mode")
        self.tab_widget.addTab(self.equivalence_tab, "Equivalence Mode")
        
        # Connect tab signals
        self.verification_tab.status_message.connect(self.show_status_message)
        self.equivalence_tab.status_message.connect(self.show_status_message)
        
        # Set up menu bar
        self.create_menu_bar()
        
        # Set up toolbar
        self.create_toolbar()
        
        # Set up status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_message = QLabel()
        self.status_bar.addWidget(self.status_message)
        
        logger.info("Main window initialized")
    
    def create_menu_bar(self):
        """Create the application menu bar."""
        menu_bar = self.menuBar()
        
        # File menu
        file_menu = menu_bar.addMenu("File")
        
        # New action
        new_action = QAction("New", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.new_file)
        file_menu.addAction(new_action)
        
        # Open action
        open_action = QAction("Open", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        # Save action
        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        
        # Save As action
        save_as_action = QAction("Save As", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.save_file_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        # Exit action
        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Edit menu
        edit_menu = menu_bar.addMenu("Edit")
        
        # Undo action
        undo_action = QAction("Undo", self)
        undo_action.setShortcut("Ctrl+Z")
        undo_action.triggered.connect(self.undo)
        edit_menu.addAction(undo_action)
        
        # Redo action
        redo_action = QAction("Redo", self)
        redo_action.setShortcut("Ctrl+Y")
        redo_action.triggered.connect(self.redo)
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        # Cut action
        cut_action = QAction("Cut", self)
        cut_action.setShortcut("Ctrl+X")
        cut_action.triggered.connect(self.cut)
        edit_menu.addAction(cut_action)
        
        # Copy action
        copy_action = QAction("Copy", self)
        copy_action.setShortcut("Ctrl+C")
        copy_action.triggered.connect(self.copy)
        edit_menu.addAction(copy_action)
        
        # Paste action
        paste_action = QAction("Paste", self)
        paste_action.setShortcut("Ctrl+V")
        paste_action.triggered.connect(self.paste)
        edit_menu.addAction(paste_action)
        
        # Tools menu
        tools_menu = menu_bar.addMenu("Tools")
        
        # Verify action
        verify_action = QAction("Verify Program", self)
        verify_action.setShortcut("F5")
        verify_action.triggered.connect(self.verify_program)
        tools_menu.addAction(verify_action)
        
        # Check equivalence action
        equiv_action = QAction("Check Equivalence", self)
        equiv_action.setShortcut("F6")
        equiv_action.triggered.connect(self.check_equivalence)
        tools_menu.addAction(equiv_action)
        
        tools_menu.addSeparator()
        
        # Settings action
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.show_settings)
        tools_menu.addAction(settings_action)
        
        # Help menu
        help_menu = menu_bar.addMenu("Help")
        
        # About action
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_toolbar(self):
        """Create the application toolbar."""
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)
        
        # New file action
        new_action = QAction("New", self)
        new_action.triggered.connect(self.new_file)
        toolbar.addAction(new_action)
        
        # Open file action
        open_action = QAction("Open", self)
        open_action.triggered.connect(self.open_file)
        toolbar.addAction(open_action)
        
        # Save file action
        save_action = QAction("Save", self)
        save_action.triggered.connect(self.save_file)
        toolbar.addAction(save_action)
        
        toolbar.addSeparator()
        
        # Verify program action
        verify_action = QAction("Verify", self)
        verify_action.triggered.connect(self.verify_program)
        toolbar.addAction(verify_action)
        
        # Check equivalence action
        equiv_action = QAction("Check Equivalence", self)
        equiv_action.triggered.connect(self.check_equivalence)
        toolbar.addAction(equiv_action)
    
    # File operations
    def new_file(self):
        """Create a new file."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'new_file'):
            current_tab.new_file()
    
    def open_file(self):
        """Open a file."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'open_file'):
            current_tab.open_file()
    
    def save_file(self):
        """Save the current file."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'save_file'):
            current_tab.save_file()
    
    def save_file_as(self):
        """Save the current file with a new name."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'save_file_as'):
            current_tab.save_file_as()
    
    # Edit operations
    def undo(self):
        """Undo the last action."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'undo'):
            current_tab.undo()
    
    def redo(self):
        """Redo the last undone action."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'redo'):
            current_tab.redo()
    
    def cut(self):
        """Cut selected text."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'cut'):
            current_tab.cut()
    
    def copy(self):
        """Copy selected text."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'copy'):
            current_tab.copy()
    
    def paste(self):
        """Paste text from clipboard."""
        current_tab = self.tab_widget.currentWidget()
        if hasattr(current_tab, 'paste'):
            current_tab.paste()
    
    # Tool operations
    def verify_program(self):
        """Verify the current program."""
        # Switch to verification tab
        self.tab_widget.setCurrentIndex(0)
        self.verification_tab.verify_program()
    
    def check_equivalence(self):
        """Check equivalence of two programs."""
        # Switch to equivalence tab
        self.tab_widget.setCurrentIndex(1)
        self.equivalence_tab.check_equivalence()
    
    def show_settings(self):
        """Show the settings dialog."""
        QMessageBox.information(self, "Settings", "Settings dialog will be implemented here.")
    
    def show_about(self):
        """Show the about dialog."""
        QMessageBox.about(self, "About", 
                         "Formal Methods Verifier\n\n"
                         "A tool for analyzing program correctness "
                         "and equivalence using formal methods.")
    
    def show_status_message(self, message):
        """Show a message in the status bar."""
        self.status_message.setText(message)


def main():
    """Main function to run the application."""
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO, 
                       format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    main()