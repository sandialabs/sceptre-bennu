"""End-to-end check of the OpenDSS solver against the installed opendssdirect.py.

The solver uses the legacy callable API (dss.Generators.kW(x), dss.Transformers.Wdg(n), ...), which
opendssdirect.py 0.8/0.9 deprecate/reshape, so a version bump must prove this still works.
"""

import base64
import json
import os

import pytest

pytest.importorskip("opendssdirect")

try:  # the SWIG endpoint extension is only present in a built tree; the solver never uses it here
    import pybennu.distributed.swig._Endpoint  # noqa: F401
except ImportError:
    import sys
    from unittest import mock

    sys.modules["pybennu.distributed.swig._Endpoint"] = mock.MagicMock()

from pybennu.distributed.provider import Provider
from pybennu.providers.power import PowerSolverError
from pybennu.providers.power.solvers.opendss import OpenDSS

# the solver must not use deprecated opendssdirect API (run_command, Iterator, ...)
pytestmark = pytest.mark.filterwarnings("error::DeprecationWarning")

CIRCUIT = """\
clear
New Circuit.t basekv=138 bus1=src pu=1.02 R1=1.2 X1=7 R0=2 X0=10
New Transformer.sub phases=3 windings=2 buses=(src.1.2.3,lv.1.2.3.0) conns=(delta,wye) kvs=(138,12.47) kvas=(20000,20000) xhl=7.5 numtaps=16
New Line.l1 phases=3 bus1=lv bus2=ld length=1 units=km r1=0.3 x1=0.15 r0=1 x0=0.5 c1=0 c0=0
New Generator.g1 phases=3 bus1=ld kv=12.47 kw=1000 pf=1
New Load.ld1 phases=3 bus1=ld kv=12.47 kw=500 pf=0.95
New Capacitor.cap1 phases=3 bus1=ld kv=12.47 kvar=300
set voltagebases=[138 12.47]
calcv
"""


# A PV inverter under volt/var control and a disabled single-phase capacitor on phase 2.
INVERTER_CIRCUIT = CIRCUIT.replace(
    "set voltagebases",
    """New XYCurve.aa npts=6 Yarray=[9 9 9 9 9 9] XArray=[7 7 7 7 7 7]
New XYCurve.vv npts=6 Yarray=[1 1 0 0 -1 -1] XArray=[0.5 0.92 0.98 1.02 1.08 1.5]
New XYCurve.zz npts=6 Yarray=[8 8 8 8 8 8] XArray=[6 6 6 6 6 6]
New PVSystem.pv1 phases=3 bus1=ld kv=12.47 kVA=500 Pmpp=400
New InvControl.ic1 PVSystemList=[pv1] Mode=VOLTVAR vvc_curve1=vv RefReactivePower={ref}
New Capacitor.cap2 phases=1 bus1=ld.2 kv=7.2 kvar=100 enabled=no
set voltagebases""",
)


def make_solver(tmp_path, monkeypatch, circuit=CIRCUIT, clear_circuit="disabled"):
    monkeypatch.setattr(Provider, "__init__", lambda self, *a, **k: None)  # no sockets
    dss_file = tmp_path / "ckt.dss"
    dss_file.write_text(circuit)
    return OpenDSS(
        "",
        "",
        str(dss_file),
        debug=False,
        clear_circuit=clear_circuit,
        jitter="disabled",
    )


@pytest.fixture
def solver(tmp_path, monkeypatch):
    return make_solver(tmp_path, monkeypatch)


def _ack(reply):
    assert reply.startswith("ACK="), reply
    return reply[4:]


def _val(solver, tag):
    return _ack(solver.read(tag))


def test_create_and_query(solver):
    tags = _ack(solver.query()).split(",")
    assert any(t.startswith("generator_g1.") for t in tags)
    assert any(t.startswith("load_ld1.") for t in tags)
    assert any(t.startswith("transformer_sub.") for t in tags)
    assert any(t.startswith("shunt_cap1.") for t in tags)
    assert any(t.startswith("branch_l1.") for t in tags)


