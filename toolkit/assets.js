// The proof and the downloaded file share the same bytes, including offline.
function specimenAssets(site) {
  const files = new Map(), faces = new Map();
  async function cached(cache, key, make) {
    if (!cache.has(key)) cache.set(key, make());
    const operation = cache.get(key);
    try { return await operation; }
    catch (error) {
      if (cache.get(key) === operation) cache.delete(key);
      throw error;
    }
  }
  function bytes(source) {
    return cached(files, source, async () => {
      if (!site) return Uint8Array.from(atob(source), c => c.charCodeAt(0));
      const response = await fetch(source);
      if (!response.ok) throw new Error('File unavailable');
      return new Uint8Array(await response.arrayBuffer());
    });
  }
  function load(source, name) {
    return cached(faces, name, async () => {
      const face = new FontFace(name, await bytes(source));
      await face.load();
      document.fonts.add(face);
      return name;
    });
  }
  return {bytes, load, forget:source => files.delete(source)};
}
function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
