"""Generate the follow-up figure from itatani-results.json (requires matplotlib)."""
import json,os,sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, Rectangle

src,out=map(Path,sys.argv[1:]); data=json.loads(src.read_text()); records=data['records']
assets=Path(os.environ.get('CHART_FONT_DIR', '.'))
def font(name,fallback):
    path=assets/name
    return FontProperties(fname=path) if path.is_file() else FontProperties(family=fallback)
regular=font('MelangeGrotesk-350.ttf','DejaVu Sans'); bold=font('MelangeGrotesk-600.otf','DejaVu Sans'); display=font('Aime-Light.ttf','DejaVu Serif')
ink,sec,teal='#251f21','#585254','#185e51'
fig=plt.figure(figsize=(4.25,7.28),facecolor='#f4efec')
bg=fig.add_axes([0,0,1,1]); bg.set_axis_off()
bg.add_patch(FancyBboxPatch((.016,.012),.968,.978,boxstyle='round,pad=0.002,rounding_size=0.024',facecolor='white',edgecolor='none'))
def label(x,y,s,size=9,f=regular,c=ink,ha='left'):
    fig.text(x,y,s,va='top',ha=ha,fontsize=size,fontproperties=f,color=c,linespacing=1.23)
label(.067,.957,'ITATANI  /  SPONTANEOUS SPIKE RECORDINGS',7.8,bold,teal)
label(.067,.924,'The same trio in two recordings',17.2,display)
label(.067,.877,'Channels 5, 6 and 7 rank first in both held-out segments.\nThe adjustment is fit on the first 200 seconds only.',9)
label(.389,.811,'Discovery',8.5,bold,ha='center'); label(.774,.811,'Held-out',8.5,bold,ha='center')
cm=LinearSegmentedColormap.from_list('div',['#a86944','#fafaf8','#185e51']); cm.set_bad('#eae9ea')
for rr,r in enumerate(records):
    label(.061,.767-rr*.203,r['member'].split('.')[0],8.2,bold)
    for k,x in enumerate((.234,.619)):
        ax=fig.add_axes([x,.592-rr*.203,.31,.181]); mat=np.full((8,8),np.nan)
        for (a,b),v in zip(data['pairs'],r['adjusted'][k]): mat[a,b]=mat[b,a]=v
        im=ax.imshow(mat,cmap=cm,vmin=-1,vmax=1,interpolation='nearest')
        ax.set_xticks(np.arange(8)); ax.set_yticks(np.arange(8)); ax.set_xticks(np.arange(-.5,8,1),minor=True); ax.set_yticks(np.arange(-.5,8,1),minor=True)
        ax.grid(which='minor',linewidth=.4,color='#eae9ea'); ax.tick_params(axis='both',which='both',length=0,pad=1.8,labelsize=6.3,colors=sec)
        ax.add_patch(Rectangle((4.5,4.5),3,3,facecolor='none',edgecolor=ink,linewidth=.85))
        for sp in ax.spines.values(): sp.set_visible(False)
legend=fig.add_axes([.337,.357,.496,.010]); cb=fig.colorbar(im,cax=legend,orientation='horizontal',ticks=[-1,0,1]); cb.outline.set_visible(False)
cb.ax.tick_params(length=0,labelsize=6.4,pad=1.8,labelcolor=sec)
label(.585,.33,'Adjusted Pearson r · 50 ms count bins',7.5,regular,sec,ha='center')
label(.067,.283,'Temporal controls lower the score',11,bold)
label(.067,.251,'Held-out mean r of the discovery trio',8,regular,sec)
for x,s in [(.500,'Observed'),(.677,'Circular'),(.875,'Within 1 s')]: label(x,.217,s,7.8,bold,ha='center')
for k,r in enumerate(records):
    y=.184-k*.037
    label(.067,y,r['member'].split('.')[0],8,bold)
    for x,v,f,c in [(.5,r['discovery_trio_r'][1],bold,teal),(.677,r['controls']['circular']['p99'],regular,sec),(.875,r['controls']['within_second']['p99'],regular,sec)]:
        label(x,y,f'{v:.3f}',8.2,f,c,ha='center')
label(.067,.107,'Controls shown: 99th percentile of 999 surrogate draws.',7.7,regular,sec)
label(.067,.078,'Repeated channel labels do not identify a shared mechanism.',7.4,regular,sec)
label(.067,.044,'Source: N. Itatani, Zenodo v1 · CC BY 4.0',7.1,regular,sec)
fig.savefig(out,dpi=220,facecolor=fig.get_facecolor())
