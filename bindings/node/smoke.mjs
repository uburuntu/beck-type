import { describe } from './glyphry.mjs';

console.log(JSON.stringify(await describe(process.argv[2])));
