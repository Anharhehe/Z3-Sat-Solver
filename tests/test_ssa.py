"""
Tests for the SSA module components.
"""

import unittest
from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.ssa.ssa_converter import SSAConverter
from src.ssa.cfg import CFGGenerator


class TestCFG(unittest.TestCase):
    """Test cases for the Control Flow Graph generation."""
    
    def setUp(self):
        self.lexer = Lexer()
        self.parser = Parser()
        self.cfg_generator = CFGGenerator()
    
    def test_simple_cfg(self):
        """Test generating a CFG for a simple linear program."""
        code = """function test() returns void {
            x = 5;
            y = x + 10;
            z = x * y;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Should have a single basic block
        self.assertEqual(len(cfg.blocks), 1)
        self.assertEqual(len(cfg.blocks[0].statements), 3)
        
        # Check entry and exit
        self.assertEqual(cfg.entry_block, 0)
        self.assertEqual(cfg.exit_blocks, [0])
    
    def test_if_else_cfg(self):
        """Test generating a CFG for a program with if-else."""
        code = """function test(int x) returns int {
            int result;
            if (x > 0) {
                result = x * 2;
            } else {
                result = -x;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Should have 4 blocks: entry, if, else, exit
        self.assertEqual(len(cfg.blocks), 4)
        
        # Check successors of entry block (should branch to if and else blocks)
        entry_block = cfg.blocks[cfg.entry_block]
        self.assertEqual(len(entry_block.successors), 2)
        
        # Both if and else blocks should converge to the exit block
        if_block_id = entry_block.successors[0]
        else_block_id = entry_block.successors[1]
        
        if_block = cfg.blocks[if_block_id]
        else_block = cfg.blocks[else_block_id]
        
        # Both branches should lead to the same exit block
        self.assertEqual(len(if_block.successors), 1)
        self.assertEqual(len(else_block.successors), 1)
        self.assertEqual(if_block.successors[0], else_block.successors[0])
    
    def test_while_loop_cfg(self):
        """Test generating a CFG for a program with a while loop."""
        code = """function sum(int n) returns int {
            int result = 0;
            int i = 1;
            while (i <= n) {
                result = result + i;
                i = i + 1;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Should have 4 blocks: entry, loop condition, loop body, exit
        self.assertEqual(len(cfg.blocks), 4)
        
        # Find the loop condition block (should have 2 successors)
        loop_cond_block = None
        for block_id, block in cfg.blocks.items():
            if len(block.successors) == 2:
                loop_cond_block = block
                loop_cond_id = block_id
                break
        
        self.assertIsNotNone(loop_cond_block)
        
        # Loop body should have loop condition as a successor (back edge)
        loop_body_id = loop_cond_block.successors[0]
        loop_body = cfg.blocks[loop_body_id]
        self.assertIn(loop_cond_id, loop_body.successors)


class TestSSAConverter(unittest.TestCase):
    """Test cases for the SSA conversion."""
    
    def setUp(self):
        self.lexer = Lexer()
        self.parser = Parser()
        self.cfg_generator = CFGGenerator()
        self.ssa_converter = SSAConverter()
    
    def test_simple_ssa_conversion(self):
        """Test SSA conversion for a simple program."""
        code = """function test() returns void {
            x = 5;
            y = x + 10;
            x = x * 2;
            z = x + y;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        
        # Check if variable versions are created
        block = ssa_result.blocks[0]
        
        # Find variable x_1 (first assignment)
        found_x1 = False
        # Find variable x_2 (second assignment)
        found_x2 = False
        # Find variable y_1
        found_y1 = False
        # Find variable z_1
        found_z1 = False
        
        for stmt in block.statements:
            if hasattr(stmt, 'target') and hasattr(stmt.target, 'name'):
                if stmt.target.name == 'x_1':
                    found_x1 = True
                elif stmt.target.name == 'x_2':
                    found_x2 = True
                elif stmt.target.name == 'y_1':
                    found_y1 = True
                elif stmt.target.name == 'z_1':
                    found_z1 = True
        
        self.assertTrue(found_x1)
        self.assertTrue(found_x2)
        self.assertTrue(found_y1) 
        self.assertTrue(found_z1)
        
        # x_2 should use x_1 in its computation
        x2_assignment = None
        for stmt in block.statements:
            if hasattr(stmt, 'target') and hasattr(stmt.target, 'name') and stmt.target.name == 'x_2':
                x2_assignment = stmt
                break
        
        self.assertIsNotNone(x2_assignment)
        # Check if x_1 is used in the right-hand side
        self.assertTrue(self._contains_variable(x2_assignment.value, 'x_1'))
    
    def test_if_else_ssa_conversion(self):
        """Test SSA conversion for a program with if-else."""
        code = """function abs(int x) returns int {
            int result;
            if (x < 0) {
                result = -x;
            } else {
                result = x;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        
        # Find merge block (should contain phi node for result)
        merge_block = None
        for block in ssa_result.blocks:
            if hasattr(block, 'phi_nodes') and block.phi_nodes:
                merge_block = block
                break
        
        self.assertIsNotNone(merge_block)
        
        # Check if phi node exists for result
        self.assertIn('result', merge_block.phi_nodes)
        phi_node = merge_block.phi_nodes['result']
        
        # Phi node should have two source variables
        self.assertEqual(len(phi_node.sources), 2)
    
    def test_while_loop_ssa_conversion(self):
        """Test SSA conversion for a program with a while loop."""
        code = """function sum(int n) returns int {
            int result = 0;
            int i = 1;
            while (i <= n) {
                result = result + i;
                i = i + 1;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        
        # Find loop header block (should contain phi nodes)
        loop_header = None
        for block in ssa_result.blocks:
            if hasattr(block, 'phi_nodes') and len(block.phi_nodes) >= 2:
                loop_header = block
                break
        
        self.assertIsNotNone(loop_header)
        
        # Should have phi nodes for result and i
        self.assertTrue('result' in loop_header.phi_nodes)
        self.assertTrue('i' in loop_header.phi_nodes)
        
        # Each phi node should have two sources (initial value and loop back value)
        self.assertEqual(len(loop_header.phi_nodes['result'].sources), 2)
        self.assertEqual(len(loop_header.phi_nodes['i'].sources), 2)
    
    def _contains_variable(self, expr, var_name):
        """Helper to check if an expression contains a variable with the given name."""
        if hasattr(expr, 'name') and expr.name == var_name:
            return True
        
        # Recursively check subexpressions
        for attr_name in dir(expr):
            if attr_name.startswith('__'):
                continue
            
            attr = getattr(expr, attr_name)
            
            # Check if it's an expression
            if hasattr(attr, 'name') or hasattr(attr, 'value'):
                if self._contains_variable(attr, var_name):
                    return True
            
            # Check lists of expressions
            if isinstance(attr, list):
                for item in attr:
                    if hasattr(item, 'name') or hasattr(item, 'value'):
                        if self._contains_variable(item, var_name):
                            return True
        
        return False


if __name__ == "__main__":
    unittest.main()