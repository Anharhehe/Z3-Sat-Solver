"""
GUI modules for the formal methods verifier.
"""

from src.gui.main_window import MainWindow
from src.gui.verification_tab import VerificationTab
from src.gui.equivalence_tab import EquivalenceTab
from src.gui.ssa_view import SSAView
from src.gui.cfg_view import CFGView
from src.gui.results_view import ResultsView

__all__ = [
    'MainWindow',
    'VerificationTab',
    'EquivalenceTab',
    'SSAView',
    'CFGView',
    'ResultsView'
]