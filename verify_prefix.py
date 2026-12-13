"""Optional quick real-input verification using the first 1,000 baskets."""
import json, multiprocessing, sys, platform
from pathlib import Path
from mba import sha256
from verify_correctness import check, require

def main():
    source=Path('data/baskets.json'); audit=json.loads(Path('data/audit.json').read_text())
    h=sha256(source); require(h==audit['baskets_sha256'],'Dataset hash mismatch')
    baskets=json.loads(source.read_text())[:1000]
    env=dict(python=sys.version.split()[0], platform=platform.platform(), process_start_method=multiprocessing.get_start_method(), dataset_sha256=h, source_sha256={f:sha256(Path(f)) for f in ['mba.py','parallel_mba.py','verify_correctness.py','verify_prefix.py']})
    out=Path(sys.argv[1] if len(sys.argv)>1 else 'verification_prefix.json')
    require(not out.exists(),'Choose a new output path')
    results=list(check('first_1000',baskets,[1,2,4,8],repeats=1,digest=True))
    out.write_text(json.dumps(dict(environment=env,results=results),indent=2)+'\n')
    print(f'PASS: {len(results)} trials; evidence: {out}',flush=True)
if __name__=='__main__':
    multiprocessing.freeze_support(); main()
