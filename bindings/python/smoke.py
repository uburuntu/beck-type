import json
import sys

from glyphry import GlyphryError, describe, invoke

binary = sys.argv[1]
if len(sys.argv) == 2:
    print(json.dumps(describe(binary)))
else:
    try:
        print(json.dumps(invoke(*sys.argv[2:], binary=binary)))
    except GlyphryError as error:
        print(json.dumps({"status": error.status, "report": error.report}))
