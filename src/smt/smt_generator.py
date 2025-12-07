"""
SMT Generator module for the formal methods verifier.
This module converts SSA form into SMT constraints with proper path handling.
"""

from z3 import *
from typing import Dict
from src.parser.ast_nodes import Expression, Number, Boolean, Variable, BinaryOp, UnaryOp, ArrayAccess, Assignment, AssertStatement
from src.ssa.ssa_converter import SSAVariable
from src.utils.z3_wrapper import Z3Wrapper
import logging

logger = logging.getLogger(__name__)


class Literal:
    def __init__(self, name, sort='int'):
        if sort == 'int':
            self.var = Int(name)
        elif sort == 'real':
            self.var = Real(name)
        elif sort == 'bool':
            self.var = Bool(name)
        else:
            raise ValueError(f"Unsupported sort: {sort}")

    def get(self):
        return self.var


class AssumeStmt:
    def __init__(self, condition):
        if not isinstance(condition, BoolRef):
            raise TypeError("AssumeStmt requires a Z3 boolean expression")
        self.condition = condition

    def apply(self, solver):
        solver.add(self.condition)


class AssertStmt:
    def __init__(self, condition):
        if not isinstance(condition, BoolRef):
            raise TypeError("AssertStmt requires a Z3 boolean expression")
        self.condition = condition

    def apply(self, solver):
        solver.add(self.condition)


