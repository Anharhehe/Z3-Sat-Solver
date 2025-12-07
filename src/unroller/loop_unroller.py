"""
Loop Unroller module.
Unrolls loops in the AST to a specified depth.
"""
from typing import List, Dict, Any, Optional
import copy

from src.parser.ast_nodes import (
    Program, Statement, Assignment, IfStatement, WhileLoop, ForLoop,
    AssertStatement, Expression, BinaryOp, UnaryOp, Variable, ArrayAccess,
    Number, Boolean
)


class LoopUnroller:
    """Unrolls loops in the AST to a specified depth."""
    
    def __init__(self, max_depth: int = 5):
        """
        Initialize the loop unroller.
        
        Args:
            max_depth: Maximum number of iterations to unroll
        """
        self.max_depth = max_depth
    
    def unroll(self, program: Program, *args) -> Program:
        """
        Unroll all loops in the program.
        
        Args:
            program: The program to unroll
            
        Returns:
            The unrolled program
        """
        unrolled_statements = []
        
        for stmt in program.statements:
            unrolled_statements.extend(self.unroll_statement(stmt))
        
        return Program(unrolled_statements)
    
    def unroll_statement(self, stmt: Statement) -> List[Statement]:
        """
        Unroll a single statement, handling loops.
        
        Args:
            stmt: The statement to unroll
            
        Returns:
            A list of unrolled statements
        """
        if isinstance(stmt, WhileLoop):
            return self.unroll_while_loop(stmt)
        elif isinstance(stmt, ForLoop):
            return self.unroll_for_loop(stmt)
        elif isinstance(stmt, IfStatement):
            return [self.unroll_if_statement(stmt)]
        else:
            return [copy.deepcopy(stmt)]
    
    def unroll_while_loop(self, loop: WhileLoop) -> List[Statement]:
        """
        Unroll a while loop to the specified depth.
        
        Args:
            loop: The while loop to unroll
            
        Returns:
            A list of unrolled statements
        """
        result = []
        
        # Create depth copies of the loop body with a guard
        for i in range(self.max_depth):
            # Add a guard: if (condition) { body }
            guard = IfStatement(
                copy.deepcopy(loop.condition),
                self.unroll_statements(loop.body),
                []  # No else branch
            )
            result.append(guard)
        
        return result
    
    def unroll_for_loop(self, loop: ForLoop) -> List[Statement]:
        """
        Unroll a for loop to the specified depth.
        
        Args:
            loop: The for loop to unroll
            
        Returns:
            A list of unrolled statements
        """
        result = []
        
        # Add initialization
        result.append(copy.deepcopy(loop.init))
        
        # Create depth copies of the loop body with a guard
        for i in range(self.max_depth):
            # Add a guard: if (condition) { body; update; }
            body = self.unroll_statements(loop.body)
            body.append(copy.deepcopy(loop.update))
            
            guard = IfStatement(
                copy.deepcopy(loop.condition),
                body,
                []  # No else branch
            )
            result.append(guard)
        
        return result
    
    def unroll_if_statement(self, stmt: IfStatement) -> IfStatement:
        """
        Recursively unroll an if statement.
        
        Args:
            stmt: The if statement to unroll
            
        Returns:
            The unrolled if statement
        """
        then_branch = self.unroll_statements(stmt.then_branch)
        else_branch = self.unroll_statements(stmt.else_branch)
        
        return IfStatement(copy.deepcopy(stmt.condition), then_branch, else_branch)
    
    def unroll_statements(self, statements: List[Statement]) -> List[Statement]:
        """
        Unroll a list of statements.
        
        Args:
            statements: The statements to unroll
            
        Returns:
            The unrolled statements
        """
        result = []
        
        for stmt in statements:
            result.extend(self.unroll_statement(stmt))
        
        return result