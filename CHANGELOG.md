# [2026.12.14](https://github.com/sandialabs/sceptre-bennu/compare/v2026.12.03...v2026.12.14) - 2026-12-14

### 🐛 Bug Fixes

- _(field-deviced)_ treat a pidfile whose process is gone as stale [_(c24b37c)_](https://github.com/sandialabs/sceptre-bennu/commit/c24b37cd4c2e1e43871aa6dc4b06120e99c7fdc4) ([PR 92](https://github.com/sandialabs/sceptre-bennu/pull/92))

- _(comms)_ read CommandInterface and Provider requests by size, not up to a NUL [_(3a9d2e9)_](https://github.com/sandialabs/sceptre-bennu/commit/3a9d2e9b3a62ab662a991231d3c33ae1d97759d4) ([PR 92](https://github.com/sandialabs/sceptre-bennu/pull/92))

- _(comms)_ reply ERR to a non-numeric CommandInterface WRITE instead of aborting [_(3468328)_](https://github.com/sandialabs/sceptre-bennu/commit/34683289e222df282416a99c2f8c6f7f9e16d6e0) ([PR 92](https://github.com/sandialabs/sceptre-bennu/pull/92))

- _(distributed)_ last value wins and malformed points reject a provider WRITE [_(b47c405)_](https://github.com/sandialabs/sceptre-bennu/commit/b47c405e234349f12fd2bc2021e453a4dd5df34d) ([PR 92](https://github.com/sandialabs/sceptre-bennu/pull/92))

- _(field-device)_ keep a point's configured type when a provider publishes another type [_(9108574)_](https://github.com/sandialabs/sceptre-bennu/commit/9108574a4a6a5a9a5f0879977f3ec91965176571) ([PR 92](https://github.com/sandialabs/sceptre-bennu/pull/92))

- _(iec104)_ decode periodic binary ASDUs in the client [_(7ca108d)_](https://github.com/sandialabs/sceptre-bennu/commit/7ca108d16c08665d64e62870f14707048b413ef1) ([PR 93](https://github.com/sandialabs/sceptre-bennu/pull/93))

- _(iec104)_ stop truncating the 24-bit IOA to 16 bits [_(0a8f51d)_](https://github.com/sandialabs/sceptre-bennu/commit/0a8f51daf4270831c384a52188f715ee125d5d71) ([PR 93](https://github.com/sandialabs/sceptre-bennu/pull/93))

- _(dnp3)_ apply AnalogOutput Int16/Int32/Double64 commands like Float32 [_(1728d65)_](https://github.com/sandialabs/sceptre-bennu/commit/1728d65872b869764b672037d6c787f2310cd7a3) ([PR 93](https://github.com/sandialabs/sceptre-bennu/pull/93))

- _(modbus)_ scale holding and input registers independently [_(bb2da2b)_](https://github.com/sandialabs/sceptre-bennu/commit/bb2da2b1d0da14d81d8f4c59d7e5eb0cc225d9b2) ([PR 91](https://github.com/sandialabs/sceptre-bennu/pull/91))

- _(modbus)_ reject FC15/FC16 requests shorter than their byte count [_(3a19525)_](https://github.com/sandialabs/sceptre-bennu/commit/3a1952541595777dccd670a2857958f50c932876) ([PR 91](https://github.com/sandialabs/sceptre-bennu/pull/91))

- _(field-device)_ hold an ACKed write until the stream confirms it [_(b54a9ba)_](https://github.com/sandialabs/sceptre-bennu/commit/b54a9ba6ee900fc8346e5fa7191a24e153425b95) ([PR 90](https://github.com/sandialabs/sceptre-bennu/pull/90))

- _(pybennu)_ serve PyPower branch flows and currents [_(8d5e267)_](https://github.com/sandialabs/sceptre-bennu/commit/8d5e267c327176f1c14be9fe459c784620f516d7) ([PR 98](https://github.com/sandialabs/sceptre-bennu/pull/98))

### ⚙️ Miscellaneous Tasks

- build Ubuntu 26.04 debs in CI and attach them to releases [_(91e1306)_](https://github.com/sandialabs/sceptre-bennu/commit/91e13068a3c385cd49ff51e6e0a85d1fcf2c27e2) ([PR 97](https://github.com/sandialabs/sceptre-bennu/pull/97))

# [2026.12.03](https://github.com/sandialabs/sceptre-bennu/compare/v2026.11.03...v2026.12.03) - 2026-12-03

### ❌ Breaking

_(gobennu)_ [**breaking**]: remove deprecated gobennu [_(e6b8fe6)_](https://github.com/sandialabs/sceptre-bennu/commit/e6b8fe6081678cd5837518314d7d02e4cddc7b82) ([PR 74](https://github.com/sandialabs/sceptre-bennu/pull/74))

> Removes the deprecated and unused Go implementation of bennu
> (`src/gobennu`) along with all associated build targets, CI jobs,
> test harnesses, developer tooling, and documentation references.

> remove deprecated gobennu

### 🚀 Features

- add speedgoat provider [_(cd3bb5b)_](https://github.com/sandialabs/sceptre-bennu/commit/cd3bb5b28be1a97c4b22123fd8a8cd183ecf81c6) ([PR 83](https://github.com/sandialabs/sceptre-bennu/pull/83))

- _(logging)_ toggle file logging and level on a running field device [_(35d5718)_](https://github.com/sandialabs/sceptre-bennu/commit/35d57181e4df7719abd03159aacadf2d514eaab5) ([PR 80](https://github.com/sandialabs/sceptre-bennu/pull/80))

- _(build)_ build bennu debs natively on arm64 [_(5831624)_](https://github.com/sandialabs/sceptre-bennu/commit/583162469daee434381da859b0a4d7f75434c27d) ([PR 78](https://github.com/sandialabs/sceptre-bennu/pull/78))

### 🐛 Bug Fixes

- _(groundtruth-monitor)_ give bulk documents a deterministic _id so retries do not duplicate [_(6b085e4)_](https://github.com/sandialabs/sceptre-bennu/commit/6b085e4e5507030516050205f50eb80fdf095461) ([PR 89](https://github.com/sandialabs/sceptre-bennu/pull/89))

- OpenDSS booleans, a leading XML comment, '-' in HELICS logic tags, QUERY commas [_(d34a235)_](https://github.com/sandialabs/sceptre-bennu/commit/d34a2351d2dca7ebad9653bd503761bf4b856345) ([PR 95](https://github.com/sandialabs/sceptre-bennu/pull/95))

- _(modbus)_ answer unserved function codes with exception 01 [_(fb630ec)_](https://github.com/sandialabs/sceptre-bennu/commit/fb630ecf7498626310a0befaea7e953f44bf342b) ([PR 96](https://github.com/sandialabs/sceptre-bennu/pull/96))

- _(groundtruth-monitor)_ exit cleanly on SIGTERM and SIGINT [_(9d33536)_](https://github.com/sandialabs/sceptre-bennu/commit/9d335360d42f269354599c5fb79e1d249b937797) ([PR 87](https://github.com/sandialabs/sceptre-bennu/pull/87))

- _(groundtruth-monitor)_ bound the pending queue and retry failed bulk pushes [_(96a9c87)_](https://github.com/sandialabs/sceptre-bennu/commit/96a9c87a4e31a4ebe147fe284f951893cf82ead5) ([PR 86](https://github.com/sandialabs/sceptre-bennu/pull/86))

- _(groundtruth-monitor)_ build the Elasticsearch client for elasticsearch-py 8 and fix the entry point [_(9b4801c)_](https://github.com/sandialabs/sceptre-bennu/commit/9b4801c2e9d50dee629b646a14c2b0b15da07076) ([PR 85](https://github.com/sandialabs/sceptre-bennu/pull/85))

- _(groundtruth-monitor)_ use UTC, and rate limit only the alert/batch point [_(6c0941c)_](https://github.com/sandialabs/sceptre-bennu/commit/6c0941c62bd0fb54c34d5bf89009a15a0b5fd788) ([PR 84](https://github.com/sandialabs/sceptre-bennu/pull/84))

- _(modbus)_ close accepted client sockets on disconnect [_(2db3d5c)_](https://github.com/sandialabs/sceptre-bennu/commit/2db3d5c3290e3ba56b2c87662ccf60f98ffb3426) ([PR 79](https://github.com/sandialabs/sceptre-bennu/pull/79))

- harden shutdown, input validation and edge cases found by new tests [_(29d7299)_](https://github.com/sandialabs/sceptre-bennu/commit/29d7299f13e1a47504852e66497365604059a179) ([PR 76](https://github.com/sandialabs/sceptre-bennu/pull/76))

- _(comms)_ harden goose, modbus, dnp3 and iec-104 servers against errors [_(bb3dbf9)_](https://github.com/sandialabs/sceptre-bennu/commit/bb3dbf9756571db260a480c0254e3d2161979fd8) ([PR 81](https://github.com/sandialabs/sceptre-bennu/pull/81))

- _(logic)_ substitute every occurrence of a repeated tag [_(8e6a670)_](https://github.com/sandialabs/sceptre-bennu/commit/8e6a670f195ad48cec707d479364c981ae070c9e) ([PR 77](https://github.com/sandialabs/sceptre-bennu/pull/77))

- _(watcherd)_ stop logging "pid = N" on every poll [_(bd2da65)_](https://github.com/sandialabs/sceptre-bennu/commit/bd2da65080374f058c44d24fbbd0bdd3019a49ae) ([PR 82](https://github.com/sandialabs/sceptre-bennu/pull/82))

### ⚡ Performance

- _(groundtruth-monitor)_ do not re-parse an unchanged filter on every message [_(c5a570d)_](https://github.com/sandialabs/sceptre-bennu/commit/c5a570d3d35389a6a65378984e7f809b8e528c61) ([PR 88](https://github.com/sandialabs/sceptre-bennu/pull/88))

### 🎨 Styling

- clang-format and ruff fixes for the provider interop changes [_(ef8afe5)_](https://github.com/sandialabs/sceptre-bennu/commit/ef8afe5d08d1db3389145ddac3d61fef30b8259d) ([PR 95](https://github.com/sandialabs/sceptre-bennu/pull/95))

### 🧪 Testing

- add comprehensive automated unit and regression test suites in prep for Ubuntu 26.04 upgrade [_(808bbea)_](https://github.com/sandialabs/sceptre-bennu/commit/808bbea5aa6b48b702bccf2c1787b784bd55f15b) ([PR 76](https://github.com/sandialabs/sceptre-bennu/pull/76))

### ⚙️ Miscellaneous Tasks

- support Ubuntu 26.04 (gcc 15, Boost 1.90, CMake 4, Python 3.14) [_(f081e3a)_](https://github.com/sandialabs/sceptre-bennu/commit/f081e3a534362258e4c318ba98a184017c9bad9f) ([PR 94](https://github.com/sandialabs/sceptre-bennu/pull/94))

# [2026.11.03](https://github.com/sandialabs/sceptre-bennu/compare/v2026.09.30...v2026.11.03) - 2026-11-03

## 🚀 Features

- _(iec104)_ implement select-before-operate for control commands [_(eecacd2)_](https://github.com/sandialabs/sceptre-bennu/commit/eecacd23d8307a35605a9161aadbb583e8ab30d2) ([PR 68](https://github.com/sandialabs/sceptre-bennu/pull/68))

- _(release)_ use CalVer (vYYYY.MM.DD) for release names and tags [_(2e91e37)_](https://github.com/sandialabs/sceptre-bennu/commit/2e91e37ea4bb395d9f09091488fc9ad77fefc821) ([PR 63](https://github.com/sandialabs/sceptre-bennu/pull/63))

### 🐛 Bug Fixes

- _(pybennu)_ apply every device in a batched OpenDSS write [_(d0774bb)_](https://github.com/sandialabs/sceptre-bennu/commit/d0774bbca484c80a469c58200b755417b3dcada8) ([PR 64](https://github.com/sandialabs/sceptre-bennu/pull/64))

- _(distributed)_ keep publish datagrams within a configurable link MTU [_(e00008e)_](https://github.com/sandialabs/sceptre-bennu/commit/e00008ead695ea13b19e95bb12afb3d71151d1da) ([PR 67](https://github.com/sandialabs/sceptre-bennu/pull/67))

- _(simulink-provider)_ size updates FIFO to hold a full write batch [_(e59691f)_](https://github.com/sandialabs/sceptre-bennu/commit/e59691f4707f794ce6585ccf3b9c80682c23446f) ([PR 66](https://github.com/sandialabs/sceptre-bennu/pull/66))

- _(pybennu)_ separate PowerWorld query tags with commas [_(3315fb2)_](https://github.com/sandialabs/sceptre-bennu/commit/3315fb2fe7bd61f3a9ebedd0cd1d332b72332462) ([PR 65](https://github.com/sandialabs/sceptre-bennu/pull/65))

- _(dnp3)_ register control points as output status, stop event overflow [_(a17b391)_](https://github.com/sandialabs/sceptre-bennu/commit/a17b3915e8fa497827f3925a5a71abdb5da4b803) ([PR 52](https://github.com/sandialabs/sceptre-bennu/pull/52))

- _(gobennu)_ keep failed writes, time out the updater, isolate logic errors [_(ed658d7)_](https://github.com/sandialabs/sceptre-bennu/commit/ed658d7663b2e3afb90813aafe2c3abe8dfcd27b)

- _(pybennu)_ logging, publisher chunking, provider fixes, batch writes [_(62822a1)_](https://github.com/sandialabs/sceptre-bennu/commit/62822a1de015fed29b365afcd6bbf306d29e48fd) ([PR 56](https://github.com/sandialabs/sceptre-bennu/pull/56))

- _(bennu)_ batch field-device writes; 800 tags ~398 s -> 1.0 s per cycle [_(91fd137)_](https://github.com/sandialabs/sceptre-bennu/commit/91fd1372fff72d18eef94d32345e7f40a11b2e28) ([PR 55](https://github.com/sandialabs/sceptre-bennu/pull/55))

### 🚜 Refactor

- _(pybennu)_ log with loguru instead of logging and print [_(2d09959)_](https://github.com/sandialabs/sceptre-bennu/commit/2d09959350e610227a1c26df92d44ba312ed797f)

### 🧹 Chore

- _(lint)_ exclude generated CHANGELOG.md from rumdl [_(5958cdf)_](https://github.com/sandialabs/sceptre-bennu/commit/5958cdf8a8ba5084f6e60ca79cde1c4acac10c4a) ([PR 71](https://github.com/sandialabs/sceptre-bennu/pull/71))

- _(ci)_ add releasaurus release workflow and conventional commit checks [_(d348b03)_](https://github.com/sandialabs/sceptre-bennu/commit/d348b03a8046b4b4bc016a25044782b56661082e) ([PR 69](https://github.com/sandialabs/sceptre-bennu/pull/69))

- _(cmake)_ replace vendored precompiled libzmq with FetchContent [_(1907d2b)_](https://github.com/sandialabs/sceptre-bennu/commit/1907d2b3ad5951d56a924debb3a610f1a557db08) ([PR 62](https://github.com/sandialabs/sceptre-bennu/pull/62))

- _(lint)_ add lint configs and apply mechanical formatting [_(8a61e60)_](https://github.com/sandialabs/sceptre-bennu/commit/8a61e6009eff3e6b49215176300d34ac2b971d1e) ([PR 54](https://github.com/sandialabs/sceptre-bennu/pull/54))

### ⏩ CI/CD

- run formatting and lint hooks through prek [_(cf5f8f8)_](https://github.com/sandialabs/sceptre-bennu/commit/cf5f8f89f2fd9be194755a9f9e4f36eccf056237)

- _(lint)_ enforce lint in CI; docs for logging and testing [_(7d0e245)_](https://github.com/sandialabs/sceptre-bennu/commit/7d0e245e54c7034a816ebad436a5371b22951355)

- pin actions to commit SHAs and move test jobs to ubuntu-24.04 [_(3497d4d)_](https://github.com/sandialabs/sceptre-bennu/commit/3497d4db56659483254e80822614bb60f6f99f0d)

- _(tests)_ add unit tests to build-bennu job via ctest [_(c9c2cf6)_](https://github.com/sandialabs/sceptre-bennu/commit/c9c2cf603fe134997bbbd40979525836c02ffb0b) ([PR 53](https://github.com/sandialabs/sceptre-bennu/pull/53))

## Before automated releases

Release notes above this section are generated from the Conventional Commit
subjects on `main` when each release is made. The notes below were written by
hand before releases were automated.

## [release-20260930-620eb8d] - 2026-09-30

- Update editorconfig and repository cleanup

## [release-20260902-705f238] - 2026-09-02

- Bump pyzmq version to fix build

## [release-20260306-b5f1380] - 2026-03-06

- Documentation updates for sceptre-docs

## [release-20251201-5e12497] - 2025-12-01

- pybennu Makefile cleanup

## [release-20251113-4b1f4a4] - 2025-11-13

- Initial CI build workflow update
