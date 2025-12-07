"""
SSA Converter module.
Transforms AST into Static Single Assignment form.
"""
from typing import Dict, List, Set, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
import copy

from src.parser.ast_nodes import (
    Program, Statement, Assignment, IfStatement, WhileLoop, ForLoop,
    AssertStatement, Expression, BinaryOp, UnaryOp, Variable, ArrayAccess,
    Number, Boolean
)


@dataclass
class SSAVariable:
    """Represents a variable in SSA form."""
    name: str
    version: int
    
    def __str__(self):
        return f"{self.name}_{self.version}"


@dataclass
class PhiFunction:
    """Represents a phi function in SSA form."""
    target: SSAVariable
    sources: List[SSAVariable]
    
    def __str__(self):
        sources_str = ", ".join(str(src) for src in self.sources)
        return f"{self.target} = φ({sources_str})"


@dataclass
class SSABasicBlock:
    """Represents a basic block in SSA form."""
    label: str  # This is now a required field
    statements: List[Any] = field(default_factory=list)
    phi_functions: List[PhiFunction] = field(default_factory=list)
    predecessors: List['SSABasicBlock'] = field(default_factory=list)
    successors: List['SSABasicBlock'] = field(default_factory=list)
    ssa_vars: Dict[str, int] = field(default_factory=dict)
    path_condition: Optional[Expression] = None
    
    def __init__(self, label: str, statements=None, phi_functions=None, 
                 predecessors=None, successors=None, ssa_vars=None, path_condition=None):
        self.label = label
        self.statements = statements if statements is not None else []
        self.phi_functions = phi_functions if phi_functions is not None else []
        self.predecessors = predecessors if predecessors is not None else []
        self.successors = successors if successors is not None else []
        self.ssa_vars = ssa_vars if ssa_vars is not None else {}
        self.path_condition = path_condition
    
    def __str__(self):
        result = f"Block {self.label}:\n"
        
        if self.phi_functions:
            result += "  Phi Functions:\n"
            for phi in self.phi_functions:
                result += f"    {phi}\n"
        
        if self.statements:
            result += "  Statements:\n"
            for stmt in self.statements:
                result += f"    {stmt}\n"
        
        if self.successors:
            result += "  Successors: " + ", ".join(block.label for block in self.successors) + "\n"
        
        return result


