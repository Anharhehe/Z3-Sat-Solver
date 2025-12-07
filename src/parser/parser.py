"""
Parser for the mini-language.
"""
from typing import List, Optional

from src.parser.lexer import Token, Lexer
from src.parser.ast_nodes import (
    Program, Statement, Assignment, IfStatement, WhileLoop, ForLoop,
    AssertStatement, Expression, BinaryOp, UnaryOp, Variable, ArrayAccess,
    Number, Boolean
)


class Parser:
    """Parser for the mini-language."""
    
    def __init__(self):
        self.tokens: List[Token] = []
        self.current_index = 0
    
    def parse(self, source: str) -> Program:
        """
        Parse a source code string into an AST.
        
        Args:
            source: The source code to parse
            
        Returns:
            The root node of the AST
        """
        lexer = Lexer()
        self.tokens = lexer.tokenize(source)
        self.current_index = 0
        
        statements = []
        while not self.match('EOF'):
            statements.append(self.parse_statement())
        
        return Program(statements)
    
    def current_token(self) -> Token:
        """Get the current token."""
        return self.tokens[self.current_index]
    
    def peek(self, offset: int = 1) -> Token:
        """Look ahead to a future token."""
        index = self.current_index + offset
        if index >= len(self.tokens):
            return self.tokens[-1]  # Return EOF token
        return self.tokens[index]
    
    def advance(self) -> Token:
        """Consume the current token and return it."""
        token = self.current_token()
        self.current_index += 1
        return token
    
    def match(self, *types) -> bool:
        """Check if the current token matches any of the given types."""
        return self.current_token().type in types
    
    def consume(self, type_: str, error_message: str) -> Token:
        """
        Consume a token of the expected type or raise an error.
        
        Args:
            type_: The expected token type
            error_message: The error message if the token doesn't match
            
        Returns:
            The consumed token
        """
        if self.match(type_):
            return self.advance()
        
        token = self.current_token()
        raise SyntaxError(f"Line {token.line}, Column {token.column}: {error_message}")
    
    def parse_statement(self) -> Statement:
        """Parse a statement."""
        if self.match('IF'):
            return self.parse_if_statement()
        elif self.match('WHILE'):
            return self.parse_while_loop()
        elif self.match('FOR'):
            return self.parse_for_loop()
        elif self.match('ASSERT'):
            return self.parse_assert_statement()
        elif self.match('IDENTIFIER'):
            # Either assignment or function call
            if self.peek().type in ('ASSIGN', 'LBRACKET'):
                return self.parse_assignment()
            else:
                raise SyntaxError(f"Unexpected token: {self.current_token().value}")
        else:
            raise SyntaxError(f"Unexpected token: {self.current_token().value}")
    
    def parse_assignment(self) -> Assignment:
        """Parse an assignment statement: x := expr;"""
        target_token = self.advance()  # Consume identifier
        
        # Check if it's an array access
        if self.match('LBRACKET'):
            self.advance()  # Consume '['
            index = self.parse_expression()
            self.consume('RBRACKET', "Expected ']'")
            target = ArrayAccess(target_token.value, index)
        else:
            target = Variable(target_token.value)
        
        self.consume('ASSIGN', "Expected ':='")
        value = self.parse_expression()
        self.consume('SEMICOLON', "Expected ';'")
        
        return Assignment(target, value)
    
    def parse_if_statement(self) -> IfStatement:
        """Parse an if statement: if (condition) { then_branch } else { else_branch }"""
        self.advance()  # Consume 'if'
        self.consume('LPAREN', "Expected '('")
        condition = self.parse_expression()
        self.consume('RPAREN', "Expected ')'")
        self.consume('LBRACE', "Expected '{'")
        
        then_branch = []
        while not self.match('RBRACE', 'EOF'):
            then_branch.append(self.parse_statement())
        
        self.consume('RBRACE', "Expected '}'")
        
        else_branch = []
        if self.match('ELSE'):
            self.advance()  # Consume 'else'
            self.consume('LBRACE', "Expected '{'")
            
            while not self.match('RBRACE', 'EOF'):
                else_branch.append(self.parse_statement())
            
            self.consume('RBRACE', "Expected '}'")
        
        return IfStatement(condition, then_branch, else_branch)
    
    def parse_while_loop(self) -> WhileLoop:
        """Parse a while loop: while (condition) { body }"""
        self.advance()  # Consume 'while'
        self.consume('LPAREN', "Expected '('")
        condition = self.parse_expression()
        self.consume('RPAREN', "Expected ')'")
        self.consume('LBRACE', "Expected '{'")
        
        body = []
        while not self.match('RBRACE', 'EOF'):
            body.append(self.parse_statement())
        
        self.consume('RBRACE', "Expected '}'")
        
        return WhileLoop(condition, body)
    
    def parse_for_loop(self) -> ForLoop:
        """Parse a for loop: for (init; condition; update) { body }"""
        self.advance()  # Consume 'for'
        self.consume('LPAREN', "Expected '('")
        
        init = self.parse_statement()
        # No semicolon for the condition part as it's part of the expression
        condition = self.parse_expression()
        self.consume('SEMICOLON', "Expected ';'")
        update = self.parse_statement()
        
        self.consume('RPAREN', "Expected ')'")
        self.consume('LBRACE', "Expected '{'")
        
        body = []
        while not self.match('RBRACE', 'EOF'):
            body.append(self.parse_statement())
        
        self.consume('RBRACE', "Expected '}'")
        
        return ForLoop(init, condition, update, body)
    
    def parse_assert_statement(self) -> AssertStatement:
        """Parse an assert statement: assert(condition);"""
        self.advance()  # Consume 'assert'
        self.consume('LPAREN', "Expected '('")
        condition = self.parse_expression()
        self.consume('RPAREN', "Expected ')'")
        self.consume('SEMICOLON', "Expected ';'")
        
        return AssertStatement(condition)
    
    def parse_expression(self) -> Expression:
        """Parse an expression."""
        return self.parse_logic_or()
    
    def parse_logic_or(self) -> Expression:
        """Parse logical OR expressions."""
        expr = self.parse_logic_and()
        
        while self.match('OR'):
            operator = self.advance().value
            right = self.parse_logic_and()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_logic_and(self) -> Expression:
        """Parse logical AND expressions."""
        expr = self.parse_equality()
        
        while self.match('AND'):
            operator = self.advance().value
            right = self.parse_equality()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_equality(self) -> Expression:
        """Parse equality expressions."""
        expr = self.parse_comparison()
        
        while self.match('EQ', 'NEQ'):
            operator = self.advance().value
            right = self.parse_comparison()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_comparison(self) -> Expression:
        """Parse comparison expressions."""
        expr = self.parse_term()
        
        while self.match('LT', 'GT', 'LEQ', 'GEQ'):
            operator = self.advance().value
            right = self.parse_term()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_term(self) -> Expression:
        """Parse addition and subtraction."""
        expr = self.parse_factor()
        
        while self.match('PLUS', 'MINUS'):
            operator = self.advance().value
            right = self.parse_factor()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_factor(self) -> Expression:
        """Parse multiplication and division."""
        expr = self.parse_unary()
        
        while self.match('MULTIPLY', 'DIVIDE'):
            operator = self.advance().value
            right = self.parse_unary()
            expr = BinaryOp(expr, operator, right)
        
        return expr
    
    def parse_unary(self) -> Expression:
        """Parse unary expressions."""
        if self.match('MINUS', 'NOT'):
            operator = self.advance().value
            right = self.parse_unary()
            return UnaryOp(operator, right)
        
        return self.parse_primary()
    
    def parse_primary(self) -> Expression:
        """Parse primary expressions."""
        if self.match('NUMBER'):
            token = self.advance()
            return Number(int(token.value))
        elif self.match('TRUE'):
            self.advance()
            return Boolean(True)
        elif self.match('FALSE'):
            self.advance()
            return Boolean(False)
        elif self.match('IDENTIFIER'):
            token = self.advance()
            
            # Check if it's an array access
            if self.match('LBRACKET'):
                self.advance()  # Consume '['
                index = self.parse_expression()
                self.consume('RBRACKET', "Expected ']'")
                return ArrayAccess(token.value, index)
            
            return Variable(token.value)
        elif self.match('LPAREN'):
            self.advance()  # Consume '('
            expr = self.parse_expression()
            self.consume('RPAREN', "Expected ')'")
            return expr
        else:
            raise SyntaxError(f"Unexpected token: {self.current_token().value}")