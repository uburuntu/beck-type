# Offline WOFF2 export

[woff2-encoder 2.0.0](https://github.com/itskyedo/woff2-encoder/tree/6a84f674374bbf56e7ffa78dea7a22878b58e0f9)
provides the unmodified npm distribution file `dist/index.js`. It includes a
base64 WebAssembly module. The upstream [build recipe](https://github.com/itskyedo/woff2-encoder/blob/6a84f674374bbf56e7ffa78dea7a22878b58e0f9/Dockerfile)
uses Emscripten 3.1.46 and [Google WOFF2](https://github.com/google/woff2/tree/4721483ad780ee2b63cb787bfee4aa64b61a0446).
The Brotli notice comes from that WOFF2 revision's submodule reference.
[NOTICES.txt](NOTICES.txt) includes the MIT license for the wrapper, the
Google bindings notice, both Google libraries' licenses and runtime notices.

[The Python helper](../../toolkit/webfont.py) checks both files before
embedding them. It retains the distribution's Emscripten factory and replaces
the eager module entry point with one lazy classic-script function. The helper
also substitutes a fixed binding for Embind’s runtime JavaScript generation.
Both exports accept a single `std::string` and return a JavaScript value.
Review that signature on upgrade and test with string evaluation disabled. Call
`await encodeWoff2(ttf)` on a generated TrueType font. It copies the result
immediately because the binding returns a view into reusable WebAssembly memory.
Neither a build nor an export requires npm, a server or a separate Wasm file.
The Python CLI continues to use FontTools. Compare decoded fonts across the
two encoders, as their compressed bytes can differ.

## Reproduce the vendored files

Run these commands from the repository root to retrieve and compare copies in a
temporary directory. This optional check needs network access and runs no npm
scripts. When upgrading, review the loader and entry point again before
changing the hashes in the helper.

```bash
set -eu
vendor="$PWD/vendor/woff2"
cd "$(mktemp -d)"
curl -fsSL https://registry.npmjs.org/woff2-encoder/-/woff2-encoder-2.0.0.tgz -o package.tgz
echo '579d13c0474c84ae1e96a180178de3afcbe397fcb414329174420012389eaeba  package.tgz' | sha256sum -c -
tar -xOf package.tgz package/dist/index.js > index.js
raw=https://raw.githubusercontent.com
ems="$raw/emscripten-core/emscripten/3.1.46"
{
  printf 'woff2-encoder 2.0.0\n\n'
  tar -xOf package.tgz package/LICENSE
  printf '\nGoogle WOFF2 and bindings\nCopyright 2013 Google Inc. All Rights Reserved.\n\n'
  curl -fsSL "$raw/google/woff2/4721483ad780ee2b63cb787bfee4aa64b61a0446/LICENSE"
  printf '\nBrotli\n\n'
  curl -fsSL "$raw/google/brotli/533843e3546cd24c8344eaa899c6b0b681c8d222/LICENSE"
  printf '\nEmscripten 3.1.46\n\n'
  curl -fsSL "$ems/LICENSE"
  printf '\nmusl libc\n\n'
  curl -fsSL "$ems/system/lib/libc/musl/COPYRIGHT"
} > NOTICES.txt
cmp index.js "$vendor/index.js"
cmp NOTICES.txt "$vendor/NOTICES.txt"
```

From the root, run the [offline Chromium check](../../tests/webfont_browser.py)
with `uv run --locked --with playwright==1.62.0 python tests/webfont_browser.py`.
