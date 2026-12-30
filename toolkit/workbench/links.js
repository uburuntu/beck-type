// A v1 link carries the same design as a .beck file. Each row starts with a
// character and variant, then (point index, x, y) for each moved point in order.
const DesignLinks = (() => {
  const validate = typeof module !== 'undefined' && module.exports
    ? require('../outlines.js').validateOutlineProject : validateOutlineProject;
  const limit = 1800;

  // CRC-32 detects accidental changes, including edits that still parse as JSON.
  function checksum(text) {
    let crc = -1;
    for (const char of text) {
      crc ^= char.charCodeAt(0);
      for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
    }
    return (~crc >>> 0).toString(16).padStart(8, '0');
  }

  function encode(source, project) {
    validate(source, project);
    const rows = Object.entries(project.edits).map(([char, {variant, points}]) => {
      const base = source.glyphs[char][variant].points;
      const row = [char, variant];
      points.forEach(([x, y], i) => {
        if (x !== base[i][0] || y !== base[i][1]) row.push(i, x, y);
      });
      return row;
    });
    // The v1 character set is printable ASCII plus ß. All fit in one byte.
    const data = JSON.stringify([project.version, project.source, project.name, rows]);
    const body = btoa(data).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
    if (body.length + 8 > limit) {
      throw new RangeError('This design is too large for a link. Share the font kit ZIP instead.');
    }
    return body + checksum(body);
  }

  function decode(source, token) {
    const invalid = new TypeError('Invalid or incomplete design link. Ask for a new link or the font kit ZIP.');
    if (typeof token !== 'string' || token.length > limit || !/^[A-Za-z0-9_-]+$/.test(token)) throw invalid;
    const body = token.slice(0, -8);
    if (checksum(body) !== token.slice(-8)) throw invalid;
    let data;
    try {
      data = JSON.parse(atob(body.replaceAll('-', '+').replaceAll('_', '/')));
    } catch {
      throw invalid;
    }
    if (!Array.isArray(data) || data.length !== 4 || !Array.isArray(data[3])) throw invalid;
    const [version, pin, name, rows] = data;
    const project = {version, source:pin, name, edits:{}};
    validate(source, project);
    for (const row of rows) {
      if (!Array.isArray(row) || (row.length - 2) % 3 !== 0) throw invalid;
      const [char, variant] = row;
      if (typeof char !== 'string' || !Object.hasOwn(source.glyphs, char) ||
          !Number.isInteger(variant) || !source.glyphs[char][variant]) throw invalid;
      const points = source.glyphs[char][variant].points.map(([x, y]) => [x, y]);
      for (let i = 2; i < row.length; i += 3) {
        const index = row[i];
        if (!Number.isInteger(index) || index < 0 || index >= points.length) throw invalid;
        points[index] = [row[i + 1], row[i + 2]];
      }
      project.edits[char] = {variant, points};
    }
    // Validate the reconstructed contours and reject duplicate or redundant
    // changes, reordered points and alternative encodings of the same data.
    if (encode(source, project) !== token) throw invalid;
    return project;
  }
  return {encode, decode};
})();
if (typeof module !== 'undefined' && module.exports) module.exports = DesignLinks;
