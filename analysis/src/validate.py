"""Independent arithmetic checks with CSV, statistics and explicit tied ranks."""
import csv
import math
import statistics as stats
from collections import defaultdict,Counter
import pandas as pd
from .prepare import DATA, RES, FIG, require, validate_ids


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def ranks(values):
    lookup={}
    start=1
    for x,n in sorted(Counter(values).items()):
        lookup[x]=start+(n-1)/2
        start+=n
    return [lookup[x] for x in values]


def near(x,y,tol=1e-8):
    require(math.isclose(float(x),float(y),abs_tol=tol,rel_tol=tol),f'{x} differs from {y}')


def check_sensitivity():
    """Recompute all exploratory cells from counts, explicit midranks and standard library summaries."""
    dur=read(RES/'measure_duration.csv')
    freq=read(RES/'measure_frequency.csv')
    require(len(dur)==48 and len(freq)==16,'Exploration counts')
    def by_metric(rows,metric):
        a,b={'standard':(1,1),'double':(1,2),'likes':(1,0),'comments':(0,1)}[metric]
        g=defaultdict(list)
        for v in rows:
            if v['likes']!='' and v['comments']!='':
                y=(a*float(v['likes'])+b*float(v['comments']))*100/int(v['views'])
                g[v['channel_id']].append((int(v['duration_sec']),y))
        return g
    functions={'median':stats.median,'mean':stats.mean}
    for sample,file in [('original','videos.csv'),('followup','replication_videos.csv')]:
        obs=[v for v in read(DATA/file) if v.get('eligible','True')=='True']
        counts=Counter(v['channel_id'] for v in obs)
        for metric in ('standard','double','likes','comments'):
            g=by_metric(obs,metric)
            for r in freq:
                if r['sample']!=sample or r['metric']!=metric:continue
                vals=[functions[r['stat']](v for _,v in group) for group in g.values()]
                near(len(g),r['channels'])
                near(stats.correlation(ranks([counts[i] for i in g]),ranks(vals)),r['rho'])
            for row in dur:
                if row['sample']!=sample or row['metric']!=metric:continue
                k=int(row['seconds'])
                op=functions[row['stat']]
                diffs=[]
                for group in g.values():
                    a=[v for sec,v in group if sec<=k]
                    b=[v for sec,v in group if sec>k]
                    if min(len(a),len(b))>=5:diffs.append(op(a)-op(b))
                near(stats.median(diffs),row['gap'])
                near(stats.mean(diffs),row['mean_gap'])
                near(len(diffs),row['pairs'])
                near(sum(v>0 for v in diffs),row['higher'])
                near(sum(v==0 for v in diffs),row['ties'])
        missing=Counter(r['channel_id'] for r in obs if '' in (r['likes'],r['comments']))
        audit=next(r for r in read(RES/'interaction_audit.csv') if r['sample']==sample)
        near(missing.most_common(1)[0][1],audit['top_missing'])
        near(sum(missing.values()),len(obs)-int(audit['complete']))
        for key in ['likes','comments']:
            near(sum(float(v[key]) for v in obs if '' not in (v['likes'],v['comments'])),audit[key])
        flags={r['video_id'] for r in obs if r['likes'] and float(r['likes'])>int(r['views'])}
        require(flags=={r['video_id'] for r in read(RES/'rate_flags.csv') if r['sample']==sample},'Rate flags')
        for row in read(RES/'quality_checks.csv'):
            if row['sample']!=sample:continue
            omit={'primary':set(),'complete_channels':set(missing),'omit_top_missing':{missing.most_common(1)[0][0]},'mask_flags':set()}[row['rule']]
            used=[r for r in obs if r['channel_id'] not in omit and (row['rule']!='mask_flags' or r['video_id'] not in flags)]
            g=by_metric(used,'standard')
            near(len(g),row['channels'])
            near(stats.correlation(ranks([counts[i] for i in g]),ranks([stats.mean(y for _,y in z) for z in g.values()])),row['rho'])
            for k in (1,5):
                pairs=[]
                for z in g.values():
                    a=[v for x,v in z if x<=60*k]
                    b=[v for x,v in z if x>60*k]
                    if min(len(a),len(b))>=5:pairs.append(stats.median(a)-stats.median(b))
                near(stats.median(pairs),row['gap_'+str(k)])
                near(len(pairs),row['pairs_'+str(k)])
