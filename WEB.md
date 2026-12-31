# Deliver one web face

Build `cargo build --locked`, then `uv sync --locked`. Activate the
environment in each shell so isolated python3 sees FontTools, uharfbuzz and Brotli.

```sh
. .venv/bin/activate
export PATH="$PWD/target/debug:$PATH"
glyphry web meridian/expanded.json my-kit
glyphry inspect my-kit/font.woff2 'Łukasz'
glyphry web my-kit/recipe.json another-kit
```

Start with an OFL face whose terms permit redistribution and subsetting.
Check attribution and reserved names yourself. Use a static Regular 400
TTF or a single variable weight axis spanning 400–600. The operation keeps
internal names, layout features and license metadata and restricts variable
weight to 400–600. Place base.ttf and its OFL.txt next to your JSON recipe.
Copy [the example](meridian/full.json), setting both digests with
`sha256sum base.ttf OFL.txt`. Family sets the CSS alias. Required is a
string of mandatory **direct** mappings. Use synthetic examples because
the recipe travels with the kit. Ranges are inclusive decimal codepoint
pairs. An empty list retains all mappings. The compiler reports upstream
gaps separately from omitted ranges. It decodes the WOFF2 and compares
the reopened map before generating CSS. Verify shaping separately per
script, including decomposed input and a known missing letter.

Serve the new directory locally and edit the preview text in index.html.
Keep font.css, font.woff2 and OFL.txt together for deployment. Include
`<link rel="stylesheet" href="./font.css">` then specify the recipe family
on the intended elements, including code and form fields. Keep the entire
kit privately for future edits. Build each change into a new directory.

See the [Sprout Log handoff](sprout/) for a second creator's static
Regular kit with customized preview, installation steps and font checks.
The generator never overwrites an existing destination. Carry custom
preview changes forward separately.