def test_write_resolves_and_reads_back(solver):
    assert solver.write({"generator_g1.active_power_output": "2000"}).startswith("ACK")
    assert float(_val(solver, "generator_g1.active_power_output")) == pytest.approx(
        2000
    )
    assert solver.write({"load_ld1.active": "false"}).startswith("ACK")
    assert _val(solver, "load_ld1.active") == "false"
    assert solver.write({"transformer_sub.tap_setting_wdg2": "1.05"}).startswith("ACK")
    assert float(_val(solver, "transformer_sub.tap_setting_wdg2")) == pytest.approx(
        1.05
    )
    assert solver.write({"shunt_cap1.active": "false"}).startswith("ACK")
    assert _val(solver, "shunt_cap1.active") == "false"
    assert solver.write({"branch_l1.active": "false"}).startswith("ACK")
    assert _val(solver, "branch_l1.active") == "false"


@pytest.mark.parametrize(("ref", "expected"), [("VARMAX", "2"), ("VARAVAL", "3")])
def test_inverter_volt_var_settings(tmp_path, monkeypatch, ref, expected):
    # opendssdirect 0.9 reports Mode as 'Voltvar' and RefReactivePower as VARMAX/VARAVAL
    solver = make_solver(tmp_path, monkeypatch, INVERTER_CIRCUIT.format(ref=ref))
    assert _val(solver, "inverter_pv1.controller_name") == "ic1"
    assert _val(solver, "inverter_pv1.volt_var_enable") == "true"
    assert _val(solver, "inverter_pv1.volt_var_curve_name") == "vv"
    assert _val(solver, "inverter_pv1.volt_var_reference") == expected


def test_inverter_curve_points_read_from_xycurve(tmp_path, monkeypatch):
    # the volt/var curve is found by iterating dss.XYCurves, at create and at every update
    solver = make_solver(tmp_path, monkeypatch, INVERTER_CIRCUIT.format(ref="VARMAX"))
    volts = [0.5, 0.92, 0.98, 1.02, 1.08, 1.5]
    vars_ = [1, 1, 0, 0, -1, -1]
    for i, (v, q) in enumerate(zip(volts, vars_), 1):
        assert float(_val(solver, f"inverter_pv1.curve_volt_pt_{i}")) == pytest.approx(
            v
        )
        assert float(_val(solver, f"inverter_pv1.curve_var_pt_{i}")) == pytest.approx(q)


def test_inverter_curve_points_refresh_on_update(tmp_path, monkeypatch):
    solver = make_solver(tmp_path, monkeypatch, INVERTER_CIRCUIT.format(ref="VARMAX"))
    solver._OpenDSS__run_command(
        "edit xycurve.vv xarray=[0.4 0.8 0.9 1.1 1.2 1.6] yarray=[2 2 0 0 -2 -2]"
    )
    solver._OpenDSS__solve()
    assert float(_val(solver, "inverter_pv1.curve_volt_pt_6")) == pytest.approx(1.6)
    assert float(_val(solver, "inverter_pv1.curve_var_pt_1")) == pytest.approx(2)


def test_disabled_capacitor_phases_from_bus(tmp_path, monkeypatch):
    # NodeOrder() raises on a disabled element under opendssdirect 0.9; phases come from bus1
    solver = make_solver(tmp_path, monkeypatch, INVERTER_CIRCUIT.format(ref="VARMAX"))
    phases = json.loads(base64.b64decode(_val(solver, "shunt_cap2.phases")[2:-1]))
    assert phases == {"p1": False, "p2": True, "p3": False, "pn": False}


def test_clear_circuit_round_trip(tmp_path, monkeypatch):
    # the solver saves the circuit, clears it, and compiles the saved copy before each write
    solver = make_solver(tmp_path, monkeypatch, clear_circuit="enabled")
    solver._OpenDSS__compile_circuit()
    assert float(_val(solver, "generator_g1.active_power_output")) == pytest.approx(
        1000
    )


