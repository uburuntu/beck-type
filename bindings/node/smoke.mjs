import { describe, GlyphryError, invoke } from './glyphry.mjs';

const [, , binary, command, ...args] = process.argv;
try {
  console.log(JSON.stringify(command ? await invoke(command, args, binary) : await describe(binary)));
} catch (error) {
  if (!(error instanceof GlyphryError)) throw error;
  console.log(JSON.stringify({status: error.status, report: error.report}));
}
