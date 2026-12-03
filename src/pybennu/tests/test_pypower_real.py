"""Runs the installed PYPOWER for real (test_python_power_solve.py mocks it).

PYPOWER 5.1.19 imports numpy.in1d, which NumPy 2.4 removed, so `import pypower.api` failed on
Python 3.14. A subprocess keeps the real module clear of the MagicMock other tests put in sys.modules.
"""

import subprocess
import sys

import pytest

pytest.importorskip("pypower")


def test_runpf_case9_converges():
    code = (
        "from pypower.api import case9, ppoption, runpf\n"
        "_, ok = runpf(case9(), ppoption(VERBOSE=0, OUT_ALL=0))\n"
        "assert ok, 'case9 power flow did not converge'\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
