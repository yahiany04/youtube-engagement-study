'use strict';
const D=window.STUDY, $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
const fmt=n=>n.toLocaleString('en-US'), num=(v,n=3)=>v.toFixed(n).replace('-','−');
const gap=v=>(v>0?'+':'')+num(v), ci=r=>num(r.low)+' to '+num(r.high), prob=p=>p<.001?'&lt;0.001':num(p);
const color=v=>v>0?'#4852a5':'#b94b29';
let sample=0, cut=300, fixed=false, section='overview';
const pages={overview:'YouTube engagement',duration:'Video length',frequency:'Posting frequency',schedule:'Inside a channel',measures:'Compare measures',methods:'Study methods'};
const intro={overview:'Public uploads from 1 June to 23 November 2026',duration:'Do shorter videos get more likes and comments per view?',frequency:'Do channels that post more often earn higher average engagement?',measures:'Change one assumption and see both samples side by side.',methods:'Two separate samples and one 176-day publication window.',schedule:'When a creator posts more often, how does engagement change?'};
function metric(title,value,caption){
 return '<div class="stat"><div>'+title+'</div><b>'+value+'</b><small>'+caption+'</small></div>';
}
function table(head,body){
 return '<div class="flow"><table><thead><tr>'+head.map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+body.map(row=>'<tr>'+row.map((x,i)=>'<td data-label="'+head[i]+'">'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
function card(title,desc,body,href=''){
 return '<section class="card"><div class="line"><h2>'+title+'</h2>'+(href?'<a class="arrow" aria-label="Explore '+title+'" href="#'+href+'">↗</a>':'')+'</div><p class="muted">'+desc+'</p>'+body+'</section>';
}
function grid(a,b){return '<div class="grid">'+a+b+'</div>'}
function chart(name){return '<div class="chart" id="'+name+'"></div>'}
function draw(id,label,kind,rows){
 const el=$('#'+id); if(!el)return;
 const w=Math.max(235,Math.floor(el.clientWidth)), h=w<400?234:260;
 const l=kind==='scatter'?38:36,r=w-12,top=22,bt=h-39,fw=r-l,fh=bt-top;
 let svg='<svg role="img" aria-label="'+label+'" viewBox="0 0 '+w+' '+h+'">';
 const line=(x,y,x2,y2,strong=false)=>'<line x1="'+x+'" y1="'+y+'" x2="'+x2+'" y2="'+y2+'" stroke="'+(strong?'#8a8ca6':'#dedfe9')+'" stroke-width="'+(strong?1.2:1)+'"/>';
 const text=(x,y,t,anchor='middle',fill='')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" '+(fill?'class="bold" style="fill:'+fill+'"':'')+'>'+t+'</text>';
 if(kind==='scatter'){
  const max=sample?256:64, ymax=Math.max(sample?16:14,Math.ceil(Math.max(...rows.map(v=>v[1]))/4)*4);
  const x=v=>l+fw*Math.log2(v/.32)/Math.log2(max*1.14/.32), y=v=>bt-fh*v/ymax;
  for(let j=0;j<=ymax;j+=sample?4:2)svg+=line(l,y(j),r,y(j))+text(l-8,y(j)+4,j+'%','end');
  const ticks=sample?[.5,2,8,32,128]:[.5,1,2,4,8,16,32,64];
  ticks.forEach((v,i)=>{if(!sample&&w<360&&i%2)return;svg+=text(x(v),bt+19,v)});
  rows.forEach(([a,b])=>svg+='<circle cx="'+x(a)+'" cy="'+y(b)+'" r="'+(w<380?3.4:4.2)+'" fill="#4852a5" fill-opacity=".69" stroke="white" stroke-width=".65" data-tip="'+num(a,2)+' uploads/week · '+num(b,2)+'% engagement"/>');
  svg+=text((l+r)/2,h-1,'Uploads per week (log scale)');
 }else if(kind==='contrast'){
  const y=v=>top+(0.65-v)*fh/1.3;
  for(const j of [-.5,-.25,0,.25,.5])svg+=line(l,y(j),r,y(j),j===0)+text(l-6,y(j)+4,j===0?'0':num(j,2),'end');
  const step=fw/rows.length,bw=Math.min(80,step*.59);
  rows.forEach((a,i)=>{
   const x=l+step*(i+.5),v=a.median_pp,c=color(v),detail=a.seconds/60+' min · '+a.n+' channels · 95% CI '+ci(a)+' pp';
   svg+='<rect class="'+(v<0?'negative':'positive')+'" data-cut="'+a.seconds+'" tabindex="0" role="button" aria-label="Explore '+detail+'" data-tip="'+detail+'" x="'+(x-bw/2)+'" y="'+Math.min(y(v),y(0))+'" width="'+bw+'" height="'+Math.abs(y(v)-y(0))+'" rx="4" fill="'+c+'"/>';
   svg+=text(x,y(v)+(v<0?16:-7),gap(v),'middle',c)+text(x,bt+22,(a.seconds/60)+' min');
  });
 }else{
  const lo=Math.floor(Math.min(...rows)),hi=Math.ceil(Math.max(...rows)),y=v=>top+(hi-v)*fh/(hi-lo),bw=fw/rows.length;
  for(const v of [...new Set([lo,Math.round(lo/2),0,Math.round(hi/2),hi])])svg+=line(l,y(v),r,y(v),v===0)+text(l-6,y(v)+4,v,'end');
  rows.forEach((v,i)=>{svg+='<rect class="'+(v<0?'negative':'positive')+'" data-tip="Channel rank '+(i+1)+' · '+gap(v)+' pp" x="'+(l+i*bw)+'" y="'+Math.min(y(v),y(0))+'" width="'+Math.max(1,bw*.85)+'" height="'+Math.abs(y(v)-y(0))+'" fill="'+color(v)+'"/>'});
  svg+=text((l+r)/2,bt+23,'Channels ranked by difference');
 }
 el.innerHTML=svg+'</svg>';
}
let mode='standard', summary='median';
const labels={standard:'Likes + comments',double:'Comments ×2',likes:'Likes only',comments:'Comments only'};
const selections={median:'Median',mean:'Mean'};
function choose(key,options,active,title){
 return '<div class="toggle mini" role="group" aria-label="'+title+'">'+Object.entries(options).map(([value,label])=>'<button type="button" data-option="'+key+'" data-value="'+value+'" aria-pressed="'+(active===value)+'">'+label+'</button>').join('')+'</div>';
}
let rule=0, pair=0, rank=50;
const tests=['3+ rates','5+ rates','Shift 8 days'];
function pulse(s){
 const r=s.periods[0];
 return '<section class="card case"><div class="kicker">Inside the same channel &nbsp; / &nbsp; Q2</div><div class="line"><h2>Does a busier month help?</h2><a class="arrow" href="#schedule" aria-label="Explore posting periods">↗</a></div><p>We compared adjacent four-week periods, giving every creator one vote.</p>'+split(r)+'<a class="compare-link" href="#schedule">Explore all six periods →</a></section>';
}
function split(r){
 return '<div class="split" aria-hidden="true"><span style="width:'+r.higher*100/r.channels+'%"></span></div><div class="line counts"><b>'+r.higher+' higher</b><b>'+r.lower+' lower</b></div><p>Busier periods had an average change of <strong>'+gap(r.gap)+' pp</strong> across '+r.channels+' creators.</p>';
}
function timing(s){
 const r=s.periods[rule], c=s.profile;
 const a=c[2*pair],b=c[2*pair+1], busy=a.uploads>b.uploads?a:b,quiet=busy===b?a:b;
 const dates=['1 Jun','29 Jun','27 Jul','24 Aug','21 Sep','19 Oct'];
 const pane=card('Change the comparison','Six non-overlapping 28-day periods make three pairs. We skip tied counts and periods with too few usable rates.',
 '<div class="toggle mini tabs" role="group" aria-label="Period rule">'+tests.map((t,i)=>'<button data-rule="'+i+'" aria-pressed="'+(i===rule)+'">'+t+'</button>').join('')+'</div>'+
 '<p class="muted">'+(rule===2?'9 June – 23 November · 3+ rates per period':'1 June – 15 November · '+r.minimum+'+ rates per period')+'</p>'+split(r)+
 '<div class="insight">'+r.pairs+' pairs · 95% interval <b>'+ci(r)+' pp</b>. '+(r.low>0||r.high<0?'The interval excludes zero for this choice of dates and threshold.':'The interval includes zero.')+' The sign test counts wins rather than their size (adjusted p = '+num(r.holm_p)+').</div>');
 const distribution=card('A different response for each creator','One bar per channel, ranked by change in percentage points. Move the slider to inspect a channel.',chart('scheduleBars')+
 '<div class="legend"><span>Busier period higher</span><span>Quieter period higher</span></div><input type="range" min="1" max="'+r.channels+'" value="'+Math.round(1+(r.channels-1)*rank/100)+'" id="rank" aria-label="Creator rank"><div class="line"><span id="rankID"></span><strong id="rankGap"></strong></div>');
 const profile='<section class="card feature"><div class="kicker">Coverage case &nbsp; / &nbsp; '+(sample?'Follow-up':'Original sample')+'</div><h2>Six periods, one creator</h2><p>For each sample we chose the channel with the most uploads in its quietest period among creators with complete counts and three unequal pairs. We selected by coverage. Dates here always start on 1 June.</p><div class="selectPairs">'+[0,1,2].map(i=>'<button data-pair="'+i+'" aria-pressed="'+(pair===i)+'">Pair '+(i+1)+'</button>').join('')+'</div>'+
 '<div class="periods">'+c.map((v,i)=>'<button data-pair="'+Math.floor(i/2)+'" aria-label="'+dates[i]+', '+v.uploads+' uploads, '+num(v.rate,2)+' percent" class="'+(Math.floor(i/2)===pair?'marked':'')+'"><b>'+fmt(v.uploads)+'</b><div class="col"><i style="height:'+100*v.uploads/Math.max(...c.map(a=>a.uploads))+'%"></i></div><small>'+dates[i]+'</small><span>'+num(v.rate,2)+'%</span></button>').join('')+'</div><p class="muted">Bar height shows upload count. Below each bar is the mean engagement rate for the period starting on that date.</p>'+
 '<div class="caseResult" aria-live="polite"><strong>'+gap(busy.rate-quiet.rate)+' pp</strong><span>With '+fmt(busy.uploads-quiet.uploads)+' more uploads, engagement went from '+num(quiet.rate,2)+'% in the quieter period to '+num(busy.rate,2)+'% in the busier one.</span></div></section>';
 const q=s.model;
 return grid(pane,distribution)+grid(profile,card('How much depends on the calendar?','Busier minus quieter, in percentage points. Each creator contributes the average of their pair differences.',
 table(['Rule','All rates','Flagged rates held out','Median check'],s.periods.map((v,i)=>[tests[i],gap(v.gap),gap(v.masked),gap(v.robust)]))+
 '<p>'+(sample?'Two videos had more likes than views. Shifting the dates brings their channel into a comparison where those rates can reverse the overall sign.':'Moving the start date eight days changes the direction of the estimate. Calendar timing and video age can matter.')+'</p><p>Older videos had longer to earn engagement. The comparisons are exploratory and cannot show what changing a schedule would cause.</p><div class="insight"><strong>Across creators</strong> An adjusted doubling in posting frequency corresponds to '+gap(q.estimate)+' pp (95% interval '+ci(q)+'). This separate estimate accounts for audience size, language, topic, upload spacing and video mix.</div>'));
}
function markRank(){
 const input=$('#rank');if(!input)return;
 const n=+input.value, v=D.samples[sample].periods[rule].diff[n-1];
 $('#rankID').textContent='Rank '+n+' of '+input.max;
 $('#rankGap').textContent=gap(v)+' pp';
 all('#scheduleBars rect').forEach((r,i)=>r.classList.toggle('picked',i===n-1));
}
document.addEventListener('input',e=>{if(e.target.id==='rank'){rank=100*(+e.target.value-1)/(+e.target.max-1);markRank()}});
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-rule],[data-pair],#scheduleBars rect');if(!b)return;
 if(b.hasAttribute('data-rule')){rule=Number(b.dataset.rule);render();document.querySelector('[data-rule="'+rule+'"]').focus({preventScroll:true})}
 else if(b.hasAttribute('data-pair')){pair=Number(b.dataset.pair);render();document.querySelector('.selectPairs [data-pair="'+pair+'"]').focus({preventScroll:true})}
 else {const slider=$('#rank');slider.value=all('#scheduleBars rect').indexOf(b)+1;slider.dispatchEvent(new Event('input',{bubbles:true}))}
});

