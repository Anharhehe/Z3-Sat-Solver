"""
Tests for the loop unrolling mechanism.
"""

import unittest
from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.ssa.ssa_converter import SSAConverter
from src.ssa.cfg import CFGGenerator
from src.unroller.loop_unroller import LoopUnroller
from src.smt.smt_generator import SMTGenerator
from src.utils.z3_wrapper import Z3Solver


class TestUnroller(unittest.TestCase):
    """Test cases for the loop unrolling mechanism."""
    
    def setUp(self):
        self.lexer = Lexer()
        self.parser = Parser()
        self.cfg_generator = CFGGenerator()
        self.ssa_converter = SSAConverter()
        self.unroller = LoopUnroller()
        self.smt_generator = SMTGenerator()
        self.z3_solver = Z3Solver()
    
    def test_simple_loop_unrolling(self):
        """Test unrolling a simple loop with a fixed number of iterations."""
        code = """function sum_to_5() returns int {
            int sum = 0;
            for (int i = 1; i <= 5; i = i + 1) {
                sum = sum + i;
            }
            return sum;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll the loop with bound 5
        unrolled_cfg = self.unroller.unroll_loops(cfg, 5)
        
        # Should not have any loops after unrolling
        has_back_edge = False
        for block_id, block in unrolled_cfg.blocks.items():
            for succ_id in block.successors:
                if succ_id <= block_id:  # Check for back edges
                    has_back_edge = True
                    break
        
        self.assertFalse(has_back_edge)
        
        # After SSA conversion, should have multiple versions of sum and i
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        
        var_versions = set()
        for block in ssa_result.blocks:
            for stmt in block.statements:
                if hasattr(stmt, 'target') and hasattr(stmt.target, 'name'):
                    var_versions.add(stmt.target.name)
        
        # Check if we have at least 5 versions of sum (initial + 5 iterations)
        sum_versions = [v for v in var_versions if v.startswith('sum_')]
        self.assertGreaterEqual(len(sum_versions), 6)
        
        # Verify the final value
        constraints = self.smt_generator.generate_constraints(ssa_result)
        constraints.append(self.z3_solver.create_assertion("sum_6 != 15"))  # The final sum should be 15
        
        # If the constraints are unsatisfiable, then sum must be 15
        result = self.z3_solver.check_sat(constraints)
        self.assertFalse(result.is_sat)
    
    def test_nested_loops_unrolling(self):
        """Test unrolling nested loops."""
        code = """function nested_sum() returns int {
            int sum = 0;
            for (int i = 0; i < 3; i = i + 1) {
                for (int j = 0; j < 2; j = j + 1) {
                    sum = sum + (i * 2 + j);
                }
            }
            return sum;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll the nested loops with bound 3
        unrolled_cfg = self.unroller.unroll_loops(cfg, 3)
        
        # Should not have any loops after unrolling
        has_back_edge = False
        for block_id, block in unrolled_cfg.blocks.items():
            for succ_id in block.successors:
                if succ_id <= block_id:  # Check for back edges
                    has_back_edge = True
                    break
        
        self.assertFalse(has_back_edge)
        
        # Check number of blocks to ensure proper unrolling (should have significantly more blocks than original)
        self.assertGreater(len(unrolled_cfg.blocks), len(cfg.blocks))
        
        # After SSA conversion, should have multiple versions of variables
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        
        var_versions = set()
        for block in ssa_result.blocks:
            for stmt in block.statements:
                if hasattr(stmt, 'target') and hasattr(stmt.target, 'name'):
                    var_versions.add(stmt.target.name)
        
        # Check if we have at least 7 versions of sum (initial + 3*2 iterations)
        sum_versions = [v for v in var_versions if v.startswith('sum_')]
        self.assertGreaterEqual(len(sum_versions), 7)
        
        # The final sum should be 9 (0 + (0*2+0) + (0*2+1) + (1*2+0) + (1*2+1) + (2*2+0) + (2*2+1))
        constraints = self.smt_generator.generate_constraints(ssa_result)
        # Assert that the final sum is not 9 (should be unsatisfiable)
        constraints.append(self.z3_solver.create_assertion(f"sum_{len(sum_versions)} != 9"))
        
        result = self.z3_solver.check_sat(constraints)
        self.assertFalse(result.is_sat)  # If unsatisfiable, then sum must be 9
    
    def test_while_loop_unrolling(self):
        """Test unrolling a while loop."""
        code = """function factorial(int n) returns int {
            assume n >= 0 && n <= 5;
            int result = 1;
            int i = 1;
            while (i <= n) {
                result = result * i;
                i = i + 1;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll the while loop with bound 5
        unrolled_cfg = self.unroller.unroll_loops(cfg, 5)
        
        # The unrolled CFG should have no cycles
        has_back_edge = False
        for block_id, block in unrolled_cfg.blocks.items():
            for succ_id in block.successors:
                if succ_id <= block_id:  # Check for back edges
                    has_back_edge = True
                    break
        
        self.assertFalse(has_back_edge)
        
        # Check that the conditional paths are preserved
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        
        # Generate constraints and test for n=3
        constraints = self.smt_generator.generate_constraints(ssa_result)
        constraints.append(self.z3_solver.create_assertion("n_1 == 3"))
        constraints.append(self.z3_solver.create_assertion("result_4 != 6"))  # For n=3, result should be 6
        
        result = self.z3_solver.check_sat(constraints)
        self.assertFalse(result.is_sat)  # If unsatisfiable, then result must be 6 when n=3
    
    def test_loop_with_early_exit(self):
        """Test unrolling loops with early exits (break statements)."""
        code = """function find_element(int n) returns int {
            assume n >= 0 && n <= 10;
            int result = -1;
            for (int i = 0; i <= 10; i = i + 1) {
                if (i == n) {
                    result = i;
                    break;
                }
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll the loop with bound 10
        unrolled_cfg = self.unroller.unroll_loops(cfg, 10)
        
        # Check that early exit paths exist
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        
        # Should have multiple paths - one for each potential early exit
        self.assertGreater(len(unrolled_cfg.exit_blocks), 1)
        
        # Test for n=5
        constraints = self.smt_generator.generate_constraints(ssa_result)
        constraints.append(self.z3_solver.create_assertion("n_1 == 5"))
        
        # Find the latest version of result
        result_vars = [v for v in self._get_all_variables(ssa_result) if v.startswith('result_')]
        result_vars.sort(key=lambda x: int(x.split('_')[1]))
        latest_result = result_vars[-1]
        
        constraints.append(self.z3_solver.create_assertion(f"{latest_result} != 5"))
        
        result = self.z3_solver.check_sat(constraints)
        self.assertFalse(result.is_sat)  # If unsatisfiable, then result must be 5 when n=5
    
    def test_unrolling_bound_exceeded(self):
        """Test unrolling with insufficient bound."""
        code = """function long_loop() returns int {
            int sum = 0;
            for (int i = 0; i < 100; i = i + 1) {
                sum = sum + i;
            }
            return sum;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll with bound 10, which is less than the loop's 100 iterations
        unrolled_cfg = self.unroller.unroll_loops(cfg, 10)
        
        # The unrolled CFG should have a safety assertion or error state
        has_error_state = False
        for block_id, block in unrolled_cfg.blocks.items():
            for stmt in block.statements:
                if (hasattr(stmt, 'type') and stmt.type == 'assertion' and 
                    'unrolling bound exceeded' in str(stmt)):
                    has_error_state = True
                    break
        
        self.assertTrue(has_error_state)
    
    def test_partial_loop_unrolling(self):
        """Test partial unrolling with havoc operations."""
        code = """function partially_unrolled(int n) returns int {
            assume n > 10;
            int sum = 0;
            int i = 0;
            while (i < n) {
                sum = sum + i;
                i = i + 1;
            }
            return sum;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Partially unroll the loop with bound 5
        unrolled_cfg = self.unroller.unroll_loops(cfg, 5, allow_partial=True)
        
        # Find havoc operations that model the effect of remaining iterations
        has_havoc = False
        for block_id, block in unrolled_cfg.blocks.items():
            for stmt in block.statements:
                if hasattr(stmt, 'type') and stmt.type == 'havoc':
                    has_havoc = True
                    break
        
        self.assertTrue(has_havoc)
        
        # Verify that with partial unrolling, we can still reason about properties
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Even with partial unrolling, sum should be non-negative
        all_vars = self._get_all_variables(ssa_result)
        sum_vars = [v for v in all_vars if v.startswith('sum_')]
        sum_vars.sort(key=lambda x: int(x.split('_')[1]))
        latest_sum = sum_vars[-1]
        
        constraints.append(self.z3_solver.create_assertion(f"{latest_sum} < 0"))
        
        result = self.z3_solver.check_sat(constraints)
        self.assertFalse(result.is_sat)  # Sum should never be negative
    
    def test_loop_invariant(self):
        """Test unrolling with loop invariant preservation."""
        code = """function invariant_test(int n) returns int {
            assume n >= 0;
            int sum = 0;
            int i = 0;
            // Loop invariant: sum == (i * (i - 1)) / 2
            while (i < n) {
                sum = sum + i;
                i = i + 1;
                // Loop invariant: sum == (i * (i - 1)) / 2
            }
            return sum;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        
        # Unroll the loop with bound 5
        unrolled_cfg = self.unroller.unroll_loops(cfg, 5, check_invariants=True)
        
        # Check for invariant assertions
        has_invariant_assertion = False
        for block_id, block in unrolled_cfg.blocks.items():
            for stmt in block.statements:
                if (hasattr(stmt, 'type') and stmt.type == 'assertion' and 
                    'invariant' in str(stmt)):
                    has_invariant_assertion = True
                    break
        
        self.assertTrue(has_invariant_assertion)
        
        # Verify that the invariant actually holds
        ssa_result = self.ssa_converter.convert_to_ssa(unrolled_cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        result = self.z3_solver.check_sat(constraints)
        self.assertTrue(result.is_sat)  # The invariant should be satisfiable
        
        # Now add a constraint that violates the invariant
        all_vars = self._get_all_variables(ssa_result)
        
        i_vars = [v for v in all_vars if v.startswith('i_')]
        sum_vars = [v for v in all_vars if v.startswith('sum_')]
        
        if i_vars and sum_vars:
            i_var = i_vars[-1]
            sum_var = sum_vars[-1]
            
            # Add constraint that violates the invariant: sum != (i * (i - 1)) / 2
            violation = f"{sum_var} != ({i_var} * ({i_var} - 1)) / 2"
            constraints.append(self.z3_solver.create_assertion(violation))
            
            result = self.z3_solver.check_sat(constraints)
            self.assertFalse(result.is_sat)  # Should be unsatisfiable if invariant holds
    
    def _get_all_variables(self, ssa_cfg):
        """Helper to extract all variable names from an SSA-form CFG."""
        variables = set()
        
        for block in ssa_cfg.blocks:
            # Check phi nodes
            if hasattr(block, 'phi_nodes'):
                for var_name, phi_node in block.phi_nodes.items():
                    variables.add(phi_node.target)
                    variables.update(phi_node.sources.values())
            
            # Check statements
            for stmt in block.statements:
                if hasattr(stmt, 'target') and hasattr(stmt.target, 'name'):
                    variables.add(stmt.target.name)
                
                # Check expression for variables
                self._extract_variables_from_expr(stmt, variables)
        
        return variables
    
    def _extract_variables_from_expr(self, expr, variables):
        """Recursively extract variable names from an expression."""
        if hasattr(expr, 'name'):
            variables.add(expr.name)
        
        # Recursively check subexpressions
        for attr_name in dir(expr):
            if attr_name.startswith('__'):
                continue
            
            attr = getattr(expr, attr_name)
            
            # Check if it's an expression
            if hasattr(attr, 'name'):
                variables.add(attr.name)
            
            # Check if it's a dict or list
            if isinstance(attr, dict):
                for k, v in attr.items():
                    if hasattr(v, 'name'):
                        variables.add(v.name)
            elif isinstance(attr, list):
                for item in attr:
                    if hasattr(item, 'name'):
                        variables.add(item.name)


if __name__ == "__main__":
    unittest.main()