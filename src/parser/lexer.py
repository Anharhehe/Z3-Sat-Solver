"""
Lexer for the mini-language.
"""
import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Token:
    """Represents a token in the input program."""
    type: str
    value: str
    line: int
    column: int
    
    def __str__(self):
        return f"{self.type}({self.value})"


class Lexer:
    """Tokenizes input programs according to the mini-language grammar."""
    
    # Token definitions
    TOKEN_SPECS = [
        ('WHITESPACE', r'[ \t]+'),
        ('NEWLINE', r'\n'),
        ('COMMENT', r'//.*'),
        ('NUMBER', r'\d+'),
        ('IDENTIFIER', r'[a-zA-Z_][a-zA-Z0-9_]*'),
        ('ASSIGN', r':='),
        ('SEMICOLON', r';'),
        ('LPAREN', r'\('),
        ('RPAREN', r'\)'),
        ('LBRACE', r'{'),
        ('RBRACE', r'}'),
        ('LBRACKET', r'\['),
        ('RBRACKET', r'\]'),
        ('COLON', r':'),
        ('COMMA', r','),
        ('LT', r'<'),
        ('GT', r'>'),
        ('LEQ', r'<='),
        ('GEQ', r'>='),
        ('EQ', r'=='),
        ('NEQ', r'!='),
        ('PLUS', r'\+'),
        ('MINUS', r'-'),
        ('MULTIPLY', r'\*'),
        ('DIVIDE', r'/'),
        ('AND', r'&&'),
        ('OR', r'\|\|'),
        ('NOT', r'!')
    ]
    
    # Keywords
    KEYWORDS = {
        'if': 'IF',
        'else': 'ELSE',
        'while': 'WHILE',
        'for': 'FOR',
        'assert': 'ASSERT',
        'true': 'TRUE',
        'false': 'FALSE',
        'in': 'IN',
        'range': 'RANGE'
    }
    
    def __init__(self):
        self.tokens = []
        self.source = ""
        self.pos = 0
        self.line = 1
        self.column = 1
        
        # Compile regex patterns
        self.patterns = [(name, re.compile(pattern)) for name, pattern in self.TOKEN_SPECS]
    
    def tokenize(self, source: str) -> List[Token]:
        """
        Tokenize the input source code.
        
        Args:
            source: The source code to tokenize
            
        Returns:
            A list of tokens
        """
        self.source = source
        self.tokens = []
        self.pos = 0
        self.line = 1
        self.column = 1
        
        while self.pos < len(self.source):
            match = None
            
            # Try to match a token
            for name, pattern in self.patterns:
                match = pattern.match(self.source, self.pos)
                if match:
                    value = match.group(0)
                    
                    # Skip whitespace and comments
                    if name in ('WHITESPACE', 'COMMENT'):
                        pass
                    elif name == 'NEWLINE':
                        self.line += 1
                        self.column = 1
                    elif name == 'IDENTIFIER':
                        # Check if it's a keyword
                        if value in self.KEYWORDS:
                            name = self.KEYWORDS[value]
                        self.tokens.append(Token(name, value, self.line, self.column))
                    else:
                        self.tokens.append(Token(name, value, self.line, self.column))
                    
                    # Update position
                    self.pos = match.end()
                    if name != 'NEWLINE':
                        self.column += len(value)
                    break
            
            if not match:
                # No token matched, report an error
                raise ValueError(f"Invalid character at line {self.line}, column {self.column}: '{self.source[self.pos]}'")
        
        # Add an EOF token
        self.tokens.append(Token('EOF', '', self.line, self.column))
        return self.tokens