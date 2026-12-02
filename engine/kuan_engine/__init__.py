"""KUAN scientific engine.

Pure Python package (NumPy + SciPy). It must not import web, database or UI code (NFR-MNT-001).
Everything produced from the built-in CALC-01 benchmark is software-test data and is labelled as such.
"""

ENGINE_VERSION = "0.2.0"
MODEL_VERSION = "0.1.0"  # conceptual model + method version recorded in response scenarios and manifests

__all__ = ["ENGINE_VERSION", "MODEL_VERSION"]
