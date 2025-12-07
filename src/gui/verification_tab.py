"""
Verification tab module for the formal methods verifier GUI.
"""

import os
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
                           QTextEdit, QPushButton, QLabel, QGroupBox,
                           QSpinBox, QComboBox, QCheckBox, QFileDialog,
                           QTabWidget, QMessageBox)
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
from PyQt5.QtCore import Qt, pyqtSignal, QRegExp

from src.parser.parser import Parser
from src.ssa.ssa_converter import SSAConverter
from src.ssa.cfg import CFGGenerator
from src.unroller.loop_unroller import LoopUnroller
from src.smt.verification import Verifier
from src.gui.ssa_view import SSAView
from src.gui.cfg_view import CFGView
from src.gui.results_view import ResultsView

import logging
logger = logging.getLogger(__name__)


class ProgramHighlighter(QSyntaxHighlighter):
    """
    Syntax highlighter for the program code editor.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.highlighting_rules = []
        
        # Keywords
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#569CD6"))  # Blue
        keyword_format.setFontWeight(QFont.Bold)
        keywords = ["if", "else", "while", "for", "assert", "in", "range"]
        
        for word in keywords:
            pattern = QRegExp("\\b" + word + "\\b")
            rule = (pattern, keyword_format)
            self.highlighting_rules.append(rule)
        
        # Operators
        operator_format = QTextCharFormat()
        operator_format.setForeground(QColor("#D4D4D4"))  # Light gray
        operator_format.setFontWeight(QFont.Bold)
        operators = [":=", "\\+", "-", "\\*", "/", "<", ">", "==", "!=", "<=", ">=", "&&", "\\|\\|"]
        
        for op in operators:
            pattern = QRegExp(op)
            rule = (pattern, operator_format)
            self.highlighting_rules.append(rule)
        
        # Numbers
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#B5CEA8"))  # Green
        pattern = QRegExp("\\b[0-9]+\\b")
        rule = (pattern, number_format)
        self.highlighting_rules.append(rule)
        
        # Comments
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#608B4E"))  # Green
        pattern = QRegExp("//.*$")
        rule = (pattern, comment_format)
        self.highlighting_rules.append(rule)
        
        # Parentheses and braces
        bracket_format = QTextCharFormat()
        bracket_format.setForeground(QColor("#D4D4D4"))  # Light gray
        bracket_format.setFontWeight(QFont.Bold)
        brackets = ["\\(", "\\)", "\\{", "\\}", "\\[", "\\]"]
        
        for bracket in brackets:
            pattern = QRegExp(bracket)
            rule = (pattern, bracket_format)
            self.highlighting_rules.append(rule)
    
    def highlightBlock(self, text):
        """Apply syntax highlighting rules to the given block of text."""
        for pattern, format in self.highlighting_rules:
            expression = QRegExp(pattern)
            index = expression.indexIn(text)
            while index >= 0:
                length = expression.matchedLength()
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)


class VerificationTab(QWidget):
    """
    Tab for program verification mode.
    """
    
    # Signal for status bar messages
    status_message = pyqtSignal(str)
    
    def __init__(self):
        """Initialize the verification tab."""
        super().__init__()
        
        # Set up data members
        self.current_file = None
        self.parser = Parser()
        self.ssa_converter = SSAConverter()
        # Initialize CFGGenerator instance when needed, not here
        self.loop_unroller = LoopUnroller()
        self.verifier = Verifier()
        
        # Create the layout
        self.init_ui()
        
        logger.info("Verification tab initialized")
    
    def init_ui(self):
        """Initialize the UI components."""
        # Main layout
        main_layout = QVBoxLayout(self)
        
        # Create a horizontal splitter for code and analysis views
        self.main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.main_splitter)
        
        # Left side (code editor and controls)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # Code editor
        code_group = QGroupBox("Program Code")
        code_layout = QVBoxLayout(code_group)
        
        self.code_editor = QTextEdit()
        self.code_editor.setFont(QFont("Consolas", 12))
        self.code_editor.setLineWrapMode(QTextEdit.NoWrap)
        self.code_editor.setAcceptRichText(False)
        
        # Apply syntax highlighting
        self.highlighter = ProgramHighlighter(self.code_editor.document())
        
        code_layout.addWidget(self.code_editor)
        left_layout.addWidget(code_group)
        
        # Control panel
        control_group = QGroupBox("Controls")
        control_layout = QHBoxLayout(control_group)
        
        # Loop unrolling
        unroll_label = QLabel("Loop Unrolling Depth:")
        self.unroll_spinner = QSpinBox()
        self.unroll_spinner.setMinimum(1)
        self.unroll_spinner.setMaximum(10)
        self.unroll_spinner.setValue(3)
        
        # Optimizations
        opt_label = QLabel("Optimizations:")
        self.const_prop_check = QCheckBox("Constant Propagation")
        self.const_prop_check.setChecked(True)
        self.dead_code_check = QCheckBox("Dead Code Elimination")
        self.dead_code_check.setChecked(True)
        self.common_subexpr_check = QCheckBox("Common Subexpression")
        self.common_subexpr_check.setChecked(True)
        
        # Verify button
        self.verify_button = QPushButton("Verify Program")
        self.verify_button.clicked.connect(self.verify_program)
        
        # Add controls to layout
        control_layout.addWidget(unroll_label)
        control_layout.addWidget(self.unroll_spinner)
        control_layout.addWidget(opt_label)
        control_layout.addWidget(self.const_prop_check)
        control_layout.addWidget(self.dead_code_check)
        control_layout.addWidget(self.common_subexpr_check)
        control_layout.addWidget(self.verify_button)
        
        left_layout.addWidget(control_group)
        
        # Add left panel to main splitter
        self.main_splitter.addWidget(left_widget)
        
        # Right side (analysis views)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # Tabbed view for analysis results
        self.analysis_tabs = QTabWidget()
        
        # SSA view
        self.ssa_view = SSAView()
        self.analysis_tabs.addTab(self.ssa_view, "SSA Form")
        
        # CFG view
        self.cfg_view = CFGView()
        self.analysis_tabs.addTab(self.cfg_view, "Control Flow Graph")
        
        # SMT view
        self.smt_view = QTextEdit()
        self.smt_view.setFont(QFont("Consolas", 12))
        self.smt_view.setLineWrapMode(QTextEdit.NoWrap)
        self.smt_view.setReadOnly(True)
        self.analysis_tabs.addTab(self.smt_view, "SMT Constraints")
        
        # Results view
        self.results_view = ResultsView()
        self.analysis_tabs.addTab(self.results_view, "Verification Results")
        
        right_layout.addWidget(self.analysis_tabs)
        
        # Add right panel to main splitter
        self.main_splitter.addWidget(right_widget)
        
        # Set initial splitter sizes
        self.main_splitter.setSizes([400, 800])
        
        # Load example code
        self.load_example_code()
    
    def load_example_code(self):
        """Load an example program into the code editor."""
        example_code = """// Example If-Else Program
