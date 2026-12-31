# Sprout Log

Serve this directory locally with `python3 -m http.server --bind 127.0.0.1`.
Open http://127.0.0.1:8000/ to try the editable sample. Edits last until reload.

Deploy font.css, font.woff2 and OFL.txt together. Add
`<link rel="stylesheet" href="./font.css">` and use
`.garden, .garden input, .garden textarea, .garden code { font: 400 24px/1.4 'Sprout Log', monospace; }`
on the log and its controls. This is Regular 400 only. O and 0 look alike.
Use a different face for seed packet codes.

Keep the full directory privately for revisions. With Glyphry and its
Python environment active, edit recipe.json and run
`glyphry web recipe.json ../sprout-next` from here. Check the new report
and copy your customized index.html and INSTALL.md into the new directory.

Sprout Log is a CSS alias for Port Picnic Regular, a static adaptation of
Pixelify Sans with Cyrillic О and П added in Glyphry. Original designer
Stefie Justprince. Copyright 2021 The Pixelify Sans Project Authors
(https://github.com/eifetx/Pixelify-Sans). The font remains under the
SIL Open Font License 1.1. Include the complete OFL.txt with font copies.
