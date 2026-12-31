# Draw your family

Run `glyphry guide` for a worked example. Each style has an `art` map in
`family.json`. Keep the same characters across all styles. Use 16 equal
rows of dots and # cells per tile. The baseline follows row 12. Each
character can also link to another character in the same style.

Draw two versions of A in a new file called `changes.json`. Use the
style names in your own family. A quick way to start with two styles is
to copy the entire `art` map of each into a new object under that style's
name. Remove the space entries. Add an A under each key and draw its rows
using `tile.json` as a template. The changes file has no `art` wrappers.

```sh
glyphry propose . changes.json > first.patch
glyphry preview . first.patch 'A A' first.svg
glyphry apply . first.patch
glyphry build .
```

The report gives a `directory` relative to this project containing all
the TTFs, a stylesheet and the notice. Keep that folder together for a
private trial. Set `required` and `tabular` in `project.json` as the brief
grows. Keep this design private until ownership and terms are settled.
