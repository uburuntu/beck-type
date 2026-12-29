"""Compare every profile transfer on the published page with the Python adapters."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from families.pairwise import source_adapters

CHECK = """
const {transferPlan} = require('./toolkit/transfer.js');
const docs = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const rows = [];
for (const source of docs) {
  const keys = Object.keys(source.bindings);
  for (let i=0; i<2**keys.length; i++) {
    const bits = i.toString(2).padStart(keys.length, '0');
    const choices = Object.fromEntries(keys.map((k,j) => [k,bits[j]==='1']));
    for (const target of docs) rows.push(transferPlan(source,target,choices));
  }
}
process.stdout.write(JSON.stringify(rows));
"""


def compare():
    page = (ROOT / 'dist/site/pairwise/index.html').read_text(encoding="utf8")
    data, _ = json.JSONDecoder().raw_decode(page.partition("const data=")[2])
    docs = data["adapters"]
    registry = source_adapters()
    # Key order matters for the installed name, never for matching a preference.
    if (page.count((ROOT / 'toolkit/transfer.js').read_text(encoding="utf8")) != 1 or
            json.dumps(docs) != json.dumps({k: a.to_dict() for k, a in registry.items()})):
        raise ValueError("Rebuild the Pairwise site with the current adapters and transfer code")
    results = json.loads(subprocess.check_output(["node", "-e", CHECK], cwd=ROOT,
                                               input=json.dumps(list(docs.values())).encode()))
    index = passed = 0
    for source in registry.values():
        keys = list(source.bindings)
        for bits in product((False, True), repeat=len(keys)):
            for target in registry.values():
                row = source.migrate(dict(zip(keys, bits)), target)
                expected = {k: row[k] for k in ("preserved", "unsupported", "dropped", "defaults",
                                                 "compatible", "choices")}
                if results[index] != expected or list(results[index]["choices"] or {}) != list(row["choices"] or {}):
                    raise ValueError(source.id, bits, target.id, expected, results[index])
                passed += row["compatible"]
                index += 1
    if len(results) != index:
        raise ValueError("Unexpected number of previews", len(results), index)
    return {"matched": index, "compatible": passed, "blocked": index - passed}


if __name__ == "__main__":
    print(json.dumps(compare()))
