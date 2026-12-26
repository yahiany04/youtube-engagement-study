"""Generate a self-contained channel directory using escaped text and public channel IDs."""
import html
import json
from zipfile import ZipFile
import pandas as pd
from .prepare import DATA,ROOT,RES,ID,save,require


def directory():
    rows=[]
    candidates=[]
    for label,filename,source,pairs in [
        ('Original','snapshot.zip','expanded_channels','paired_channels'),
        ('Follow-up','replication.zip','replication_channels','replication_pairs')]:
        with ZipFile(DATA/filename) as z:
            selection=pd.read_csv(z.open('channels.csv'),keep_default_na=False)
            pool=selection if label=='Original' else pd.read_csv(z.open('pool.csv'),keep_default_na=False)
            candidates.append(pool[['channel_id','channel_name','language','category','tier']].assign(source=label))
        names=selection.set_index(ID).channel_name
        rates=pd.read_csv(RES/(source+'.csv'))
        pair=pd.read_csv(RES/(pairs+'.csv'))
        for r in rates.itertuples():
            k=r.channel_id
            rows.append(dict(source=label,channel_name=names[k],channel_id=k,
               url='https://www.youtube.com/channel/'+k,language=r.language,topic=r.category,tier=r.tier,
               uploads=r.uploads,usable=r.valid,eligible=r.uploads>=10,
               paired_5min=bool(((pair[ID]==k)&(pair.seconds==300)).any()),q2=r.uploads>=10 and r.valid>0))
    d=pd.DataFrame(rows).sort_values(['source','channel_name'],key=lambda c:c.str.casefold())
    require(d[ID].is_unique and d[ID].str.fullmatch('UC[0-9A-Za-z_-]{22}').all(),'Non-unique or unsafe ID')
    parts=[pd.read_csv(DATA/n,usecols=['channel_id','likes','comments','video_id']) for n in
           ['videos_clean.csv','low_upload_supplement.csv','replication_videos.csv']]
    records=pd.concat(parts,ignore_index=True)
    require(records.video_id.is_unique and len(records)==50439,'Study-window ID discrepancy')
    counts=records.groupby(ID).agg(rows=('video_id','size'),likes_seen=('likes','count'),comments_seen=('comments','count'))
    valid=records.dropna(subset=['likes','comments']).groupby(ID).size()
    require(d[ID].map(counts.rows).eq(d.uploads).all() and d[ID].map(valid).fillna(0).eq(d.usable).all(),'Directory count mismatch')
    d['likes_missing']=d.uploads-d[ID].map(counts.likes_seen)
    d['comments_missing']=d.uploads-d[ID].map(counts.comments_seen)
    def status(r):
        if r.uploads<10:
            return 'Below ten uploads' + (' and no likes available' if r.likes_missing==r.uploads else '')
        if r.usable==0:
            return 'No likes available' if r.likes_missing==r.uploads else 'No complete rates'
        return 'Q1 and Q2' if r.paired_5min else 'Q2 only, fewer than five complete rates on one side'
    d['analysis_status']=d.apply(status,axis=1)
    save(d,'channel_directory')
    audit=pd.concat(candidates,ignore_index=True).merge(d[[ID,'uploads','usable','analysis_status']],
            how='left',on=ID,validate='one_to_one')
    audit['collected']=audit.uploads.notna()
    audit.loc[~audit.collected & audit.source.eq('Original'),'analysis_status']='Not collected, keep=n'
    audit.loc[~audit.collected & audit.source.eq('Follow-up'),'analysis_status']='Not drawn from the search pool'
    require(len(audit)==1587 and audit.collected.sum()==314,'Candidate audit')
    save(audit,'candidate_audit')
    body=[]
    for r in d.itertuples():
        status=('Main' if r.eligible else 'Below 10')
        vals=[r.source,r.topic,r.language.title(),r.tier.title(),f'{r.uploads:,}',f'{r.usable:,}',status,
              'Yes' if r.paired_5min else 'â€”','Yes' if r.q2 else 'â€”',r.analysis_status]
        body.append('<tr><td><a target="_blank" rel="noopener noreferrer" href="'+r.url+'"><bdi>'+
                    html.escape(r.channel_name)+'</bdi></a></td>'+''.join('<td>'+html.escape(v)+'</td>' for v in vals)+'</tr>')
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Channel directory â€¢ Team 28</title><style>
*{box-sizing:border-box}body{margin:0;color:#14344a;background:#f3f7f8;font:16px/1.5 "Segoe UI",sans-serif}
main{margin:auto;max-width:1440px;padding:28px 4%}h1{font-size:36px;line-height:1.2;margin:8px 0}
strong,a{color:#00685f}a{text-decoration:none;font-weight:600}a:hover{text-decoration:underline}p{max-width:90ch}
aside{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:18px 0}input,select{font:inherit;border:1px solid #b6c7cd;padding:9px 14px;background:white;border-radius:5px;color:inherit}input{min-width:250px;flex:1}
section{overflow:auto;max-height:65vh;background:white}table{border-collapse:collapse;width:100%;text-align:left;font-size:15px}
th{background:#16384f;color:white;position:sticky;top:0}td,th{padding:10px 12px;border-bottom:1px solid #dbe5e9}
td:first-child{min-width:210px}td:nth-child(6),td:nth-child(7){text-align:right;font-variant-numeric:tabular-nums}
tr:hover{background:#eff9f7}small{font-size:14px;color:#425d6d}
</style><main><strong>CSCI322 &nbsp; / &nbsp; TEAM 28 &nbsp; / &nbsp; PROJECT 9</strong><h1>Which channels did we study?</h1>
<p>The original collection covers 206 channels on 24 December. The independent follow-up covers 108 others on 26 December. Every channel has uploads. Five have no usable engagement rates because like counts were unavailable. Select a channel name to open YouTube.</p>
<aside><input id="query" type="search" aria-label="Search channels" placeholder="Search names, topics or language">
<select id="sample" aria-label="Collection"><option value="">All collections</option><option>Original</option><option>Follow-up</option></select>
<select id="scope" aria-label="Analysis"><option value="0">All collected channels</option><option value="7">At least 10 uploads in the draws</option><option value="8">Q1 Â· Five-minute pairs</option><option value="9">Q2 Â· Measurable average</option><option value="10">Below 10 uploads</option><option value="11">No complete rates</option></select>
<strong id="count" aria-live="polite"></strong></aside>
<section><table><thead><tr><th>Channel â†—</th><th>Collection</th><th>Topic</th><th>Language</th><th>Tier</th><th>Uploads</th><th>Usable</th><th>Sample</th><th>Q1</th><th>Q2</th><th>Analysis status</th></tr></thead><tbody>BODYROWS</tbody></table></section>
<p><small>Topic and language describe sampling labels. Usable counts require both likes and comments. Q1 requires at least five usable uploads on each side of five minutes. Q2 requires at least one usable rate.</small></p></main>
<script>
const get=id=>document.getElementById(id), rows=[...document.querySelectorAll('tbody tr')];
function update(){let n=0;const q=get('query').value.trim().toLowerCase(),s=get('sample').value,i=+get('scope').value;
for(const r of rows){const c=r.cells;const pass=(!s||c[1].textContent===s)&&r.textContent.toLowerCase().includes(q)&&
(!i||(i===11?c[6].textContent==='0':i===10?c[7].textContent==='Below 10':c[i].textContent===(i===7?'Main':'Yes')));r.hidden=!pass;if(pass)n++}
get('count').textContent=n+(n===1?' channel':' channels')}
for(const id of ['query','scope','sample'])get(id).addEventListener('input',update);update();
</script></html>"""
    (ROOT/'Channel directory.html').write_text(page.replace('BODYROWS',''.join(body)),encoding='utf8')
