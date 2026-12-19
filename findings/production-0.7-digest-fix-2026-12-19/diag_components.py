import sys, hashlib, json
from pathlib import Path
from app.casepack.loader import load_casepack
from app.casepack.validate import validate_pack_dir
from app.simulation.content import canonical_json, load_runtime_pack
from app.transformation.model import load_content

p = Path(sys.argv[1])
r = load_runtime_pack(p)
print('digest', r.pack_digest)
print('casepack', hashlib.sha256(canonical_json(r.casepack)).hexdigest())
print('runtime', hashlib.sha256(canonical_json(r.runtime)).hexdigest())
t = load_content(p)
print('transformation', hashlib.sha256(canonical_json(t)).hexdigest())
print('transformation keys', sorted(t.keys()))
print('pack keys', sorted(r.casepack.model_dump(mode='json').keys()))
