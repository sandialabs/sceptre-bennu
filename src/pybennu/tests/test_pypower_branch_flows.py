"""PyPower provider serves branch flows from the real PYPOWER case9 solve."""

import math
from unittest.mock import MagicMock

import pytest

pypower_api = pytest.importorskip("pypower.api")
if isinstance(pypower_api, MagicMock):  # another test file mocked pypower first
    pytest.skip("pypower is mocked in this process", allow_module_level=True)

from pypower.api import case9, case14, ppoption, runpf  # noqa: E402
from pypower.idx_brch import PF, PT, QF, QT  # noqa: E402

import pybennu.providers.power.solvers.python_power as pp  # noqa: E402

FLOWS = (
    "current_from",
    "current",
    "source_mw",
    "source_mvar",
    "target_mw",
    "target_mvar",
)


@pytest.fixture
def solver():
    # case9 has 9 branches; branch 1 is bus 1 -> bus 4, no parallel lines
    return pp.PyPower("tcp://127.0.0.1:0", "tcp://127.0.0.1:0", case9())


def expected():
    results, ok = runpf(case9(), ppoption(VERBOSE=0, OUT_ALL=0))
    assert ok
    return results


def test_query_lists_flow_fields(solver):
    tags = solver.query()[len("ACK=") :].split(",")
    for field in FLOWS:
        assert f"branch-1_1-4.{field}" in tags


def test_read_matches_pypower(solver):
    res = expected()
    for i, row in enumerate(res["branch"]):
        name = f"branch-1_{int(row[0])}-{int(row[1])}"
        for field, col in (
            ("source_mw", PF),
            ("source_mvar", QF),
            ("target_mw", PT),
            ("target_mvar", QT),
        ):
            reply = solver.read(f"{name}.{field}")
            assert reply.startswith("ACK=")
            assert float(reply.split(":")[1]) == pytest.approx(row[col], rel=1e-6), i
    assert solver.read("branch-1_1-4.current").startswith("ACK=branch-1_1-4.current:")


def test_amps_hand_calc(solver):
    # branch 1-4 is at bus 1 (slack, 16.5 kV base, 1.04 pu) and bus 4 (345 kV)
    res = expected()
    row = res["branch"][0]
    vm_from, vm_to = res["bus"][0][7], res["bus"][3][7]
    amps_from = 1000 * math.hypot(row[PF], row[QF]) / (math.sqrt(3) * vm_from * 345.0)
    amps_to = 1000 * math.hypot(row[PT], row[QT]) / (math.sqrt(3) * vm_to * 345.0)
    el = solver.elements["branch"]["branch-1_1-4"]
    assert el["current_from"] == pytest.approx(amps_from, rel=1e-6)
    assert el["current"] == pytest.approx(amps_to, rel=1e-6)
    assert el["current_from"] > 100  # sane: a 345 kV line carrying ~70 MW


def test_out_of_service_branch_reads_zero_and_others_stay_live():
    # case9 does not converge with a line out of service, case14 does
    s = pp.PyPower("tcp://127.0.0.1:0", "tcp://127.0.0.1:0", case14())
    assert s.elements["branch"]["branch-1_9-10"]["source_mw"] != 0
    assert s.write({"branch-1_9-10.active": "false"}).startswith("ACK=")
    assert not s.elements["bus"]["bus-alert"]["active"]
    assert all(s.elements["branch"]["branch-1_9-10"][f] == 0 for f in FLOWS)
    assert s.elements["branch"]["branch-1_1-2"]["source_mw"] != 0
    msg = s._pack_data()  # published value of an out-of-service branch has no noise
    assert "branch-1_9-10.source_mw:0.0," in msg
    assert "branch-1_1-2.source_mw:0.0," not in msg


@pytest.mark.parametrize("field", FLOWS)
def test_flow_write_refused(solver, field):
    before = solver.elements["branch"]["branch-1_1-4"][field]
    reply = solver.write({f"branch-1_1-4.{field}": "5"})
    assert reply == f"ERR={field} is not writable for branch-1_1-4"
    assert solver.elements["branch"]["branch-1_1-4"][field] == before


def test_failed_first_solve_serves_zero(monkeypatch):
    monkeypatch.setattr(pp, "runpf", lambda system, options: (system, False))
    s = pp.PyPower("tcp://127.0.0.1:0", "tcp://127.0.0.1:0", case9())
    assert s.elements["bus"]["bus-alert"]["active"]
    assert s.elements["branch"]["branch-1_1-4"]["source_mw"] == 0.0
