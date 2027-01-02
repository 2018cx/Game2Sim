"""Validate final Stretch 3 evidence without reconstructing a task or score."""
import argparse,csv,gzip,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
def require(ok,detail):
    if not ok: raise AssertionError(detail)
def stream(path):
    with gzip.open(path,'rt',encoding='utf-8') as f:
        for l in f: yield json.loads(l)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--recordings',required=True);ap.add_argument('--media',required=True);args=ap.parse_args()
    trials=list(csv.DictReader((P/'results/trials.csv').open()))
    task=json.loads((P/'task.json').read_text());seeds=task['seeds']
    lookup={(r['condition'],int(r['seed'])):r for r in trials}
    expected={(c,s) for c in ('win','lose','lose_rule_off','shortcut') for s in seeds}
    require(len(trials)==len(expected) and set(lookup)==expected,'incorrect or duplicated 64-trial grid')
    for seed in seeds:
        for cond in ('win','lose','lose_rule_off','shortcut'):
            row=lookup[cond,seed];events=[json.loads(l) for l in (P/row['trace_ref']).read_text().splitlines()]
            require(bool(events),'missing events')
            stock=[e for e in events if e['event']=='shelf_stocked']
            paid=[e for e in events if e['event']=='checkout_paid']
            if cond in ('win','lose_rule_off'):
                require(len(stock)==6 and len(paid)==2 and events[-1]['event']=='round_complete',(seed,cond))
            else:
                require(not paid and events[-1]['event']=='urgent_customer_left',(seed,cond))
            require(not any(e['event']=='checkout_credit_without_shelf' for e in events),(seed,cond))
        for cond in (('win','lose') if seed==0 else ('win',)):
            p=Path(args.recordings)/f'{cond}-{seed:02d}.jsonl.gz'
            n=0; ev=[]; last=None; have_contact=False
            for row in stream(p):
                require(all(k in row for k in ('qpos','qvel','ctrl','body_pos','camera_pos','contacts','events','act','score_cents')),(p,n))
                n+=1; ev.extend(row['events']);last=row
                have_contact|=any(a[0] in ('finger_left','finger_right') or a[1] in ('finger_left','finger_right') for a in row['contacts'])
            require(n>100 and have_contact and last is not None,(p,n,'no contact'))
            expected_terminal='round_complete' if cond=='win' else 'urgent_customer_left'
            require(ev[-1]['event']==expected_terminal,(p,'terminal'))
            require(abs(last['t']-float(lookup[cond,seed]['seconds']))<.01,(p,'time mismatch'))
    needed=('market-whole-scene.png','market-handled-object.png','market-robot-working.png',
            'market-native-model-camera.png','market-native-head-camera.png','market-win.mp4',
            'market-loss.mp4','market-win.frames.json','market-loss.frames.json')
    for name in needed:
        require((Path(args.media)/name).stat().st_size>1000,name)
    print(f'Verified 64 condition traces, 17 native recordings and {len(needed)} media files/manifests')
if __name__=='__main__': main()
