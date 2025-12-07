"""
Tests for the SMT module components.
"""

import unittest
from src.parser.lexer import Lexer
from src.parser.parser import Parser
from src.ssa.ssa_converter import SSAConverter
from src.ssa.cfg import CFGGenerator
from src.smt.smt_generator import SMTGenerator
from src.smt.verification import VerificationEngine
from src.smt.equivalence import EquivalenceChecker
from src.utils.z3_wrapper import Z3Solver


class TestSMTGenerator(unittest.TestCase):
    """Test cases for the SMT constraint generation."""
    
    def setUp(self):
        self.lexer = Lexer()
        self.parser = Parser()
        self.cfg_generator = CFGGenerator()
        self.ssa_converter = SSAConverter()
        self.smt_generator = SMTGenerator()
    
    def test_simple_constraints(self):
        """Test generating SMT constraints for a simple program."""
        code = """function test() returns void {
            int x = 5;
            int y = x + 10;
            int z = x * y;
            assert z > 0;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Check that constraints were generated
        self.assertGreater(len(constraints), 0)
        
        # Verify constraint structure (should have assignments and assertion)
        has_assignment = False
        has_assertion = False
        
        for constraint in constraints:
            if 'x_1 = 5' in str(constraint):
                has_assignment = True
            if 'z_1 > 0' in str(constraint):
                has_assertion = True
        
        self.assertTrue(has_assignment)
        self.assertTrue(has_assertion)
    
    def test_if_else_constraints(self):
        """Test generating SMT constraints for a program with if-else."""
        code = """function abs(int x) returns int {
            int result;
            if (x < 0) {
                result = -x;
            } else {
                result = x;
            }
            assert result >= 0;
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Check that constraints were generated
        self.assertGreater(len(constraints), 0)
        
        # Constraints should include branch conditions and assertion
        has_branch_condition = False
        has_assertion = False
        
        for constraint in constraints:
            if 'x_1 < 0' in str(constraint):
                has_branch_condition = True
            if 'result' in str(constraint) and '>= 0' in str(constraint):
                has_assertion = True
        
        self.assertTrue(has_branch_condition)
        self.assertTrue(has_assertion)
    
    def test_loop_constraints(self):
        """Test generating SMT constraints for a program with a loop."""
        code = """function sum(int n) returns int {
            assume n >= 0;
            int result = 0;
            int i = 0;
            while (i < n) {
                i = i + 1;
                result = result + i;
            }
            assert result > 0 || n == 0;
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Check that constraints were generated
        self.assertGreater(len(constraints), 0)
        
        # Should include assumptions and assertions
        has_assumption = False
        has_assertion = False
        
        for constraint in constraints:
            if 'n_1 >= 0' in str(constraint):
                has_assumption = True
            if 'result' in str(constraint) and ('> 0' in str(constraint) or 'n_1 == 0' in str(constraint)):
                has_assertion = True
        
        self.assertTrue(has_assumption)
        self.assertTrue(has_assertion)
    
    def test_array_constraints(self):
        """Test generating SMT constraints for a program with arrays."""
        code = """function array_test() returns void {
            int[] arr = [1, 2, 3, 4, 5];
            int sum = 0;
            for (int i = 0; i < 5; i = i + 1) {
                sum = sum + arr[i];
            }
            assert sum == 15;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Check that array constraints were generated
        self.assertGreater(len(constraints), 0)
        
        # Should include array access and sum assertion
        has_array_access = False
        has_sum_assertion = False
        
        for constraint in constraints:
            if 'arr_1' in str(constraint) and 'select' in str(constraint):
                has_array_access = True
            if 'sum' in str(constraint) and '== 15' in str(constraint):
                has_sum_assertion = True
                
        self.assertTrue(has_array_access)
        self.assertTrue(has_sum_assertion)
    
    def test_boolean_constraints(self):
        """Test generating SMT constraints for boolean expressions."""
        code = """function logic_test(bool a, bool b) returns bool {
            bool result;
            if (a && b) {
                result = true;
            } else if (a || b) {
                result = a != b;  // XOR
            } else {
                result = false;
            }
            return result;
        }"""
        
        tokens = self.lexer.tokenize(code)
        ast = self.parser.parse(tokens)
        cfg = self.cfg_generator.generate_cfg(ast.functions[0])
        ssa_result = self.ssa_converter.convert_to_ssa(cfg)
        constraints = self.smt_generator.generate_constraints(ssa_result)
        
        # Check that boolean constraints were generated
        self.assertGreater(len(constraints), 0)
        
        # Should include logical operations
        has_and_operation = False
        has_or_operation = False
        has_not_equal = False
        
        for constraint in constraints:
            constraint_str = str(constraint)
            if 'a_1' in constraint_str and 'b_1' in constraint_str and 'And' in constraint_str:
                has_and_operation = True
            if 'a_1' in constraint_str and 'b_1' in constraint_str and 'Or' in constraint_str:
                has_or_operation = True
            if 'a_1' in constraint_str and 'b_1' in constraint_str and '!=' in constraint_str:
                has_not_equal = True
                
        self.assertTrue(has_and_operation)
        self.assertTrue(has_or_operation)
        self.assertTrue(has_not_equal)


class TestVerificationEngine(unittest.TestCase):
    """Test cases for the verification engine."""
    
    def setUp(self):
        self.verifier = VerificationEngine()
        self.z3_solver = Z3Solver()
    
    def test_simple_verification_success(self):
        """Test verification of a simple valid program."""
        code = """function always_positive(int x) returns int {
            int result;
            if (x > 0) {
                result = x;
            } else {
                result = -x;
            }
            assert result >= 0;
            return result;
        }"""
        
        result = self.verifier.verify(code)
        
        self.assertTrue(result.is_verified)
        self.assertFalse(result.has_counterexample)
        self.assertEqual(len(result.errors), 0)
    
    def test_verification_failure(self):
        """Test verification of a program with a failing assertion."""
        code = """function overflow_check(int x) returns int {
            int result;
            result = x + 10;
            assert result > x;  // This can fail with integer overflow
            return result;
        }"""
        
        result = self.verifier.verify(code)
        
        self.assertFalse(result.is_verified)
        self.assertTrue(result.has_counterexample)
        self.assertIsNotNone(result.counterexample)
    
    def test_loop_verification(self):
        """Test verification of a program with a loop."""
        code = """function factorial(int n) returns int {
            assume n >= 0;
            int result = 1;
            int i = 1;
            while (i <= n) {
                result = result * i;
                i = i + 1;
            }
            assert result >= 1;  // Valid assertion
            return result;
        }"""
        
        # This test may need to be adjusted based on your loop handling strategy
        result = self.verifier.verify(code, loop_bound=5)
        
        self.assertTrue(result.is_verified)
        self.assertFalse(result.has_counterexample)
    
    def test_assume_assert_verification(self):
        """Test verification with assumptions and assertions."""
        code = """function sqrt_approx(int x) returns int {
            assume x >= 0;
            int result = 0;
            while (result * result <= x) {
                result = result + 1;
            }
            result = result - 1;
            assert result * result <= x && (result + 1) * (result + 1) > x;
            return result;
        }"""
        
        result = self.verifier.verify(code, loop_bound=10)
        
        self.assertTrue(result.is_verified)
        self.assertFalse(result.has_counterexample)
    
    def test_function_contracts(self):
        """Test verification of function contracts (pre/post conditions)."""
        code = """function divide(int a, int b) returns int {
            require b != 0;  // Precondition
            int result = a / b;
            ensure result * b <= a && result * b > a - b;  // Postcondition
            return result;
        }"""
        
        result = self.verifier.verify(code)
        
        self.assertTrue(result.is_verified)
        self.assertFalse(result.has_counterexample)


class TestEquivalenceChecker(unittest.TestCase):
    """Test cases for the equivalence checker."""
    
    def setUp(self):
        self.equivalence_checker = EquivalenceChecker()
    
    def test_equivalent_programs(self):
        """Test checking equivalence of two functionally identical programs."""
        program1 = """function max(int a, int b) returns int {
            int result;
            if (a > b) {
                result = a;
            } else {
                result = b;
            }
            return result;
        }"""
        
        program2 = """function maximum(int x, int y) returns int {
            if (x > y) {
                return x;
            }
            return y;
        }"""
        
        result = self.equivalence_checker.check_equivalence(program1, program2)
        
        self.assertTrue(result.is_equivalent)
        self.assertFalse(result.has_counterexample)
    
    def test_non_equivalent_programs(self):
        """Test checking equivalence of two different programs."""
        program1 = """function abs(int x) returns int {
            if (x < 0) {
                return -x;
            } else {
                return x;
            }
        }"""
        
        program2 = """function square(int x) returns int {
            return x * x;
        }"""
        
        result = self.equivalence_checker.check_equivalence(program1, program2)
        
        self.assertFalse(result.is_equivalent)
        self.assertTrue(result.has_counterexample)
        self.assertIsNotNone(result.counterexample)
    
    def test_equivalent_with_different_implementations(self):
        """Test checking equivalence of two different implementations with same behavior."""
        program1 = """function factorial(int n) returns int {
            assume n >= 0;
            int result = 1;
            int i = 1;
            while (i <= n) {
                result = result * i;
                i = i + 1;
            }
            return result;
        }"""
        
        program2 = """function factorial_recursive(int n) returns int {
            assume n >= 0;
            if (n <= 1) {
                return 1;
            }
            return n * factorial_recursive(n - 1);
        }"""
        
        result = self.equivalence_checker.check_equivalence(program1, program2, input_bounds={"n": (0, 5)})
        
        self.assertTrue(result.is_equivalent)
        self.assertFalse(result.has_counterexample)
    
    def test_almost_equivalent_programs(self):
        """Test checking equivalence of two nearly identical programs with an edge case difference."""
        program1 = """function divide(int a, int b) returns int {
            if (b == 0) {
                return 0;  // Handle division by zero
            }
            return a / b;
        }"""
        
        program2 = """function safe_divide(int a, int b) returns int {
            if (b == 0) {
                return -1;  // Different behavior for division by zero
            }
            return a / b;
        }"""
        
        result = self.equivalence_checker.check_equivalence(program1, program2)
        
        self.assertFalse(result.is_equivalent)
        self.assertTrue(result.has_counterexample)
        # Counterexample should involve b=0
        self.assertEqual(result.counterexample.get('b'), 0)

  

if __name__ == "__main__":
    unittest.main()