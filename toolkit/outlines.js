// Only the site build supplies a template, point topology and byte offsets.
// A saved project chooses a drawing and provides integer positions in font units.
function validateOutlineProject(source, project) {
  const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const exact = (value, keys) => record(value) && Object.keys(value).length === keys.length &&
    keys.every(key => Object.hasOwn(value, key));
  if (!exact(project, ['version', 'source', 'name', 'edits']) || !record(project.edits)) {
    throw new TypeError('Expected an outline project with version, source, name and edits.');
  }
  if (project.version !== 1 || project.source !== source.sha256) {
    throw new TypeError('This project uses a different version or source font.');
  }
  if (typeof project.name !== 'string' || project.name.length > 32 ||
      !/^[A-Za-z][A-Za-z0-9]*(?: [A-Za-z0-9]+)*$/.test(project.name)) {
    throw new TypeError('Use 1–32 letters A–Z, digits and single spaces. Start with a letter.');
  }
  if (/plex/i.test(project.name.replaceAll(' ', ''))) {
    throw new TypeError('Plex is a reserved font name. Choose a new family name.');
  }
  for (const [char, edit] of Object.entries(project.edits)) {
    if (!Object.hasOwn(source.glyphs, char) || !exact(edit, ['variant', 'points']) ||
        !Number.isInteger(edit.variant) || !source.glyphs[char][edit.variant]) {
      throw new TypeError('Unknown character or drawing in the project.');
    }
    const drawing = source.glyphs[char][edit.variant];
    const points = edit.points;
    if (!Array.isArray(points) || points.length !== drawing.points.length) {
      throw new TypeError(`Expected ${drawing.points.length} points for ${char}.`);
    }
    for (const point of points) {
      if (!Array.isArray(point) || point.length !== 2 ||
          !Number.isInteger(point[0]) || point[0] < 0 || point[0] > source.cell ||
          !Number.isInteger(point[1]) || point[1] < -250 || point[1] > 900) {
        throw new TypeError(`Use whole units for ${char} within x 0–${source.cell} and y −250–900.`);
      }
    }
    // A contour must span at least two dimensions. Coincident controls are legal.
    let start = 0;
    for (const end of drawing.ends) {
      const contour = points.slice(start, end + 1);
      const [x, y] = contour[0];
      const second = contour.find(([u, v]) => u !== x || v !== y);
      if (!second || contour.every(([u, v]) => (second[0] - x) * (v - y) === (second[1] - y) * (u - x))) {
        throw new TypeError(`A contour in ${char} has collapsed to a line or point.`);
      }
      start = end + 1;
    }
  }
}

function compileOutlines(source, project) {
  validateOutlineProject(source, project);
  const raw = atob(source.font);
  const font = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) font[i] = raw.charCodeAt(i);
  const view = new DataView(font.buffer);
  const program = source.program;
  for (const [char, {variant, points}] of Object.entries(project.edits)) {
    const drawing = source.glyphs[char][variant];
    const slot = program.slots[char][variant];
    // Keep the source hints for a drawing selected without any point changes.
    const moved = points.some(([x, y], i) => x !== drawing.points[i][0] || y !== drawing.points[i][1]);
    for (const offset of program.maps[char]) view.setUint16(offset, moved ? slot.id : slot.original);
    if (!moved) continue;

    const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
    const box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    box.forEach((value, i) => view.setInt16(slot.outline + 2 + i * 2, value));
    view.setInt16(slot.bearing, box[0]);
    // Skip the header, contour ends, instruction length and per-point flags.
    let pos = slot.outline + 12 + 2 * drawing.ends.length + points.length;
    for (const axis of [xs, ys]) {
      let previous = 0;
      for (const value of axis) {
        view.setInt16(pos, value - previous);
        previous = value;
        pos += 2;
      }
    }
  }

  const family = project.name;
  const ps = family.replaceAll(' ', '') + '-Regular';
  const names = {1: family, 3: '0.100;NONE;' + ps, 4: family + ' Regular', 6: ps};
  for (const [id, name] of Object.entries(names)) {
    const [length, offset, capacity] = program.names[id];
    if (name.length * 2 > capacity) throw new RangeError('Family name exceeds the template.');
    view.setUint16(length, 2 * name.length);
    font.fill(0, offset, offset + capacity);
    for (let i = 0; i < name.length; i++) view.setUint16(offset + 2 * i, name.charCodeAt(i));
  }

  // sfnt checksums use big-endian words, including each table's padding.
  function checksum(start, size) {
    let sum = 0;
    for (let i = start; i < start + size; i += 4) sum += view.getUint32(i);
    return sum >>> 0;
  }
  for (const [entry, start, size] of program.checksums) view.setUint32(entry, checksum(start, size));
  view.setUint32(program.adjustment, 0);
  view.setUint32(program.adjustment, 0xB1B0AFBA - checksum(0, font.length));
  return font;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {compileOutlines, validateOutlineProject};
}
