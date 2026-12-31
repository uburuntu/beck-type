import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const run = promisify(execFile);

/** Query a trusted Glyphry executable. Process errors reject the promise. */
export async function describe(binary = 'glyphry') {
  const { stdout } = await run(binary, ['describe']);
  const info = JSON.parse(stdout);
  if (info.protocol !== 1) throw new Error('Unsupported Glyphry protocol');
  return info;
}
