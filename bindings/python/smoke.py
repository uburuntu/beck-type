import json
import sys

from glyphry import describe

print(json.dumps(describe(sys.argv[1])))
