"""Check stored results, or compare a locally reproduced run. Python standard library only."""
import argparse
import csv
import gzip
import hashlib
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGEST = 'dd435633a8f1209ad8b03e0bb475bab539c0b626c9484e9ea64d93e44f2ddc9d'

def read(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def check(ok, message):
    if not ok:
        raise ValueError(message)

def verify(folder):
    rows = read(ROOT/'data/judgments.csv')
    gold = {(r['task'],r['article_id']):int(r['relevant']) for r in rows}
    check(len(gold)==len(rows)==100 and set(gold.values())=={0,1},'Review file is incomplete')
    metrics = {(r['task'],int(r['cutoff'])):r for r in read(folder/'precision.csv')}
    result = {}
    for task in ('insurance','weather'):
        ranked = read(folder/f'{task}_top50.csv')
        ids = [r['article_id'] for r in ranked]
        titles = {r['title'].strip().casefold() for r in ranked}
        scores = [float(r['cosine']) for r in ranked]
        check(len(ids)==len(set(ids))==len(titles)==50,task+' must have 50 distinct IDs and titles')
        check([int(r['rank']) for r in ranked]==list(range(1,51)),task+' ranks are inconsistent')
        check(scores==sorted(scores,reverse=True) and all(-1<=x<=1 for x in scores),task+' score order')
        judgments = [gold[task,key] for key in ids]
        check(judgments==[int(float(r['relevant'])) for r in ranked],task+' labels do not match')
        for k in (10,50):
            hits = sum(judgments[:k])
            row = metrics[task,k]
            check(int(row['judged'])==k and int(row['relevant'])==hits and
                  math.isclose(float(row['precision']),hits/k),task+' metric mismatch')
            print(f'{task:<10} P@{k} = {hits}/{k} ({hits/k:.0%})')
        result[task] = ids
    return result

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare-run',action='store_true')
    args = parser.parse_args()
    snapshot = gzip.decompress((ROOT/'data/agriculture.csv.gz').read_bytes())
    check(hashlib.sha256(snapshot).hexdigest()==DIGEST,'Unexpected snapshot')
    baseline = verify(ROOT/'results')
    if args.compare_run:
        print('Local run')
        check(verify(ROOT/'run/results')==baseline,'Ranked IDs differ from reference')
        print('Both lists match the reference, including order.')
