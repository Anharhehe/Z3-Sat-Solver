"""
Abstract Syntax Tree nodes for representing programs.
"""
from dataclasses import dataclass
from typing import List, Optional, Union, Dict


class ASTNode:
    """Base class for all AST nodes."""
    pass


@dataclass
class Program(ASTNode):
    """Root node representing a complete program."""
    statements: List['Statement']
    
    def __str__(self):
        return '\n'.join(str(stmt) for stmt in self.statements)


class Statement(ASTNode):
    """Base class for all statement nodes."""
    pass


@dataclass
class Assignment(Statement):
    """Assignment statement: x := expr;"""
    target: Union['Variable', 'ArrayAccess']
    value: 'Expression'
    
    def __str__(self):
        return f"{self.target} := {self.value};"


@dataclass
class IfStatement(Statement):
    """If-else statement: if (condition) { then_branch } else { else_branch }"""
    condition: 'Expression'
    then_branch: List[Statement]
    else_branch: List[Statement]
    
    def __str__(self):
        then_str = '\n  '.join(str(stmt) for stmt in self.then_branch)
        if self.else_branch:
            else_str = '\n  '.join(str(stmt) for stmt in self.else_branch)
            return f"if ({self.condition}) {{\n  {then_str}\n}} else {{\n  {else_str}\n}}"
        else:
            return f"if ({self.condition}) {{\n  {then_str}\n}}"


@dataclass
class WhileLoop(Statement):
    """While loop: while (condition) { body }"""
    condition: 'Expression'
    body: List[Statement]
    
    def __str__(self):
        body_str = '\n  '.join(str(stmt) for stmt in self.body)
        return f"while ({self.condition}) {{\n  {body_str}\n}}"


@dataclass
class ForLoop(Statement):
    """For loop: for (init; condition; update) { body }"""
    init: Statement
    condition: 'Expression'
    update: Statement
    body: List[Statement]
    
    def __str__(self):
        body_str = '\n  '.join(str(stmt) for stmt in self.body)
        return f"for ({self.init} {self.condition}; {self.update}) {{\n  {body_str}\n}}"


@dataclass
class AssertStatement(Statement):
    """Assert statement: assert(condition);"""
    condition: 'Expression'
    
    def __str__(self):
        return f"assert({self.condition});"


class Expression(ASTNode):
    """Base class for all expression nodes."""
    pass


@dataclass
class BinaryOp(Expression):
    """Binary operation: left op right"""
    left: Expression
    operator: str
    right: Expression
    
    def __str__(self):
        return f"({self.left} {self.operator} {self.right})"


@dataclass
class UnaryOp(Expression):
    """Unary operation: op expr"""
    operator: str
    expr: Expression
    
    def __str__(self):
        return f"{self.operator}{self.expr}"


@dataclass
class Variable(Expression):
    """Variable reference: x"""
    name: str
    
    def __str__(self):
        return self.name


@dataclass
class ArrayAccess(Expression):
    """Array access: arr[index]"""
    array: str
    index: Expression
    
    def __str__(self):
        return f"{self.array}[{self.index}]"


@dataclass
class Number(Expression):
    """Numeric literal: 123"""
    value: int
    
    def __str__(self):
        return str(self.value)


@dataclass
class Boolean(Expression):
    """Boolean literal: true or false"""
    value: bool
    
    def __str__(self):
        return str(self.value).lower()