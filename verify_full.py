"""Full-input exact verification with reduced verification overhead."""
import argparse, gc, json, math, multiprocessing, platform, sys
from collections import Counter
from itertools import chain
from pathlib import Path
from mba import count_pairs, fingerprint, sha256
from parallel_mba import count_pairs_parallel, partition_baskets
from verify_correctness import require

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--out',type=Path,default=Path('verification_full_exact.json'))
    a=p.parse_args(); require(not a.out.exists(),'Choose a new output path')
    source=Path('data/baskets.json'); audit=json.loads(Path('data/audit.json').read_text()); h=sha256(source)
    require(h==audit['baskets_sha256'],'Dataset hash mismatch')
    baskets=json.loads(source.read_text()); require(len(baskets)==audit['baskets'],'Basket count mismatch')
    require(all(b==sorted(set(b)) for b in baskets),'Noncanonical basket')
    total=sum(math.comb(len(b),2) for b in baskets); require(total==audit['pair_occurrences'],'Audit total mismatch')
    parts=partition_baskets(baskets,a.workers); expected=Counter(map(id,baskets)); actual=Counter(map(id,chain.from_iterable(parts)))
    missing=sum((expected-actual).values()); extra=sum((actual-expected).values()); require(missing==extra==0,'Basket coverage mismatch')
    del parts,expected,actual
    env=dict(python=sys.version.split()[0],platform=platform.platform(),process_start_method=multiprocessing.get_start_method(),dataset_sha256=h,source_sha256={f:sha256(Path(f)) for f in ['mba.py','parallel_mba.py','verify_full.py','verify_correctness.py']})
    print(json.dumps(env),flush=True); print('Input and partition checks: PASS',flush=True)
    seq=count_pairs(baskets); require(seq.total()==total,'Sequential total mismatch'); print('Sequential count complete',flush=True)
    par=count_pairs_parallel(baskets,a.workers); print('Parallel count complete',flush=True)
    # Positive counts: exact dictionary equality checks every key and value.
    require(dict.__eq__(seq,par),'Complete pair counts differ'); require(par.total()==total,'Parallel total mismatch')
    print('Exact complete map comparison: PASS',flush=True)
    # Filter both maps independently; sort only retained rows (equivalent to the original global filter).
    cutoff=math.ceil(.01*len(baskets))
    sr=sorted(((a,b,c,c/len(baskets)) for (a,b),c in seq.items() if c>=cutoff),key=lambda x:(-x[2],x[:2]))
    pr=sorted(((a,b,c,c/len(baskets)) for (a,b),c in par.items() if c>=cutoff),key=lambda x:(-x[2],x[:2]))
    require(sr==pr,'Frequent output mismatch'); print('Global support output: PASS',flush=True)
    # One canonical digest is sufficient after exact equality; no separately computed parallel hash claimed.
    del par; gc.collect(); digest=fingerprint(seq)
    r=dict(case='100_percent',workers=a.workers,trial=1,baskets=len(baskets),missing_baskets=missing,duplicated_or_extra_baskets=extra,pair_occurrences=total,distinct_pairs=len(seq),frequent_pairs=len(sr),mismatched_pair_counts=0,frequent_output_equal=True,canonical_sha256=digest,sha256_note='Computed from sequential map after exact equality with parallel map',status='PASS')
    print(json.dumps(r),flush=True); a.out.write_text(json.dumps(dict(environment=env,results=[r]),indent=2)+'\n')
    print('PASS: full exact verification',flush=True)
if __name__=='__main__':
    multiprocessing.freeze_support(); main()