class SMTGenerator:
    """
    Generates SMT constraints from SSA form for verification or equivalence checking.
    With proper handling of control flow and path conditions.
    """

    def __init__(self):
        """Initialize the SMT generator."""
        self.z3_wrapper = Z3Wrapper()
        self.solver = self.z3_wrapper.get_solver()
        self.z3_vars = {}
        self.array_vars = {}
        self.z3_functions = {}  # Added missing dictionary for functions
        self.constraints = []
        # Store path conditions and their scopes
        self.path_conditions = []
        self.assertions = []
        self.current_path_condition = None
        self.logic = "QF_LIA"  # Default logic for integer linear arithmetic

    def reset(self):
        """Reset the generator state."""
        self.solver = self.z3_wrapper.get_solver()
        self.z3_vars = {}
        self.array_vars = {}
        self.z3_functions = {}  # Reset functions dictionary too
        self.constraints = []
        self.path_conditions = []
        self.assertions = []
        self.current_path_condition = None

    def get_z3_var(self, var_name, var_type='Int'):
        """
        Get or create a Z3 variable.

        Args:
            var_name (str): Name of the variable
            var_type (str): Type of the variable (Int, Bool, etc.)

        Returns:
            Z3 variable
        """
        if var_name in self.z3_vars:
            return self.z3_vars[var_name]

        if var_type == 'Int':
            z3_var = Int(var_name)
        elif var_type == 'Bool':
            z3_var = Bool(var_name)
        elif var_type == 'Real':
            z3_var = Real(var_name)
        else:
            raise ValueError(f"Unsupported variable type: {var_type}")

        self.z3_vars[var_name] = z3_var
        return z3_var

    def get_array_var(self, array_name, size, version=0):
        """
        Get or create a Z3 array variable.

        Args:
            array_name (str): Name of the array
            size (int): Size of the array
            version (int): SSA version of the array

        Returns:
            Z3 array variable
        """
        full_name = f"{array_name}_{version}"
        if full_name in self.array_vars:
            return self.array_vars[full_name]

        # Create an array of integer indices to integer values
        array_var = Array(full_name, IntSort(), IntSort())
        self.array_vars[full_name] = array_var
        return array_var

    def translate_expr(self, expr, ssa_vars):
        """
        Comprehensive expression translator with complete type safety

        Args:
            expr: Expression to translate
            ssa_vars: Dictionary of SSA variables

        Returns:
            Z3 expression
        """
        try:
            # Literals
            if isinstance(expr, Number):
                return IntVal(expr.value)
            if isinstance(expr, Boolean):
                return BoolVal(expr.value)

            # Variables
            if isinstance(expr, Variable):
                var_name = expr.name
                if '_' in var_name:
                    base, _, version = var_name.rpartition('_')
                    if version.isdigit():
                        return self.get_z3_var(var_name)

                if var_name in ssa_vars:
                    return self.get_z3_var(f"{var_name}_{ssa_vars[var_name].version}")
                return self.get_z3_var(var_name)

            # Binary Operations
            if isinstance(expr, BinaryOp):
                left = self.translate_expr(expr.left, ssa_vars)
                right = self.translate_expr(expr.right, ssa_vars)

                # Define operation mappings directly
                if expr.operator == '+':
                    return left + right
                elif expr.operator == '-':
                    return left - right
                elif expr.operator == '*':
                    return left * right
                elif expr.operator == '/':
                    return left / right
                elif expr.operator == '%':
                    return left % right
                elif expr.operator == '<':
                    return left < right
                elif expr.operator == '<=':
                    return left <= right
                elif expr.operator == '>':
                    return left > right
                elif expr.operator == '>=':
                    return left >= right
                elif expr.operator == '==':
                    return left == right
                elif expr.operator == '!=':
                    return left != right
                elif expr.operator in ('&&', 'and'):
                    return And(left, right)
                elif expr.operator in ('||', 'or'):
                    return Or(left, right)
                elif expr.operator == '&':
                    return left & right
                elif expr.operator == '|':
                    return left | right
                elif expr.operator == '^':
                    return left ^ right
                else:
                    raise ValueError(f"Unsupported operator: {expr.operator}")

            # Unary Operations
            if isinstance(expr, UnaryOp):
                operand = self.translate_expr(expr.expr, ssa_vars)
                if expr.operator == '-':
                    return -operand
                if expr.operator in ('!', 'not'):
                    return Not(operand)
                raise ValueError(f"Unsupported unary operator: {expr.operator}")

            # Array Access
            if isinstance(expr, ArrayAccess):
                array = self.translate_expr(expr.array, ssa_vars)
                index = self.translate_expr(expr.index, ssa_vars)
                return Select(array, index)

            # Function Calls - Using FunctionCall from imported modules
            from src.parser.ast_nodes import FunctionCall
            if isinstance(expr, FunctionCall):
                # Translate all arguments
                args = [self.translate_expr(arg, ssa_vars) for arg in expr.args]

                # Create function signature
                arg_sorts = [arg.sort() for arg in args]
                return_sort = IntSort()  # Default return type

                # Handle SSA versions in function names
                func_name = f"fn_{expr.name}"
                if expr.name in ssa_vars:
                    func_name = f"fn_{expr.name}_{ssa_vars[expr.name].version}"

                # Declare/retrieve the function
                if func_name not in self.z3_functions:
                    self.z3_functions[func_name] = Function(func_name, *arg_sorts, return_sort)

                return self.z3_functions[func_name](*args)

            raise ValueError(f"Unsupported expression type: {type(expr)}")

        except Z3Exception as e:
            raise ValueError(f"Z3 error in {type(expr).__name__}: {str(e)}")
        except Exception as e:
            raise ValueError(f"Translation failed for {expr}: {str(e)}")

    def generate_constraints(self, ssa_blocks):
        """
        Generate SMT constraints from SSA blocks.

        Args:
            ssa_blocks: List of SSA blocks or a container object

        Returns:
            List of Z3 constraints
        """
        self.reset()

        blocks = ssa_blocks.blocks if hasattr(ssa_blocks, 'blocks') else ssa_blocks

        logger.info(f"Processing {len(blocks)} blocks")
        for i, block in enumerate(blocks):
            logger.info(f"Block {i}: {getattr(block, 'id', i)}")
            logger.info(f"  Path condition: {getattr(block, 'path_condition', None)}")
            logger.info(f"  Statements: {len(getattr(block, 'statements', []))}")
            logger.info(f"  Phi functions: {len(getattr(block, 'phi_functions', []))}")

        has_path_conditions = any(
            hasattr(block, 'path_condition') and block.path_condition is not None for block in blocks
        )

        if has_path_conditions:
            block_info = {}
            for i, block in enumerate(blocks):
                block_id = getattr(block, 'id', i)
                path_cond = getattr(block, 'path_condition', None)
                ssa_vars = getattr(block, 'ssa_vars', {})

                z3_path_cond = self.translate_expr(path_cond, ssa_vars) if path_cond else BoolVal(True)

                block_info[block_id] = {
                    'path_condition': z3_path_cond,
                    'statements': getattr(block, 'statements', []),
                    'phi_functions': getattr(block, 'phi_functions', []),
                    'ssa_vars': ssa_vars,
                    'successors': getattr(block, 'successors', [])
                }

            for block_id, info in block_info.items():
                path_cond = info['path_condition']
                self.current_path_condition = path_cond

                # Fix: Handle phi functions using proper nested ITE
                for phi in info['phi_functions']:
                    target_z3 = self.get_z3_var(str(phi.target))
                    ite_expr = None

                    for i, source in enumerate(phi.sources):
                        source_z3 = self.get_z3_var(str(source))

                        if hasattr(phi, 'conditions') and i < len(phi.conditions):
                            cond_z3 = self.translate_expr(phi.conditions[i], info['ssa_vars'])
                        else:
                            cond_z3 = path_cond  # fallback

                        ite_expr = source_z3 if ite_expr is None else If(cond_z3, source_z3, ite_expr)

                    self.constraints.append(target_z3 == ite_expr)

                # Regular assignments and assertions
                for stmt in info['statements']:
                    if isinstance(stmt, Assignment):
                        self._process_assignment(stmt, info['ssa_vars'], path_cond)
                    elif isinstance(stmt, AssertStatement):
                        self._process_assertion(stmt, info['ssa_vars'], path_cond)

            self._build_branch_constraints(block_info)

        else:
            for block in blocks:
                ssa_vars = getattr(block, 'ssa_vars', {})

                for phi in getattr(block, 'phi_functions', []):
                    self._process_phi_function_simple(phi, ssa_vars)

                for stmt in getattr(block, 'statements', []):
                    if isinstance(stmt, Assignment):
                        self._process_assignment_simple(stmt, ssa_vars)
                    elif isinstance(stmt, AssertStatement):
                        self._process_assertion_simple(stmt, ssa_vars)

        # ✅ Skip constraint cleanup — handled correctly by path conditions now
        # self._check_constraint_consistency()

        return self.constraints

    def _process_phi_function(self, phi, ssa_vars, path_cond):
        """
        Process a phi function with proper path condition handling.

        Args:
            phi: The phi function to process
            ssa_vars: SSA variable mapping
            path_cond: Current path condition
        """
        target_var = phi.target
        target_name = str(target_var)
        target_z3 = self.get_z3_var(target_name)

        # For each source variable, create a conditional assignment based on incoming edge
        for i, source in enumerate(phi.sources):
            source_name = str(source)
            source_z3 = self.get_z3_var(source_name)

            # Get the branch condition for this phi source
            branch_cond = phi.conditions[i] if hasattr(phi, 'conditions') and i < len(phi.conditions) else None

            if branch_cond:
                z3_branch_cond = self.translate_expr(branch_cond, ssa_vars)
                # Add conditional constraint: if branch_cond then target = source
                constraint = Implies(z3_branch_cond, target_z3 == source_z3)
            else:
                # If we don't have a branch condition, use path_cond for this block
                constraint = Implies(path_cond, target_z3 == source_z3)

            self.constraints.append(constraint)

    def _process_assignment(self, assignment, ssa_vars, path_cond):
        """
        Process an assignment statement with path condition.

        Args:
            assignment: The assignment statement
            ssa_vars: SSA variable mapping
            path_cond: Current path condition
        """
        lhs_var = assignment.target
        rhs_expr = assignment.value
        rhs_value = self.translate_expr(rhs_expr, ssa_vars)

        if isinstance(lhs_var, ArrayAccess):
            array_var = lhs_var.array

            if isinstance(array_var, Variable):
                array_name = array_var.name
                index_expr = self.translate_expr(lhs_var.index, ssa_vars)

                if '_' in array_name:
                    base, _, version = array_name.rpartition('_')
                    if version.isdigit():
                        version = int(version)
                        old_array = self.get_array_var(base, 100, version - 1)
                        new_array = self.get_array_var(base, 100, version)
                        self.constraints.append(
                            Implies(path_cond, new_array == Store(old_array, index_expr, rhs_value)))
                        return

                if array_name in ssa_vars:
                    ssa_var = ssa_vars[array_name]
                    old_array = self.get_array_var(array_name, 100, ssa_var.version - 1)
                    new_array = self.get_array_var(array_name, 100, ssa_var.version)
                    self.constraints.append(Implies(path_cond, new_array == Store(old_array, index_expr, rhs_value)))
                else:
                    logger.warning(f"Array {array_name} not found in SSA variables, using version 0")
                    old_array = self.get_array_var(array_name, 100, 0)
                    new_array = self.get_array_var(array_name, 100, 1)
                    self.constraints.append(Implies(path_cond, new_array == Store(old_array, index_expr, rhs_value)))

        elif isinstance(lhs_var, Variable):
            var_name = lhs_var.name

            if '_' in var_name:
                z3_var = self.get_z3_var(var_name)
            elif var_name in ssa_vars:
                ssa_var = ssa_vars[var_name]
                z3_var = self.get_z3_var(f"{var_name}_{ssa_var.version}")
            else:
                logger.warning(f"Variable {var_name} not found in SSA variables, creating as-is")
                z3_var = self.get_z3_var(var_name)

            constraint = Implies(path_cond, z3_var == rhs_value)
            self.constraints.append(constraint)

        else:
            raise ValueError(f"Unsupported left-hand side: {type(lhs_var)}")

    def _process_assertion(self, assertion, ssa_vars, path_cond):
        """
        Process an assertion statement with path condition.

        Args:
            assertion: The assertion statement
            ssa_vars: SSA variable mapping
            path_cond: Current path condition
        """
        assertion_expr = self.translate_expr(assertion.condition, ssa_vars)

        # An assertion should only be checked if its path is taken
        conditional_assertion = Implies(path_cond, assertion_expr)
        self.assertions.append(conditional_assertion)
        self.constraints.append(conditional_assertion)

    def verify_assertions(self, negate=True):
        """
        Verify all assertions with proper path condition handling.
        """
        all_verified = True
        counterexamples = []

        # First, add all non-assertion constraints
        base_solver = self.z3_wrapper.get_solver()
        for constraint in self.constraints:
            if constraint not in self.assertions:
                base_solver.add(constraint)

        # Check each assertion with its path conditions
        for i, assertion in enumerate(self.assertions):
            temp_solver = base_solver.translate(self.z3_wrapper.ctx)

            # Add the path condition for this assertion
            assertion_path_cond = self.assertion_path_conditions[i]
            temp_solver.add(assertion_path_cond)

            # Check either the assertion or its negation
            if negate:
                temp_solver.add(Not(assertion))
            else:
                temp_solver.add(assertion)

            if temp_solver.check() == sat:
                if negate:
                    all_verified = False
                    model = temp_solver.model()
                    counterexample = {str(v): model.evaluate(v) for v in self.z3_vars.values()}
                    counterexamples.append((i, assertion, counterexample))
            else:
                if not negate:
                    all_verified = False

        return all_verified, counterexamples

    def get_smt_string(self):
        """
        Get the SMT constraints as a string in SMT-LIB format.

        Returns:
            str: SMT constraints in SMT-LIB format
        """
        result = []

        # Set the logic
        result.append(f"(set-logic {self.logic})")

        # Add variable declarations
        for var_name, z3_var in self.z3_vars.items():
            sort_name = z3_var.sort().name()
            result.append(f"(declare-const {var_name} {sort_name})")

        # Add array declarations
        for array_name, array_var in self.array_vars.items():
            result.append(f"(declare-fun {array_name} (Int) Int)")

        # Add assertions for each constraint with comments
        for i, constraint in enumerate(self.constraints):
            result.append(f"; Constraint {i+1}")
            result.append(f"(assert {constraint})")

        # Add assertion checking (for verification)
        if self.assertions:
            result.append("; Negated assertion for UNSAT checking")
            for assertion in self.assertions:
                result.append(f"(assert (not {assertion}))")

        # Add check-sat command
        result.append("(check-sat)")

        return "\n".join(result)

    def handle_if_then_else(self, condition, ssa_vars, then_block, else_block=None):
        """
        Handle if-then-else constructs explicitly.

        Args:
            condition: The if condition
            ssa_vars: SSA variable mapping
            then_block: The 'then' block statements
            else_block: The 'else' block statements (optional)
        """
        z3_condition = self.translate_expr(condition, ssa_vars)

        # Process 'then' block with its path condition
        for stmt in then_block:
            self._process_assignment(stmt, ssa_vars, z3_condition)

        # Process 'else' block if provided
        if else_block:
            not_condition = Not(z3_condition)
            for stmt in else_block:
                self._process_assignment(stmt, ssa_vars, not_condition)

    def build_ite_constraints(self):
        """
        Convert path-conditional constraints to if-then-else (ITE) format.
        This makes the SMT more readable and often more efficient for solvers.
        """
        new_constraints = []

        # Group constraints by affected variable
        var_constraints = {}

        for constraint in self.constraints:
            # Look for Implies(cond, var == expr) pattern
            if is_implies(constraint) and is_eq(constraint.arg(1)):
                cond = constraint.arg(0)
                eq = constraint.arg(1)
                var = eq.arg(0)
                expr = eq.arg(1)

                var_name = str(var)
                if var_name not in var_constraints:
                    var_constraints[var_name] = []

                var_constraints[var_name].append((cond, expr))

        # For each variable, build an ITE structure
        for var_name, conditions in var_constraints.items():
            if len(conditions) <= 1:
                continue  # Skip single path assignments

            z3_var = self.get_z3_var(var_name)

            # Build nested ITE for this variable
            ite_expr = None
            for i, (cond, expr) in enumerate(conditions):
                if i == 0:
                    ite_expr = If(cond, expr, z3_var)  # Start with first condition
                else:
                    ite_expr = If(cond, expr, ite_expr)  # Nest previous ITEs

            if ite_expr:
                new_constraints.append(z3_var == ite_expr)

        # Add these new constraints
        self.constraints.extend(new_constraints)

    def _process_phi_function(self, phi, ssa_vars, path_cond):
        """
        Process a phi function with proper path condition handling.
        """
        target_var = phi.target
        target_name = str(target_var)
        target_z3 = self.get_z3_var(target_name)

        # For phi functions, we need to consider all incoming paths
        if len(phi.sources) == 2 and len(phi.source_blocks) == 2:
            # Get conditions for each branch
            then_cond = self.block_conditions[phi.source_blocks[0]]
            else_cond = self.block_conditions[phi.source_blocks[1]]

            then_source = self.get_z3_var(str(phi.sources[0]))
            else_source = self.get_z3_var(str(phi.sources[1]))

            # Create ITE based on path conditions
            phi_expr = If(then_cond, then_source, else_source)
            self.constraints.append(target_z3 == phi_expr)


    def _process_assignment_simple(self, assignment, ssa_vars):
        """
        Process an assignment statement without path conditions.

        Args:
            assignment: The assignment statement
            ssa_vars: SSA variable mapping
        """
        lhs_var = assignment.target
        rhs_expr = assignment.value

        # Handle array assignments
        if isinstance(lhs_var, ArrayAccess):
            array_var = lhs_var.array

            if isinstance(array_var, Variable):
                array_name = array_var.name
                index_expr = self.translate_expr(lhs_var.index, ssa_vars)
                rhs_value = self.translate_expr(rhs_expr, ssa_vars)

                # Handle SSA-formatted variable names
                if '_' in array_name:
                    parts = array_name.split('_', 1)
                    if len(parts) == 2:
                        base_name, version = parts
                        if version.isdigit():  # Check if version is a valid number
                            version = int(version)
                            old_array = self.get_array_var(base_name, 100, version - 1)
                            new_array = self.get_array_var(base_name, 100, version)

                            # Direct array update (no path condition)
                            constraint = new_array == Store(old_array, index_expr, rhs_value)
                            self.constraints.append(constraint)
                            return

                if array_name in ssa_vars:
                    ssa_var = ssa_vars[array_name]
                    old_array = self.get_array_var(array_name, 100, ssa_var.version - 1)
                    new_array = self.get_array_var(array_name, 100, ssa_var.version)

                    constraint = new_array == Store(old_array, index_expr, rhs_value)
                    self.constraints.append(constraint)
                else:
                    logger.warning(f"Array {array_name} not found in SSA variables, using version 0")
                    old_array = self.get_array_var(array_name, 100, 0)
                    new_array = self.get_array_var(array_name, 100, 1)

                    constraint = new_array == Store(old_array, index_expr, rhs_value)
                    self.constraints.append(constraint)
            else:
                raise ValueError(f"Unsupported array variable type: {type(array_var)}")

        # Handle regular variable assignments
        elif isinstance(lhs_var, Variable):
            var_name = lhs_var.name

            # Handle SSA-formatted variable names
            if '_' in var_name:
                z3_var = self.get_z3_var(var_name)
                rhs_value = self.translate_expr(rhs_expr, ssa_vars)

                # Direct assignment (no path condition)
                constraint = z3_var == rhs_value
                self.constraints.append(constraint)
                return

            if var_name in ssa_vars:
                ssa_var = ssa_vars[var_name]
                z3_var_name = f"{var_name}_{ssa_var.version}"
                z3_var = self.get_z3_var(z3_var_name)

                # Translate right-hand side expression
                rhs_value = self.translate_expr(rhs_expr, ssa_vars)

                # Direct assignment (no path condition)
                constraint = z3_var == rhs_value
                self.constraints.append(constraint)
            else:
                logger.warning(f"Variable {var_name} not found in SSA variables, creating as-is")
                z3_var = self.get_z3_var(var_name)
                rhs_value = self.translate_expr(rhs_expr, ssa_vars)

                constraint = z3_var == rhs_value
                self.constraints.append(constraint)
        else:
            raise ValueError(f"Unsupported left-hand side: {type(lhs_var)}")

    def _process_assertion_simple(self, assertion, ssa_vars):
        """
        Process an assertion statement without path conditions.

        Args:
            assertion: The assertion statement
            ssa_vars: SSA variable mapping
        """
        assertion_expr = self.translate_expr(assertion.condition, ssa_vars)

        # Direct assertion (no path condition)
        self.assertions.append(assertion_expr)
        self.constraints.append(assertion_expr)

    def debug_if_else_example(self):
        """
        Generate constraints specifically for the if-else example.
        This is a manual implementation to handle the specific example correctly.

        The example program is:

        x := 3;
        if (x < 5) {
          y := x + 1;
        } else {
          y := x - 1;
        }
        assert(y > 2);
        """
        # Reset the generator
        self.reset()

        # Create SSA variables
        x_0 = self.get_z3_var("x_0")
        x_1 = self.get_z3_var("x_1")
        y_0 = self.get_z3_var("y_0")
        y_1 = self.get_z3_var("y_1")
        y_2 = self.get_z3_var("y_2")

        # Create path conditions
        cond_then = x_1 < 5
        cond_else = Not(x_1 < 5)

        # Assignment: x := 3
        self.constraints.append(x_1 == 3)

        # If branch: y := x + 1 (if x < 5)
        self.constraints.append(Implies(cond_then, y_1 == x_1 + 1))

        # Else branch: y := x - 1 (if !(x < 5))
        self.constraints.append(Implies(cond_else, y_2 == x_1 - 1))

        # Phi function for y
        self.constraints.append(y_0 == If(cond_then, y_1, y_2))

        # Assertion: assert(y > 2)
        self.assertions.append(y_0 > 2)
        self.constraints.append(y_0 > 2)

        return self.constraints

    def _build_branch_constraints(self, block_info):
        """
        Build branch constraints for proper if-then-else structures.

        Args:
            block_info: Dictionary of block information
        """
        # For blocks with multiple predecessors, ensure phi functions correctly capture
        # the value from the right predecessor based on which path is taken
        for block_id, info in block_info.items():
            # Check for blocks with phi functions
            if info['phi_functions']:
                for phi in info['phi_functions']:
                    target_var = phi.target
                    target_name = str(target_var)
                    target_z3 = self.get_z3_var(target_name)

                    # If we have sources and corresponding blocks
                    if hasattr(phi, 'source_blocks') and len(phi.sources) == len(phi.source_blocks):
                        phi_constraint = None

                        for i, (source, source_block) in enumerate(zip(phi.sources, phi.source_blocks)):
                            source_name = str(source)
                            source_z3 = self.get_z3_var(source_name)

                            # Get path condition for the source block
                            if source_block in block_info:
                                source_path_cond = block_info[source_block]['path_condition']

                                # Build nested If structure
                                if phi_constraint is None:
                                    phi_constraint = If(source_path_cond, source_z3, target_z3)
                                else:
                                    phi_constraint = If(source_path_cond, source_z3, phi_constraint)

                        if phi_constraint is not None:
                            self.constraints.append(target_z3 == phi_constraint)

    # def _check_constraint_consistency(self):
    #     """
    #     Check for constraints consistency and resolve only truly contradictory assignments.
    #     Avoid removing valid path-conditional assignments.
    #     """
    #     var_constraints = {}
    #
    #     for constraint in self.constraints:
    #         # Look for == or Implies(cond, lhs == rhs)
    #         if is_eq(constraint):
    #             var = constraint.arg(0)
    #             if is_const(var) and not is_bool(var):
    #                 var_name = str(var)
    #                 var_constraints.setdefault(var_name, []).append(constraint)
    #         elif is_implies(constraint) and is_eq(constraint.arg(1)):
    #             eq = constraint.arg(1)
    #             var = eq.arg(0)
    #             if is_const(var) and not is_bool(var):
    #                 var_name = str(var)
    #                 var_constraints.setdefault(var_name, []).append(constraint)
    #
    #     # Remove truly redundant *unconditional* direct assignments
    #     for var_name, constraints_list in var_constraints.items():
    #         # Separate unconditional equalities (e.g., y_1 == x + 1) from conditional ones
    #         unconditional = [c for c in constraints_list if is_eq(c)]
    #         conditional = [c for c in constraints_list if is_implies(c)]
    #
    #         if len(unconditional) > 1:
    #             # Keep only the last unconditional assignment
    #             for c in unconditional[:-1]:
    #                 if c in self.constraints:
    #                     self.constraints.remove(c)
    #                     logger.warning(f"Removed redundant unconditional assignment for {var_name}: {c}")
    #
    #         # Do NOT touch conditional assignments like Implies(cond, var == expr)
    #         # These are valid due to branching and should be handled via ITE or phi merging

    def check_equivalence(self, program1_constraints, program2_constraints):
        """
        Check if two programs represented by their constraints are equivalent.

        Args:
            program1_constraints: List of constraints for the first program
            program2_constraints: List of constraints for the second program

        Returns:
            tuple: (are_equivalent, counterexample)
                are_equivalent (bool): True if the programs are equivalent
                counterexample (dict): Counterexample model if not equivalent, None otherwise
        """
        solver = self.z3_wrapper.get_solver()

        # Extract output variables (usually the highest SSA index for each base variable)
        all_vars = set()
        for c in program1_constraints + program2_constraints:
            all_vars.update(get_vars(c))

        # Find output variables (variables with highest SSA index)
        output_vars = {}
        for var in all_vars:
            var_name = str(var)
            if '_' in var_name:
                base_name, version = var_name.rsplit('_', 1)
                if version.isdigit():
                    version = int(version)
                    if base_name not in output_vars or version > output_vars[base_name][1]:
                        output_vars[base_name] = (var, version)

        # Get just the variables
        final_outputs1 = [v[0] for v in output_vars.values()]

        # Create new variables for the second program
        program2_var_mapping = {}
        for var in all_vars:
            var_name = str(var)
            new_var_name = f"{var_name}_p2"
            new_var = self.get_z3_var(new_var_name)
            program2_var_mapping[var] = new_var

        # Add original program1 constraints
        for c in program1_constraints:
            solver.add(c)

        # Add renamed program2 constraints
        for c in program2_constraints:
            # Replace variables with their program2 versions
            new_c = substitute(c, program2_var_mapping)
            solver.add(new_c)

        # Assert that outputs are not equal
        output_assertion = False
        for var in final_outputs1:
            var_p2 = program2_var_mapping[var]
            output_assertion = Or(output_assertion, var != var_p2)

        solver.add(output_assertion)

        # Check for satisfiability
        if solver.check() == sat:
            model = solver.model()
            counterexample = {
                str(var): model.evaluate(var)
                for var in final_outputs1
            }
            counterexample.update({
                f"{str(var)}_p2": model.evaluate(program2_var_mapping[var])
                for var in final_outputs1
            })
            return False, counterexample
        else:
            return True, None

    def optimize_constraints(self):
        """
        Optimize the constraints for better solver performance.
        This can include combining constraints, eliminating redundancies, etc.

        Returns:
            list: Optimized constraints
        """
        optimized = []
        seen_constraints = set()

        # Pass 1: Remove duplicates
        for c in self.constraints:
            c_str = str(c)
            if c_str not in seen_constraints:
                seen_constraints.add(c_str)
                optimized.append(c)

        # Pass 2: Combine implications with same condition
        implications = {}
        non_implications = []

        for c in optimized:
            if is_implies(c):
                cond = c.arg(0)
                result = c.arg(1)

                cond_str = str(cond)
                if cond_str not in implications:
                    implications[cond_str] = []
                implications[cond_str].append(result)
            else:
                non_implications.append(c)

        # Combine implications
        combined_constraints = non_implications
        for cond_str, results in implications.items():
            cond = None
            for c in optimized:
                if is_implies(c) and str(c.arg(0)) == cond_str:
                    cond = c.arg(0)
                    break

            if cond is not None and len(results) > 1:
                combined_constraints.append(Implies(cond, And(*results)))
            elif cond is not None:
                combined_constraints.append(Implies(cond, results[0]))

        return combined_constraints

    def apply_solver_tactics(self):
        """
        Apply specific Z3 solver tactics to improve performance.

        Returns:
            Solver: Optimized solver
        """
        # Create a tactic sequence for better performance
        # simplify: Basic simplification
        # ctx-solver-simplify: Contextual simplification
        # propagate-values: Constant propagation
        # solve-eqs: Solve equations
        tactics = Then('simplify',
                       'propagate-values',
                       'ctx-simplify',
                       'solve-eqs',
                       'bit-blast',
                       'sat')

        solver = tactics.solver()

        # Add all constraints to the solver
        for c in self.constraints:
            solver.add(c)

        return solver

    def save_smt2_file(self, filename):
        """
        Save the SMT constraints to an SMT2 file.

        Args:
            filename (str): Path to save the file
        """
        with open(filename, 'w') as f:
            f.write(self.get_smt_string())

        logger.info(f"SMT constraints saved to {filename}")

    def run_example(self):
        """
        Run an example to demonstrate the SMT generator.
        """
        # Define a simple program
        # x = 5
        # if x > 0:
        #   y = x + 1
        # else:
        #   y = x - 1
        # assert y > 0

        # Create variables
        x_0 = Int('x_0')
        x_1 = Int('x_1')
        y_0 = Int('y_0')
        y_1 = Int('y_1')
        y_2 = Int('y_2')

        # Create constraints
        constraints = [
            x_1 == 5,
            Implies(x_1 > 0, y_1 == x_1 + 1),
            Implies(Not(x_1 > 0), y_2 == x_1 - 1),
            y_0 == If(x_1 > 0, y_1, y_2),
        ]

        # Add assertion
        assertion = y_0 > 0
        constraints.append(assertion)
        self.assertions.append(assertion)

        # Set constraints
        self.constraints = constraints

        # Verify
        all_verified, counterexamples = self.verify_assertions()

        if all_verified:
            logger.info("All assertions verified!")
        else:
            logger.warning(f"Assertions failed with counterexamples: {counterexamples}")

        return all_verified, counterexamples

# Helper functions for working with Z3 expressions
def get_vars(expr):
    """
    Extract all variables from a Z3 expression.

    Args:
        expr: Z3 expression

    Returns:
        set: Set of variables in the expression
    """
    vars_set = set()

    def collect_vars(e):
        if is_const(e) and e.decl().kind() == Z3_OP_UNINTERPRETED:
            vars_set.add(e)
        else:
            for child in e.children():
                collect_vars(child)

    if expr is not None:
        collect_vars(expr)

    return vars_set

# Example usage and test code
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    # Create SMT generator
    smt_gen = SMTGenerator()

    # Run example
    verified, counter = smt_gen.run_example()

    # Print results
    print(f"Example verified: {verified}")
    if not verified:
        print(f"Counterexample: {counter}")

    # Save SMT constraints to file
    smt_gen.save_smt2_file("example.smt2")

    # Print SMT string
    print("\nSMT-LIB format:")
    print(smt_gen.get_smt_string())


