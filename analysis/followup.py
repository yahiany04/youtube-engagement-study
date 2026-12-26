"""Separate dated replication. Run this script from the Team28 folder after reading the design."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Lock
import csv, hashlib, json, os, random, sys, time
import requests
from src import collector as api

ROOT=Path(__file__).resolve().parent
DATE=datetime.now(timezone.utc).date().isoformat()
OUT=ROOT/'followup'/DATE
CACHE=OUT/'http_cache'
CALLS=Counter()
lock=Lock()

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def fetch(endpoint,**kwargs):
    name=hashlib.sha256(json.dumps([endpoint,kwargs],sort_keys=True).encode()).hexdigest()
    path=CACHE/(name+'.json')
    if path.exists():
        return json.loads(path.read_text(encoding='utf8'))
    for wait in [0,2,5]:
        if datetime.now(timezone.utc).date().isoformat()!=DATE:
            raise RuntimeError('UTC date changed. Keep the runs separate.')
        with lock:
            bucket='search' if endpoint=='search' else 'other'
            if CALLS[bucket]>=(65 if bucket=='search' else 3500):
                raise RuntimeError('Reached local cap.')
            CALLS[bucket]+=1
        time.sleep(wait)
        try:
            r=requests.get(api.API+endpoint,params=dict(kwargs,key=api.KEY),timeout=35,allow_redirects=False)
        except requests.RequestException:
            continue
        if r.status_code==200:
            obj=r.json()
            path.write_text(json.dumps(obj),encoding='utf8')
            return obj
        if r.status_code==404 and endpoint=='playlistItems':
            return {'items':[]}
        if r.status_code<500:
            try:
                code=r.json()['error']['errors'][0]['reason']
            except (IndexError,KeyError,ValueError):
                code='unspecified'
            if not str(code).isalnum():
                code='unspecified'
            raise RuntimeError(f'{endpoint} returned {r.status_code}, reason {code}')
    raise RuntimeError('Connection error after three attempts')

def find(q):
    lang,cat,word=q
    result=fetch('search',part='snippet',q=word,type='video',maxResults=50,
              publishedAfter=api.START,publishedBefore=api.END,relevanceLanguage={'english':'en','arabic':'ar'}[lang],
              fields='items(snippet(channelId))')
    return [v['snippet']['channelId'] for v in result['items']]

def details(batch):
    return fetch('channels',part='snippet,statistics,contentDetails',id=','.join(batch),maxResults=50,
       fields='items(id,snippet(title),statistics(hiddenSubscriberCount,subscriberCount),contentDetails(relatedPlaylists(uploads)))')['items']

def select():
    prior={r['channel_id'] for r in read(ROOT/'results/channel_decisions.csv')}
    sizes={(r['language'],r['category'],r['tier']):int(r['q2']) for r in read(ROOT/'results/sampling_strata.csv')}
    queries=[(l,c,q) for (l,c),seq in api.QUERIES.items() for q in seq]
    seen={}
    first=find(queries[0])
    print('Public API access confirmed.',flush=True)
    with ThreadPoolExecutor(5) as pool:
        for (l,c,_),ids in zip(queries,[first]+list(pool.map(find,queries[1:]))):
            for k in ids:
                if k not in prior:
                    seen.setdefault(k,(l,c))
        details_list=[v for batch in pool.map(details,api.chunks(sorted(seen))) for v in batch]
    groups={k:[] for k in sizes}
    for v in sorted(details_list,key=lambda c:c['id']):
        k=v['id']
        lang,cat=seen[k]
        subs=int(v['statistics'].get('subscriberCount',0))
        tier=api.tier(subs)
        if tier is None or v['statistics'].get('hiddenSubscriberCount'):
            continue
        groups[lang,cat,tier].append(dict(keep='y',language=lang,category=cat,tier=tier,
            channel_name=v['snippet']['title'],channel_id=k,subscribers=subs,
            uploads_playlist=v['contentDetails']['relatedPlaylists']['uploads']))
    rng=random.Random(322)
    selected,plan=[],[]
    for (l,c,t),items in sorted(groups.items()):
        n=sizes[l,c,t]
        target=6 if n<5 else 3
        draw=rng.sample(items,min(target,len(items)))
        selected.extend(draw)
        plan.append(dict(language=l,category=c,tier=t,original_q2=n,target=target,
                         pool=len(items),selected=len(draw)))
    api.save(OUT/'design.csv',plan)
    api.save(OUT/'channels.csv',selected)
    api.save(OUT/'pool.csv',[x for group in groups.values() for x in group])
    print('Selection saved',len(selected),flush=True)

def videos(c):
    channel=c['channel_id']
    dest=OUT/'cache'/(channel+'.json')
    if dest.exists():
        return json.loads(dest.read_text(encoding='utf8'))
    ids=api.upload_ids(c['uploads_playlist'])
    collected=[]
    for batch in api.chunks(list(dict.fromkeys(ids))):
        data=fetch('videos',id=','.join(batch),part='snippet,contentDetails,statistics,liveStreamingDetails',
            fields='items(id,snippet(channelId,title,publishedAt),contentDetails(duration),statistics(viewCount,likeCount,commentCount),liveStreamingDetails)')
        for v in data['items']:
            if 'liveStreamingDetails' in v:
                continue
            a=v['snippet']
            if a['channelId']!=channel or not api.START<=a['publishedAt']<api.END:
                continue
            s=v.get('statistics',{})
            collected.append(dict(video_id=v['id'],channel_id=channel,channel_name=c['channel_name'],
                language=c['language'],category=c['category'],tier=c['tier'],subscribers=c['subscribers'],
                title=a['title'],published_at=a['publishedAt'],duration_sec=api.seconds(v['contentDetails'].get('duration')),
                views=s.get('viewCount',''),likes=s.get('likeCount',''),comments=s.get('commentCount',''),collected_on=DATE))
    dest.write_text(json.dumps(collected),encoding='utf8')
    return collected

if __name__=='__main__':
    if not api.KEY:
        sys.exit('Set YT_API_KEY locally.')
    CACHE.mkdir(parents=True,exist_ok=True)
    (OUT/'cache').mkdir(exist_ok=True)
    api.get=fetch
    if not (OUT/'channels.csv').exists():
        select()
    if 'collect' in sys.argv:
        chans=read(OUT/'channels.csv')
        with ThreadPoolExecutor(5) as pool:
            for i,_ in enumerate(pool.map(videos,chans),1):
                if i%10==0:
                    print('Completed',i,'of',len(chans),flush=True)
        print('Completed all channels',len(chans))
    print('Requests',dict(CALLS))

