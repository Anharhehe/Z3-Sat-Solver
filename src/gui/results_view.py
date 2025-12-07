"""
Results view module for displaying verification results.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, 
    QTextEdit, QTabWidget, QScrollArea, QPushButton, QGridLayout, 
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtCore import Qt
import logging

logger = logging.getLogger(__name__)

class ResultsView(QWidget):
    """
    Widget for displaying verification results.
    """
    
    def __init__(self):
        """Initialize the results view."""
        super().__init__()
        
        # Create the layout
        self.init_ui()
        
        logger.info("Results view initialized")
    
    def init_ui(self):
        """Initialize the UI components."""
        # Main layout
        layout = QVBoxLayout(self)
        
        # Overall status display
        self.status_label = QLabel("Verification Status: Not verified")
        self.status_label.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(self.status_label)
        
        # Create tab widget for viewing different results
        self.tabs = QTabWidget()
        
        # Summary tab
        self.summary_widget = QWidget()
        self.summary_layout = QVBoxLayout(self.summary_widget)
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_layout.addWidget(self.summary_text)
        self.tabs.addTab(self.summary_widget, "Summary")
        
        # Assertions tab
        self.assertions_widget = QScrollArea()
        self.assertions_widget.setWidgetResizable(True)
        self.assertions_content = QWidget()
        self.assertions_layout = QVBoxLayout(self.assertions_content)
        self.assertions_widget.setWidget(self.assertions_content)
        self.tabs.addTab(self.assertions_widget, "Assertions")
        
        # Model tab for viewing variable values
        self.model_widget = QWidget()
        self.model_layout = QVBoxLayout(self.model_widget)
        self.model_table = QTableWidget(0, 2)
        self.model_table.setHorizontalHeaderLabels(["Variable", "Value"])
        self.model_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.model_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.model_layout.addWidget(self.model_table)
        self.tabs.addTab(self.model_widget, "Model")
        
        layout.addWidget(self.tabs)
    
    def display_verification_results(self, verification_result):
        """
        Display verification results.
        
        Args:
            verification_result: Dictionary containing verification results
        """
        try:
            logger.info("Displaying verification results")
            
            # Update overall status based on satisfiability
            if "error" in verification_result:
                self.status_label.setText(f"Verification Status: Error - {verification_result['error']}")
                self.status_label.setStyleSheet("color: red")
            elif verification_result.get("satisfiable", False):
                # Check if all assertions were verified
                assertions = verification_result.get("assertions", [])
                all_verified = all(a.get("verified", False) for a in assertions) if assertions else True

                if all_verified:
                    self.status_label.setText("Verification Status: All assertions verified")
                    self.status_label.setStyleSheet("color: green")
                else:
                    self.status_label.setText("Verification Status: Some assertions failed")
                    self.status_label.setStyleSheet("color: orange")
            else:
                self.status_label.setText("Verification Status: Program constraints unsatisfiable")
                self.status_label.setStyleSheet("color: red")

            # Update summary
            self._update_summary(verification_result)

            # Update assertions
            self._update_assertions(verification_result.get("assertions", []))

            # Update model
            self._update_model(verification_result.get("model", {}))

        except Exception as e:
            logger.error(f"Error displaying verification results: {str(e)}", exc_info=True)
            self.summary_text.setText(f"Error displaying results: {str(e)}")

    def _update_summary(self, verification_result):
        """Update the summary tab with verification result information."""
        summary = ""

        # Display overall status
        if verification_result.get("satisfiable", False):
            summary += "✅ Program constraints are satisfiable\n\n"
        else:
            summary += "❌ Program constraints are unsatisfiable\n\n"
            if "error" in verification_result:
                summary += f"Error: {verification_result['error']}\n\n"
        
        # Display assertion summary
        assertions = verification_result.get("assertions", [])
        if assertions:
            verified_count = sum(1 for a in assertions if a.get("verified", False))
            total_count = len(assertions)
            
            summary += f"Assertions: {verified_count} of {total_count} verified\n\n"
            
            for i, assertion in enumerate(assertions):
                is_verified = assertion.get("verified", False)
                status = "✅" if is_verified else "❌"
                expression = assertion.get("expression", "Unknown")
                summary += f"{status} Assertion {i+1}: {expression}\n"
                
                if not is_verified and "counterexample" in assertion:
                    summary += "  Counterexample exists (see Assertions tab for details)\n"
        else:
            summary += "No assertions to verify\n"
        
        self.summary_text.setText(summary)
    
    def _update_assertions(self, assertions):
        """Update the assertions tab with detailed assertion information."""
        # Clear previous content
        while self.assertions_layout.count():
            item = self.assertions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        if not assertions:
            label = QLabel("No assertions to display")
            self.assertions_layout.addWidget(label)
            return
        
        # Add each assertion
        for i, assertion in enumerate(assertions):
            assertion_group = QGroupBox(f"Assertion {i+1}")
            assertion_layout = QVBoxLayout(assertion_group)
            
            # Expression
            expr_label = QLabel(f"Expression: {assertion.get('expression', 'Unknown')}")
            expr_label.setWordWrap(True)
            assertion_layout.addWidget(expr_label)
            
            # Status
            is_verified = assertion.get("verified", False)
            status_label = QLabel("Status: " + ("Verified ✅" if is_verified else "Failed ❌"))
            status_label.setStyleSheet("color: " + ("green" if is_verified else "red"))
            status_label.setFont(QFont("Arial", 10, QFont.Bold))
            assertion_layout.addWidget(status_label)
            
            if is_verified:
                example_group = QGroupBox("Example Values")
                example_layout = QGridLayout(example_group)
                
                # Add example values
                example = assertion.get("example", {})
                row = 0
                for var, value in example.items():
                    if var != "arrays":  # Handle arrays separately
                        example_layout.addWidget(QLabel(var), row, 0)
                        example_layout.addWidget(QLabel(str(value)), row, 1)
                        row += 1
                
                if not example:
                    example_layout.addWidget(QLabel("No example values available"), 0, 0, 1, 2)
                
                assertion_layout.addWidget(example_group)
            else:
                # Counterexample
                counterexample_group = QGroupBox("Counterexample")
                counterexample_layout = QGridLayout(counterexample_group)
                
                counterexample = assertion.get("counterexample", {})
                row = 0
                for var, value in counterexample.items():
                    if var != "arrays":  # Handle arrays separately
                        counterexample_layout.addWidget(QLabel(var), row, 0)
                        counterexample_layout.addWidget(QLabel(str(value)), row, 1)
                        row += 1
                
                if "arrays" in counterexample:
                    arrays = counterexample["arrays"]
                    for array_name, indices in arrays.items():
                        for idx, val in indices.items():
                            var_name = f"{array_name}[{idx}]"
                            counterexample_layout.addWidget(QLabel(var_name), row, 0)
                            counterexample_layout.addWidget(QLabel(str(val)), row, 1)
                            row += 1
                
                if not counterexample:
                    counterexample_layout.addWidget(QLabel("No counterexample available"), 0, 0, 1, 2)
                
                assertion_layout.addWidget(counterexample_group)
                
                # Additional counterexamples
                additional = assertion.get("additional_counterexamples", [])
                if additional:
                    additional_button = QPushButton(f"Show {len(additional)} Additional Counterexample(s)")
                    additional_button.setCheckable(True)
                    
                    additional_widget = QWidget()
                    additional_layout = QVBoxLayout(additional_widget)
                    additional_widget.setVisible(False)
                    
                    for j, example in enumerate(additional):
                        example_group = QGroupBox(f"Counterexample {j+2}")
                        example_layout = QGridLayout(example_group)
                        
                        row = 0
                        for var, value in example.items():
                            if var != "arrays":
                                example_layout.addWidget(QLabel(var), row, 0)
                                example_layout.addWidget(QLabel(str(value)), row, 1)
                                row += 1
                        
                        if "arrays" in example:
                            arrays = example["arrays"]
                            for array_name, indices in arrays.items():
                                for idx, val in indices.items():
                                    var_name = f"{array_name}[{idx}]"
                                    example_layout.addWidget(QLabel(var_name), row, 0)
                                    example_layout.addWidget(QLabel(str(val)), row, 1)
                                    row += 1
                        
                        additional_layout.addWidget(example_group)
                    
                    # Connect button to show/hide additional counterexamples
                    additional_button.toggled.connect(lambda checked, w=additional_widget: w.setVisible(checked))
                    
                    assertion_layout.addWidget(additional_button)
                    assertion_layout.addWidget(additional_widget)
            
            self.assertions_layout.addWidget(assertion_group)
        
        # Add stretch to push everything to the top
        self.assertions_layout.addStretch()
    
    def _update_model(self, model):
        """Update the model tab with variable values."""
        self.model_table.setRowCount(0)
        
        if not model:
            self.model_table.setRowCount(1)
            self.model_table.setSpan(0, 0, 1, 2)
            item = QTableWidgetItem("No model available")
            item.setTextAlignment(Qt.AlignCenter)
            self.model_table.setItem(0, 0, item)
            return
        
        # Add regular variables
        for var, value in model.items():
            if var != "arrays":
                row = self.model_table.rowCount()
                self.model_table.insertRow(row)
                self.model_table.setItem(row, 0, QTableWidgetItem(var))
                self.model_table.setItem(row, 1, QTableWidgetItem(str(value)))
        
        # Add array variables
        if "arrays" in model:
            arrays = model["arrays"]
            for array_name, indices in arrays.items():
                for idx, val in indices.items():
                    row = self.model_table.rowCount()
                    self.model_table.insertRow(row)
                    self.model_table.setItem(row, 0, QTableWidgetItem(f"{array_name}[{idx}]"))
                    self.model_table.setItem(row, 1, QTableWidgetItem(str(val)))
        
        # Sort by variable name
        self.model_table.sortItems(0)

    def display_equivalence_results(self, equivalence_result):
        """
        Display equivalence checking results.

        Args:
            equivalence_result: Dictionary containing equivalence checking results
        """
        try:
            logger.info("Displaying equivalence results")

            # Update overall status based on equivalence
            if "error" in equivalence_result:
                self.status_label.setText(f"Equivalence Status: Error - {equivalence_result['error']}")
                self.status_label.setStyleSheet("color: red")
            elif equivalence_result.get("constraints_satisfiable", False) == False:
                self.status_label.setText("Equivalence Status: Program constraints unsatisfiable")
                self.status_label.setStyleSheet("color: red")
            elif equivalence_result.get("equivalent", False):
                self.status_label.setText("Equivalence Status: Programs are equivalent")
                self.status_label.setStyleSheet("color: green")
            else:
                self.status_label.setText("Equivalence Status: Programs are not equivalent")
                self.status_label.setStyleSheet("color: orange")

            # Update summary
            self._update_equivalence_summary(equivalence_result)

            # Update model with example if programs are equivalent
            if equivalence_result.get("equivalent", False):
                self._update_model(equivalence_result.get("example", {}).get("inputs", {}))
            # Or update with counterexample if not equivalent
            elif "counterexample" in equivalence_result:
                self._update_equivalence_counterexample(equivalence_result)

        except Exception as e:
            logger.error(f"Error displaying equivalence results: {str(e)}", exc_info=True)
            self.summary_text.setText(f"Error displaying results: {str(e)}")

    def _update_equivalence_summary(self, equivalence_result):
        """Update the summary tab with equivalence result information."""
        summary = ""

        # Display overall status
        if equivalence_result.get("constraints_satisfiable", False) == False:
            summary += "❌ Combined program constraints are unsatisfiable\n\n"
            if "error" in equivalence_result:
                summary += f"Error: {equivalence_result['error']}\n\n"
            return

        if equivalence_result.get("equivalent", False):
            summary += "✅ Programs are equivalent for the specified output variables\n\n"

            # Show example values where both programs produce the same output
            example = equivalence_result.get("example", {})
            if example:
                summary += "Example values where both programs produce the same output:\n"

                # Display input values
                inputs = example.get("inputs", {})
                if inputs:
                    summary += "\nInputs:\n"
                    for var, value in inputs.items():
                        summary += f"  {var} = {value}\n"

                # Display output values
                outputs = example.get("outputs", {})
                if outputs:
                    summary += "\nOutputs:\n"
                    for var, value in outputs.items():
                        if var != "arrays":
                            summary += f"  {var} = {value}\n"

                    # Display array outputs if any
                    if "arrays" in outputs:
                        for array_name, indices in outputs["arrays"].items():
                            for idx, value in indices.items():
                                summary += f"  {array_name}[{idx}] = {value}\n"
        else:
            summary += "❌ Programs are not equivalent for the specified output variables\n\n"

            # Show a counterexample
            counterexample = equivalence_result.get("counterexample", {})
            if counterexample:
                summary += "Counterexample where programs produce different outputs:\n"

                # Display input values
                inputs = counterexample.get("inputs", {})
                if inputs:
                    summary += "\nInputs:\n"
                    for var, value in inputs.items():
                        summary += f"  {var} = {value}\n"

                # Display output values from both programs
                prog1 = counterexample.get("program1", {})
                prog2 = counterexample.get("program2", {})

                if prog1 or prog2:
                    summary += "\nOutputs:\n"

                    # Find all output variables across both programs
                    all_vars = set(prog1.keys()).union(set(prog2.keys()))
                    all_vars.discard("arrays")  # Handle arrays separately

                    for var in all_vars:
                        val1 = prog1.get(var, "undefined")
                        val2 = prog2.get(var, "undefined")

                        if val1 != val2:
                            summary += f"  {var} = {val1} (Program 1) ≠ {val2} (Program 2)\n"
                        else:
                            summary += f"  {var} = {val1} (same in both programs)\n"

                    # Handle arrays
                    if "arrays" in prog1 or "arrays" in prog2:
                        prog1_arrays = prog1.get("arrays", {})
                        prog2_arrays = prog2.get("arrays", {})

                        all_arrays = set(prog1_arrays.keys()).union(set(prog2_arrays.keys()))

                        for array_name in all_arrays:
                            array1 = prog1_arrays.get(array_name, {})
                            array2 = prog2_arrays.get(array_name, {})

                            all_indices = set(array1.keys()).union(set(array2.keys()))

                            for idx in all_indices:
                                val1 = array1.get(idx, "undefined")
                                val2 = array2.get(idx, "undefined")

                                if val1 != val2:
                                    summary += f"  {array_name}[{idx}] = {val1} (Program 1) ≠ {val2} (Program 2)\n"
                                else:
                                    summary += f"  {array_name}[{idx}] = {val1} (same in both programs)\n"

                # Mention additional counterexamples if any
                additional = equivalence_result.get("additional_counterexamples", [])
                if additional:
                    summary += f"\nThere are {len(additional)} additional counterexample(s) available.\n"

        self.summary_text.setText(summary)

    def _update_equivalence_counterexample(self, equivalence_result):
        """Update the assertions tab with counterexample information for equivalence checking."""
        # Clear previous content
        while self.assertions_layout.count():
            item = self.assertions_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        # Rename the tab to "Counterexamples"
        self.tabs.setTabText(1, "Counterexamples")

        counterexample = equivalence_result.get("counterexample", {})
        if not counterexample:
            label = QLabel("No counterexample available")
            self.assertions_layout.addWidget(label)
            return

        # Main counterexample
        ce_group = QGroupBox("Counterexample")
        ce_layout = QVBoxLayout(ce_group)

        # Input values
        input_group = QGroupBox("Inputs")
        input_layout = QGridLayout(input_group)

        inputs = counterexample.get("inputs", {})
        row = 0
        for var, value in inputs.items():
            input_layout.addWidget(QLabel(var), row, 0)
            input_layout.addWidget(QLabel(str(value)), row, 1)
            row += 1

        if not inputs:
            input_layout.addWidget(QLabel("No input values"), 0, 0, 1, 2)

        ce_layout.addWidget(input_group)

        # Output values in tabular format
        output_group = QGroupBox("Outputs")
        output_layout = QVBoxLayout(output_group)

        output_table = QTableWidget()
        output_table.setColumnCount(3)
        output_table.setHorizontalHeaderLabels(["Variable", "Program 1", "Program 2"])
        output_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        prog1 = counterexample.get("program1", {})
        prog2 = counterexample.get("program2", {})

        # Regular variables
        all_vars = set(prog1.keys()).union(set(prog2.keys()))
        all_vars.discard("arrays")  # Handle arrays separately

        output_table.setRowCount(len(all_vars))
        row = 0
        for var in all_vars:
            val1 = prog1.get(var, "undefined")
            val2 = prog2.get(var, "undefined")

            output_table.setItem(row, 0, QTableWidgetItem(var))
            output_table.setItem(row, 1, QTableWidgetItem(str(val1)))
            output_table.setItem(row, 2, QTableWidgetItem(str(val2)))

            # Highlight differences
            if val1 != val2:
                for col in range(1, 3):
                    item = output_table.item(row, col)
                    item.setBackground(QColor(255, 200, 200))

            row += 1

        # Array variables
        prog1_arrays = prog1.get("arrays", {})
        prog2_arrays = prog2.get("arrays", {})

        if prog1_arrays or prog2_arrays:
            all_arrays = set(prog1_arrays.keys()).union(set(prog2_arrays.keys()))

            for array_name in all_arrays:
                array1 = prog1_arrays.get(array_name, {})
                array2 = prog2_arrays.get(array_name, {})

                all_indices = set(array1.keys()).union(set(array2.keys()))

                for idx in all_indices:
                    val1 = array1.get(idx, "undefined")
                    val2 = array2.get(idx, "undefined")

                    output_table.insertRow(row)
                    output_table.setItem(row, 0, QTableWidgetItem(f"{array_name}[{idx}]"))
                    output_table.setItem(row, 1, QTableWidgetItem(str(val1)))
                    output_table.setItem(row, 2, QTableWidgetItem(str(val2)))

                    # Highlight differences
                    if val1 != val2:
                        for col in range(1, 3):
                            item = output_table.item(row, col)
                            item.setBackground(QColor(255, 200, 200))

                    row += 1

        output_layout.addWidget(output_table)
        ce_layout.addWidget(output_group)

        self.assertions_layout.addWidget(ce_group)

        # Additional counterexamples
        additional = equivalence_result.get("additional_counterexamples", [])
        if additional:
            additional_button = QPushButton(f"Show {len(additional)} Additional Counterexample(s)")
            additional_button.setCheckable(True)

            additional_widget = QWidget()
            additional_layout = QVBoxLayout(additional_widget)
            additional_widget.setVisible(False)

            for i, example in enumerate(additional):
                example_group = QGroupBox(f"Counterexample {i + 2}")
                example_layout = QVBoxLayout(example_group)

                # Inputs
                example_inputs = QGroupBox("Inputs")
                example_inputs_layout = QGridLayout(example_inputs)

                inputs = example.get("inputs", {})
                row = 0
                for var, value in inputs.items():
                    example_inputs_layout.addWidget(QLabel(var), row, 0)
                    example_inputs_layout.addWidget(QLabel(str(value)), row, 1)
                    row += 1

                if not inputs:
                    example_inputs_layout.addWidget(QLabel("No input values"), 0, 0, 1, 2)

                example_layout.addWidget(example_inputs)

                # Outputs
                example_outputs = QGroupBox("Outputs")
                example_outputs_layout = QGridLayout(example_outputs)

                prog1 = example.get("program1", {})
                prog2 = example.get("program2", {})

                row = 0
                all_vars = set(prog1.keys()).union(set(prog2.keys()))
                all_vars.discard("arrays")

                for var in all_vars:
                    val1 = prog1.get(var, "undefined")
                    val2 = prog2.get(var, "undefined")

                    example_outputs_layout.addWidget(QLabel(var), row, 0)
                    val1_label = QLabel(str(val1))
                    val2_label = QLabel(str(val2))

                    if val1 != val2:
                        val1_label.setStyleSheet("background-color: #ffcccc;")
                        val2_label.setStyleSheet("background-color: #ffcccc;")

                    example_outputs_layout.addWidget(val1_label, row, 1)
                    example_outputs_layout.addWidget(val2_label, row, 2)
                    row += 1

                # Arrays
                prog1_arrays = prog1.get("arrays", {})
                prog2_arrays = prog2.get("arrays", {})

                if prog1_arrays or prog2_arrays:
                    all_arrays = set(prog1_arrays.keys()).union(set(prog2_arrays.keys()))

                    for array_name in all_arrays:
                        array1 = prog1_arrays.get(array_name, {})
                        array2 = prog2_arrays.get(array_name, {})

                        all_indices = set(array1.keys()).union(set(array2.keys()))

                        for idx in all_indices:
                            val1 = array1.get(idx, "undefined")
                            val2 = array2.get(idx, "undefined")

                            example_outputs_layout.addWidget(QLabel(f"{array_name}[{idx}]"), row, 0)
                            val1_label = QLabel(str(val1))
                            val2_label = QLabel(str(val2))

                            if val1 != val2:
                                val1_label.setStyleSheet("background-color: #ffcccc;")
                                val2_label.setStyleSheet("background-color: #ffcccc;")

                            example_outputs_layout.addWidget(val1_label, row, 1)
                            example_outputs_layout.addWidget(val2_label, row, 2)
                            row += 1

                example_layout.addWidget(example_outputs)
                additional_layout.addWidget(example_group)

            # Connect button to show/hide additional counterexamples
            additional_button.toggled.connect(lambda checked, w=additional_widget: w.setVisible(checked))

            self.assertions_layout.addWidget(additional_button)
            self.assertions_layout.addWidget(additional_widget)

        # Add stretch to push everything to the top
        self.assertions_layout.addStretch()