class SSAConverter:
    """Converts an AST to SSA form."""
    
    def __init__(self):
        self.counter = 0  # For generating unique block labels
        self.var_versions: Dict[str, int] = {}  # Current version of each variable
        self.blocks: List[SSABasicBlock] = []
        self.current_block: Optional[SSABasicBlock] = None
        self.var_defs: Dict[str, Dict[int, SSABasicBlock]] = {}

    def generate_label(self) -> str:
        """Generate a unique block label."""
        label = f"B{self.counter}"
        self.counter += 1
        return label
      
    def new_block(self) -> SSABasicBlock:
        """Create a new basic block."""
        block = SSABasicBlock(label=self.generate_label())
        self.blocks.append(block)
        return block
       
    def get_var_version(self, name: str) -> int:
        """Get the current version of a variable."""
        return self.var_versions.get(name, 0)
    
    def new_var_version(self, name: str) -> SSAVariable:
        """Create a new version of a variable."""
        version = self.get_var_version(name) + 1
        self.var_versions[name] = version
        
        # Record where this variable version is defined
        if name not in self.var_defs:
            self.var_defs[name] = {}
        self.var_defs[name][version] = self.current_block
        
        return SSAVariable(name, version)
    
    def get_current_var(self, name: str) -> SSAVariable:
        """Get the current version of a variable as an SSAVariable."""
        version = self.get_var_version(name)
        return SSAVariable(name, version)
    
    def convert_statement(self, stmt: Statement) -> None:
        """
        Convert a statement to SSA form.
        
        Args:
            stmt: The statement to convert
        """
        if isinstance(stmt, Assignment):
            self.convert_assignment(stmt)
        elif isinstance(stmt, IfStatement):
            self.convert_if_statement(stmt)
        elif isinstance(stmt, WhileLoop):
            self.convert_while_loop(stmt)
        elif isinstance(stmt, ForLoop):
            self.convert_for_loop(stmt)
        elif isinstance(stmt, AssertStatement):
            self.convert_assert_statement(stmt)
        else:
            raise ValueError(f"Unknown statement type: {type(stmt)}")
    
    def convert(self, program: Program) -> List[SSABasicBlock]:
        """
        Convert a program to SSA form.
        
        Args:
            program: The AST program to convert
            
        Returns:
            A list of SSA basic blocks
        """
        self.counter = 0
        self.var_versions = {}
        self.blocks = []
        self.var_defs = {}
        
        # Create the entry block
        self.current_block = self.new_block()
        
        # Convert each statement
        for stmt in program.statements:
            self.convert_statement(stmt)
        
        return self.blocks
    
    def convert_assignment(self, stmt: Assignment) -> None:
        """Convert an assignment to SSA form."""
        # Handle the right-hand side
        rhs = self.convert_expression(stmt.value)
        
        # Create a new version of the variable
        if isinstance(stmt.target, Variable):
            target = self.new_var_version(stmt.target.name)
            # Create a new Variable object using the SSA variable's string representation
            ssa_var = Variable(str(target))
            ssa_stmt = Assignment(ssa_var, rhs)
            self.current_block.statements.append(ssa_stmt)
        elif isinstance(stmt.target, ArrayAccess):
            # For array access, we need to handle the index expression
            index = self.convert_expression(stmt.target.index)
            
            # Get the current version of the array
            current_array_var = self.get_current_var(stmt.target.array.name)
            
            # Create a new version for the array
            new_array_var = self.new_var_version(stmt.target.array.name)
            
            # Create a new array access with the current array version
            array_var = Variable(str(new_array_var))
            target = ArrayAccess(array_var, index)
            
            ssa_stmt = Assignment(target, rhs)
            self.current_block.statements.append(ssa_stmt)

    def convert_if_statement(self, stmt: IfStatement) -> None:
        """Convert an if statement to SSA form with path conditions."""
        # Convert the condition
        condition = self.convert_expression(stmt.condition)

        # Create blocks for then, else, and merge
        then_block = self.new_block()
        else_block = self.new_block()
        merge_block = self.new_block()

        # Set path conditions
        then_block.path_condition = condition
        else_block.path_condition = UnaryOp('!', condition)

        # Rest of the conversion remains the same...
        
        # Set up control flow
        self.current_block.successors.append(then_block)
        self.current_block.successors.append(else_block)
        then_block.predecessors.append(self.current_block)
        else_block.predecessors.append(self.current_block)
        
        # Save the current variable versions
        saved_versions = self.var_versions.copy()
        
        # Process the then branch
        self.current_block = then_block
        for s in stmt.then_branch:
            self.convert_statement(s)
        then_versions = self.var_versions.copy()
        then_exit = self.current_block
        
        # Restore and process the else branch
        self.var_versions = saved_versions.copy()
        self.current_block = else_block
        for s in stmt.else_branch:
            self.convert_statement(s)
        else_versions = self.var_versions.copy()
        else_exit = self.current_block
        
        # Link exits to merge block
        then_exit.successors.append(merge_block)
        else_exit.successors.append(merge_block)
        merge_block.predecessors.append(then_exit)
        merge_block.predecessors.append(else_exit)
        
        # Create phi functions for variables modified in either branch
        self.current_block = merge_block
        
        # Find variables modified in either branch
        all_vars = set(then_versions.keys()) | set(else_versions.keys())
        for var_name in all_vars:
            then_ver = then_versions.get(var_name, saved_versions.get(var_name, 0))
            else_ver = else_versions.get(var_name, saved_versions.get(var_name, 0))
            
            if then_ver != saved_versions.get(var_name, 0) or else_ver != saved_versions.get(var_name, 0):
                # Variable was modified, create a phi function
                then_var = SSAVariable(var_name, then_ver)
                else_var = SSAVariable(var_name, else_ver)
                target = self.new_var_version(var_name)
                phi = PhiFunction(target, [then_var, else_var])
                merge_block.phi_functions.append(phi)
    
    def convert_while_loop(self, stmt: WhileLoop) -> None:
        """Convert a while loop to SSA form."""
        # Create blocks for header, body, and exit
        header_block = self.new_block()
        body_block = self.new_block()
        exit_block = self.new_block()
        
        # Connect current block to header
        self.current_block.successors.append(header_block)
        header_block.predecessors.append(self.current_block)
        
        # Save current variable versions before the loop
        pre_loop_versions = self.var_versions.copy()
        
        # First run header with pre-loop versions
        self.current_block = header_block
        condition = self.convert_expression(stmt.condition)
        
        # Connect header to body and exit
        header_block.successors.append(body_block)
        header_block.successors.append(exit_block)
        body_block.predecessors.append(header_block)
        exit_block.predecessors.append(header_block)
        
        # Process the body
        self.current_block = body_block
        for s in stmt.body:
            self.convert_statement(s)
        
        # Connect body back to header
        self.current_block.successors.append(header_block)
        header_block.predecessors.append(self.current_block)
        
        # Get post-loop versions
        post_loop_versions = self.var_versions.copy()
        
        # Create phi functions for variables modified in the loop
        modified_vars = {}
        for var_name, post_version in post_loop_versions.items():
            pre_version = pre_loop_versions.get(var_name, 0)
            if post_version != pre_version:
                # Variable was modified in the loop
                pre_var = SSAVariable(var_name, pre_version)
                post_var = SSAVariable(var_name, post_version)
                
                # Add phi function to the header
                target = self.new_var_version(var_name)
                phi = PhiFunction(target, [pre_var, post_var])
                header_block.phi_functions.insert(0, phi)  # Insert at beginning
                
                # Keep track of phi-modified variables
                modified_vars[var_name] = target.version
        
        # Update variables in the condition using phi results
        for var_name, phi_version in modified_vars.items():
            self.var_versions[var_name] = phi_version
        
        # Now that we have all phi functions defined, convert the condition again
        # to use the phi results for the next iteration
        header_condition = self.convert_expression(stmt.condition)
        
        # Continue from the exit block
        self.current_block = exit_block
        
        # Exit block should use the latest versions of variables
        for var_name, ver in modified_vars.items():
            self.var_versions[var_name] = ver
    
    def convert_for_loop(self, stmt: ForLoop) -> None:
        """Convert a for loop to SSA form."""
        # For loops can be rewritten as:
        # init;
        # while (condition) {
        #     body;
        #     update;
        # }
        
        # Convert the initialization
        self.convert_statement(stmt.init)
        
        # Create blocks for header, body, and exit
        header_block = self.new_block()
        body_block = self.new_block()
        exit_block = self.new_block()
        
        # Connect current block to header
        self.current_block.successors.append(header_block)
        header_block.predecessors.append(self.current_block)
        
        # Save current variable versions before the loop
        pre_loop_versions = self.var_versions.copy()
        
        # First run header with pre-loop versions
        self.current_block = header_block
        condition = self.convert_expression(stmt.condition)
        
        # Connect header to body and exit
        header_block.successors.append(body_block)
        header_block.successors.append(exit_block)
        body_block.predecessors.append(header_block)
        exit_block.predecessors.append(header_block)
        
        # Process the body
        self.current_block = body_block
        for s in stmt.body:
            self.convert_statement(s)
        
        # Process the update
        self.convert_statement(stmt.update)
        
        # Connect body back to header
        self.current_block.successors.append(header_block)
        header_block.predecessors.append(self.current_block)
        
        # Get post-loop versions
        post_loop_versions = self.var_versions.copy()
        
        # Create phi functions for variables modified in the loop
        modified_vars = {}
        for var_name, post_version in post_loop_versions.items():
            pre_version = pre_loop_versions.get(var_name, 0)
            if post_version != pre_version:
                # Variable was modified in the loop
                pre_var = SSAVariable(var_name, pre_version)
                post_var = SSAVariable(var_name, post_version)
                
                # Add phi function to the header
                target = self.new_var_version(var_name)
                phi = PhiFunction(target, [pre_var, post_var])
                header_block.phi_functions.insert(0, phi)  # Insert at beginning
                
                # Keep track of phi-modified variables
                modified_vars[var_name] = target.version
        
        # Update variables in the condition using phi results
        for var_name, phi_version in modified_vars.items():
            self.var_versions[var_name] = phi_version
        
        # Now that we have all phi functions defined, convert the condition again
        # to use the phi results for the next iteration
        header_condition = self.convert_expression(stmt.condition)
        
        # Continue from the exit block
        self.current_block = exit_block
        
        # Exit block should use the latest versions of variables
        for var_name, ver in modified_vars.items():
            self.var_versions[var_name] = ver
    
    def convert_assert_statement(self, stmt: AssertStatement) -> None:
        """Convert an assert statement to SSA form."""
        condition = self.convert_expression(stmt.condition)
        ssa_stmt = AssertStatement(condition)
        self.current_block.statements.append(ssa_stmt)
    
    def convert_expression(self, expr: Expression) -> Expression:
        """
        Convert an expression to SSA form.
        
        Args:
            expr: The expression to convert
            
        Returns:
            The converted expression
        """
        if isinstance(expr, BinaryOp):
            left = self.convert_expression(expr.left)
            right = self.convert_expression(expr.right)
            return BinaryOp(left, expr.operator, right)
        
        elif isinstance(expr, UnaryOp):
            operand = self.convert_expression(expr.expr)
            return UnaryOp(expr.operator, operand)
        
        elif isinstance(expr, Variable):
            # Replace variable with its current SSA version
            ssa_var = self.get_current_var(expr.name)
            return Variable(str(ssa_var))
        
        elif isinstance(expr, ArrayAccess):
            # Convert the index expression
            index = self.convert_expression(expr.index)
            # Use the current version of the array
            ssa_array = self.get_current_var(expr.array.name)
            # Create a new Variable using the SSA variable's string representation
            array_var = Variable(str(ssa_array))
            return ArrayAccess(array_var, index)
        
        elif isinstance(expr, (Number, Boolean)):
            # These are already in the right form
            return copy.deepcopy(expr)
        
        else:
            raise ValueError(f"Unknown expression type: {type(expr)}")
        

        