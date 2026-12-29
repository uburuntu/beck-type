async ({template, program, module, hashes, glyphs}) => {
  const unpack = str => Uint8Array.from(atob(str), ch => ch.charCodeAt(0));
  const source = unpack(template);
  const edits = Object.values(program.writes);
  const commands = edits.flatMap((ops, i) => ops.flatMap(fields => [1 << (edits.length-i-1), ...fields]));
  const start = Math.ceil(source.length / 4) * 4;
  const end = start + 4 * commands.length;
  const binary = unpack(module);
  const before = performance.now();
  const {instance:{exports:{memory, apply}}} = await WebAssembly.instantiate(binary);
  const init = performance.now() - before;
  if (end > memory.buffer.byteLength) memory.grow(Math.ceil((end - memory.buffer.byteLength) / 65536));
  const view = new Uint8Array(memory.buffer, 0, source.length);
  const commandsView = new DataView(memory.buffer);
  commands.forEach((v,i) => commandsView.setUint32(start + 4*i, v, true));
  function wasm(bits) {
    view.set(source);
    apply(parseInt(bits,2), start, end, program.adjustment);
    return view.slice();
  }
  const js = bits => instanceBytes(source, program, bits);
  const hex = buf => Array.from(new Uint8Array(buf), n => n.toString(16).padStart(2,'0')).join('');
  const keys = Object.keys(hashes);
  for (const bits of keys) {
    const file = js(bits);
    if (hex(await crypto.subtle.digest('SHA-256',file)) !== hashes[bits])
      throw new Error('JavaScript mismatch for ' + bits);
    const other = wasm(bits);
    if (file.length !== other.length || file.some((v, i) => v !== other[i]))
      throw new Error('WebAssembly mismatch for ' + bits);
  }
  // Draw only one character per bitmap. Context, neighboring letters and
  // kerning must not create a difference in an otherwise unchanged control.
  async function pixels() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 128;
    const context = canvas.getContext('2d', {willReadFrequently:true});
    const size = 96;
    const zero = '0'.repeat(glyphs.length);
    async function draw(bits) {
      const face = await new FontFace('probe' + bits, js(bits)).load();
      document.fonts.add(face);
      try {
        context.font = size + 'px ' + face.family;
        return glyphs.map(glyph => {
          context.clearRect(0, 0, canvas.width, canvas.height);
          context.fillText(glyph, 10, 100);
          const {data} = context.getImageData(0, 0, canvas.width, canvas.height);
          if (!data.some(v => v)) throw new Error('Empty canvas for ' + bits + ' / ' + glyph);
          return data;
        });
      } finally {
        document.fonts.delete(face);
      }
    }
    const original = await draw(zero);
    let changed = 0, unchanged = 0;
    for (let i = 0; i < glyphs.length; i++) {
      const bits = zero.slice(0, i) + '1' + zero.slice(i + 1);
      const trial = await draw(bits);
      for (let j = 0; j < glyphs.length; j++) {
        const different = trial[j].some((v,k) => v !== original[j][k]);
        if (different !== (i === j)) {
          throw new Error('Unexpected pixels for ' + glyphs[j] + ' when switching ' + glyphs[i] + ' / ' + bits);
        }
        if (different) changed++;
        else unchanged++;
      }
    }
    return {glyphs, size_px:size, changed, unchanged};
  }

  // Batch measurements avoid sub-clock readings. Exclude digests and rendering.
  function measure(render) {
    const times = [];
    let observed = 0;
    for (let batch = 0; batch < 64; batch++) {
      const t = performance.now();
      for (let i = 0; i < 64; i++) {
        const file = render(keys[(64*batch+i)%keys.length]);
        observed += file[program.adjustment];
      }
      times.push((performance.now() - t) * 1000 / 64);
    }
    if (!observed) throw new Error('No font bytes measured');
    times.sort((a,b) => a-b);
    return {p50_us:times[31],p95_us:times[60]};
  }
  return {wasm_init_ms:init, wasm_memory_bytes:memory.buffer.byteLength,
          js:measure(js), wasm:measure(wasm), pixels:await pixels()};
}
