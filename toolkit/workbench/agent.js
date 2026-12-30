// The standalone command and the browser share the compiler and kit writer.
// All projects, including user-supplied .beck files, are data only.
const fs = require('node:fs');
const {join} = require('node:path');
const {createHash} = require('node:crypto');

function fail(code, message) {
  throw Object.assign(new Error(message), {code});
}

function parse([command, ...args]) {
  const opts = {command, edits:[]};
  if (command === 'list' && !args.length) return opts;
  if (command !== 'build' && command !== 'inspect') {
    fail('USAGE', 'Use list, inspect GLYPH [--from SOURCE], or build --from SOURCE --out DIR.');
  }
  if (command === 'inspect') opts.glyph = args.shift();
  for (let i = 0; i < args.length; i += 2) {
    const flag = args[i], value = args[i + 1];
    if (!value || value.startsWith('--')) fail('USAGE', 'Supply a value after each option.');
    if (flag === '--variant' || flag === '--point') {
      opts.edits.push([flag, value]);
    } else if (flag === '--from' || (command === 'build' && ['--name', '--out', '--brief'].includes(flag))) {
      const key = flag.slice(2);
      if (Object.hasOwn(opts, key)) fail('USAGE', 'Only --variant and --point can be repeated.');
      opts[key] = value;
    } else {
      fail('USAGE', 'Unknown option for this command.');
    }
  }
  if (command === 'build' && (!opts.from || !opts.out)) {
    fail('USAGE', 'Use build --from SOURCE --out DIR [--name NAME] [--brief tide] [--variant g=1] [--point g:0=495,17].');
  }
  return opts;
}

function loadProject({source, projects}, id = 'original') {
  if (id === 'original') return {version:1, source:source.sha256, name:'Beck Grove', edits:{}};
  if (Object.hasOwn(projects, id)) return projects[id];
  if (!id.endsWith('.beck')) fail('UNKNOWN_SOURCE', 'Choose a preset from list, original or a .beck file.');
  let text;
  try {
    const info = fs.statSync(id);
    if (info.isFile() && info.size <= 1024 * 1024) text = fs.readFileSync(id, 'utf8');
  } catch {
    fail('PROJECT_READ', 'Could not read the selected .beck file.');
  }
  if (!text) fail('PROJECT_READ', 'Choose a nonempty .beck file of at most 1 MB.');
  try {
    return JSON.parse(text);
  } catch {
    fail('INVALID_PROJECT', 'The .beck file must contain valid JSON.');
  }
}

function validate(source, project) {
  try {
    validateOutlineProject(source, project);
  } catch (error) {
    fail('INVALID_PROJECT', error.message);
  }
}

function drawings(source, char) {
  if (!Object.hasOwn(source.glyphs, char)) fail('UNKNOWN_GLYPH', 'Choose one editable character from list.');
  return source.glyphs[char];
}

function variants(drawings) {
  return drawings.map(({label, points}, variant) => ({variant, label, count:points.length}));
}

function editProject(source, project, edits) {
  // Apply in command-line order. Selecting a variant resets its points.
  for (const [flag, value] of edits) {
    const choose = flag === '--variant';
    const match = choose ? /^(.)=(\d+)$/u.exec(value) : /^(.):(\d+)=(-?\d+),(-?\d+)$/u.exec(value);
    if (!match) fail('USAGE', 'Use --variant g=1 or --point g:0=495,17 with zero-based indices.');
    const char = match[1], index = Number(match[2]);
    const options = drawings(source, char);
    const current = project.edits[char];
    const variant = choose ? index : current?.variant ?? 0;
    if (!options[variant]) fail('UNKNOWN_VARIANT', 'Inspect the glyph to find its available drawings.');
    const points = !choose && current ? current.points : options[variant].points.map(([x,y]) => [x,y]);
    if (!choose) {
      if (index >= points.length) fail('UNKNOWN_POINT', 'Inspect the selected drawing for valid point indices.');
      points[index] = [Number(match[3]), Number(match[4])];
    }
    // Like Reset glyph in the editor, omit unmodified source drawings.
    if (variant === 0 && points.every(([x,y], i) => {
      const original = options[0].points[i];
      return x === original[0] && y === original[1];
    })) delete project.edits[char];
    else project.edits[char] = {variant, points};
  }
  validate(source, project);
}

