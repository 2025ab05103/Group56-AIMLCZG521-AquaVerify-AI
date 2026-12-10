"""
Member 2 Module — Owner: KRISHNAGOPAL RAJAGOPAL NAIR (2025AA05451 | 2025aa05451@wilp.bits-pilani.ac.in)
Freshwater Reconciliation, Holding-Time & Physicochemical Validation Engine (Package: src.validation)
"""

from .reconciler import FreshwaterValidationEngine
from .standards import FRESHWATER_PARAMETER_SPECS, REGULATORY_GUIDELINE_CORPUS

__all__ = [
    "FRESHWATER_PARAMETER_SPECS",
    "FreshwaterValidationEngine",
    "REGULATORY_GUIDELINE_CORPUS",
]
