# Shout · binary-only trial

A new agent received only a copy of the Glyphry executable and the task
of drawing matching GO! and ДА! prompts. It used help, the built-in guide
and the generated project instructions. It opened the G counter and
doubled its crossbar. The feet of Д make ДА! two pixels wider at 16 px.
This private study covers only the two prompts and space.

| Before | Revised |
| --- | --- |
| ![Initial drawing](before.svg) | ![Revised G](shout.svg) |

Rebuild in this folder with the [environment ready](../README.md).

```sh
glyphry show . 'GO! ДА!'
glyphry build .
glyphry compare before.ttf Shout.ttf expected.json
```

The comparison reports one redraw, five unchanged tiles and no metric
changes. G.patch retains both drawings. It has already been applied to
art.json. A second application should fail. The original trial checked
the SVG paths without a renderer. The terminal preview and explicit TTF
readiness summary in doctor were added following that agent's feedback.
