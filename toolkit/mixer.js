// Browser resolver for a finite set of prebuilt features. The recipe has no text field.
function createMixer({catalog, bank, assets, family, alias}) {
  const ids = Object.keys(catalog.features);
  function resolve(input) {
    if (!input || input.version !== 2 || input.base !== catalog.base ||
        typeof input.style !== 'string' || !catalog.styles.includes(input.style) ||
        !Array.isArray(input.features) || Object.keys(input).length !== 4 ||
        input.features.some(id => !ids.includes(id)) ||
        new Set(input.features).size !== input.features.length) {
      throw new TypeError('Invalid mixer profile');
    }
    const style = input.style;
    const features = ids.filter(id => input.features.includes(id));
    const bits = ids.map(id => Number(features.includes(id))).join('');
    const profile = {version:2, base:catalog.base, style, features};
    const name = family + ' ' + catalog.series + bits;
    const stem = name.replaceAll(' ', '') + '-' + style;
    const source = bank[style][bits];
    if (!source) throw new Error('Missing profile ' + bits);
    return {
      bits, name, profile,
      load:() => assets.load(source, alias + style + bits),
      async font() {
        const bytes = await assets.bytes(source);
        download(new Blob([bytes], {type:'font/ttf'}), stem + '.ttf');
      },
      save() {
        download(new Blob([JSON.stringify(profile, null, 2)], {type:'application/json'}), stem + '.json');
      }
    };
  }
  return {ids, resolve};
}

if (typeof module !== 'undefined' && module.exports) module.exports = {createMixer};