# Two of each class: SetActiveElement does not move the class interface (dss.Generators, ...), so
# class-interface reads/writes used to land on the last element created.
TWO_CIRCUIT = CIRCUIT.replace(
    "set voltagebases",
    """New Transformer.sub2 phases=3 windings=2 buses=(src.1.2.3,lv2.1.2.3.0) conns=(delta,wye) kvs=(138,12.47) kvas=(10000,10000) xhl=6 numtaps=16
New Line.l2 phases=3 bus1=lv2 bus2=ld length=2 units=km r1=0.6 x1=0.3 r0=1 x0=0.5 c1=0 c0=0
New Generator.g2 phases=3 bus1=ld kv=12.47 kw=300 pf=1
New Load.ld2 phases=3 bus1=ld kv=12.47 kw=200 pf=0.95
New Capacitor.cap2 phases=3 bus1=ld kv=12.47 kvar=150
New PVSystem.pv1 phases=3 bus1=ld kv=12.47 kVA=500 Pmpp=400
New PVSystem.pv2 phases=3 bus1=ld kv=12.47 kVA=250 Pmpp=200
set voltagebases""",
)


@pytest.fixture
def two_solver(tmp_path, monkeypatch):
    return make_solver(tmp_path, monkeypatch, TWO_CIRCUIT)


def test_two_elements_created_independently(two_solver):
    assert float(
        _val(two_solver, "generator_g1.rated_apparent_power")
    ) == pytest.approx(1200)
    assert float(
        _val(two_solver, "generator_g2.rated_apparent_power")
    ) == pytest.approx(360)
    assert float(_val(two_solver, "shunt_cap1.rated_reactive_power")) == pytest.approx(
        300
    )
    assert float(_val(two_solver, "shunt_cap2.rated_reactive_power")) == pytest.approx(
        150
    )
    assert float(
        _val(two_solver, "inverter_pv1.rated_apparent_power")
    ) == pytest.approx(500)
    assert float(
        _val(two_solver, "inverter_pv2.rated_apparent_power")
    ) == pytest.approx(250)
    assert float(_val(two_solver, "branch_l1.resistance")) == pytest.approx(0.3)
    assert float(_val(two_solver, "branch_l2.resistance")) == pytest.approx(0.6)
    assert float(_val(two_solver, "transformer_sub.kva_rating_wdg1")) == pytest.approx(
        20000
    )
    assert float(_val(two_solver, "transformer_sub2.kva_rating_wdg1")) == pytest.approx(
        10000
    )


@pytest.mark.parametrize(
    ("first", "second"),
    [("generator_g1", "generator_g2"), ("generator_g2", "generator_g1")],
)
def test_two_generators_write_independently(two_solver, first, second):
    before = float(_val(two_solver, f"{second}.active_power_output"))
    assert two_solver.write({f"{first}.active_power_output": "4321"}).startswith("ACK")
    assert float(_val(two_solver, f"{first}.active_power_output")) == pytest.approx(
        4321
    )
    assert float(_val(two_solver, f"{second}.active_power_output")) == pytest.approx(
        before
    )


@pytest.mark.parametrize(
    "tag", ["load_ld1", "load_ld2", "shunt_cap1", "shunt_cap2", "branch_l1", "branch_l2",
            "generator_g1", "generator_g2", "transformer_sub", "transformer_sub2",
            "inverter_pv1", "inverter_pv2"]
)  # fmt: skip
def test_two_elements_disable_independently(two_solver, tag):
    tags = [t.split(".")[0] for t in _ack(two_solver.query()).split(",")]
    others = sorted({t for t in tags if t.split("_")[0] == tag.split("_")[0]} - {tag})
    assert others, tag
    assert two_solver.write({f"{tag}.active": "false"}).startswith("ACK")
    assert _val(two_solver, f"{tag}.active") == "false"
    for other in others:
        assert _val(two_solver, f"{other}.active") == "true"


