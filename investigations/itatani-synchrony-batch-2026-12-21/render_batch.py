"""Make the batch evidence figure from batch-results.json (requires Matplotlib)."""
import json
import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch

src,out=map(Path,sys.argv[1:]); data=json.loads(src.read_text()); s=data['summary']; rows=data['rows']
base=Path(os.environ.get('CHART_FONT_DIR','.'))
def font(name, fallback, weight='normal'):
    p=base/name
    return FontProperties(fname=p) if p.is_file() else FontProperties(family=fallback,weight=weight)
body=font('MelangeGrotesk-350.ttf','DejaVu Sans'); bold=font('MelangeGrotesk-600.otf','DejaVu Sans','bold'); title=font('Aime-Light.ttf','DejaVu Serif')
ink,muted,teal='#251f21','#585254','#185e51'
fig=plt.figure(figsize=(4.3,6.25),facecolor='#f4efec')
bg=fig.add_axes([0,0,1,1]); bg.axis('off')
bg.add_patch(FancyBboxPatch((.018,.016),.964,.97,boxstyle='round,pad=.003,rounding_size=.024',facecolor='white',edgecolor='none'))
def line(x,y,s,size=9,f=body,c=ink,ha='left'):
    fig.text(x,y,s,va='top',ha=ha,fontsize=size,fontproperties=f,color=c,linespacing=1.2)
line(.073,.952,'ITATANI  /  32 ELIGIBLE RECORDINGS',8,bold,teal)
line(.073,.912,'The original trio was rare',18,title)
line(.073,.842,f'{s["new"]["primary"]}/{s["new"]["n"]} new recordings met exact recurrence',11,bold,teal)
line(.073,.799,'The two original recordings are shown as anchors only.',7.9,body,muted)
line(.073,.739,'New files by channel block',10,bold)
for x,label in [(.079,'Block'),(.435,'Exact\nrecurrence'),(.69,'Fixed trio beats\nboth nulls'),(.877,'Other trio*')]:
    line(x,.704,label,7.6,bold,ha='left' if x<.1 else 'center')
for i,(b,v) in enumerate(s['new_by_org'].items()):
    y=.622-i*.047
    line(.079,y,'org'+b,8,bold)
    for x,key in [(.435,'primary'),(.69,'fixed_timing'),(.877,'adaptive')]:
        line(x,y,f'{v[key]}/{v["n"]}',8.35,bold if key=='primary' and v[key] else body,teal if key=='primary' and v[key] else muted,ha='center')
line(.079,.424,'*Different trio ranks first in both halves and beats both nulls.',7.6,body,muted)
line(.073,.374,'Strength of the three exact matches',10.5,bold)
line(.073,.333,'Held-out mean adjusted correlation r',8,body,muted)
plot=fig.add_axes([.40,.142,.498,.162],facecolor='white')
chosen=[r for r in rows if r['primary']]
for k,r in enumerate(chosen):
    v=r['fixed_r'][1]
    c='#8b8186' if r['anchor'] else teal
    plot.hlines(k,0,v,color=c,linewidth=1.5)
    plot.scatter([v],[k],color=c,s=26,zorder=4)
    plot.text(v+.04,k,f'{v:.3f}',va='center',ha='left',fontproperties=bold,fontsize=7.7,color=c)
    line(.079,.287-k*.048,r['file'].split('.')[0],8.2,bold,teal if not r['anchor'] else ink)
plot.set_xlim(0,1.09); plot.set_ylim(2.65,-.4); plot.set_yticks([]); plot.set_xticks([0,.5,1]); plot.set_xticklabels(['0','0.5','1']); plot.tick_params(axis='x',length=0,labelsize=7,colors=muted)
plot.grid(axis='x',color='#eae9ea',linewidth=.7)
for sp in plot.spines.values(): sp.set_visible(False)
line(.073,.090,'Rank repeated once; the original effect size did not.',8.4,bold)
line(.073,.053,'N. Itatani · Zenodo v1 · CC BY 4.0',7.3,body,muted)
fig.savefig(out,dpi=220,facecolor=fig.get_facecolor())
