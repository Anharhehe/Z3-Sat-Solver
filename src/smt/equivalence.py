"""
Equivalence checking module for the formal methods verifier.
This module handles checking whether two programs are semantically equivalent.
"""
#from z3 import is_bool_value, is_real_value
from z3 import *
from src.smt.smt_generator import SMTGenerator
from src.utils.z3_wrapper import Z3Wrapper
import logging

logger = logging.getLogger(__name__)

def is_bool_value(val):
    return is_expr(val) and val.sort() == BoolSort()

def is_real_value(val):
    return is_expr(val) and val.sort() == RealSort()

class EquivalenceChecker:
    """
    Checks semantic equivalence between two programs using SMT solver.
    """

    def __init__(self):
        """Initialize the equivalence checker."""
        self.prog1_generator = SMTGenerator()
        self.prog2_generator = SMTGenerator()
        self.z3_wrapper = Z3Wrapper()

    def check_equivalence(self, ssa_blocks1, ssa_blocks2, output_vars):
        """
        Check if two programs are semantically equivalent.

        Args:
            ssa_blocks1: SSA blocks for program 1
            ssa_blocks2: SSA blocks for program 2
            output_vars: List of output variables to compare

        Returns:
            dict: Equivalence checking results
        """
        # Generate SMT constraints for both programs
        self.prog1_generator.generate_constraints(ssa_blocks1)
        self.prog2_generator.generate_constraints(ssa_blocks2)

        # Create a new solver for checking equivalence
        solver = self.z3_wrapper.get_solver()

        # Add constraints from both programs
        for constraint in self.prog1_generator.constraints:
            solver.add(constraint)
        for constraint in self.prog2_generator.constraints:
            solver.add(constraint)

        # Add path conditions from both programs
        for path_cond in self.prog1_generator.path_conditions:
            solver.add(path_cond)
        for path_cond in self.prog2_generator.path_conditions:
            solver.add(path_cond)

        # Create equivalence conditions
        equiv_conditions = self._create_equivalence_conditions(output_vars)

        # First check if the combined program is satisfiable (consistent)
        result = {}
        if solver.check() == sat:
            logger.info("Combined program constraints are satisfiable")
            result["constraints_satisfiable"] = True

            # Initialize result structure
            result["equivalent"] = True
            result["output_vars"] = output_vars
            result["equivalence_conditions"] = [str(cond) for cond in equiv_conditions]

            # Find cases where the outputs are different (counterexamples to equivalence)
            for cond in equiv_conditions:
                equiv_solver = solver.copy()
                equiv_solver.add(Not(cond))

                if equiv_solver.check() == sat:
                    # Found a counterexample - programs are not equivalent
                    result["equivalent"] = False
                    counterexample_model = equiv_solver.model()

                    # Extract values for both programs
                    result["counterexample"] = self._extract_counterexample(counterexample_model, output_vars)

                    # Find more counterexamples (at least 1 more if possible)
                    more_counterexamples = self._find_more_counterexamples(equiv_solver, counterexample_model)
                    result["additional_counterexamples"] = more_counterexamples
                    break

            # If equivalent, extract an example where both programs produce the same output
            if result["equivalent"]:
                model = solver.model()
                result["example"] = self._extract_example(model, output_vars)
                logger.info("Programs are equivalent for the specified output variables")
        else:
            logger.warning("Combined program constraints are unsatisfiable")
            result["constraints_satisfiable"] = False
            result["equivalent"] = False
            result["error"] = "Combined program constraints are inconsistent"

        # Generate SMT strings for display
        result["smt_string_prog1"] = self.prog1_generator.get_smt_string()
        result["smt_string_prog2"] = self.prog2_generator.get_smt_string()

        return result

    def _create_equivalence_conditions(self, output_vars):
        """
        Create conditions for checking equivalence of output variables.

        Args:
            output_vars: List of output variables to compare

        Returns:
            list: Z3 expressions for equivalence conditions
        """
        equiv_conditions = []

        for var_info in output_vars:
            var_name = var_info["name"]

            # Handle arrays
            if var_info.get("is_array", False):
                size = var_info.get("size", 10)  # Default size if not specified

                # Get the final SSA version of the array in both programs
                # For simplicity, we assume the array is in the last block of both programs
                prog1_array_name = f"{var_name}_1"  # Suffix with 1 for program 1
                prog2_array_name = f"{var_name}_2"  # Suffix with 2 for program 2

                if prog1_array_name in self.prog1_generator.array_vars and prog2_array_name in self.prog2_generator.array_vars:
                    prog1_array = self.prog1_generator.array_vars[prog1_array_name]
                    prog2_array = self.prog2_generator.array_vars[prog2_array_name]

                    # Create equality conditions for each index
                    for i in range(size):
                        idx = IntVal(i)
                        equiv_condition = Select(prog1_array, idx) == Select(prog2_array, idx)
                        equiv_conditions.append(equiv_condition)
            else:
                # Handle scalar variables
                # For simplicity, we assume the variable is in the last block of both programs
                prog1_var_name = f"{var_name}_1"  # Suffix with 1 for program 1
                prog2_var_name = f"{var_name}_2"  # Suffix with 2 for program 2

                if prog1_var_name in self.prog1_generator.z3_vars and prog2_var_name in self.prog2_generator.z3_vars:
                    prog1_var = self.prog1_generator.z3_vars[prog1_var_name]
                    prog2_var = self.prog2_generator.z3_vars[prog2_var_name]

                    equiv_condition = prog1_var == prog2_var
                    equiv_conditions.append(equiv_condition)

        return equiv_conditions

    def _find_more_counterexamples(self, solver, previous_model, max_count=2):
        """
        Find more counterexamples by excluding the previous ones.

        Args:
            solver: Z3 solver
            previous_model: Previous counterexample model
            max_count: Maximum number of additional counterexamples to find

        Returns:
            list: Additional counterexamples
        """
        counterexamples = []
        current_solver = solver.copy()

        # Try to find more counterexamples
        for _ in range(max_count):
            # Create a constraint that excludes the previous model
            block_constraint = self._create_blocking_constraint(previous_model)
            current_solver.add(block_constraint)

            if current_solver.check() == sat:
                new_model = current_solver.model()
                counterexample = self._extract_counterexample(new_model, [])  # Empty list to extract all vars
                counterexamples.append(counterexample)
                previous_model = new_model
            else:
                break

        return counterexamples

    def _create_blocking_constraint(self, model):
        """
        Create a constraint that blocks the given model.

        Args:
            model: Z3 model to block

        Returns:
            Z3 expression that is false for the given model
        """
        block_terms = []

        for decl in model:
            if decl.arity() == 0:  # Only consider constants
                name = str(decl.name())  # Changed: Use str() instead of .as_string()
                value = model[decl]

                if is_int(value) or is_bool(value) or is_real(value):
                    var = decl()
                    block_terms.append(var != value)

        return Or(block_terms)

    def _extract_counterexample(self, model, output_vars):
        """
        Extract counterexample values from the model.

        Args:
            model: Z3 model
            output_vars: List of output variables

        Returns:
            dict: Counterexample values
        """
        result = {
            "program1": {},
            "program2": {},
            "inputs": {}
        }

        # Extract values for all variables
        for decl in model:
            if decl.arity() == 0:  # Only consider constants
                name = str(decl.name())  # Changed: Use str() instead of .as_string()
                value = model[decl]

                # Convert Z3 values to Python values
                if is_int_value(value):
                    pvalue = value.as_long()
                elif is_bool_value(value):
                    pvalue = is_true(value)
                elif is_real_value(value):
                    pvalue = float(value.as_decimal(10))
                else:
                    pvalue = str(value)

                # Categorize variables by program
                if name.endswith("_1"):  # Program 1
                    base_name = name[:-2]  # Remove _1 suffix
                    result["program1"][base_name] = pvalue
                elif name.endswith("_2"):  # Program 2
                    base_name = name[:-2]  # Remove _2 suffix
                    result["program2"][base_name] = pvalue
                else:
                    # Assume it's an input variable
                    result["inputs"][name] = pvalue

        # Extract array values for both programs
        arrays1 = {}
        arrays2 = {}

        for name, array_var in self.prog1_generator.array_vars.items():
            if name.endswith("_1"):  # Program 1
                base_name = name[:-2]  # Remove _1 suffix
                arrays1[base_name] = {}

                # Check array indices from 0 to 9 (can be extended)
                for i in range(10):
                    idx_val = model.eval(Select(array_var, IntVal(i)))
                    if idx_val is not None:
                        arrays1[base_name][i] = idx_val.as_long() if is_int_value(idx_val) else str(idx_val)

        for name, array_var in self.prog2_generator.array_vars.items():
            if name.endswith("_2"):  # Program 2
                base_name = name[:-2]  # Remove _2 suffix
                arrays2[base_name] = {}

                # Check array indices from 0 to 9 (can be extended)
                for i in range(10):
                    idx_val = model.eval(Select(array_var, IntVal(i)))
                    if idx_val is not None:
                        arrays2[base_name][i] = idx_val.as_long() if is_int_value(idx_val) else str(idx_val)

        if arrays1:
            result["program1"]["arrays"] = arrays1

        if arrays2:
            result["program2"]["arrays"] = arrays2

        return result

    def _extract_example(self, model, output_vars):
        """
        Extract example values where both programs produce the same output.

        Args:
            model: Z3 model
            output_vars: List of output variables

        Returns:
            dict: Example values
        """
        result = {
            "inputs": {},
            "outputs": {}
        }

        # Extract input values
        for decl in model:
            if decl.arity() == 0:  # Only consider constants
                name = str(decl.name())  # Changed: Use str() instead of .as_string()

                # Skip program-specific variables (with _1 or _2 suffix)
                if name.endswith("_1") or name.endswith("_2"):
                    continue

                value = model[decl]

                # Convert Z3 values to Python values
                if is_int_value(value):
                    pvalue = value.as_long()
                elif is_bool_value(value):
                    pvalue = is_true(value)
                elif is_real_value(value):
                    pvalue = float(value.as_decimal(10))
                else:
                    pvalue = str(value)

                # Add to inputs
                result["inputs"][name] = pvalue

        # Extract output values
        for var_info in output_vars:
            var_name = var_info["name"]

            # Handle arrays
            if var_info.get("is_array", False):
                size = var_info.get("size", 10)  # Default size if not specified

                # Get program 1's array (could use program 2's as well since they're equivalent)
                prog1_array_name = f"{var_name}_1"

                if prog1_array_name in self.prog1_generator.array_vars:
                    prog1_array = self.prog1_generator.array_vars[prog1_array_name]
                    array_values = {}

                    # Extract values for each index
                    for i in range(size):
                        idx_val = model.eval(Select(prog1_array, IntVal(i)))
                        if idx_val is not None:
                            array_values[i] = idx_val.as_long() if is_int_value(idx_val) else str(idx_val)

                    if "arrays" not in result["outputs"]:
                        result["outputs"]["arrays"] = {}

                    result["outputs"]["arrays"][var_name] = array_values
            else:
                # Handle scalar variables
                prog1_var_name = f"{var_name}_1"

                if prog1_var_name in self.prog1_generator.z3_vars:
                    prog1_var = self.prog1_generator.z3_vars[prog1_var_name]
                    value = model.eval(prog1_var)

                    # Convert Z3 values to Python values
                    if is_int_value(value):
                        pvalue = value.as_long()
                    elif is_bool_value(value):
                        pvalue = is_true(value)
                    elif is_real_value(value):
                        pvalue = float(value.as_decimal(10))
                    else:
                        pvalue = str(value)

                    result["outputs"][var_name] = pvalue

        return result

    def get_combined_smt_formula(self):
        """
        Get the combined SMT formula representation for both programs.

        Returns:
            str: Combined SMT formula as a string
        """
        prog1_smt = self.prog1_generator.get_smt_string()
        prog2_smt = self.prog2_generator.get_smt_string()

        return f"; Program 1 constraints:\n{prog1_smt}\n\n; Program 2 constraints:\n{prog2_smt}"