function meters(rows,max){
 return rows.map(([label,v])=>'<div class="meter"><span>'+label+'</span><span class="track" aria-hidden="true"><i style="left:'+ (50+Math.min(0,v)*49/max)+'%;width:'+Math.abs(v)*49/max+'%;background:'+color(v)+'"></i></span><b>'+gap(v)+'</b></div>').join('');
}
function measures(s){
 const key=mode+'_'+summary, selected=s.checks[key], other=D.samples[1-sample].checks[key];
 const five=selected.cuts.find(r=>r.seconds===300), second=other.cuts.find(r=>r.seconds===300);
 const units=mode==='double'?'weighted points per 100 views':'percentage points';
 const definitions={standard:'100 × (likes + comments) / views',double:'100 × (likes + 2 × comments) / views',likes:'100 × likes / views',comments:'100 × comments / views'};
 const control=card('Choose how to measure engagement','Every option uses the same '+fmt(s.valid)+' videos with both counts available. Our main analysis uses medians for length and means for frequency.',
  '<div class="choiceRow"><div><strong>Interactions</strong>'+choose('mode',labels,mode,'Interaction measure')+'</div><div><strong>Within each channel</strong>'+choose('summary',selections,summary,'Within-channel summary')+'</div></div>'+
  '<div class="insight"><strong>'+definitions[mode]+'</strong> '+(mode==='double'?'Double weight is a hypothetical scenario. A comment has no established exchange rate in likes.':summary==='median'?'The middle rate is less sensitive to a few unusually high videos.':'Each measurable video counts once in the arithmetic mean.')+'</div>');
 const duration=card('Which length led?','Median of channel gaps in '+units+'. Positive values favor shorter videos.',
  meters(selected.cuts.map(r=>[r.seconds/60+' min',r.gap]),Math.max(.65,...Object.values(s.checks).flatMap(a=>a.cuts.map(r=>Math.abs(r.gap)))))+
  '<p>At five minutes, shorter videos led in <strong>'+five.higher+' of '+five.pairs+'</strong> channels. Longer videos led in '+five.lower+(five.ties?', with '+five.ties+' tied':'')+'.</p><p class="muted">For each creator we subtract the longer group’s '+summary+' from the shorter group’s '+summary+'. We then take the median difference across creators.</p>');
 const fre=card('Does posting more often help?','Weekly uploads versus each creator’s '+summary+' rate, using '+selected.channels+' measurable channels.',
  '<div class="two"><div><small>Spearman correlation</small><b>'+num(selected.rho)+'</b></div><div><small>Other sample</small><b>'+num(other.rho)+'</b></div></div>'+
  '<p>'+(mode==='comments'?'The comments-only estimate is negative in both samples. This exploratory pattern deserves further study.':'The rank correlations are close to zero for this choice. They compare different creators and cannot predict the effect of changing a schedule.')+'</p>'+
  '<p class="muted">The upload count includes videos with missing interactions. Each channel has equal weight. The primary analysis and uncertainty intervals are on the posting frequency page.</p><a class="compare-link" href="#frequency">See primary estimates →</a>');
 const both=card('Did the five-minute result repeat?','Each cell shows a shorter minus longer difference in '+units+'.',
 table(['Sample','Pairs','Gap'],[[sample?'Follow-up':'Original',five.pairs,gap(five.gap)],[sample?'Original':'Follow-up',second.pairs,gap(second.gap)]])+
 '<p>Likes accounted for '+num(s.audit.like_share,2)+'% of all recorded interactions in this sample. A combined rate can hide a different pattern for comments.</p><p class="muted">These comparisons are exploratory. The cutoff uses duration alone, independent of YouTube format labels.</p>');
 return control+grid(duration,fre)+grid(both,pulse(s))+qualityCard(s);
}
function qualityCard(s){
 const q=s.quality,a=s.audit;
 return card('What happens when counts are missing?',fmt(q.primary.unavailable)+' uploads lacked at least one count. '+fmt(a.missing_likes_only)+' lacked only likes, '+fmt(a.missing_comments_only)+' lacked only comments and '+a.missing_both+' lacked both. These checks always use the primary measures.',
 table(['Records used','Missing ≤5 min','Missing >5 min','Five-minute gap','Frequency ρ'],['primary','omit_top_missing','complete_channels'].map((key,i)=>{const r=q[key];return [['All eligible','Without the most affected channel','Fully measured channels'][i],num(r.short_pct,2)+'%',num(r.long_pct,2)+'%',gap(r.gap_5)+' pp',num(r.rho)]}))+
 '<p>One channel accounted for '+a.top_missing+' incomplete videos. We leave unavailable counts blank and keep genuine zeros. Excluding an entire channel changes the mix of creators.</p>'+
 (q.mask_flags?'<p>Two uploads recorded more likes than views. Withholding just those rates kept the five-minute gap at '+gap(q.mask_flags.gap_5)+' pp and moved frequency ρ to '+num(q.mask_flags.rho)+'. Both uploads still count toward posting frequency.</p>':''));
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-option]');if(!b)return;
 const {option,value}=b.dataset;
 if(option==='mode')mode=value;
 if(option==='summary')summary=value;

 render();
 document.querySelector('[data-option="'+option+'"][data-value="'+value+'"]').focus({preventScroll:true});
});

