"""pybennu's Endpoint hash must match the C++ bennu Endpoint::hash (src/bennu/distributed/Utils.hpp).

The expected values come from compiling that hash with g++ and running it on Ubuntu 22.04 and 26.04
(aarch64) and x86_64; all gave the same output.
"""

import os
import random
import re
import shutil
import subprocess
import sys
import textwrap

import pytest
import zmq

import pybennu.distributed.swig._Endpoint as E

PKG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CPP_HASHES = {
    "": "553e93901e462a6",
    "a": "454ddee488c1ed6",
    "abcdefg": "deee6830a3af82a",
    "abcdefgh": "783db3e38db898b",
    "abcdefghi": "b4ec9257851c8aa",
    "0123456789abcde": "83c59a3f62a3e14",
    "0123456789abcdef": "934b0d760642ed8",
    "0123456789abcdefg": "1e959b991607e7f",
    "udp://239.0.0.1:40000": "54386972605942b",
    "udp://10.0.0.5;239.0.0.1:40000": "54386972605942b",
    "udp://eth0;239.0.0.1:40000": "54386972605942b",
    "tcp://127.0.0.1:5555": "958bbe71fc3cf7c",
    "tcp://0.0.0.0:5556": "f96f7903d6436ee",
    "udp://239.255.255.250:9999": "f7d555f18132eed",
    "x;y": "e7a5bbc5d6d73d2",
    "\u00e9t\u00e9": "c06adaf473848e7",
    "ipc:///tmp/bennu.sock": "d0778bc860a4a2d",
}


def _hash(s):
    ep = E.new_Endpoint()
    E.Endpoint_str_set(ep, s)
    return E.Endpoint_hash(ep)


def test_str_roundtrip():
    ep = E.new_Endpoint()
    E.Endpoint_str_set(ep, "udp://239.0.0.1:40000")
    assert E.Endpoint_str_get(ep) == "udp://239.0.0.1:40000"


@pytest.mark.parametrize(("endpoint", "expected"), CPP_HASHES.items())
def test_hash_matches_cpp(endpoint, expected):
    assert _hash(endpoint) == expected


UTILS_HPP = os.path.join(PKG_ROOT, "..", "bennu", "distributed", "Utils.hpp")


@pytest.mark.skipif(
    not (shutil.which("g++") and os.path.exists(UTILS_HPP)),
    reason="needs g++ and the bennu C++ source",
)
def test_hash_matches_cpp_compiled_now(tmp_path):
    # Compile the Endpoint struct straight from Utils.hpp, so a change to the C++ code or to
    # libstdc++'s std::hash is caught here instead of by publishers and subscribers missing each other.
    struct = re.search(
        r"^struct Endpoint\n\{.*?^\};", open(UTILS_HPP).read(), re.S | re.M
    ).group(0)
    src = tmp_path / "ep.cpp"
    src.write_text(
        "#include <functional>\n#include <iostream>\n#include <sstream>\n#include <string>\n"
        + struct
        + "\n#include <stdexcept>\nint main() { std::string l; while (std::getline(std::cin, l)) {\n"
        "  try { std::cout << Endpoint{l}.hash() << '\\n'; } catch (const std::out_of_range&) { std::cout << \"out_of_range\\n\"; } } }\n"
    )
    subprocess.run(["g++", "-O1", "-o", str(tmp_path / "ep"), str(src)], check=True)
    rng = random.Random(0)
    alphabet = "abcxyz0189:/;.-_\u00e9\u4e2d"
    inputs = ["".join(rng.choices(alphabet, k=rng.randrange(40))) for _ in range(2000)]
    inputs += [
        f"udp://{rng.choice(['eth0', '10.0.0.5'])};239.0.{i}.1:{40000 + i}"
        for i in range(200)
    ]
    out = subprocess.run(
        [str(tmp_path / "ep")],
        input="\n".join(inputs) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout.split("\n")
    for s, expected in zip(inputs, out):
        if expected == "out_of_range":
            with pytest.raises(ValueError, match="malformed endpoint"):
                _hash(s)
        else:
            assert _hash(s) == expected, s
    assert len(out) - 1 == len(inputs)


@pytest.mark.skipif(
    not zmq.has("draft"), reason="pyzmq built without draft (RADIO/DISH)"
)
def test_publisher_subscriber_roundtrip():
    # conftest stubs pybennu.distributed.publisher in-process, so use a fresh interpreter
    code = textwrap.dedent(
        """
        import pybennu.distributed.swig._Endpoint as E
        from pybennu.distributed.publisher import Publisher
        from pybennu.distributed.subscriber import Subscriber

        ep = E.new_Endpoint()
        E.Endpoint_str_set(ep, "udp://127.0.0.1:40123")
        sub = Subscriber(ep)
        sock = sub._Subscriber__socket
        sock.rcvtimeo = 200
        pub = Publisher(ep)
        for _ in range(50):
            pub.publish("hello")
            try:
                if sock.recv_string() == "hello":
                    print("OK")
                    break
            except Exception:
                pass
        """
    )
    r = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=PKG_ROOT,
        env={**os.environ, "PYTHONPATH": PKG_ROOT},
    )
    assert "OK" in r.stdout, r.stderr
