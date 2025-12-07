"""
Z3 Wrapper module for the formal methods verifier.
This module provides an interface to the Z3 SMT solver.
"""

from z3 import *
import logging
from z3 import IntNumRef
#from z3 import is_bool_value, is_real_value
logger = logging.getLogger(__name__)

def is_bool_value(val):
    """Check if a Z3 value is a boolean value."""
    return z3.is_expr(val) and val.sort() == z3.BoolSort()

def is_real_value(val):
    """Check if a Z3 value is a real value."""
    return z3.is_expr(val) and val.sort() == z3.RealSort()


class Z3Wrapper:
    """
    Wrapper for the Z3 SMT solver with utility functions.
    """
    
    def __init__(self):
        """Initialize the Z3 wrapper."""
        self.solvers = {}
        self.timeout_ms = 30000  # Default timeout: 30 seconds

    def set_timeout(self, timeout_ms):
        """
        Set the timeout for Z3 solver operations.
        
        Args:
            timeout_ms (int): Timeout in milliseconds
        """
        self.timeout_ms = timeout_ms
        logger.info(f"Z3 solver timeout set to {timeout_ms} ms")
        
    def get_solver(self, logic="QF_AUFLIA", name=None):
        """
        Get or create a Z3 solver with specified logic.
        
        Args:
            logic (str): SMT logic to use (default: QF_AUFLIA for arrays, uninterpreted functions, linear arithmetic)
            name (str): Optional name for the solver instance
            
        Returns:
            z3.Solver: Configured Z3 solver
        """
        solver_key = name if name else "default"
        
        if solver_key in self.solvers:
            # Reset the existing solver
            self.solvers[solver_key].reset()
        else:
            # Create a new solver
            self.solvers[solver_key] = Solver()
            
            # Set the logic
            self.solvers[solver_key].set(logic=logic)
            
            # Set timeout
            self.solvers[solver_key].set("timeout", self.timeout_ms)
        
        return self.solvers[solver_key]
    
    def check_satisfiability(self, formulas, logic="QF_AUFLIA", name=None):
        """
        Check if a set of formulas is satisfiable.
        
        Args:
            formulas (list): List of Z3 formulas to check
            logic (str): SMT logic to use
            name (str): Optional name for the solver instance
            
        Returns:
            tuple: (is_sat, model) where is_sat is a boolean and model is the Z3 model (or None)
        """
        solver = self.get_solver(logic, name)
        
        # Add all formulas to the solver
        for formula in formulas:
            solver.add(formula)
        
        # Check satisfiability
        result = solver.check()
        
        if result == sat:
            logger.info("Formula is satisfiable")
            return True, solver.model()
        elif result == unsat:
            logger.info("Formula is unsatisfiable")
            return False, None
        else:  # unknown
            logger.warning("Satisfiability unknown (timeout or undecidable)")
            return None, None
    
    def check_validity(self, formula, logic="QF_AUFLIA", name=None):
        """
        Check if a formula is valid (true for all interpretations).
        A formula is valid if its negation is unsatisfiable.
        
        Args:
            formula: Z3 formula to check
            logic (str): SMT logic to use
            name (str): Optional name for the solver instance
            
        Returns:
            tuple: (is_valid, counterexample) where is_valid is a boolean and 
                  counterexample is a Z3 model (or None)
        """
        # To check validity, we check the unsatisfiability of the negation
        solver = self.get_solver(logic, name)
        solver.add(Not(formula))
        
        result = solver.check()
        
        if result == unsat:
            logger.info("Formula is valid")
            return True, None
        elif result == sat:
            logger.info("Formula is not valid, counterexample found")
            return False, solver.model()
        else:  # unknown
            logger.warning("Validity unknown (timeout or undecidable)")
            return None, None
    
    def simplify_formula(self, formula):
        """
        Simplify a Z3 formula.
        
        Args:
            formula: Z3 formula to simplify
            
        Returns:
            Simplified Z3 formula
        """
        return simplify(formula)
    
    def get_unsat_core(self, assertions, logic="QF_AUFLIA", name=None):
        """
        Get the unsatisfiable core of a set of assertions.
        
        Args:
            assertions (list): List of (name, formula) tuples
            logic (str): SMT logic to use
            name (str): Optional name for the solver instance
            
        Returns:
            list: Names of assertions in the unsatisfiable core
        """
        solver = self.get_solver(logic, name)
        
        # Create tracked assertions
        tracked = []
        for name, formula in assertions:
            # Create a boolean variable for tracking
            tracker = Bool(f"track_{name}")
            solver.assert_and_track(formula, tracker)
            tracked.append((name, tracker))
        
        # Check satisfiability
        if solver.check() == unsat:
            # Get the unsat core
            core = solver.unsat_core()
            
            # Map the core back to the original assertion names
            result = []
            for name, tracker in tracked:
                if tracker in core:
                    result.append(name)
            
            return result
        else:
            logger.warning("Formula is satisfiable or unknown, no unsat core available")
            return []
    
    def get_smt2_string(self, formulas):
        """
        Convert Z3 formulas to SMT-LIB2 string format.
        
        Args:
            formulas (list): List of Z3 formulas
            
        Returns:
            str: SMT-LIB2 string representation
        """
        solver = self.get_solver()
        
        # Add all formulas to the solver
        for formula in formulas:
            solver.add(formula)
        
        # Convert to SMT-LIB2 string
        return solver.to_smt2()
    
    def parse_smt2_string(self, smt2_string):
        """
        Parse SMT-LIB2 string into Z3 formulas.
        
        Args:
            smt2_string (str): SMT-LIB2 string
            
        Returns:
            list: List of Z3 formulas
        """
        try:
            # Parse SMT-LIB2 string
            formulas = parse_smt2_string(smt2_string)
            return formulas
        except Z3Exception as e:
            logger.error(f"Error parsing SMT-LIB2 string: {e}")
            return []
    
    def evaluate_in_model(self, model, expr):
        """
        Evaluate an expression in a given model.
        
        Args:
            model: Z3 model
            expr: Z3 expression to evaluate
            
        Returns:
            Evaluated result
        """
        if model is None:
            logger.warning("Cannot evaluate expression: model is None")
            return None
        
        try:
            result = model.eval(expr, model_completion=True)
            
            # Convert to Python value if possible
            if is_int_value(result):
                return result.as_long()
            elif is_bool_value(result):
                return is_true(result)
            elif is_real_value(result):
                return float(result.as_decimal(10))
            else:
                return result
        except Z3Exception as e:
            logger.error(f"Error evaluating expression in model: {e}")
            return None
        
