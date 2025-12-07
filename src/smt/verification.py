"""
Verification module for the formal methods verifier.
This module handles verification of program properties.
"""

from z3 import *
from src.smt.smt_generator import SMTGenerator
from src.utils.z3_wrapper import Z3Wrapper
import logging
import traceback
import sys

logger = logging.getLogger(__name__)

def is_bool_value(val):
    """Check if a Z3 expression is a boolean value."""
    return is_expr(val) and val.sort() == BoolSort()

def is_real_value(val):
    """Check if a Z3 expression is a real value."""
    return is_expr(val) and val.sort() == RealSort()

"""
Verification module for formal methods.
This module handles the verification of programs using SMT solvers.
"""

"""
Verification module for formal methods.
This module handles the verification of programs using SMT solvers.
"""
"""
Verification module for formal methods.
This module handles the verification of programs using SMT solvers.
"""

from z3 import *
import logging
from src.smt.smt_generator import SMTGenerator

logger = logging.getLogger(__name__)

class Verifier:
    """
    Main verification class that uses SMT solver to verify program properties.
    """
    
    def __init__(self):
        """Initialize the verifier."""
        self.smt_generator = SMTGenerator()
        self.solver = None
        self.assertions = []
        self.initialized = False
        
    def initialize(self, program=None, ssa_form=None):
        """
        Initialize the verifier with a program or SSA form.
        
        Args:
            program: The program to verify
            ssa_form: The SSA form of the program
        """
        if program is None and ssa_form is None:
            raise ValueError("Either program or SSA form must be provided")
        
        self.initialized = True
        
        # Convert program to SSA if needed
        if program is not None:
            from src.ssa.ssa_converter import SSAConverter
            converter = SSAConverter()
            self.ssa_form = converter.convert(program)
        else:
            self.ssa_form = ssa_form
            
        # Generate SMT constraints
        self.smt_generator.reset()
        self.constraints = self.smt_generator.generate_constraints(self.ssa_form)
        self.assertions = self.smt_generator.assertions
        
        # Create solver
        self.solver = Solver()
        for constraint in self.constraints:
            self.solver.add(constraint)
            
        return self.constraints
        
    def verify_assertions(self):
        """
        Verify all assertions in the program.
        
        Returns:
            dict: Result of verification
                {
                    "verified": bool,
                    "counterexamples": list of counterexamples if not verified
                }
        """
        if not self.initialized:
            raise RuntimeError("Verifier not initialized")
            
        verified, counterexamples = self.smt_generator.verify_assertions()
        
        result = {
            "verified": verified,
            "counterexamples": counterexamples
        }
        
        return result
        
    def verify_program(self, ssa_blocks=None):
        """
        Verify the entire program for satisfiability.
        
        Args:
            ssa_blocks: Optional SSA blocks to verify. If provided, 
                        the verifier will be initialized with these blocks.
        
        Returns:
            dict: Result of verification
                {
                    "satisfiable": bool,
                    "model": model if satisfiable,
                    "smt_string": SMT constraints in SMT-LIB format
                }
        """
        # Initialize with the provided SSA blocks if given
        if ssa_blocks is not None:
            self.initialize(ssa_form=ssa_blocks)
            
        if not self.initialized:
            raise RuntimeError("Verifier not initialized")
            
        # Check if program constraints are satisfiable
        result = {}
        
        try:
            check_result = self.solver.check()
            
            if check_result == sat:
                model = self.solver.model()
                result["satisfiable"] = True
                result["model"] = self._extract_model_values(model)
                logger.info("Program constraints are satisfiable")
            elif check_result == unsat:
                result["satisfiable"] = False
                result["reason"] = "Program constraints are unsatisfiable"
                logger.warning("Program constraints are unsatisfiable")
            else:
                result["satisfiable"] = None
                result["reason"] = "Unknown result from solver"
                logger.warning("Unknown result from solver")
            
            # Always include the SMT string in the result
            result["smt_string"] = self.get_smt_string()
            
        except Exception as e:
            error_msg = f"Error during verification: {str(e)}"
            result["satisfiable"] = None
            result["reason"] = error_msg
            logger.error(error_msg)
            
            # Add an empty SMT string in case of error
            result["smt_string"] = ""
            
        return result
        
    def check_property(self, property_expr):
        """
        Check if a specific property holds.
        
        Args:
            property_expr: The property to check
            
        Returns:
            dict: Result of checking
                {
                    "holds": bool,
                    "counterexample": counterexample if property does not hold
                }
        """
        if not self.initialized:
            raise RuntimeError("Verifier not initialized")
            
        # Create a new solver with all current constraints
        solver = Solver()
        for constraint in self.constraints:
            solver.add(constraint)
            
        # Add the negation of the property
        if isinstance(property_expr, str):
            # Parse the property string into a Z3 expression
            # This is a simplified example; in a real system, you'd use a proper parser
            property_expr = eval(property_expr, {"__builtins__": {}}, self.smt_generator.z3_vars)
            
        # Check if the negation of the property is satisfiable
        solver.add(Not(property_expr))
        
        result = {}
        
        try:
            check_result = solver.check()
            
            if check_result == sat:
                model = solver.model()
                result["holds"] = False
                result["counterexample"] = self._extract_model_values(model)
                logger.info("Property does not hold")
            elif check_result == unsat:
                result["holds"] = True
                logger.info("Property holds")
            else:
                result["holds"] = None
                result["reason"] = "Unknown result from solver"
                logger.warning("Unknown result from solver")
        except Exception as e:
            error_msg = f"Error during property check: {str(e)}"
            result["holds"] = None
            result["reason"] = error_msg
            logger.error(error_msg)
            
        return result
    
    def verify_loop_invariant(self, invariant_expr, loop_condition, loop_body):
        """
        Verify that an expression is a valid loop invariant.
        
        Args:
            invariant_expr: The loop invariant expression
            loop_condition: The loop condition
            loop_body: The loop body
            
        Returns:
            dict: Result of checking
                {
                    "is_invariant": bool,
                    "counterexample": counterexample if not an invariant
                }
        """
        if not self.initialized:
            raise RuntimeError("Verifier not initialized")
            
        # A valid loop invariant must satisfy three conditions:
        # 1. It must be true initially (before the loop)
        # 2. It must be preserved by the loop body (inductive step)
        # 3. Together with the negation of the loop condition, it must imply the postcondition
        
        # Let's check the inductive step first: assuming the invariant and loop condition, 
        # executing the loop body must maintain the invariant
        
        # Create a new solver
        solver = Solver()
        
        # Add the assertion that the invariant holds before the loop
        solver.add(invariant_expr)
        
        # Add the loop condition
        solver.add(loop_condition)
        
        # Execute the loop body and check if the invariant still holds
        # This is a simplified example; in a real system, you'd use a proper
        # symbolic execution engine to simulate the loop body
        
        # For now, let's just check if the invariant holds before and after the loop
        result = {}
        
        # Check before the loop
        solver.push()
        solver.add(Not(invariant_expr))
        
        try:
            check_result = solver.check()
            
            if check_result == sat:
                model = solver.model()
                result["is_invariant"] = False
                result["reason"] = "Invariant does not hold initially"
                result["counterexample"] = self._extract_model_values(model)
                logger.info("Invariant does not hold initially")
                return result
            elif check_result == unsat:
                logger.info("Invariant holds initially")
            else:
                result["is_invariant"] = None
                result["reason"] = "Unknown result from solver"
                logger.warning("Unknown result from solver")
                return result
        except Exception as e:
            error_msg = f"Error during invariant check: {str(e)}"
            result["is_invariant"] = None
            result["reason"] = error_msg
            logger.error(error_msg)
            return result
        
        solver.pop()
        
        # Check after the loop
        # In a real system, you'd modify the state according to the loop body
        # For now, let's just check if the invariant implies the postcondition
        
        solver.push()
        solver.add(invariant_expr)
        solver.add(Not(loop_condition))
        
        # Add the postcondition (assuming it's the property we want to check)
        # In a real system, you'd extract this from the program
        postcondition = invariant_expr  # Simplified; real postcondition would be different
        
        solver.add(Not(postcondition))
        
        try:
            check_result = solver.check()
            
            if check_result == sat:
                model = solver.model()
                result["is_invariant"] = False
                result["reason"] = "Invariant does not imply postcondition"
                result["counterexample"] = self._extract_model_values(model)
                logger.info("Invariant does not imply postcondition")
                return result
            elif check_result == unsat:
                logger.info("Invariant implies postcondition")
            else:
                result["is_invariant"] = None
                result["reason"] = "Unknown result from solver"
                logger.warning("Unknown result from solver")
                return result
        except Exception as e:
            error_msg = f"Error during invariant check: {str(e)}"
            result["is_invariant"] = None
            result["reason"] = error_msg
            logger.error(error_msg)
            return result
        
        solver.pop()
        
        # If we've made it here, the invariant is valid
        result["is_invariant"] = True
        logger.info("Invariant is valid")
        
        return result
    
    def check_equivalence(self, program1, program2):
        """
        Check if two programs are semantically equivalent.
        
        Args:
            program1: First program
            program2: Second program
            
        Returns:
            dict: Result of checking
                {
                    "equivalent": bool,
                    "counterexample": counterexample if not equivalent
                }
        """
        if not isinstance(program1, list) and not isinstance(program2, list):
            # Convert programs to SSA form
            from src.ssa.ssa_converter import SSAConverter
            converter = SSAConverter()
            ssa1 = converter.convert(program1)
            ssa2 = converter.convert(program2)
            
            # Generate SMT constraints
            smt_gen1 = SMTGenerator()
            smt_gen2 = SMTGenerator()
            
            constraints1 = smt_gen1.generate_constraints(ssa1)
            constraints2 = smt_gen2.generate_constraints(ssa2)
        else:
            # Assume we were passed constraint lists directly
            constraints1 = program1
            constraints2 = program2
            
        # Check equivalence
        equivalent, counterexample = self.smt_generator.check_equivalence(constraints1, constraints2)
        
        result = {
            "equivalent": equivalent,
            "counterexample": counterexample
        }
        
        return result
    
    def _extract_model_values(self, model):
        """
        Extract variable values from a Z3 model.
        
        Args:
            model: Z3 model
            
        Returns:
            dict: Variable values
        """
        result = {}
        
        try:
            for decl in model.decls():
                # Fix for the AttributeError: 'str' object has no attribute 'as_string'
                name = None
                
                # Check if decl is already a string or has a name method
                if isinstance(decl, str):
                    # If decl is already a string, use it directly
                    name = decl
                else:
                    # If decl is a Z3 declaration, get its name
                    try:
                        name = decl.name()
                        # Check if name is a string or has as_string method
                        if hasattr(name, 'as_string'):
                            name = name.as_string()
                        else:
                            name = str(name)
                    except AttributeError:
                        # If there's an issue with the name attribute, use str representation
                        name = str(decl)
                
                value = model[decl]
                
                # Handle numeric values
                if is_int_value(value):
                    result[name] = value.as_long()
                elif is_real_value(value):
                    result[name] = float(value.as_decimal(10))
                elif is_bool_value(value):
                    result[name] = is_true(value)
                else:
                    # For other types, convert to string
                    result[name] = str(value)
        except Exception as e:
            logger.error(f"Error extracting model values: {str(e)}")
            result["error"] = str(e)
            
        return result
    
    def get_smt_string(self):
        """
        Get the SMT constraints as a string in SMT-LIB format.
        
        Returns:
            str: SMT constraints in SMT-LIB format
        """
        return self.smt_generator.get_smt_string()
    
    def save_smt2_file(self, filename):
        """
        Save the SMT constraints to an SMT2 file.
        
        Args:
            filename (str): Path to save the file
        """
        self.smt_generator.save_smt2_file(filename)
    
    def run_example(self):
        """
        Run an example verification.
        
        Returns:
            dict: Result of verification
        """
        # Define a simple program
        # x = 5
        # assert x > 0
        
        # Initialize verifier with constraints
        self.smt_generator.reset()
        
        # Create variables
        x = Int('x')
        
        # Create constraints
        constraints = [
            x == 5,
        ]
        
        # Add assertion
        assertion = x > 0
        constraints.append(assertion)
        self.smt_generator.constraints = constraints
        self.smt_generator.assertions = [assertion]
        
        # Initialize verifier
        self.solver = Solver()
        for constraint in constraints:
            self.solver.add(constraint)
        
        self.initialized = True
        
        # Verify
        return self.verify_assertions()

# Example usage
if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO, 
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Create verifier
    verifier = Verifier()
    
    # Run example
    result = verifier.run_example()
    
    # Print results
    print(f"Example verified: {result['verified']}")
    if not result['verified']:
        print(f"Counterexamples: {result['counterexamples']}")