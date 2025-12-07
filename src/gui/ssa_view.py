"""
SSA view module for displaying SSA form of programs.
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QGroupBox
from PyQt5.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter
from PyQt5.QtCore import QRegExp
import logging

logger = logging.getLogger(__name__)


class SSAHighlighter(QSyntaxHighlighter):
    """
    Syntax highlighter for SSA form code.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.highlighting_rules = []
        
        # SSA variable format (e.g., x_1, y_2)
        ssa_var_format = QTextCharFormat()
        ssa_var_format.setForeground(QColor("#9CDCFE"))  # Light blue
        pattern = QRegExp("\\b[a-zA-Z_][a-zA-Z0-9_]*_[0-9]+\\b")
        rule = (pattern, ssa_var_format)
        self.highlighting_rules.append(rule)
        
        # Basic variable format (e.g., x, y)
        var_format = QTextCharFormat()
        var_format.setForeground(QColor("#9CDCFE"))  # Light blue
        pattern = QRegExp("\\b[a-zA-Z_][a-zA-Z0-9_]*\\b")
        rule = (pattern, var_format)
        self.highlighting_rules.append(rule)
        
        # Block labels
        block_format = QTextCharFormat()
        block_format.setForeground(QColor("#DCDCAA"))  # Yellow
        block_format.setFontWeight(QFont.Bold)
        pattern = QRegExp("Block [0-9]+:")
        rule = (pattern, block_format)
        self.highlighting_rules.append(rule)
        
        # Phi function
        phi_format = QTextCharFormat()
        phi_format.setForeground(QColor("#C586C0"))  # Purple
        phi_format.setFontWeight(QFont.Bold)
        pattern = QRegExp("\\bphi\\b")
        rule = (pattern, phi_format)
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
    
    def highlightBlock(self, text):
        """Apply syntax highlighting rules to the given block of text."""
        for pattern, format in self.highlighting_rules:
            expression = QRegExp(pattern)
            index = expression.indexIn(text)
            while index >= 0:
                length = expression.matchedLength()
                self.setFormat(index, length, format)
                index = expression.indexIn(text, index + length)


class SSAView(QWidget):
    """
    Widget for displaying SSA form of programs.
    """
    
    def __init__(self):
        """Initialize the SSA view."""
        super().__init__()
        
        # Create the layout
        self.init_ui()
        
        logger.info("SSA view initialized")
    
    def init_ui(self):
        """Initialize the UI components."""
        # Main layout
        layout = QVBoxLayout(self)
        
        # SSA display
        ssa_group = QGroupBox("SSA Form")
        ssa_layout = QVBoxLayout(ssa_group)
        
        self.ssa_display = QTextEdit()
        self.ssa_display.setFont(QFont("Consolas", 12))
        self.ssa_display.setLineWrapMode(QTextEdit.NoWrap)
        self.ssa_display.setReadOnly(True)
        
        # Apply syntax highlighting
        self.highlighter = SSAHighlighter(self.ssa_display.document())
        
        ssa_layout.addWidget(self.ssa_display)
        layout.addWidget(ssa_group)
    
    def display_ssa(self, ssa_result):
        """
        Display the SSA form of a program.
        
        Args:
            ssa_result: The SSA conversion result, which can be either an object with blocks attribute
                       or a list of blocks directly
        """
        try:
            ssa_text = ""
            
            # Check if ssa_result is a list or an object with blocks attribute
            blocks = ssa_result if isinstance(ssa_result, list) else getattr(ssa_result, 'blocks', None)
            
            if blocks is None:
                raise ValueError("Invalid SSA result format: cannot find blocks to display")
            
            # Convert blocks to readable format
            for i, block in enumerate(blocks):
                ssa_text += f"Block {i}:\n"
                
                # Check if block has phi_nodes attribute
                phi_nodes = getattr(block, 'phi_nodes', {})
                if phi_nodes:
                    # Add phi nodes
                    for var, phi_node in phi_nodes.items():
                        sources = getattr(phi_node, 'sources', [])
                        ssa_text += f"  {var} := phi("
                        ssa_text += ", ".join(str(source) for source in sources)
                        ssa_text += ")\n"
                
                # Add statements - handle different possible formats
                statements = getattr(block, 'statements', [])
                if isinstance(statements, list):
                    for stmt in statements:
                        ssa_text += f"  {stmt}\n"
                
                # Add terminator if it exists
                terminator = getattr(block, 'terminator', None)
                if terminator:
                    ssa_text += f"  {terminator}\n"
                
                ssa_text += "\n"
            
            # Display the SSA text
            self.ssa_display.setText(ssa_text)
            
        except Exception as e:
            logger.error(f"Error displaying SSA form: {str(e)}", exc_info=True)
            self.ssa_display.setText(f"Error displaying SSA form: {str(e)}")
            
            # Add more detailed error info to help debugging
            import traceback
            trace_info = traceback.format_exc()
            logger.error(f"Detailed error: {trace_info}")
            
            # Show a simpler representation to help diagnose the issue
            try:
                ssa_text = "Debug representation of SSA result:\n\n"
                ssa_text += f"Type of ssa_result: {type(ssa_result)}\n\n"
                
                if isinstance(ssa_result, list):
                    ssa_text += f"Number of items in list: {len(ssa_result)}\n"
                    # Show the first item's structure if available
                    if ssa_result and len(ssa_result) > 0:
                        first_item = ssa_result[0]
                        ssa_text += f"First item type: {type(first_item)}\n"
                        ssa_text += f"First item attributes: {dir(first_item)}\n\n"
                        
                        # Try to print statements from the first block
                        if hasattr(first_item, 'statements'):
                            ssa_text += "First block statements:\n"
                            for stmt in first_item.statements:
                                ssa_text += f"  {stmt}\n"
                
                self.ssa_display.setText(ssa_text)
            except Exception as debug_error:
                logger.error(f"Error during debug display: {str(debug_error)}")
                self.ssa_display.setText(f"Error displaying SSA form and during debug: {str(e)}")