import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const run = promisify(execFile);

export class GlyphryError extends Error {
  constructor(status, report) {
    super(report.error ?? (report.complete === false ? 'incomplete sketch' : 'comparison did not match'));
    this.status = status;
    this.report = report;
  }
}

/** Run one JSON command without a shell. Supply a trusted executable. */
export async function invoke(command, args = [], binary = 'glyphry') {
  let stdout;
  try {
    ({ stdout } = await run(binary, [command, ...args], { maxBuffer: 16 * 1024 * 1024 }));
  } catch (error) {
    if (typeof error.code !== 'number') throw error;
    throw new GlyphryError(error.code, JSON.parse(error.stdout || error.stderr));
  }
  const value = JSON.parse(stdout);
  const isObject = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  if (command === 'propose' && Array.isArray(value) && value.every(isObject)) return value;
  if (!isObject(value)) {
    throw new Error('Expected a JSON object from Glyphry');
  }
  return value;
}

/** Query the available commands and check the process protocol. */
export async function describe(binary = 'glyphry') {
  const info = await invoke('describe', [], binary);
  if (info.protocol !== 1) throw new Error('Unsupported Glyphry protocol');
  return info;
}
