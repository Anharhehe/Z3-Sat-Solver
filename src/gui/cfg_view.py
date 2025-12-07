"""
Control Flow Graph visualization module.
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel, QComboBox
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt
import logging
import os
import tempfile

logger = logging.getLogger(__name__)

# No graphviz imports - using text-based visualization only
GRAPHVIZ_AVAILABLE = False


class CFGGenerator:
    """Control Flow Graph Generator"""
    
    def __init__(self):
        self.basic_blocks = []
        self.edges = []
    
    def generate(self, ast):
        """Generate a control flow graph from an AST.
        
        Args:
            ast: The abstract syntax tree to process
            
        Returns:
            A dictionary containing 'blocks' and 'edges' representing the CFG
        """
        # Reset state
        self.basic_blocks = []
        self.edges = []
        
        # Create entry and exit blocks
        entry_block = self._create_basic_block("ENTRY")
        exit_block = self._create_basic_block("EXIT")
        
        # Process the AST
        last_block = self._process_node(ast, entry_block)
        
        # Connect last block to exit
        self._add_edge(last_block, exit_block)
        
        return {
            "blocks": self.basic_blocks,
            "edges": self.edges
        }
    
    def _create_basic_block(self, label, statements=None):
        """Create a new basic block."""
        if statements is None:
            statements = []
            
        block = {
            "id": len(self.basic_blocks),
            "label": label,
            "statements": statements
        }
        
        self.basic_blocks.append(block)
        return block
    
    def _add_edge(self, source, target, condition=None):
        """Add an edge between two blocks."""
        edge = {
            "source": source["id"],
            "target": target["id"],
            "condition": condition
        }
        
        self.edges.append(edge)
    
    def _process_node(self, node, current_block):
        """Process an AST node and update the CFG."""
        if node is None:
            return current_block
            
        node_type = node.get("type")
        
        if node_type == "Program":
            # Process each statement in the program
            for statement in node.get("body", []):
                current_block = self._process_node(statement, current_block)
            return current_block
            
        elif node_type == "Assignment":
            # Add assignment to current block
            current_block["statements"].append(node)
            return current_block
            
        elif node_type == "IfStatement":
            # Create blocks for if, then, else branches
            condition = node.get("condition")
            then_block = self._create_basic_block("THEN")
            else_block = self._create_basic_block("ELSE")
            merge_block = self._create_basic_block("MERGE")
            
            # Connect edges with conditions
            self._add_edge(current_block, then_block, condition)
            self._add_edge(current_block, else_block, {"type": "UnaryOperation", "operator": "!", "argument": condition})
            
            # Process then branch
            then_end = self._process_node(node.get("consequent"), then_block)
            self._add_edge(then_end, merge_block)
            
            # Process else branch
            else_end = self._process_node(node.get("alternate"), else_block)
            self._add_edge(else_end, merge_block)
            
            return merge_block
            
        elif node_type == "WhileLoop":
            # Create blocks for loop condition, body, and exit
            condition_block = self._create_basic_block("LOOP_CONDITION")
            body_block = self._create_basic_block("LOOP_BODY")
            exit_block = self._create_basic_block("LOOP_EXIT")
            
            # Connect current block to condition
            self._add_edge(current_block, condition_block)
            
            # Connect condition block to body and exit with appropriate conditions
            condition = node.get("condition")
            self._add_edge(condition_block, body_block, condition)
            self._add_edge(condition_block, exit_block, {"type": "UnaryOperation", "operator": "!", "argument": condition})
            
            # Process body and connect back to condition
            body_end = self._process_node(node.get("body"), body_block)
            self._add_edge(body_end, condition_block)
            
            return exit_block
            
        elif node_type == "BlockStatement":
            # Process each statement in the block
            for statement in node.get("body", []):
                current_block = self._process_node(statement, current_block)
            return current_block
            
        # Return current block for other node types
        return current_block
    
    # Remove graphviz related methods


class CFGView(QWidget):
    """
    Widget for visualizing Control Flow Graphs.
    """
    
    def __init__(self):
        """Initialize the CFG view."""
        super().__init__()
        
        # Set up data members
        self.current_cfg = None
        self.cfg_generator = CFGGenerator()
        
        # Create the layout
        self.init_ui()
        
        logger.info("CFG view initialized")
    
    def init_ui(self):
        """Initialize the UI components."""
        # Main layout
        layout = QVBoxLayout(self)
        
        # Display mode selection
        self.mode_layout = QVBoxLayout()
        mode_label = QLabel("Display Mode:")
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Graph Visualization")
        self.mode_combo.addItem("Text Representation")
        self.mode_combo.currentIndexChanged.connect(self.update_display)
        
        self.mode_layout.addWidget(mode_label)
        self.mode_layout.addWidget(self.mode_combo)
        layout.addLayout(self.mode_layout)
        
        # CFG display area
        self.cfg_display = QTextEdit()
        self.cfg_display.setFont(QFont("Consolas", 12))
        self.cfg_display.setLineWrapMode(QTextEdit.NoWrap)
        self.cfg_display.setReadOnly(True)
        layout.addWidget(self.cfg_display)
        
        # Status message
        self.status_label = QLabel()
        layout.addWidget(self.status_label)
    
    def display_cfg(self, figure):
        """
        Display a Control Flow Graph (CFG) matplotlib figure in the view.
        
        Args:
            figure: A matplotlib Figure object containing the CFG visualization
        """
        # Clear any existing widgets in the layout
        if self.layout() is not None:
            while self.layout().count():
                item = self.layout().takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
        else:
            # Create a layout if none exists
            from PyQt5.QtWidgets import QVBoxLayout
            self.setLayout(QVBoxLayout())
        
        # Import matplotlib's Qt backend
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
        from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar

        # Create a canvas to display the figure
        canvas = FigureCanvas(figure)
        
        # Create a navigation toolbar (optional - for zoom, pan, save functionality)
        toolbar = NavigationToolbar(canvas, self)
        
        # Add widgets to the layout
        self.layout().addWidget(toolbar)
        self.layout().addWidget(canvas)
        
        # Refresh the canvas
        canvas.draw()
        
        # Store references to prevent garbage collection
        self._canvas = canvas
        self._toolbar = toolbar
        self._figure = figure

    def update_display(self):
        """Update the CFG display based on the current mode."""
        if not self.current_cfg:
            self.cfg_display.clear()
            self.status_label.setText("No Control Flow Graph available.")
            return
        
        # Get the current display mode
        mode = self.mode_combo.currentText()
        
        # If current_cfg is a string, just display it
        if isinstance(self.current_cfg, str):
            self.cfg_display.setText(self.current_cfg)
            self.status_label.setText("Control Flow Graph text representation.")
            return
            
        # Convert the CFG to text representation
        try:
            if mode == "Text Representation":
                # Just display the CFG as text
                if isinstance(self.current_cfg, dict):
                    # Format the dictionary nicely
                    blocks_text = "\n".join([f"Block {b['id']} ({b['label']}): {b['statements']}" 
                                           for b in self.current_cfg.get('blocks', [])])
                    edges_text = "\n".join([f"Edge: {e['source']} -> {e['target']} {e['condition'] if e.get('condition') else ''}" 
                                          for e in self.current_cfg.get('edges', [])])
                    text_repr = f"Blocks:\n{blocks_text}\n\nEdges:\n{edges_text}"
                else:
                    # Just convert to string
                    text_repr = str(self.current_cfg)
                    
                self.cfg_display.setText(text_repr)
                self.status_label.setText("Control Flow Graph text representation.")
            else:  # Graph visualization
                # No graphviz - just show text
                if isinstance(self.current_cfg, dict):
                    blocks_text = "\n".join([f"Block {b['id']} ({b['label']}): {b['statements']}" 
                                           for b in self.current_cfg.get('blocks', [])])
                    edges_text = "\n".join([f"Edge: {e['source']} -> {e['target']} {e['condition'] if e.get('condition') else ''}" 
                                          for e in self.current_cfg.get('edges', [])])
                    text_repr = f"Blocks:\n{blocks_text}\n\nEdges:\n{edges_text}"
                else:
                    # Just convert to string
                    text_repr = str(self.current_cfg)
                    
                self.cfg_display.setText(text_repr)
                self.status_label.setText("Graphviz not available. Showing text representation.")
        except Exception as e:
            logger.error(f"Error displaying CFG: {e}")
            self.cfg_display.setText(f"Error displaying CFG: {str(e)}\n\nRaw data: {str(self.current_cfg)[:1000]}...")
            self.status_label.setText("Error displaying CFG.")
    
    def save_cfg_image(self, filename):
        """
        Save the current CFG visualization as an image.
        
        Args:
            filename (str): The name of the file to save to.
        """
        # Since we're not using graphviz, we can't save as an image
        return False


   
