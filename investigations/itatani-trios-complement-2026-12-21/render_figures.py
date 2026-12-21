"""Render catalogue and exploratory rolling examples from the saved results."""
import json,sys,os
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch

out=Path(sys.argv[1]); s=json.loads((out/'complement-results.json').read_text())['summary']; R=json.loads((out/'sttc-rolling-results.json').read_text())['records']; records={r['file']:r for r in R}
adir=Path(os.environ.get('CHART_FONT_DIR','.'))
def fp(n,b,w='normal'):
 p=adir/n; return FontProperties(fname=p) if p.is_file() else FontProperties(family=b,weight=w)
body=fp('MelangeGrotesk-350.ttf','DejaVu Sans'); bold=fp('MelangeGrotesk-600.otf','DejaVu Sans','bold'); headline=fp('Aime-Light.ttf','DejaVu Serif')
ink,muted,teal,amber,sand,grid='#251f21','#585254','#185e51','#a36942','#f4efec','#eae9ea'
def card(width,height):
 f=plt.figure(figsize=(width,height),facecolor=sand); back=f.add_axes([0,0,1,1]); back.axis('off'); back.add_patch(FancyBboxPatch((.018,.017),.964,.966,boxstyle='round,pad=.003,rounding_size=.024',facecolor='white',edgecolor='none')); return f

def label(f,x,y,t,sz=8,style=body,color=ink,ha='left'):
 f.text(x,y,t,va='top',ha=ha,fontsize=sz,fontproperties=style,color=color,linespacing=1.25)

def chartbase(ax):
 for v in ax.spines.values(): v.set_visible(False)
 ax.tick_params(axis='both',length=0,labelsize=7,colors=muted,pad=3)
 ax.set_axisbelow(True)

f=card(4.25,5.6)
label(f,.071,.944,'ITATANI  /  CATALOGUE OF 14 SELECTED RECORDINGS',7.9,bold,teal)
label(f,.071,.902,'Six recurrent trios',20,headline)
label(f,.071,.832,'Relative channel labels; not an anatomical map.',8.5,body,muted)
label(f,.071,.773,'How often each trio appears',10,bold)
ax=f.add_axes([.217,.465,.67,.272]); rows=s['repeated_exact_trios']; names=['/'.join(map(str,r['trio'])) for r in rows]; n=[r['n'] for r in rows]; y=np.arange(len(n)); ax.barh(y,n,color=[teal if k==0 else '#b6c6c0' for k in y],height=.53); ax.set_yticks(y,names); ax.set_xticks([]); ax.invert_yaxis(); ax.set_xlim(0,5.8); chartbase(ax)
for k,v in enumerate(n): ax.text(v+.12,k,str(v),va='center',fontproperties=bold,fontsize=8,color=ink)
label(f,.071,.414,'Does the same trio stay on top?',10,bold)
for i,(key,num,detail) in enumerate([('Active-channel reference',13,'Both halves and both controls'),('PC1 reference',10,'Both halves and both controls'),('Raw STTC at 20 ms',9,'Both halves (rank criterion)')]):
 y=.364-i*.076; label(f,.071,y,key,8.4,bold); label(f,.071,y-.031,detail,7.3,body,muted); label(f,.92,y,f'{num}/14',9.1,bold,teal,'right')
label(f,.071,.109,'Same fs group: 1 of 3 multi-file groups matches exactly.',7.7,body,muted)
label(f,.071,.062,'Source: N. Itatani · Zenodo v1 · CC BY 4.0',7,body,muted)
f.savefig(out/'trios-comparison.png',dpi=220,facecolor=f.get_facecolor())

f=card(4.35,6.12)
label(f,.071,.943,'ITATANI  /  EXPLORATORY ROLLING WINDOWS',8,bold,teal)
label(f,.071,.902,'Similar maps can still shift',17.8,headline)
label(f,.071,.839,'Same selected trio, scored in 100 s windows.',8.8,body,muted)
label(f,.071,.785,'● Adjusted count r',8.1,bold,teal); label(f,.49,.785,'◆ Raw STTC (±20 ms)',8.1,bold,amber)
examples=[('fs367-org0.mat','Anchor: the two measures sometimes diverge'),('fs426-org0.mat','Only new exact batch match: small scores'),('fs426-org1.mat','Different trio: high scores across windows')]
for i,(name,detail) in enumerate(examples):
 rb=records[name]; y=.719-i*.18; label(f,.073,y,name.removesuffix('.mat')+'  /  '+'-'.join(map(str,rb['count_selected'])),8.6,bold); label(f,.073,y-.032,detail,7.3,body,muted)
 ax=f.add_axes([.15,y-.144,.767,.093]); ax.axvline(200,color=muted,alpha=.45,linestyle='dashed',linewidth=.8); ax.axhline(0,color=grid,linewidth=.65)
 for method,col,marker in [('count',teal,'o'),('sttc',amber,'D')]:
  t=[w['start']+50 for w in rb['moving']]; v=[w[method]['score'] if w[method]['score'] is not None else np.nan for w in rb['moving']]; ax.plot(t,v,color=col,marker=marker,markersize=2.6,lw=1.2)
 ax.set_xlim(44,356); ax.set_ylim(-.09,1.06); ax.set_yticks([0,1]); ax.set_xticks([50,100,150,200,250,300,350]); chartbase(ax)
 if i<2:ax.set_xticklabels([])
label(f,.55,.167,'Window center (seconds)',7.4,body,muted,'center')
label(f,.071,.12,'Dashed line: discovery/held-out boundary.\nGaps indicate an unavailable trio score; windows overlap.',7.5,body,muted)
label(f,.071,.057,'Source: N. Itatani · Zenodo v1 · CC BY 4.0',7,body,muted)
f.savefig(out/'rolling-examples.png',dpi=220,facecolor=f.get_facecolor())
