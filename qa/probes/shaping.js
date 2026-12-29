async () => {
  const hb = await import('/index.mjs');
  const {files} = await (await fetch('/reference.json')).json();
  const traces = {};
  let runs = 0;

  function buffer(text) {
    const buf = new hb.Buffer();
    // Match Python's code-point clusters even for a UTF-16 surrogate pair.
    buf.addCodePoints(Array.from(text, ch => ch.codePointAt(0)));
    buf.guessSegmentProperties();
    return buf;
  }

  if (buffer('A😀B').getGlyphInfos()[2].cluster !== 2)
    throw new Error('Incorrect code-point offsets');

  for (const [path, {tests, trace}] of Object.entries(files)) {
    const data = await (await fetch('/' + path)).arrayBuffer();
    const font = new hb.Font(new hb.Face(new hb.Blob(data)));
    if (trace) {
      const [text, tag] = trace;
      const events = hb.shapeWithTrace(font, buffer(text), [new hb.Feature(tag, 1)],
                                       0, hb.TracePhase.DONT_STOP);
      traces[path] = events.map(row => row.m).filter(msg =>
        msg.startsWith('start lookup') && msg.includes(tag));
      if (!traces[path].length) throw new Error(`Missing ${tag} trace for ${path}`);
    }
    for (const [text, settings, expected] of tests) {
      const buf = buffer(text);
      const features = Object.entries(settings).map(([tag, flag]) => new hb.Feature(tag, Number(flag)));
      hb.shape(font, buf, features);
      const pos = buf.getGlyphPositions();
      const actual = buf.getGlyphInfos().map(({codepoint, cluster}, i) => [
        codepoint, cluster, pos[i].xAdvance, pos[i].yAdvance, pos[i].xOffset, pos[i].yOffset,
      ]);
      if (JSON.stringify(actual) !== JSON.stringify(expected))
        throw new Error(JSON.stringify({path, text, settings, expected, actual}));
      runs++;
    }
  }
  return {wasm: hb.versionString(), runs, traces};
}
