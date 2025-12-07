"""
SSA Optimizations module.
Implements various optimizations on SSA form.
"""
from typing import Dict, List, Set, Tuple, Optional, Any
import copy

from src.parser.ast_nodes import (
    Assignment, BinaryOp, UnaryOp, Variable, ArrayAccess, Number, Boolean
)
from src.ssa.ssa_converter import SSABasicBlock, SSAVariable, PhiFunction


class SSAOptimizer:
    """Implements optimizations on SSA form."""
    
    def __init__(self, blocks: List[SSABasicBlock]):
        self.blocks = blocks
        self.constants: Dict[str, Any] = {}  # Maps variable names to constant values
        self.expressions: Dict[str, Variable] = {}  # Maps expression string to variable
    
    def optimize(self) -> List[SSABasicBlock]:
        """
        Apply all optimizations to the SSA blocks.
        
        Returns:
            The optimized SSA blocks
        """
        # Make a deep copy to avoid modifying the original
        optimized_blocks = copy.deepcopy(self.blocks)
        
        # Apply optimizations
        optimized_blocks = self.constant_propagation(optimized_blocks)
        optimized_blocks = self.common_subexpression_elimination(optimized_blocks)
        optimized_blocks = self.dead_code_elimination(optimized_blocks)
        
        return optimized_blocks
    
    def constant_propagation(self, blocks: List[SSABasicBlock]) -> List[SSABasicBlock]:
        """
        Perform constant propagation optimization.
        
        Args:
            blocks: The SSA blocks to optimize
            
        Returns:
            The optimized SSA blocks
        """
        # First pass: identify constants
        constants = {}
        
        # Identify constants in assignments
        for block in blocks:
            for i, stmt in enumerate(block.statements):
                if isinstance(stmt, Assignment) and isinstance(stmt.target, Variable):
                    if isinstance(stmt.value, Number):
                        constants[stmt.target.name] = stmt.value.value
                    elif isinstance(stmt.value, Boolean):
                        constants[stmt.target.name] = stmt.value.value
                    elif isinstance(stmt.value, Variable) and stmt.value.name in constants:
                        constants[stmt.target.name] = constants[stmt.value.name]
        
        # Second pass: propagate constants
        for block in blocks:
            # Propagate in phi functions
            for phi in block.phi_functions:
                # If all sources have the same constant value, replace phi with constant
                values = []
                is_constant = True
                
                for src in phi.sources:
                    if src.name in constants:
                        values.append(constants[src.name])
                    else:
                        is_constant = False
                        break
                
                if is_constant and len(set(values)) == 1:
                    # All sources have the same constant value
                    constants[phi.target.name] = values[0]
            
            # Propagate in statements
            for i, stmt in enumerate(block.statements):
                if isinstance(stmt, Assignment):
                    # Replace variables with constants in the right-hand side
                    stmt.value = self._replace_constants(stmt.value, constants)
                    
                    # If the result is a constant, record it
                    if isinstance(stmt.value, Number):
                        if isinstance(stmt.target, Variable):
                            constants[stmt.target.name] = stmt.value.value
                    elif isinstance(stmt.value, Boolean):
                        if isinstance(stmt.target, Variable):
                            constants[stmt.target.name] = stmt.value.value
        
        return blocks
    
    def _replace_constants(self, expr, constants):
        """Replace variables with their constant values in an expression."""
        if isinstance(expr, Variable) and expr.name in constants:
            if isinstance(constants[expr.name], bool):
                return Boolean(constants[expr.name])
            else:
                return Number(constants[expr.name])
        elif isinstance(expr, BinaryOp):
            expr.left = self._replace_constants(expr.left, constants)
            expr.right = self._replace_constants(expr.right, constants)
            
            # Evaluate constant expressions
            if isinstance(expr.left, Number) and isinstance(expr.right, Number):
                if expr.operator == '+':
                    return Number(expr.left.value + expr.right.value)
                elif expr.operator == '-':
                    return Number(expr.left.value - expr.right.value)
                elif expr.operator == '*':
                    return Number(expr.left.value * expr.right.value)
                elif expr.operator == '/':
                    if expr.right.value != 0:  # Avoid division by zero
                        return Number(expr.left.value // expr.right.value)
            
            # Evaluate constant boolean expressions
            if isinstance(expr.left, (Number, Boolean)) and isinstance(expr.right, (Number, Boolean)):
                left_val = expr.left.value
                right_val = expr.right.value
                
                if expr.operator == '==':
                    return Boolean(left_val == right_val)
                elif expr.operator == '!=':
                    return Boolean(left_val != right_val)
                elif expr.operator == '<':
                    return Boolean(left_val < right_val)
                elif expr.operator == '<=':
                    return Boolean(left_val <= right_val)
                elif expr.operator == '>':
                    return Boolean(left_val > right_val)
                elif expr.operator == '>=':
                    return Boolean(left_val >= right_val)
                elif expr.operator == '&&':
                    return Boolean(left_val and right_val)
                elif expr.operator == '||':
                    return Boolean(left_val or right_val)
        
        elif isinstance(expr, UnaryOp):
            expr.expr = self._replace_constants(expr.expr, constants)
            
            # Evaluate constant unary expressions
            if isinstance(expr.expr, Number):
                if expr.operator == '-':
                    return Number(-expr.expr.value)
            elif isinstance(expr.expr, Boolean):
                if expr.operator == '!':
                    return Boolean(not expr.expr.value)
        
        return expr
    
    def common_subexpression_elimination(self, blocks: List[SSABasicBlock]) -> List[SSABasicBlock]:
        """
        Perform common subexpression elimination.
        
        Args:
            blocks: The SSA blocks to optimize
            
        Returns:
            The optimized SSA blocks
        """
        # Map of expression string representations to variables that hold their value
        expressions = {}
        
        for block in blocks:
            for i, stmt in enumerate(block.statements):
                if isinstance(stmt, Assignment):
                    # Check if the right-hand side is a common subexpression
                    expr_str = self._expression_to_string(stmt.value)
                    
                    if expr_str in expressions:
                        # Replace with the existing variable
                        block.statements[i] = Assignment(
                            stmt.target,
                            Variable(expressions[expr_str])
                        )
                    else:
                        # Record this expression
                        if isinstance(stmt.target, Variable):
                            expressions[expr_str] = stmt.target.name
        
        return blocks
    
    def _expression_to_string(self, expr) -> str:
        """Convert an expression to a string representation for comparison."""
        if isinstance(expr, Variable):
            return expr.name
        elif isinstance(expr, Number):
            return f"#{expr.value}"
        elif isinstance(expr, Boolean):
            return f"#{str(expr.value).lower()}"
        elif isinstance(expr, BinaryOp):
            left = self._expression_to_string(expr.left)
            right = self._expression_to_string(expr.right)
            return f"({left} {expr.operator} {right})"
        elif isinstance(expr, UnaryOp):
            operand = self._expression_to_string(expr.expr)
            return f"{expr.operator}({operand})"
        elif isinstance(expr, ArrayAccess):
            index = self._expression_to_string(expr.index)
            return f"{expr.array}[{index}]"
        else:
            return str(expr)
    
    def dead_code_elimination(self, blocks: List[SSABasicBlock]) -> List[SSABasicBlock]:
        """
        Perform dead code elimination.
        
        Args:
            blocks: The SSA blocks to optimize
            
        Returns:
            The optimized SSA blocks
        """
        # First, find all variables that are used
        used_vars = set()
        
        # Find variables used in assertions (these are always live)
        for block in blocks:
            for stmt in block.statements:
                if hasattr(stmt, 'condition'):  # AssertStatement
                    self._find_used_vars(stmt.condition, used_vars)
        
        # Work backwards from used variables to find all live variables
        changed = True
        while changed:
            changed = False
            
            for block in blocks:
                # Check phi functions
                for phi in block.phi_functions:
                    if phi.target.name in used_vars:
                        for src in phi.sources:
                            if src.name not in used_vars:
                                used_vars.add(src.name)
                                changed = True
                
                # Check statements in reverse order
                for stmt in reversed(block.statements):
                    if isinstance(stmt, Assignment):
                        if isinstance(stmt.target, Variable) and stmt.target.name in used_vars:
                            # This assignment defines a used variable
                            # Mark all variables used in the right-hand side as used
                            self._find_used_vars(stmt.value, used_vars)
        
        # Remove assignments to unused variables
        for block in blocks:
            # Filter phi functions
            block.phi_functions = [
                phi for phi in block.phi_functions
                if phi.target.name in used_vars
            ]
            
            # Filter statements
            block.statements = [
                stmt for stmt in block.statements
                if not isinstance(stmt, Assignment) or
                not isinstance(stmt.target, Variable) or
                stmt.target.name in used_vars
            ]
        
        return blocks
    
    def _find_used_vars(self, expr, used_vars):
        """Recursively find all variables used in an expression."""
        if isinstance(expr, Variable):
            used_vars.add(expr.name)
        elif isinstance(expr, BinaryOp):
            self._find_used_vars(expr.left, used_vars)
            self._find_used_vars(expr.right, used_vars)
        elif isinstance(expr, UnaryOp):
            self._find_used_vars(expr.expr, used_vars)
        elif isinstance(expr, ArrayAccess):
            used_vars.add(expr.array)
            self._find_used_vars(expr.index, used_vars)