def check_profiles():
    from datetime import date
    values=read(RES/'case_periods.csv')
    require(len(values)==12,'Case rows')
    for name,file in [('original','videos_clean'),('followup','replication_videos')]:
        raw=[r for r in read(DATA/(file+'.csv')) if r.get('eligible','True')=='True']
        g=defaultdict(lambda:[[] for _ in range(6)])
        for v in raw:
            b=(date.fromisoformat(v['published_at'][:10])-date(2026,6,1)).days//28
            if b in range(6):
                g[v['channel_id']][b].append(None if '' in (v['likes'],v['comments']) else 100*(float(v['likes'])+float(v['comments']))/int(v['views']))
        eligible={k:min(map(len,z)) for k,z in g.items() if min(map(len,z))>=3 and
                  all(None not in a for a in z) and all(len(z[i])!=len(z[i+1]) for i in (0,2,4))}
        chosen=min(eligible,key=lambda k:(-eligible[k],k))
        for row in [r for r in values if r['sample']==name]:
            require(row['channel_id']==chosen,'Coverage rule')
            near(row['candidate_count'],len(eligible))
            z=g[chosen][int(row['block'])]
            near(len(z),row['uploads'])
            near(stats.mean(z),row['rate'])
        results=[r for r in read(RES/'frequency_bands.csv') if r['sample']==name]
        obs=read(RES/('channels.csv' if name=='original' else 'replication_channels.csv'))
        for row,lo,hi in zip(results,[0,1,3,7],[1,3,7,1e6]):
            rates=[float(r['mean_pct']) for r in obs if int(r['uploads'])>=10 and r['mean_pct'] and lo<=int(r['uploads'])*7/176<hi]
            near(row['size'],len(rates))
            near(row['median'],stats.median(rates))
    print('PASS: both coverage selections, all 12 case periods and eight posting bands.')



