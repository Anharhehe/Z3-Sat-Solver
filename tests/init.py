"""
Test package for the program analysis and verification tool.
"""

import os
import sys

# Add the src directory to path to allow imports in test files
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))