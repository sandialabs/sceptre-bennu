# bennu Docker verification harness

Builds and tests bennu on ubuntu:22.04 (same deps as `.github/workflows/build.yml`, plus pytest/pyzmq).
The macOS host cannot build the C++ parts, so everything runs in a container.

    docker/test/run.sh [-s SRC_DIR] [-v CACHE_VOLUME] <mode>...

Modes: `build`, `ctest` (includes the end-to-end probe and `--help` integration tests; `smoke` is an alias), `pytest` (src/pybennu/tests, skipped if absent),
`lint` (python/codespell `make check` plus `cpp-check`; set `BASE=<ref>` to change the diff base; not part of `all` until the tree is clean), `throughput`, `all`.

- `BASE_IMAGE=ubuntu:26.04` selects another release (image tag `bennu-verify:26.04-lint`); `PLATFORM=linux/amd64` forces
  an emulated arch on an arm64 host (tag gets a `-amd64` suffix). Use a separate `-v` volume per release/arch.
  The top-level Dockerfile takes the same choice as `--build-arg REGISTRY_IMAGE=ubuntu:26.04`.
  `lint` matches CI (clang-format-15) only on the default 22.04 image; newer clang-format releases format differently.
- The image (`bennu-verify:22.04-lint`) is built on first use from `docker/test/Dockerfile`.
- Source is mounted read-only and rsynced into the volume, so the host tree is never touched. The volume
  (default `bennu-verify-cache`) holds the copy and the build dir; ccache lives in the shared `bennu-ccache` volume, so new volumes build warm.
- Baseline: `git worktree add /tmp/before HEAD`, then `run.sh -s /tmp/before -v bennu-verify-before throughput`.
  Use a separate `-v` volume per source tree or per parallel run, otherwise runs collide.
- `throughput`: a field device with `THROUGHPUT_TAGS` (50) output-mapped tags that all change every
  `THROUGHPUT_CYCLE_MS` (100 ms) cycle, writing to a mock provider (`throughput/provider.py`) for `THROUGHPUT_SECS`
  (60 s). Sets `BENNU_LOG_LEVEL=DEBUG`. Prints `requests_per_sec`, `tag_writes_per_sec` and `seconds_per_cycle`
  (mean gap between successive writes of the same tag; the end-to-end cycle cost).
