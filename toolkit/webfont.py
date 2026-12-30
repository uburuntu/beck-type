"""Embed the pinned browser encoder and its notices in an offline specimen."""
from .fonts import ROOT, Fault, pinned

VENDOR = ROOT / "vendor/woff2"
MODULE = "609dbdd9545918919a598ec6154d9c0e1e0348de16cf4ce1f2771accd5aeb866"
NOTICES = "103046c58b711e88cbb57a34908ba51da63b826e7a6c1a82e51c04e969317797"


def encoder_script() -> str:
    """Return a classic script exposing only encodeWoff2(ttf) → Promise<Uint8Array>."""
    source = pinned(VENDOR / "index.js", MODULE).decode()
    notices = pinned(VENDOR / "NOTICES.txt", NOTICES).decode()
    # Keep the Emscripten factory (g) from this exact distribution. Replace its
    # eager ES module entry point so the first export alone initializes Wasm.
    factory, _ = source.split("let C=new Promise(")
    # Embind normally generates a JS function at runtime for each C++ binding.
    # This pinned module exposes exactly two functions with the same signature.
    # Supply that binding directly so script-src can forbid string evaluation.
    start = "function(A,g,C,B,I,Q){var E=g.length;"
    end = "})(Function,h).apply(null,F)}"
    if factory.count(start) != 1 or factory.count(end) != 1:
        raise Fault("ENCODER_BINDING")
    factory = factory[:factory.index(start)] + """
function(name, types, unused, invoke, fn) {
  if (!['compress', 'decompress'].includes(name) || types.length !== 3 ||
      types[1] !== null || types[2].name !== 'std::string') {
    throw Error('Unexpected WOFF2 binding.');
  }
  const [result, , argument] = types;
  return function(bytes) {
    const input = argument.toWireType(null, bytes);
    try {
      return result.fromWireType(invoke(fn, input));
    } finally {
      argument.destructorFunction(input);
    }
  };
}""" + factory[factory.index(end)+len(end):]
    return "// " + notices.replace("\n", "\n// ") + """
globalThis.encodeWoff2 = (() => {
""" + factory + """
  let ready;
  return async function encodeWoff2(ttf) {
    if (typeof WebAssembly !== "object") throw Error("WOFF2 export requires WebAssembly.");
    const encoder = await (ready ??= g());
    const bytes = encoder.compress(ttf);
    if (!bytes) throw Error("Could not encode this font as WOFF2.");
    // Copy the view before any other call can reuse the Wasm heap.
    return bytes.slice();
  };
})();
"""
