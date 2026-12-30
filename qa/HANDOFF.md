# Rebuilding Beck Pairwise from a delivery

A fresh agent reproduced **Beck Pairwise R011101111111** from the [adaptive reading profile](../examples/adaptive-reading.json) with toolkit 0.7.0. The [source revision](https://github.com/uburuntu/beck-type/commit/d06831f) identifies the compiler for this trial. These fingerprints describe that delivery and stay fixed when a later compiler changes.

| Artifact | SHA-256 |
|---|---|
| `BeckPairwiseR011101111111-0.100-e2af543a309f.zip` | `e2af543a309f1474e5c6ac4155ffaa301dad554ea63bbf3d533101f84366287a` |
| `BeckPairwiseR011101111111.ttf` | `31e3547bd72675fa43622a9af750994647cb0bd4b4e45d5907a5eb912d593287` |
| `BeckPairwiseR011101111111.woff2` | `4746865c29b2ab9b8887517e3ddc04c9036e471334604ae9f22447857d98513b` |

## Handoff

The agent started without chat history. It received only a working directory containing the ZIP and checksum, a separately supplied expected SHA-256 value and a request to rebuild using the included documentation. It had no commands from the author and used no repository, external guide or previous output as build input. The agent ran the three shell blocks in the bundled [README template](../toolkit/REBUILD.md.in) in order. The build directory contained only `compiler/` and `profile.json` before dependency setup.

The first attempt isolated the environment so thoroughly that it lost the host’s network proxy. After restoring system networking and certificate settings, the agent started again with empty home, temporary and uv cache directories. Python 3.12.14 and uv 0.13.9 downloaded the three locked dependencies into a fresh environment on Linux. For an offline trial, populate the uv cache with `uv sync --locked` on the target platform before disconnecting.

## Evidence and limits

The rebuilt ZIP matched all 1,507,669 bytes. The companion checksum and separate comparisons of the TTF and WOFF2 matched. The agent compared all twelve profile choices against the plan and generated feature guide. A thirteenth row explains the contextual r before n. It is always present on this source and has no profile switch. The participant reported 36 seconds through choice review, including the network retry. This is a single observation on the same host.

The [automated reproduction check](README.md#rebuild-the-release-collection) repeats the input isolation with different hash seeds, paths and time zones across the collection. The designer adoption trial and cross-platform checks remain separate goals in [PLAN.md](../PLAN.md).