def verify():
    check_profiles()
    from .periods import verify_periods
    verify_periods()
    check_sensitivity()
    for ids in [['#NAME?'],['a'*11]*2,['01234'],[None]]:
        try:
            validate_ids(pd.Series(ids))
        except ValueError:
            continue
        raise AssertionError('Invalid identifier accepted')
    validate_ids(pd.Series(['-0123456789','_abcdefghij']))
    raw=read(DATA/'videos.csv')
    require(len(raw)==24388 and len(set(v['video_id'] for v in raw))==24388,'Raw count')
    groups=defaultdict(list)
    counts=Counter()
    for v in raw:
        k=v['channel_id']
        counts[k]+=1
        if v['comments'] and v['likes']:
            rate=(int(v['comments'])+int(v['likes']))/int(v['views'])*100
            groups[k].append((int(v['duration_sec']),rate))
    require(len(counts)==194 and len(groups)==192 and sum(map(len,groups.values()))==23491,
            'Unexpected channel or outcome count')
    cutoffs=read(RES/'cutoffs.csv')
    deltas={}
    for sec in [60,180,300,600]:
        diffs={}
        for k,values in groups.items():
            a=[v for length,v in values if length<=sec]
            b=[v for length,v in values if length>sec]
            if min(len(a),len(b))>=5:
                diffs[k]=stats.median(a)-stats.median(b)
        deltas[sec]=diffs
    fixed=set.intersection(*(set(d) for d in deltas.values()))
    require(len(fixed)==61,'Fixed cohort')
    for row in cutoffs:
        d=deltas[int(row['seconds'])]
        values=[d[k] for k in (fixed if row['cohort']=='fixed' else d)]
        near(len(values),row['n'])
        near(sum(x>0 for x in values),row['higher'])
        near(stats.median(values),row['median_pp'])
    near(stats.median(deltas[300].values()),.438010422)
    channels=read(RES/'channels.csv')
    x,y=[],[]
    for r in channels:
        k=r['channel_id']
        near(counts[k]*7/176,r['per_week'])
        if k in groups:
            mean=stats.mean(v for _,v in groups[k])
            near(mean,r['mean_pct'])
            x.append(counts[k])
            y.append(mean)
    rho=stats.correlation(ranks(x),ranks(y))
    check=read(RES/'frequency_checks.csv')[0]
    near(rho,check['rho'])
    near(rho,-.00711134927)
    near(check['p'],.922015249)
    # Verify supplemental outcomes using independent row-level arithmetic.
    extra=read(DATA/'low_upload_supplement.csv')
    require(len(extra)==50 and len({v['channel_id'] for v in extra})==12,'Supplement')
    validate_ids(pd.Series([v['video_id'] for v in raw+extra]))
    for v in extra:
        k=v['channel_id']
        counts[k]+=1
        if v['comments'] and v['likes']:
            groups[k].append((int(v['duration_sec']),100*(float(v['comments'])+float(v['likes']))/int(v['views'])))
    for row in read(RES/'expanded_frequency.csv'):
        keys=[k for k in counts if counts[k]>=int(row['min_uploads'])]
        rates=[k for k in keys if k in groups]
        near(len(keys),row['channels'])
        near(sum(counts[k] for k in keys),row['videos'])
        near(sum(len(groups[k]) for k in rates),row['valid_rates'])
        near(len(rates),row['q2'])
        near(stats.correlation(ranks([counts[k] for k in rates]),
                               ranks([stats.mean(y for _,y in groups[k]) for k in rates])),row['rho'])
    ranked=sorted([z for z in channels if z['mean_pct']],key=lambda z:float(z['gap_cv']))
    for row in read(RES/'spacing_tests.csv'):
        vals=[float(z[row['outcome']]) for z in ranked]
        r=ranks(vals)
        h=12/(192*193)*sum(sum(r[i:i+64])**2/64 for i in (0,64,128))-3*193
        h/=1-sum(n**3-n for n in Counter(vals).values())/(192**3-192)
        near(h,row['H'])
        near(math.exp(-h/2),row['kruskal_p'])
        for i,name in enumerate(['regular','middle','irregular']):
            near(stats.median(vals[i*64:(i+1)*64]),row[name+'_pct'])
    require(len(list(FIG.glob('*.png')))==16,'Missing plots')
    # Compute the second cohort directly from its JSON with no pandas grouping.
    import json
    from zipfile import ZipFile
    second={}
    ids={v['video_id'] for v in raw+extra}
    with ZipFile(DATA/'replication.zip') as z:
        for name in z.namelist():
            if not name.endswith('.json'):
                continue
            obs=json.loads(z.read(name))
            for r in obs:
                require(r['video_id'] not in ids,'Repeated video across snapshots')
                ids.add(r['video_id'])
            usable=[r for r in obs if int(r['views'] or 0)>0 and int(r['duration_sec'])>0]
            if len(usable)<10:
                continue
            rates=[(int(r['duration_sec']),100*(int(r['likes'])+int(r['comments']))/int(r['views']))
                   for r in usable if r['likes']!='' and r['comments']!='']
            second[name]=(len(usable),rates)
    report=read(RES/'replication_frequency.csv')[0]
    near(len(second),report['included'])
    near(sum(n for n,g in second.values()),report['videos'])
    near(sum(len(g) for n,g in second.values()),report['valid'])
    measured=[(n,stats.mean(y for _,y in g)) for n,g in second.values() if g]
    near(len(measured),report['measurable'])
    near(stats.correlation(*[ranks(v) for v in zip(*measured)]),report['rho'])
    for row in read(RES/'replication_duration.csv'):
        diffs=[]
        for n,g in second.values():
            left=[y for x,y in g if x<=int(row['seconds'])]
            right=[y for x,y in g if x>int(row['seconds'])]
            if min(len(left),len(right))>=5:
                diffs.append(stats.median(left)-stats.median(right))
        near(len(diffs),row['n'])
        near(sum(x>0 for x in diffs),row['higher'])
        near(stats.median(diffs),row['median_pp'])
    directory=read(RES/'channel_directory.csv')
    import unicodedata,re
    norm=lambda x:re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',x).casefold())
    for key in ['channel_id','url','channel_name']:
        names=[norm(r[key]) if key=='channel_name' else r[key] for r in directory]
        require(len(set(names))==len(names)==314,'Duplicate or missing channel '+key)
    require(sum(int(r['uploads']) for r in directory)==50439,'Directory count')
    print('PASS: 48 duration comparisons, 16 correlations, 314 channels and rate flags.')
    print('PASS: malformed IDs rejected, unique records, missingness, both cohorts, rates, tied ranks, expanded sample, spacing tests and independent replication.')


if __name__=='__main__':
    verify()

