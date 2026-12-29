// The trusted build supplies a static template and aligned 16-bit edits.
// A setting never supplies a byte offset or any font data.
function instanceBytes(source, program, bits) {
  const edits = Object.values(program.writes);
  if (program.version !== 1 || source.byteLength !== program.size ||
      typeof bits !== 'string' || bits.length !== edits.length || /[^01]/.test(bits)) {
    throw new TypeError('Invalid font template or profile');
  }
  const result = new Uint8Array(source);
  const view = new DataView(result.buffer);
  let total = 0;
  for (let i = 0; i < bits.length; i++) {
    if (bits[i] !== '1') continue;
    for (const [offset, value, checksum] of edits[i]) {
      const delta = (value - view.getUint16(offset)) * (offset & 2 ? 1 : 65536);
      view.setUint16(offset, value);
      view.setUint32(checksum, view.getUint32(checksum) + delta);
      total += delta;
    }
  }
  const head = program.adjustment;
  view.setUint32(head, view.getUint32(head) - 2 * total);
  return result;
}

function createInstances({source, program}, assets, prefix) {
  const faces = new Map();
  let ready;
  async function template() {
    const raw = await assets.bytes(source);
    if (globalThis.crypto?.subtle) {
      const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', raw));
      const digest = Array.from(hash, byte => byte.toString(16).padStart(2, '0')).join('');
      if (digest !== program.sha256) {
        assets.forget(source);
        throw new Error('Font template mismatch');
      }
    }
    return raw;
  }
  async function bytes(bits) {
    if (!ready) ready = template().catch(error => {ready = undefined; throw error;});
    return instanceBytes(await ready, program, bits);
  }
  async function load(bits) {
    if (faces.has(bits)) {
      const cached = faces.get(bits);
      faces.delete(bits);
      faces.set(bits, cached);
      return cached;
    }
    const promise = (async () => {
      const face = await new FontFace(prefix + bits, await bytes(bits)).load();
      if (faces.get(bits) === promise) document.fonts.add(face);
      return face;
    })();
    faces.set(bits, promise);
    if (faces.size > 24) {
      const [old, pending] = faces.entries().next().value;
      faces.delete(old);
      pending.then(face => document.fonts.delete(face), () => {});
    }
    try { return await promise; }
    catch (error) {
      if (faces.get(bits) === promise) faces.delete(bits);
      throw error;
    }
  }
  return {bytes, load:async bits => (await load(bits)).family};
}

if (typeof module !== 'undefined' && module.exports) module.exports = {instanceBytes};

// Fixed outlines and metrics live in templates, independent letter choices in
// the suffix. A shared prefix keeps the face name equal to the full profile ID.
function createInstanceBank(bank, assets, prefix) {
  const length = Object.keys(bank)[0].length;
  const templates = Object.fromEntries(Object.entries(bank).map(([key, spec]) =>
    [key, createInstances(spec, assets, prefix + key)]));
  const run = method => bits => templates[bits.slice(0, length)][method](bits.slice(length));
  return {bytes:run('bytes'), load:run('load')};
}
