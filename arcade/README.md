# Apple Run · Made with Glyphry

From the repository root, install Rust via rustup and use the locked Python
environment (Python 3.11+ with FontTools 4.61.1). No model or reference
checkout is involved.

```sh
cargo build --locked
uv sync --locked
. .venv/bin/activate
export PATH="$PWD/target/debug:$PATH"
glyphry build arcade/pip
glyphry build arcade/port
glyphry inspect arcade/port/base.ttf 'Олег и Паша'
glyphry inspect arcade/port/PortPicnic.ttf 'Олег и Паша'
python3 qa/pixel_game.py arcade/pip/PipOrchard.ttf
python3 qa/pixel_game.py --pixelify arcade/port/base.ttf arcade/port/PortPicnic.ttf
```

Load the TTF with CSS `@font-face` or a game engine. Bundle the applicable
notices. Begin at 16 or 32 CSS pixels with no letter spacing. Reserve six
equal slots for Port Picnic's score. Keep the original string in the input
and let shaping handle decomposed ё. Inspect one script and direction at
a time. A missing direct mark may still shape successfully. Glyph ID 0
signals a missing shaped glyph. Browser fallback needs a separate check.

## Take a project with you

Copy [pip](pip/) or [port](port/) anywhere. Keep project.json with the
artwork, source and notices. Change the family in project.json for a fork.
The family without spaces determines the output filename. Choose required
characters for your own project and set tabular to characters that must
share an advance. A failed build keeps the previous export. The notice
digest checks file identity only. Verify ownership and terms before
sharing, especially [Pip Orchard's proposed license](pip/README.md).

For a conditional edit, work on a copy. Save the proposal before making
another change. A proposal includes the target's old value.

```sh
cp -R arcade/pip my-orchard
glyphry propose my-orchard 0 my-orchard/alt.json > zero.patch
# Edit the ! rows by hand in my-orchard/art.json and save.
glyphry build my-orchard
glyphry apply my-orchard zero.patch
glyphry build my-orchard
```

Compare the preview digest from apply with the next build. Apply edits
art.json only, reformats JSON and refuses a changed target, a width change
or a change to another resolved tile. A conflict leaves the source alone.
Inspect the current value and redraw or propose again if appropriate.
Keep source history in Git and use one writer at a time.
