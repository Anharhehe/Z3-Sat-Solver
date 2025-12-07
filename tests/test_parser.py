"""
Tests for the parser module components.
"""

import unittest
from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.parser.ast_nodes import (
    Program, Function, VarDecl, If, While, 
    Assignment, BinaryOp, UnaryOp, Variable, 
    IntLiteral, BoolLiteral, Return, ArrayAccess,
    ArrayAssignment, Assert, Assume
)


class TestLexer(unittest.TestCase):
    """Test cases for the lexer module."""
    
    def setUp(self):
        self.lexer = Lexer()
    
    def test_tokenize_simple_assignment(self):
        """Test tokenizing a simple assignment statement."""
        code = "x = 5;"
        tokens = self.lexer.tokenize(code)
        
        self.assertEqual(len(tokens), 4)  # IDENT, ASSIGN, INT_LIT, SEMICOLON
        self.assertEqual(tokens[0].type, "IDENT")
        self.assertEqual(tokens[0].value, "x")
        self.assertEqual(tokens[1].type, "ASSIGN")
        self.assertEqual(tokens[2].type, "INT_LIT")
        self.assertEqual(tokens[2].value, "5")
        self.assertEqual(tokens[3].type, "SEMICOLON")
    
    def test_tokenize_function_declaration(self):
        """Test tokenizing a function declaration."""
        code = """function max(int a, int b) returns int {
            if (a > b) {
                return a;
            } else {
                return b;
            }
        }"""
        
        tokens = self.lexer.tokenize(code)
        
        # Check basic structure
        self.assertGreater(len(tokens), 10)
        self.assertEqual(tokens[0].type, "FUNCTION")
        self.assertEqual(tokens[1].type, "IDENT")
        self.assertEqual(tokens[1].value, "max")
        self.assertEqual(tokens[2].type, "LPAREN")
    
    def test_tokenize_if_else(self):
        """Test tokenizing an if-else statement."""
        code = """if (x > 0) {
            y = x * 2;
        } else {
            y = -x;
        }"""
        
        tokens = self.lexer.tokenize(code)
        
        self.assertGreater(len(tokens), 15)
        self.assertEqual(tokens[0].type, "IF")
        self.assertEqual(tokens[1].type, "LPAREN")
        
        # Find ELSE token
        else_index = -1
        for i, token in enumerate(tokens):
            if token.type == "ELSE":
                else_index = i
                break
        
        self.assertGreater(else_index, 0)
    
    def test_tokenize_while_loop(self):
        """Test tokenizing a while loop."""
        code = """while (i < n) {
            sum = sum + i;
            i = i + 1;
        }"""
        
        tokens = self.lexer.tokenize(code)
        
        self.assertGreater(len(tokens), 10)
        self.assertEqual(tokens[0].type, "WHILE")
        self.assertEqual(tokens[1].type, "LPAREN")
    
    def test_tokenize_assert_assume(self):
        """Test tokenizing assert and assume statements."""
        code = """
        assume x > 0;
        y = x * 2;
        assert y > x;
        """
        
        tokens = self.lexer.tokenize(code)
        
        assume_index = -1
        assert_index = -1
        
        for i, token in enumerate(tokens):
            if token.type == "ASSUME":
                assume_index = i
            elif token.type == "ASSERT":
                assert_index = i
        
        self.assertGreater(assume_index, -1)
        self.assertGreater(assert_index, -1)
        self.assertGreater(assert_index, assume_index)
    
    def test_tokenize_array_operations(self):
        """Test tokenizing array operations."""
        code = """
        arr[i] = arr[j];
        temp = arr[i+1];
        """
        
        tokens = self.lexer.tokenize(code)
        
        # Find array access brackets
        lbracket_count = 0
        rbracket_count = 0
        
        for token in tokens:
            if token.type == "LBRACKET":
                lbracket_count += 1
            elif token.type == "RBRACKET":
                rbracket_count += 1
        
        self.assertEqual(lbracket_count, 3)
        self.assertEqual(rbracket_count, 3)


