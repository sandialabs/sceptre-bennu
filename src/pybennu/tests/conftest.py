"""Stub the zmq-backed Server/Publisher/Subscriber so Provider and CLI executables import without sockets."""

import sys
import types

for name in ("pybennu.distributed.server", "pybennu.distributed.publisher"):
    mod = types.ModuleType(name)
    mod.Server = type(
        "Server", (), {"__init__": lambda self, *a, **k: None, "run": lambda self: None}
    )
    mod.Publisher = type(
        "Publisher",
        (),
        {"__init__": lambda self, *a, **k: None, "publish": lambda self, m: None},
    )
    sys.modules[name] = mod

if "pybennu.distributed.subscriber" not in sys.modules:
    sub_mod = types.ModuleType("pybennu.distributed.subscriber")
    sub_mod.Subscriber = type(
        "Subscriber",
        (),
        {
            "__init__": lambda self, *a, **k: None,
            "run": lambda self: None,
            "disconnect": lambda self: None,
        },
    )
    sys.modules["pybennu.distributed.subscriber"] = sub_mod

if "elasticsearch" not in sys.modules:
    try:
        import elasticsearch  # noqa: F401
    except ImportError:
        es_mod = types.ModuleType("elasticsearch")

        class MockBulkIndexError(Exception):
            def __init__(self, message, errors=None):
                super().__init__(message)
                self.errors = errors or []

        helpers_mod = types.ModuleType("elasticsearch.helpers")
        helpers_mod.BulkIndexError = MockBulkIndexError
        helpers_mod.bulk = lambda *a, **k: (0, [])

        class MockElasticsearch:
            def __init__(self, *a, **k):
                self.indices = types.SimpleNamespace(
                    exists=lambda **k: True,
                    create=lambda **k: None,
                )

            def ping(self):
                return True

            def close(self):
                pass

        es_mod.Elasticsearch = MockElasticsearch
        es_mod.helpers = helpers_mod
        sys.modules["elasticsearch"] = es_mod
        sys.modules["elasticsearch.helpers"] = helpers_mod