function inspect(source, project, glyph) {
  const options = drawings(source, glyph);
  const edit = project.edits[glyph];
  const variant = edit?.variant ?? 0;
  const drawing = options[variant];
  const points = drawing.points.map(([baseX, baseY, onCurve], index) => {
    const [x,y] = edit?.points[index] ?? [baseX, baseY];
    return {index, x, y, onCurve};
  });
  return {glyph, variant, variants:variants(options), ends:drawing.ends, points};
}

function publish(folder, files) {
  const written = [];
  try {
    fs.mkdirSync(folder, {recursive:true});
    return Object.entries(files).map(([name, contents]) => {
      const path = join(folder, name);
      const bytes = Buffer.from(contents);
      const fd = fs.openSync(path, 'wx');
      written.push(path);
      try {
        fs.writeFileSync(fd, bytes);
      } finally {
        fs.closeSync(fd);
      }
      return {path, bytes:bytes.length, sha256:createHash('sha256').update(bytes).digest('hex')};
    });
  } catch (error) {
    // Never replace existing downloads or leave an incomplete kit on a collision.
    for (const path of written) fs.rmSync(path, {force:true});
    if (error.code === 'EEXIST') fail('OUTPUT_EXISTS', 'An output already exists. Choose a fresh --out directory.');
    fail('OUTPUT_WRITE', 'Could not write the kit. Choose a writable --out directory.');
  }
}

async function main(data, args) {
  const opts = parse(args);
  const {source, projects, briefs} = data;
  if (opts.brief && !Object.hasOwn(briefs, opts.brief)) fail('UNKNOWN_BRIEF', 'Use --brief tide or omit it.');
  const meta = {source:source.sha256, units:source.units, cell:source.cell};
  if (opts.command === 'list') {
    const glyphs = Object.keys(source.glyphs);
    const alternates = {};
    for (const char of glyphs) {
      const options = source.glyphs[char];
      if (options.length > 1) alternates[char] = variants(options);
    }
    const presets = ['original', ...Object.keys(projects)].map(id => {
      const project = loadProject(data, id);
      validate(source, project);
      return {id, name:project.name, edited:Object.keys(project.edits)};
    });
    return {...meta, glyphs, alternates, presets, briefs:Object.keys(briefs)};
  }
  const project = loadProject(data, opts.from);
  validate(source, project);
  if (opts.name) project.name = opts.name;
  editProject(source, project, opts.edits);
  const {name} = project;
  const result = {...meta, name, edited:Object.keys(project.edits)};
  if (opts.command === 'inspect') return {...result, ...inspect(source, project, opts.glyph)};
  const original = Buffer.from(source.font, 'base64');
  if (createHash('sha256').update(original).digest('hex') !== source.templateSha256) {
    fail('TEMPLATE_MISMATCH', 'Download a fresh workbench. The font template is damaged.');
  }
  const ttf = compileOutlines(source, project);
  const woff2 = await encodeWoff2(ttf);
  const files = designFiles({name, original, ttf, woff2, project, license:source.license, brief:briefs[opts.brief]});
  files[name.replaceAll(' ', '')+'.zip'] = designArchive(files);
  return {...result, files:publish(opts.out, files)};
}

async function runWorkbench(data) {
  try {
    const result = await main(data, process.argv.slice(2));
    console.log(JSON.stringify({ok:true, ...result}));
  } catch (error) {
    process.exitCode = 1;
    console.log(JSON.stringify({ok:false, error:{code:error.code || 'BUILD_FAILED', message:error.message}}));
  }
}
