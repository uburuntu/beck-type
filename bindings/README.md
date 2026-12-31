# Glyphry from Python and Node.js

These source adapters run a trusted local Glyphry CLI directly, without a shell. From the repository root run `cargo build --locked --bin glyphry`. For a standard debug build on Linux or macOS, use the following examples.

```python
from bindings.python.glyphry import describe

print(describe("./target/debug/glyphry"))
```

```js
// In a Node ES module at the repository root
import { describe } from './bindings/node/glyphry.mjs';

console.log(await describe('./target/debug/glyphry'));
```

Omit the path to find `glyphry` on PATH. An unavailable binary, failed command, malformed JSON or unsupported protocol raises an exception in Python or rejects the promise in Node. The [workspace check](../tools/check.py) compares both results with the actual binary. The only operation available here is discovery. Neither adapter is published as a package.