x := 3;
if (x < 5) {
    y := x + 1;
} else {
    y := x - 1;
}
assert(y > 0);
"""
        self.code_editor.setText(example_code)

    def verify_program(self):
        """Verify the current program."""
        try:
            self.status_message.emit("Verifying program...")

            # Get the program code
            program_text = self.code_editor.toPlainText()

            # Parse the program
            ast = self.parser.parse(program_text)
            if not ast:
                QMessageBox.critical(self, "Parse Error", "Failed to parse the program.")
                self.status_message.emit("Parse error")
                return

            # Get unrolling depth
            unroll_depth = self.unroll_spinner.value()

            # Unroll loops if needed
            unrolled_ast = self.loop_unroller.unroll(ast, unroll_depth)

            # Convert to SSA form
            ssa_blocks = self.ssa_converter.convert(unrolled_ast)

            # Apply optimizations
            if self.const_prop_check.isChecked():
                # Apply constant propagation
                pass

            if self.dead_code_check.isChecked():
                # Apply dead code elimination
                pass

            if self.common_subexpr_check.isChecked():
                # Apply common subexpression elimination
                pass

            # Generate CFG - Create the generator with the blocks
            #cfg_generator = CFGGenerator(ssa_blocks)
            
            #cfg = cfg_generator.draw()
            #self.cfg_view.display_cfg(cfg)
            
            cfg_generator = CFGGenerator(ssa_blocks)
                    
                    # Draw the CFG but don't display it in a new window
            cfg_figure = cfg_generator.draw(display=True)
                    
                    # Update CFG view
            self.cfg_view.display_cfg(cfg_figure)


            #cfg_generator = CFGGenerator(ssa_blocks)

            # Option 1: Display the graph directly
            #cfg_generator.draw(title="My Program CFG")

            # Option 2: Save the graph to a file
            #cfg_generator.draw(title="My Program CFG", save_path="my_cfg.png", display=False)

            # Option 3: Get base64 encoded image (for web applications)
            #base64_img = cfg_generator.draw_to_base64(title="My Program CFG")


            # Update SSA view
            self.ssa_view.display_ssa(ssa_blocks)

            # Update CFG view
            

            # Verify program
            verification_result = self.verifier.verify_program(ssa_blocks)

            # Update SMT view
            self.smt_view.setText(verification_result["smt_string"])

            # Update results view
            self.results_view.display_verification_results(verification_result)

            # Switch to results tab
            self.analysis_tabs.setCurrentIndex(3)  # Results tab

            # Check if verification is satisfiable
            if "satisfiable" in verification_result:
                if verification_result["satisfiable"] is True:
                    self.status_message.emit("Verification successful: Program is satisfiable")
                elif verification_result["satisfiable"] is False:
                    self.status_message.emit("Verification failed: Program is unsatisfiable")
                else:
                    self.status_message.emit("Verification result unknown")
            else:
                self.status_message.emit("Verification completed")

        except Exception as e:
            logger.error(f"Error during verification: {str(e)}", exc_info=True)
            QMessageBox.critical(self, "Verification Error", f"An error occurred during verification: {str(e)}")
            self.status_message.emit("Verification error")
    
    # File operations
    def new_file(self):
        """Create a new file."""
        if self.check_unsaved_changes():
            self.code_editor.clear()
            self.current_file = None
            self.status_message.emit("New file created")
    
    def open_file(self):
        """Open a file."""
        if self.check_unsaved_changes():
            file_name, _ = QFileDialog.getOpenFileName(
                self, "Open Program", "", "Text Files (*.txt);;All Files (*)"
            )
            
            if file_name:
                try:
                    with open(file_name, "r") as file:
                        self.code_editor.setText(file.read())
                    
                    self.current_file = file_name
                    self.status_message.emit(f"Opened {os.path.basename(file_name)}")
                except Exception as e:
                    QMessageBox.critical(self, "Open Error", f"Could not open file: {str(e)}")
    
    def save_file(self):
        """Save the current file."""
        if self.current_file:
            try:
                with open(self.current_file, "w") as file:
                    file.write(self.code_editor.toPlainText())
                
                self.status_message.emit(f"Saved {os.path.basename(self.current_file)}")
                return True
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Could not save file: {str(e)}")
                return False
        else:
            return self.save_file_as()
    
    def save_file_as(self):
        """Save the current file with a new name."""
        file_name, _ = QFileDialog.getSaveFileName(
            self, "Save Program", "", "Text Files (*.txt);;All Files (*)"
        )
        
        if file_name:
            self.current_file = file_name
            return self.save_file()
        
        return False
    
    def check_unsaved_changes(self):
        """
        Check if there are unsaved changes and prompt the user to save them.
        
        Returns:
            bool: True if it's safe to proceed, False otherwise
        """
        # For now, just return True (no check)
        # In a real implementation, check if the document has been modified
        return True
    
    # Edit operations
    def undo(self):
        """Undo the last action."""
        self.code_editor.undo()
    
    def redo(self):
        """Redo the last undone action."""
        self.code_editor.redo()
    
    def cut(self):
        """Cut selected text."""
        self.code_editor.cut()
    
    def copy(self):
        """Copy selected text."""
        self.code_editor.copy()
    
    def paste(self):
        """Paste text from clipboard."""
        self.code_editor.paste()