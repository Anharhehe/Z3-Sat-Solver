"""
Control Flow Graph module.
Generates and visualizes control flow graphs for SSA form.
"""
from typing import List, Dict, Set, Optional
import networkx as nx
import matplotlib.pyplot as plt
from io import BytesIO
import base64

from src.ssa.ssa_converter import SSABasicBlock


class CFGGenerator:
    """Generates control flow graphs for SSA form."""
    
    def __init__(self, blocks: List[SSABasicBlock]):
        self.blocks = blocks
        self.graph = self._build_graph()
    
    def _build_graph(self) -> nx.DiGraph:
        """
        Build a NetworkX directed graph from the SSA blocks.
        
        Returns:
            A NetworkX directed graph
        """
        graph = nx.DiGraph()
        
        # Add nodes
        for block in self.blocks:
            # Create a label with the block label and statements
            label = f"Block {block.label}\n"
            
            if block.phi_functions:
                label += "Phi:\n"
                for phi in block.phi_functions:
                    label += f"  {phi}\n"
            
            if block.statements:
                label += "Stmts:\n"
                for stmt in block.statements:
                    label += f"  {stmt}\n"
            
            graph.add_node(block.label, label=label)
        
        # Add edges
        for block in self.blocks:
            for succ in block.successors:
                graph.add_edge(block.label, succ.label)
        
        return graph
    
    def draw(self, title: str = "Control Flow Graph", save_path: Optional[str] = None, display: bool = True):
        """
        Draw the control flow graph and optionally save it to a file or display it.
        
        Args:
            title: The title for the graph
            save_path: Optional path to save the image
            display: Whether to display the graph (default: True)
            
        Returns:
            The matplotlib figure object
        """
        plt.figure(figsize=(12, 8))
        plt.title(title)
        
        # Define node positions using spring layout
        pos = nx.spring_layout(self.graph, seed=42)
        
        # Draw nodes with basic labels (just the block ID)
        nx.draw(
            self.graph,
            pos,
            with_labels=True,
            node_color="lightblue",
            node_size=3000,
            arrows=True,
            arrowsize=20,
            labels={node: node for node in self.graph.nodes()}
        )
        
        # Add detailed node labels as text annotations
        labels = nx.get_node_attributes(self.graph, 'label')
        for node, label in labels.items():
            # Position the text slightly below the node
            x, y = pos[node]
            lines = label.count('\n')
            plt.annotate(
                label,
                xy=(x, y),
                xytext=(x, y - 0.1 - lines * 0.01),  # Offset based on number of lines
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.8),
                ha='center',
                va='top'
            )
        
        # Save the figure if a path is provided
        if save_path:
            plt.savefig(save_path, dpi=100, bbox_inches='tight')
        
        # Display the figure if requested
        if display:
            plt.show()
        else:
            plt.close()
        
        return plt.gcf()
    
    def draw_to_base64(self, title: str = "Control Flow Graph") -> str:
        """
        Draw the control flow graph and return as a base64-encoded PNG image.
        
        Args:
            title: The title for the graph
            
        Returns:
            A base64-encoded PNG image
        """
        plt.figure(figsize=(12, 8))
        plt.title(title)
        
        # Define node positions using spring layout
        pos = nx.spring_layout(self.graph, seed=42)
        
        # Draw nodes with basic labels
        nx.draw(
            self.graph,
            pos,
            with_labels=True,
            node_color="lightblue",
            node_size=3000,
            arrows=True,
            arrowsize=20,
            labels={node: node for node in self.graph.nodes()}
        )
        
        # Add detailed node labels as text annotations
        labels = nx.get_node_attributes(self.graph, 'label')
        for node, label in labels.items():
            # Position the text slightly below the node
            x, y = pos[node]
            lines = label.count('\n')
            plt.annotate(
                label,
                xy=(x, y),
                xytext=(x, y - 0.1 - lines * 0.01),  # Offset based on number of lines
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.8),
                ha='center',
                va='top'
            )
        
        # Save to a BytesIO object
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        plt.close()
        
        # Convert to base64
        buffer.seek(0)
        img_str = base64.b64encode(buffer.read()).decode('utf-8')
        return img_str
    
    def get_dot(self) -> str:
        """
        Return the graph in DOT format.
        
        Returns:
            The graph in DOT format
        """
        dot_graph = ['digraph CFG {']
        dot_graph.append('  node [shape=box, style=filled, fillcolor=lightblue];')
        
        # Add nodes
        for block in self.blocks:
            # Escape newlines in the label
            label = f"Block {block.label}\\n"
            
            if block.phi_functions:
                label += "Phi:\\n"
                for phi in block.phi_functions:
                    phi_str = str(phi).replace("{", "{{").replace("}", "}}").replace('"', '\\"')
                    label += f"  {phi_str}\\n"

            if block.statements:
                label += "Stmts:\\n"
                for stmt in block.statements:
                    stmt_str = str(stmt).replace("{", "{{").replace("}", "}}").replace('"', '\\"')
                    label += f"  {stmt_str}\\n"

            dot_graph.append(f'  "{block.label}" [label="{label}"];')
        
        # Add edges
        for block in self.blocks:
            for succ in block.successors:
                dot_graph.append(f'  "{block.label}" -> "{succ.label}";')
        
        dot_graph.append('}')
        return '\n'.join(dot_graph)