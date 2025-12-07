"""
Equivalence tab module for the formal methods verifier GUI.
"""
import os
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                           QTextEdit, QPushButton, QLabel, QGroupBox,
                           QSpinBox, QComboBox, QCheckBox, QFileDialog,
                           QTabWidget, QMessageBox, QLineEdit)
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtCore import Qt, pyqtSignal
from src.parser.parser import Parser
from src.ssa.ssa_converter import SSAConverter
from src.unroller.loop_unroller import LoopUnroller
from src.smt.equivalence import EquivalenceChecker
from src.gui.ssa_view import SSAView
from src.gui.results_view import ResultsView
from src.gui.verification_tab import ProgramHighlighter
import logging
logger = logging.getLogger(__name__)

class EquivalenceTab(QWidget):
    """
    Tab for program equivalence checking.
    """
    
    # Signal for status bar messages
    status_message = pyqtSignal(str)
    
    def __init__(self):
        """Initialize the equivalence tab."""
        super().__init__()
        
        # Set up data members
        self.current_file1 = None
        self.current_file2 = None
        self.parser = Parser()
        self.ssa_converter = SSAConverter()
        self.loop_unroller = LoopUnroller()
        self.equivalence_checker = EquivalenceChecker()
        
        # Create the layout
        self.init_ui()
        
        logger.info("Equivalence tab initialized")
    
    def init_ui(self):
        """Initialize the UI components."""
        # Main layout
        main_layout = QVBoxLayout(self)
        
        # Create a horizontal splitter for code and analysis views
        self.main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.main_splitter)
        
        # Left side (code editors and controls)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # Create a vertical splitter for two code editors
        self.code_splitter = QSplitter(Qt.Vertical)
        left_layout.addWidget(self.code_splitter)
        
        # First program editor
        prog1_widget = QWidget()
        prog1_layout = QVBoxLayout(prog1_widget)
        
        prog1_group = QGroupBox("Program 1")
        prog1_box_layout = QVBoxLayout(prog1_group)
        
        self.code_editor1 = QTextEdit()
        self.code_editor1.setFont(QFont("Consolas", 12))
        self.code_editor1.setLineWrapMode(QTextEdit.NoWrap)
        self.code_editor1.setAcceptRichText(False)
        
        # Apply syntax highlighting
        self.highlighter1 = ProgramHighlighter(self.code_editor1.document())
        
        prog1_box_layout.addWidget(self.code_editor1)
        prog1_layout.addWidget(prog1_group)
        
        # File operations for program 1
        file_ops1_layout = QHBoxLayout()
        self.open_button1 = QPushButton("Open")
        self.open_button1.clicked.connect(self.open_file1)
        self.save_button1 = QPushButton("Save")
        self.save_button1.clicked.connect(self.save_file1)
        file_ops1_layout.addWidget(self.open_button1)
        file_ops1_layout.addWidget(self.save_button1)
        prog1_layout.addLayout(file_ops1_layout)
        
        self.code_splitter.addWidget(prog1_widget)
        
        # Second program editor
        prog2_widget = QWidget()
        prog2_layout = QVBoxLayout(prog2_widget)
        
        prog2_group = QGroupBox("Program 2")
        prog2_box_layout = QVBoxLayout(prog2_group)
        
        self.code_editor2 = QTextEdit()
        self.code_editor2.setFont(QFont("Consolas", 12))
        self.code_editor2.setLineWrapMode(QTextEdit.NoWrap)
        self.code_editor2.setAcceptRichText(False)
        
        # Apply syntax highlighting
        self.highlighter2 = ProgramHighlighter(self.code_editor2.document())
        
        prog2_box_layout.addWidget(self.code_editor2)
        prog2_layout.addWidget(prog2_group)
        
        # File operations for program 2
        file_ops2_layout = QHBoxLayout()
        self.open_button2 = QPushButton("Open")
        self.open_button2.clicked.connect(self.open_file2)
        self.save_button2 = QPushButton("Save")
        self.save_button2.clicked.connect(self.save_file2)
        file_ops2_layout.addWidget(self.open_button2)
        file_ops2_layout.addWidget(self.save_button2)
        prog2_layout.addLayout(file_ops2_layout)
        
        self.code_splitter.addWidget(prog2_widget)
        
        # Control panel
        control_group = QGroupBox("Controls")
        control_layout = QHBoxLayout(control_group)
        
        # Loop unrolling
        unroll_label = QLabel("Loop Unrolling Depth:")
        self.unroll_spinner = QSpinBox()
        self.unroll_spinner.setMinimum(1)
        self.unroll_spinner.setMaximum(10)
        self.unroll_spinner.setValue(3)
        
        # Variables to check
        vars_label = QLabel("Variables to Compare:")
        self.vars_input = QLineEdit()
        self.vars_input.setPlaceholderText("e.g. x,y,z")
        
        # Check equivalence button
        self.check_button = QPushButton("Check Equivalence")
        self.check_button.clicked.connect(self.check_equivalence)
        
        # Add controls to layout
        control_layout.addWidget(unroll_label)
        control_layout.addWidget(self.unroll_spinner)
        control_layout.addWidget(vars_label)
        control_layout.addWidget(self.vars_input)
        control_layout.addWidget(self.check_button)
        
        left_layout.addWidget(control_group)
        
        # Add left panel to main splitter
        self.main_splitter.addWidget(left_widget)
        
        # Right side (analysis views)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # Tabbed view for analysis results
        self.analysis_tabs = QTabWidget()
        
        # SSA views
        self.ssa_tab = QWidget()
        ssa_layout = QVBoxLayout(self.ssa_tab)
        
        self.ssa_splitter = QSplitter(Qt.Vertical)
        
        # SSA view for program 1
        self.ssa_view1 = SSAView()
        self.ssa_splitter.addWidget(self.ssa_view1)
        
        # SSA view for program 2
        self.ssa_view2 = SSAView()
        self.ssa_splitter.addWidget(self.ssa_view2)
        
        ssa_layout.addWidget(self.ssa_splitter)
        self.analysis_tabs.addTab(self.ssa_tab, "SSA Form")
        
        # SMT view
        self.smt_view = QTextEdit()
        self.smt_view.setFont(QFont("Consolas", 12))
        self.smt_view.setLineWrapMode(QTextEdit.NoWrap)
        self.smt_view.setReadOnly(True)
        self.analysis_tabs.addTab(self.smt_view, "SMT Constraints")
        
        # Results view
        self.results_view = ResultsView()
        self.analysis_tabs.addTab(self.results_view, "Equivalence Results")
        
        right_layout.addWidget(self.analysis_tabs)
        
        # Add right panel to main splitter
        self.main_splitter.addWidget(right_widget)
        
        # Set initial splitter sizes
        self.main_splitter.setSizes([400, 800])
        self.code_splitter.setSizes([300, 300])
        
        # Load example code
        self.load_example_code()
    
    def load_example_code(self):
        """Load example programs into the code editors."""
        example_code1 = """// Example Program 1
x := 5;
y := x + 2;
z := y * 2;
"""
        
        example_code2 = """// Example Program 2
x := 5;
z := (x + 2) * 2;
"""
        
        self.code_editor1.setText(example_code1)
        self.code_editor2.setText(example_code2)

    def check_equivalence(self):
        """Check equivalence of the two programs."""
        try:
            self.status_message.emit("Checking program equivalence...")

            # Get the program code
            program1_text = self.code_editor1.toPlainText()
            program2_text = self.code_editor2.toPlainText()

            # Parse the programs
            ast1 = self.parser.parse(program1_text)
            if not ast1:
                QMessageBox.critical(self, "Parse Error", "Failed to parse Program 1.")
                self.status_message.emit("Parse error in Program 1")
                return

            ast2 = self.parser.parse(program2_text)
            if not ast2:
                QMessageBox.critical(self, "Parse Error", "Failed to parse Program 2.")
                self.status_message.emit("Parse error in Program 2")
                return

            # Get unrolling depth
            unroll_depth = self.unroll_spinner.value()

            # Unroll loops if needed
            unrolled_ast1 = self.loop_unroller.unroll(ast1, unroll_depth)
            unrolled_ast2 = self.loop_unroller.unroll(ast2, unroll_depth)

            # Convert to SSA form
            ssa_blocks1 = self.ssa_converter.convert(unrolled_ast1)
            ssa_blocks2 = self.ssa_converter.convert(unrolled_ast2)

            # Get variables to check
            vars_text = self.vars_input.text().strip()
            output_vars = []
            if vars_text:
                var_names = [var.strip() for var in vars_text.split(",")]
                output_vars = [{"name": var} for var in var_names]

            # Update SSA views
            self.ssa_view1.display_ssa(ssa_blocks1)
            self.ssa_view2.display_ssa(ssa_blocks2)

            # Check equivalence
            equivalence_result = self.equivalence_checker.check_equivalence(
                ssa_blocks1, ssa_blocks2, output_vars
            )

            # Update SMT view
            # Fix for the 'smt_string' KeyError
            combined_smt = equivalence_result.get("smt_string_prog1", "") + "\n\n" + equivalence_result.get(
                "smt_string_prog2", "")
            self.smt_view.setText(combined_smt)

            # Update results view
            self.results_view.display_equivalence_results(equivalence_result)

            # Switch to results tab
            self.analysis_tabs.setCurrentIndex(2)  # Results tab

            if equivalence_result.get("equivalent", False):
                self.status_message.emit("Programs are equivalent for the specified variables")
            else:
                self.status_message.emit("Programs are not equivalent for the specified variables")

        except Exception as e:
            logger.error(f"Error during equivalence checking: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "Equivalence Check Error",
                                 f"An error occurred during equivalence checking: {str(e)}")
            self.status_message.emit("Equivalence check error")
    
    # File operations for program 1
    def open_file1(self):
        """Open a file for program 1."""
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Open Program 1", "", "Text Files (*.txt);;All Files (*)"
        )
        
        if file_name:
            try:
                with open(file_name, "r") as file:
                    self.code_editor1.setText(file.read())
                
                self.current_file1 = file_name
                self.status_message.emit(f"Opened {os.path.basename(file_name)} as Program 1")
            except Exception as e:
                QMessageBox.critical(self, "Open Error", f"Could not open file: {str(e)}")
    
    def save_file1(self):
        """Save program 1 to a file."""
        if self.current_file1:
            try:
                with open(self.current_file1, "w") as file:
                    file.write(self.code_editor1.toPlainText())
                
                self.status_message.emit(f"Saved Program 1 to {os.path.basename(self.current_file1)}")
                return True
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Could not save file: {str(e)}")
                return False
        else:
            file_name, _ = QFileDialog.getSaveFileName(
                self, "Save Program 1", "", "Text Files (*.txt);;All Files (*)"
            )
            
            if file_name:
                self.current_file1 = file_name
                return self.save_file1()
            
            return False
    
    # File operations for program 2
    def open_file2(self):
        """Open a file for program 2."""
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Open Program 2", "", "Text Files (*.txt);;All Files (*)"
        )
        
        if file_name:
            try:
                with open(file_name, "r") as file:
                    self.code_editor2.setText(file.read())
                
                self.current_file2 = file_name
                self.status_message.emit(f"Opened {os.path.basename(file_name)} as Program 2")
            except Exception as e:
                QMessageBox.critical(self, "Open Error", f"Could not open file: {str(e)}")
    
    def save_file2(self):
        """Save program 2 to a file."""
        if self.current_file2:
            try:
                with open(self.current_file2, "w") as file:
                    file.write(self.code_editor2.toPlainText())
                
                self.status_message.emit(f"Saved Program 2 to {os.path.basename(self.current_file2)}")
                return True
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Could not save file: {str(e)}")
                return False
        else:
            file_name, _ = QFileDialog.getSaveFileName(
                self, "Save Program 2", "", "Text Files (*.txt);;All Files (*)"
            )
            
            if file_name:
                self.current_file2 = file_name
                return self.save_file2()
            
            return False
    
    def cleanup(self):
        """Clean up resources before closing."""
        # Save unsaved changes if needed
        result = QMessageBox.question(
            self,
            "Save Changes?",
            "Do you want to save changes to both programs before closing?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if result == QMessageBox.Yes:
            self.save_file1()
            self.save_file2()


