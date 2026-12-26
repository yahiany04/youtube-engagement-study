"""Publication figures generated from the same channel-level estimates as the tables."""
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter
import numpy as np
from .prepare import FIG

INK, TEAL, RUST, GRID = '#173449', '#00776F', '#AD471E', '#D9E3E7'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,
                     'axes.labelcolor':INK,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False,
                     'xtick.color':INK,'ytick.color':INK,'xtick.major.size':0,
                     'ytick.major.size':0,'axes.labelpad':9})


def new(height=3.8):
    f,a=plt.subplots(figsize=(8.5,height),layout='constrained')
    a.set_axisbelow(True)
    a.grid(axis='y',color=GRID,lw=.8)
    return f,a


def finish(f, name):
    f.savefig(FIG/(name+'.png'),dpi=230,facecolor='white',metadata={'Software':'Team 28'})
    plt.close(f)


def draw(pairs,cut,bins,c):
    f,a=new()
    x=np.arange(len(bins))
    a.bar(x,bins.median_pct,color=[RUST]+[TEAL]*6,width=.65)
    a.set(ylim=(0,3.95),ylabel='Engagement (%)',xlabel='Video length in minutes and contributing channels')
    a.set_xticks(x,[f'{b}\n{n} ch.' for b,n in zip(['≤1','1–3','3–5','5–10','10–20','20–60','>60'],bins.channels)])
    for i,v in enumerate(bins.median_pct):
        a.text(i,v+.08,f'{v:.2f}%',ha='center',weight='bold')
    finish(f,'01_duration')

    f,a=new()
    val=pairs.delta_pp.sort_values().to_numpy()
    a.bar(np.arange(len(val))+1,val,color=np.where(val>0,TEAL,RUST),width=.84)
    a.axhline(0,color=INK,lw=.9)
    a.set(xlim=(0,len(val)+1),xlabel='Channels ranked by paired difference',
          ylabel='Short minus long (percentage points)')
    a.set_xticks([1,16,32,48,64,80,96])
    a.text(.04,.90,f'{(val<0).sum()} favor longer videos',color=RUST,transform=a.transAxes,weight='bold')
    a.text(.96,.08,f'{(val>0).sum()} favor shorter videos',color=TEAL,transform=a.transAxes,ha='right',weight='bold')
    finish(f,'02_pairs')

    f,a=new(4.1)
    a.grid(False)
    a.grid(axis='x',color=GRID,lw=.8)
    a.axvline(0,color=INK,lw=1)
    y=np.arange(4)[::-1]
    for name,color,marker,dy,label in [('eligible',TEAL,'o',.14,'Eligible at each cutoff'),
                                      ('fixed',RUST,'D',-.14,'Same 61 channels')]:
        g=cut[cut.cohort==name]
        a.errorbar(g.median_pp,y+dy,xerr=[g.median_pp-g.low,g.high-g.median_pp],
                   fmt=marker,color=color,ms=7,capsize=4,lw=2,label=label)
    a.legend(loc='lower center',bbox_to_anchor=(.5,1.0),ncols=2,frameon=False)
    a.set_yticks(y,['1 minute','3 minutes','5 minutes','10 minutes'])
    a.set(xlim=(-1,.8),ylim=(-.48,3.48),xlabel='Median paired difference (percentage points)')
    finish(f,'03_cutoffs')

    f,a=new(4.1)
    for lang,color,mark in [('arabic',TEAL,'o'),('english',RUST,'^')]:
        g=c.loc[c.language==lang]
        a.scatter(g.per_week,g.mean_pct,s=40,color=color,marker=mark,edgecolor='white',lw=.45,
                  alpha=.83,label=f'{lang.title()} search group ({len(g)})')
    a.set(xscale='log',xlim=(.31,84),ylim=(0,13.3),xlabel='Uploads per week (log scale)',
          ylabel='Mean engagement per video (%)')
    a.xaxis.set_major_locator(FixedLocator([.5,1,2,4,8,16,32,64]))
    a.xaxis.set_major_formatter(FuncFormatter(lambda v,pos:f'{v:g}'))
    a.minorticks_off()
    a.legend(loc='upper right',frameon=False)
    finish(f,'04_frequency')

    import pandas as pd
    g=pd.read_csv(FIG.parent/'results/q1_checks.csv').iloc[:2]
    f,a=new(2.25)
    a.grid(False)
    a.grid(axis='x',color=GRID,lw=.8)
    a.axvline(0,color=INK,lw=1)
    for i,r in g.iterrows():
        a.errorbar(r.median_pp,1-i,xerr=[[r.median_pp-r.low],[r.high-r.median_pp]],color=[TEAL,RUST][i],
                   fmt='o',ms=8,lw=2,capsize=4)
        a.text(max(.025,r.high+.03),1-i,f'{r.median_pp:+.3f}',va='center',weight='bold')
    a.set_yticks([1,0],['Likes per view','Comments per view'])
    a.set(xlim=(-.21,1.02),ylim=(-.5,1.5),xlabel='Median paired difference (percentage points)')
    finish(f,'05_components')

    # Show each creator once. Jitter is deterministic and horizontal only.
    rng=np.random.default_rng(28)
    f,a=new(3.75)
    for i,name in enumerate(['regular','middle','irregular']):
        g=c.loc[c.group==name,'mean_pct']
        color=[INK,TEAL,RUST][i]
        a.scatter(i+rng.uniform(-.19,.19,len(g)),g,s=24,color=color,alpha=.57,linewidths=0)
        a.hlines(g.median(),i-.26,i+.26,color=color,lw=3)
        a.text(i,13.07,f'{g.median():.2f}%',color=color,ha='center',weight='bold')
    a.set_xticks([0,1,2],['Most regular','Middle third','Most irregular'])
    a.set(xlim=(-.52,2.52),ylim=(0,14.35),ylabel='Channel mean engagement (%)',
          xlabel='Variation in time between uploads (64 channels per group)')
    finish(f,'06_spacing')

    f,a=new(2.7)
    miss=pd.read_csv(FIG.parent/'results/missingness.csv')
    miss=miss.loc[miss.group.eq('format')].sort_values('missing_pct')
    a.grid(False)
    a.grid(axis='x',color=GRID,lw=.8)
    a.barh([1,0],miss.missing_pct,color=[TEAL,RUST],height=.52)
    for y,(_,row) in zip([1,0],miss.iterrows()):
        a.text(row.missing_pct+.18,y,f'{row.missing_pct:.2f}%  ({row.missing:,.0f} videos)',va='center')
    a.set_yticks([1,0],['Up to 5 min','Over 5 min'])
    a.set(xlim=(0,11.7),ylim=(-.56,1.56),xlabel='Share with incomplete engagement (%)')
    finish(f,'07_missingness')

    f,axes=plt.subplots(2,2,figsize=(9,5.6),layout='constrained')
    d=pd.read_csv(FIG.parent/'data/videos_clean.csv')
    for ax,x,title,color in zip(axes.flat,[np.log10(d.views),np.log10(d.duration_sec),
          d.engagement_pct.dropna(),np.log10(d.drop_duplicates('channel_id').subscribers)],
          ['Views (log₁₀)','Duration in seconds (log₁₀)','Engagement (%)','Subscribers (log₁₀)'],
          [INK,TEAL,TEAL,INK]):
        ax.hist(x,bins=38 if len(x)>200 else 20,color=color,edgecolor='white',lw=.35)
        ax.set(xlabel=title,ylabel='Channels' if len(x)<200 else 'Videos')
        if title=='Engagement (%)':
            for key,colour,style,txt in [('median',INK,'-','Median'),('mean',RUST,'--','Mean')]:
                value = x.agg(key)
                ax.axvline(value,color=colour,ls=style,lw=1.6,label=f'{txt}  {value:.2f}%')
            ax.legend(loc='upper right',fontsize=10,frameon=False)
    finish(f,'08_distributions')