class TestParser(unittest.TestCase):
    """Test cases for the parser module."""
    
    def setUp(self):
        self.lexer = Lexer()
        self.parser = Parser()
    
    def test_parse_simple_assignment(self):
        """Test parsing a simple assignment statement."""
        code = "x = 5;"
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        self.assertIsInstance(ast, Program)
        self.assertEqual(len(ast.statements), 1)
        self.assertIsInstance(ast.statements[0], Assignment)
        self.assertEqual(ast.statements[0].target.name, "x")
        self.assertIsInstance(ast.statements[0].value, IntLiteral)
        self.assertEqual(ast.statements[0].value.value, 5)
    
    def test_parse_function_declaration(self):
        """Test parsing a function declaration."""
        code = """function max(int a, int b) returns int {
            if (a > b) {
                return a;
            } else {
                return b;
            }
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        self.assertIsInstance(ast, Program)
        self.assertEqual(len(ast.functions), 1)
        
        func = ast.functions[0]
        self.assertIsInstance(func, Function)
        self.assertEqual(func.name, "max")
        self.assertEqual(len(func.params), 2)
        self.assertEqual(func.return_type, "int")
        
        # Check body
        self.assertGreater(len(func.body), 0)
        self.assertIsInstance(func.body[0], If)
    
    def test_parse_if_else(self):
        """Test parsing an if-else statement."""
        code = """function test() returns void {
            if (x > 0) {
                y = x * 2;
            } else {
                y = -x;
            }
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        func = ast.functions[0]
        if_stmt = func.body[0]
        
        self.assertIsInstance(if_stmt, If)
        self.assertIsInstance(if_stmt.condition, BinaryOp)
        self.assertEqual(if_stmt.condition.operator, ">")
        
        # Check if branch
        self.assertGreater(len(if_stmt.if_branch), 0)
        self.assertIsInstance(if_stmt.if_branch[0], Assignment)
        
        # Check else branch
        self.assertIsNotNone(if_stmt.else_branch)
        self.assertGreater(len(if_stmt.else_branch), 0)
        self.assertIsInstance(if_stmt.else_branch[0], Assignment)
    
    def test_parse_while_loop(self):
        """Test parsing a while loop."""
        code = """function test() returns void {
            while (i < n) {
                sum = sum + i;
                i = i + 1;
            }
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        func = ast.functions[0]
        while_stmt = func.body[0]
        
        self.assertIsInstance(while_stmt, While)
        self.assertIsInstance(while_stmt.condition, BinaryOp)
        self.assertEqual(while_stmt.condition.operator, "<")
        
        # Check body
        self.assertEqual(len(while_stmt.body), 2)
        self.assertIsInstance(while_stmt.body[0], Assignment)
        self.assertIsInstance(while_stmt.body[1], Assignment)
    
    def test_parse_assert_assume(self):
        """Test parsing assert and assume statements."""
        code = """function test() returns void {
            assume x > 0;
            y = x * 2;
            assert y > x;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        func = ast.functions[0]
        
        # Check assume statement
        self.assertIsInstance(func.body[0], Assume)
        self.assertIsInstance(func.body[0].condition, BinaryOp)
        
        # Check assert statement
        self.assertIsInstance(func.body[2], Assert)
        self.assertIsInstance(func.body[2].condition, BinaryOp)
    
    def test_parse_array_operations(self):
        """Test parsing array operations."""
        code = """function test() returns void {
            arr[i] = arr[j];
            temp = arr[i+1];
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        
        func = ast.functions[0]
        
        # Check array assignment
        self.assertIsInstance(func.body[0], ArrayAssignment)
        self.assertEqual(func.body[0].array_name, "arr")
        self.assertIsInstance(func.body[0].index, Variable)
        self.assertIsInstance(func.body[0].value, ArrayAccess)
        
        # Check array access in assignment
        self.assertIsInstance(func.body[1], Assignment)
        self.assertIsInstance(func.body[1].value, ArrayAccess)
        self.assertEqual(func.body[1].value.array_name, "arr")
        self.assertIsInstance(func.body[1].value.index, BinaryOp)


if __name__ == "__main__":
    unittest.main()