function render(){
 const s=D.samples[sample],f=s.freq,n=s.points.length;
 const rows=s.cuts.filter(r=>!r.fixed), chosen=s.cuts.find(r=>r.seconds===cut&&r.fixed===fixed);
 $('#title').textContent=pages[section];$('#subtitle').textContent=intro[section];
 $('#samples').hidden=section==='methods';
 all('nav a').forEach(a=>{const yes=a.hash==='#'+section;a.classList.toggle('active',yes);if(yes)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 all('[data-idx]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.idx===sample)));
 const lengthChart=card('Video length','Median engagement gap in percentage points',chart('bars')+
  '<div class="insight"><strong>The result flips at different cutoffs.</strong> Videos up to one minute trailed by '+num(-rows[0].median_pp)+' points. At five minutes, shorter videos led by '+num(rows.find(r=>r.seconds===300).median_pp)+' points.</div>','duration');
 const frequencyChart=card('Posting frequency','Mean engagement per video · one dot per channel',chart('scatter')+
  '<div class="insight"><strong>No clear trend across '+n+' channels.</strong> Spearman ρ = '+num(f.rho)+' (p = '+num(f.p)+'). The 95% interval spans '+ci(f)+'.</div>','frequency');
 const compare=card('Did the result repeat?','The two samples use different creators and collection dates.',
   table(['Measure','Original','Follow-up'],[60,300].map(k=>[k/60+' min gap',...D.samples.map(g=>gap(g.cuts.find(a=>a.seconds===k).median_pp)+' pp')]).concat([['Frequency ρ',...D.samples.map(g=>num(g.freq.rho))]]))+'<a class="link" href="#measures">Explore mean, median and weights →</a>');
 let html='';
 if(section==='schedule'){html=timing(s)}else if(section==='measures'){html=measures(s)}else if(section==='overview'){
  html='<div class="stats">'+metric('Eligible videos',fmt(s.videos),'At least 10 per channel')+metric('Channels',s.channels,'Across five topics')+metric('Measurable videos',fmt(s.valid),num(100*s.valid/s.videos,1)+'% with both counts')+metric('Five-minute gap',gap(chosenForFive(s))+' pp','Shorter minus longer')+'</div>'+grid(lengthChart,frequencyChart)+grid(compare,pulse(s));
 }else if(section==='duration'){
  const controls='<div class="toggle mini" role="group" aria-label="Duration cutoff">'+rows.map(r=>'<button data-cut="'+r.seconds+'" aria-pressed="'+(r.seconds===cut)+'">'+r.seconds/60+' min</button>').join('')+'</div>'+
   (!sample?'<label class="check"><input id="fixed" type="checkbox" '+(fixed?'checked':'')+'>Keep the same 61 channels at every cutoff</label>':'<p class="muted">Two cutoffs were tested in the follow-up.</p>');
  const view=card('Choose a cutoff','Each channel needs at least five measurable videos per side.',controls+
   '<div class="two"><div><small>Median gap</small><b class="'+(chosen.median_pp>0?'up':'down')+'">'+gap(chosen.median_pp)+' pp</b></div><div><small>Shorter videos led</small><b>'+chosen.higher+' of '+chosen.n+'</b></div></div>'+
   '<p>95% interval from '+ci(chosen)+' percentage points.</p><p class="muted">Two-sided sign test, Holm-adjusted p '+(chosen.sign_p_holm<.001?'':'= ')+prob(chosen.sign_p_holm)+'. The interval is pointwise.</p>');
  const dist=card('Within each channel','Shorter minus longer median engagement, in points',chart('pairs')+'<div class="legend"><span>Shorter led</span><span>Longer led</span></div>');
  html=grid(view,dist)+card('How the boundary changes the answer','The channel set can change when the cutoff moves. This is a duration split, independent of the YouTube Shorts label.',
    table(['Cutoff','Channels','Shorter led','Median gap','95% interval (pp)','Adjusted sign p'],s.cuts.filter(r=>r.fixed===fixed).map(r=>[r.seconds/60+' min',r.n,r.higher,gap(r.median_pp)+' pp',ci(r),prob(r.sign_p_holm)])))+
    grid(card('Likes and comments','Five-minute cutoff · complete videos only',table(['Interaction','Shorter led','Median gap'],['likes','comments'].map(k=>{const r=s.checks[k+'_median'].cuts.find(c=>c.seconds===300);return [labels[k],r.higher+' of '+r.pairs,gap(r.gap)+' pp']}))+'<p>Shorter videos led for likes per view. Longer videos tended to attract more comments per view.</p>'),pulse(s));
 }else if(section==='frequency'){
  const a=D.spacing;
  html=grid(frequencyChart.replace(/<a class="arrow".*?<\/a>/,''),card('How strong is the relationship?','Equal weight for every measurable channel',
   '<div class="two"><div><small>Spearman ρ</small><b>'+num(f.rho)+'</b></div><div><small>Two-sided p</small><b>'+num(f.p)+'</b></div></div><p class="lead">A weak relationship in either direction remains possible.</p><p>We counted all eligible uploads and averaged each channel’s measurable engagement rates. '+(s.channels-n)+' channels had no complete rates.</p><p class="muted">A comparison between creators cannot predict what will happen when one creator changes their schedule.</p>'))+
    grid(pulse(s),card('What about smaller upload counts?','Original sample · sensitivity analysis',table(['Minimum uploads','Channels','ρ','p'],D.expanded.map(r=>[r.min_uploads,r.q2,num(r.rho),num(r.p)]))+'<p>Including less-active creators leaves the estimate close to zero.</p>'))+
    card('Spacing between uploads','Original sample · exploratory analysis',table(['Spacing group','Median of channel means'],['Most regular','Middle third','Most irregular'].map((k,i)=>[k,num([a.regular_pct,a.middle_pct,a.irregular_pct][i],2)+'%']))+'<p>Only the middle and most irregular groups differed after Holm correction (p = '+num(D.pairwise,4)+'). Spacing and weekly upload count measure different things.</p>');
 }else{
  html=card('From public uploads to two samples','Both collections use the same 176-day publication window. We kept the estimates separate.',
    table(['Stage','Original · 24 Dec 2026','Follow-up · 26 Dec 2026'],[['Candidate channels','300','1,287'],['Selected for collection','206','108'],['At least 10 uploads','194','106'],['Eligible videos','24,388','25,988'],['Measurable videos','23,491','25,480'],['Five-minute pairs','96','50'],['Frequency analysis','192','104']]))+
   '<section class="card">'+[
   ['How were creators selected?','We used 60 YouTube Data API v3 searches in Arabic and English across Education, Entertainment, Food, Gaming and Tech. The design used three subscriber tiers starting at 10,000 and seed 322. Original labels were reviewed manually. Some assignment changes and exclusion reasons were undocumented. The follow-up excluded every original candidate and drew extra creators from six sparse groups. Follow-up labels reflect search matches. Neither sample represents all of YouTube.'],
   ['What counts as engagement?','Engagement is 100 × (likes + comments) / views. An unavailable count leaves the combined rate missing. We retained those uploads in posting totals. Likes and comments per view were also measured separately. Unusual observations were checked and retained.'],
   ['How do we compare video lengths?','We subtract each channel’s median above the cutoff from its median at or below it. We then take the median across channels. A gap of +1 percentage point (pp) could mean 3% versus 2%. We used sign and signed-rank tests with Holm adjustments across eight original comparisons and two follow-up comparisons, separately for each test.'],
   ['What does the frequency chart show?','Each dot is a channel average. The horizontal axis shows uploads per week on a logarithmic scale. Spearman correlation compares ranks, accounting for tied posting counts. The 95% intervals use 10,000 paired channel resamples. We cannot infer causation from these snapshots.'],
   ['Why use both mean and median?','Unusually high rates can pull up the mean. The original videos had a mean of 2.86% and a median of 2.17%. We use medians for typical differences within a channel, and arithmetic means to answer the average engagement question. Compare lets you vary both choices on videos with complete counts. A double weight on comments is an illustrative assumption.'],
   ['How did we compare busier periods?','We compare six consecutive 28-day periods as three adjacent pairs. At least three measurable videos per period and unequal counts are required. We calculate busier minus quieter average engagement within each pair, then average pairs within creators and creators within a sample. We repeat with five rates or a later start. Sign tests use Holm adjustment over all six checks. Intervals are pointwise.'],
   ['How were the two examples chosen?','We required all six periods to have at least three uploads, complete counts and unequal posting totals within each pair. Among those channels, we selected the one with the highest upload count in its quietest period. The channel in each illustration already belongs to its sample. The site contains statistical summaries without names, channel IDs or video records.']
  ].map(([a,b],i)=>'<details '+(i===0?'open':'')+'><summary>'+a+'</summary><p>'+b+'</p></details>').join('')+'</section>';
 }
 $('#content').innerHTML=html;
 all('table').forEach(t=>{if(t.rows[0].cells.length>=4)t.classList.add('stackable')});
 $('#tip').hidden=true;
 paint();
}
function chosenForFive(s){return s.cuts.find(r=>r.seconds===300&&!r.fixed).median_pp}
function paint(){
 const s=D.samples[sample];
 draw('bars','Median gap at each duration cutoff','contrast',s.cuts.filter(r=>!r.fixed));
 draw('scatter','Weekly uploads and mean engagement percentage','scatter',s.points);
 if(section==='schedule'){draw('scheduleBars','Ranked engagement differences between periods','pairs',s.periods[rule].diff);markRank()}
 if(section==='duration')draw('pairs','Ranked differences at '+cut/60+' minutes','pairs',s.cuts.find(r=>r.seconds===cut&&r.fixed===fixed).diff);
}
function route(){
 const key=location.hash.substring(1);section=Object.hasOwn(pages,key)?key:'overview';
 render();window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
window.addEventListener('resize',paint);
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-idx],[data-cut]');
 if(!b)return;
 if(b.dataset.idx!==undefined){sample=Number(b.dataset.idx);fixed=false;if(!D.samples[sample].cuts.some(c=>c.seconds===cut))cut=300;render()}
 else{cut=Number(b.dataset.cut);if(section!=='duration'){fixed=false;location.hash='duration'}else{render();$('[data-cut="'+cut+'"]').focus({preventScroll:true})}}
});
document.addEventListener('change',e=>{if(e.target.id==='fixed'){fixed=e.target.checked;render();$('#fixed').focus({preventScroll:true})}});
document.addEventListener('keydown',e=>{if(e.target.tagName==='rect'&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))}if(e.key==='Escape')$('#tip').hidden=true});
document.addEventListener('pointermove',e=>{
 const note=e.target.dataset.tip,tip=$('#tip');
 if(!note){tip.hidden=true;return}
 tip.textContent=note;tip.hidden=false;tip.style.left=Math.min(innerWidth-tip.offsetWidth-12,e.clientX+13)+'px';tip.style.top=Math.max(6,e.clientY-tip.offsetHeight-10)+'px';
});
window.addEventListener('scroll',()=>$('#tip').hidden=true);
$('#export').onclick=()=>{
 const rows=[['sample','comparison','minutes','channels','estimate','unit','low_95','high_95','test','p_value']];
 D.samples.forEach((g,i)=>{
  if(section!=='methods'&&section!=='measures'&&i!==sample)return;
  const label=i?'Follow-up':'Original';
  if(section==='schedule'){
   g.periods.forEach((r,j)=>rows.push([label,tests[j],'',r.channels,r.gap,'percentage points',r.low,r.high,'Holm-adjusted sign',r.holm_p]));
   rows.push([label,'Adjusted change per doubling','',g.points.length,g.model.estimate,'percentage points',g.model.low,g.model.high,'HC3','']);
   return;
  }
  if(section==='measures'){
   const k=mode+'_'+summary, report=g.checks[k], unit=mode==='double'?'weighted points per 100 views':'percentage points';
   report.cuts.forEach(r=>rows.push([label,k+' median of gaps',r.seconds/60,r.pairs,r.gap,unit,'','','exploratory','']));
   rows.push([label,k+' frequency','',report.channels,report.rho,'rank correlation','','','exploratory','']);

   return;
  }
  g.cuts.forEach(c=>rows.push([label,c.fixed?'Fixed channels':'Eligible channels',c.seconds/60,c.n,c.median_pp,'percentage points',c.low,c.high,'Holm-adjusted sign',c.sign_p_holm]));
  rows.push([label,'Frequency','',g.points.length,g.freq.rho,'rank correlation',g.freq.low,g.freq.high,'Spearman',g.freq.p]);
 });
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.map(r=>r.join(',')).join('\r\n')],{type:'text/csv'}));a.download='playback-'+(section==='schedule'?'schedule-'+sample:section==='measures'?mode+'-'+summary:section==='methods'?'both':sample?'follow-up':'original')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
route();
