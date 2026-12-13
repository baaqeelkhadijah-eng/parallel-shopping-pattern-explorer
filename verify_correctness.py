"""Independent correctness tests for Stage 3 (Member 2)."""
import argparse, json, math, multiprocessing, platform, sys, gc
from collections import Counter
from itertools import chain
from pathlib import Path
from mba import count_pairs, fingerprint, frequent_pairs, sha256
from parallel_mba import partition_baskets, count_pairs_parallel

def require(ok, msg):
    if not ok: raise AssertionError(msg)

def check(name, baskets, workers_list, oracle=None, repeats=1, digest=False):
    seq = count_pairs(baskets)
    if oracle is not None: require(seq == oracle, 'Manual oracle mismatch')
    total = sum(math.comb(len(b), 2) for b in baskets)
    require(seq.total() == total, 'Sequential total mismatch')
    rows = frequent_pairs(seq, len(baskets), .01)
    sh = fingerprint(seq) if digest else None
    for workers in workers_list:
        parts = partition_baskets(baskets, workers)
        # Object IDs distinguish separate occurrences of identical-content baskets.
        expected = Counter(map(id,baskets))
        actual = Counter(map(id,chain.from_iterable(parts)))
        missing = sum((expected-actual).values()); extra = sum((actual-expected).values())
        require(missing == extra == 0, 'Basket coverage mismatch')
        require(len(parts) == min(workers,len(baskets)), 'Partition count mismatch')
        for trial in range(1,repeats+1):
            par = count_pairs_parallel(baskets, workers)
            require(par == seq, f'{name}: complete pair counts differ')
            require(par.total() == total, 'Parallel total mismatch')
            require(frequent_pairs(par,len(baskets),.01) == rows, 'Frequent output mismatch')
            ph = fingerprint(par) if digest else None
            require(sh == ph, 'Fingerprint mismatch')
            r = dict(case=name,workers=workers,trial=trial,baskets=len(baskets),missing_baskets=missing,duplicated_or_extra_baskets=extra,pair_occurrences=total,distinct_pairs=len(seq),frequent_pairs=len(rows),mismatched_pair_counts=0,frequent_output_equal=True,sequential_sha256=sh,parallel_sha256=ph,status='PASS')
            print(json.dumps(r),flush=True)
            yield r
            del par; gc.collect()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('data'))
    p.add_argument('--out',type=Path,default=Path('verification.json'))
    p.add_argument('--suite',choices=['small','full','all'],default='all')
    a=p.parse_args(); require(not a.out.exists(),'Choose a new output path')
    source=a.data/'baskets.json'; audit=json.loads((a.data/'audit.json').read_text())
    h=sha256(source); require(h==audit['baskets_sha256'],'Dataset hash mismatch')
    baskets=json.loads(source.read_text())
    require(len(baskets)==audit['baskets'],'Basket count mismatch')
    require(all(b==sorted(set(b)) for b in baskets),'Noncanonical basket')
    require(sum(math.comb(len(b),2) for b in baskets)==audit['pair_occurrences'],'Audit total mismatch')
    env=dict(python=sys.version.split()[0],platform=platform.platform(),process_start_method=multiprocessing.get_start_method(),dataset_sha256=h,source_sha256={f:sha256(Path(__file__).with_name(f)) for f in ['mba.py','parallel_mba.py','verify_correctness.py']})
    print(json.dumps(env),flush=True); results=[]
    if a.suite in ('small','all'):
        cases=[('empty',[],Counter()),('singleton',[['A']],Counter()),('known_pairs',[['A','B','C'],['A','B'],['B','C'],['D']],Counter({('A','B'):2,('A','C'):1,('B','C'):2})),('identical_baskets',[['A','B'] for _ in range(7)],Counter({('A','B'):7})),('global_support',[['A','B'] for _ in range(2)]+[['C'] for _ in range(198)],Counter({('A','B'):2}))]
        for name,data,oracle in cases: results.extend(check(name,data,[1,2,4,8],oracle))
        try: count_pairs_parallel(baskets[:2],0)
        except ValueError: print('Invalid worker count rejected: PASS',flush=True)
        else: raise AssertionError('Zero workers should fail')
        results.extend(check('25_percent',baskets[:len(baskets)//4],[1,2,4,8],repeats=2))
    if a.suite in ('full','all'): results.extend(check('100_percent',baskets,[4],digest=True))
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(json.dumps(dict(environment=env,results=results),indent=2)+'\n')
    print(f'PASS: {len(results)} trials; evidence: {a.out}',flush=True)

if __name__=='__main__':
    multiprocessing.freeze_support(); main()