@pytest.mark.parametrize(("first", "tap"), [("sub", "1.05"), ("sub2", "0.95")])
def test_two_transformers_tap_independently(two_solver, first, tap):
    second = "sub2" if first == "sub" else "sub"
    assert two_solver.write({f"transformer_{first}.tap_setting_wdg2": tap}).startswith(
        "ACK"
    )
    assert float(
        _val(two_solver, f"transformer_{first}.tap_setting_wdg2")
    ) == pytest.approx(float(tap))
    assert float(
        _val(two_solver, f"transformer_{second}.tap_setting_wdg2")
    ) == pytest.approx(1)


def test_disabled_transformers_phases_per_transformer(tmp_path, monkeypatch):
    # disabled transformers infer phases from the class interface's winding buses, so each lookup
    # must select its own transformer
    circuit = (
        TWO_CIRCUIT.replace("xhl=7.5 numtaps=16", "xhl=7.5 numtaps=16 enabled=no")
        .replace(
            "phases=3 windings=2 buses=(src.1.2.3,lv2.1.2.3.0) conns=(delta,wye) kvs=(138,12.47)",
            "phases=1 windings=2 buses=(src.2,lv2.2.0) conns=(wye,wye) kvs=(79.67,7.2)",
        )
        .replace("xhl=6 numtaps=16", "xhl=6 numtaps=16 enabled=no")
    )
    solver = make_solver(tmp_path, monkeypatch, circuit)

    def on(tag):
        raw = json.loads(base64.b64decode(_val(solver, tag)[2:-1]))
        return {k for k, v in raw.items() if v}

    assert on("transformer_sub.phases") == {
        "wdg1_p1", "wdg1_p2", "wdg1_p3", "wdg2_p1", "wdg2_p2", "wdg2_p3", "wdg2_pn",
    }  # fmt: skip
    assert on("transformer_sub2.phases") == {"wdg1_p2", "wdg2_p2", "wdg2_pn"}


def test_bad_command_raises_power_solver_error(solver):
    with pytest.raises(PowerSolverError, match="Redirect file not found"):
        solver._OpenDSS__run_command("Compile /nonexistent/x.dss")


def test_save_circuit_result_is_not_an_error(solver, tmp_path):
    solver._OpenDSS__run_command(f"Save Circuit Dir={tmp_path / 'saved'}")
    assert (tmp_path / "saved").is_dir()


def test_solver_leaves_process_cwd_alone(tmp_path, monkeypatch):
    # OpenDSS chdirs the process into each compiled/saved circuit's directory by default. clear_circuit
    # deletes those temp dirs, and a later compile from a deleted cwd segfaults in DSS C-API (CurrentDSSDir).
    cwd = os.getcwd()
    solver = make_solver(tmp_path, monkeypatch, clear_circuit="enabled")
    solver._OpenDSS__compile_circuit()
    assert os.getcwd() == cwd


def test_relative_redirect_resolves_from_circuit_dir(tmp_path, monkeypatch):
    (tmp_path / "extra.dss").write_text(
        "New Load.ld2 phases=3 bus1=ld kv=12.47 kw=250 pf=0.95\n"
    )
    solver = make_solver(
        tmp_path,
        monkeypatch,
        CIRCUIT.replace("set voltagebases", "Redirect extra.dss\nset voltagebases"),
    )
    assert _val(solver, "load_ld2.active") == "true"


def test_relative_loadshape_file_resolves_from_circuit_dir(tmp_path, monkeypatch):
    import opendssdirect as dss

    (tmp_path / "shape.csv").write_text("0.5\n0.75\n1.0\n0.25\n")
    circuit = CIRCUIT.replace(
        "New Load.ld1 phases=3 bus1=ld kv=12.47 kw=500 pf=0.95",
        "New LoadShape.ls npts=4 interval=1 mult=(file=shape.csv)\n"
        "New Load.ld1 phases=3 bus1=ld kv=12.47 kw=500 pf=0.95 daily=ls",
    )
    make_solver(tmp_path, monkeypatch, circuit)
    dss.LoadShape.Name("ls")
    assert list(dss.LoadShape.PMult()) == pytest.approx([0.5, 0.75, 1.0, 0.25])
