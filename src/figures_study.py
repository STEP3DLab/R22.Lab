"""Publication figures drawn from projected CAD coordinates and the published measurement files."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.patches import Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'figures'
OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'svg.fonttype':'none',
                     'axes.spines.top':False, 'axes.spines.right':False, 'axes.spines.left':False,
                     'axes.spines.bottom':False, 'text.color':'#182d34', 'axes.labelcolor':'#182d34',
                     'xtick.color':'#43595d', 'ytick.color':'#43595d', 'axes.unicode_minus':True})
TEAL = '#126b70'
RUST = '#a7442a'
INK = '#182d34'
MUTED = '#52686b'
GRID = '#cbd7d5'
states = ['I','II','III','IV','V']


def decimal_label(value):
    return ('%.2f'%value).replace('.',',').replace('-','−')


def contact_data():
    with (ROOT/'data/contact.csv').open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter=';'))


def cutaway():
    buf = ROOT/'build/section'
    photo = Image.open(buf/'cutaway.png').convert('RGB')
    photo.save(OUT/'cutaway.jpg',quality=91,optimize=True,subsampling=0)
    coords = json.loads((buf/'cutaway_xy.json').read_text())
    fig = plt.figure(figsize=(9.2,4.45))
    ax=fig.add_axes([.005,.015,.60,.96])
    ax.imshow(photo)
    ax.axis('off')
    # Positions in the rendered CAD image; the anchor X is the published section x=-6, y=0.
    ax.annotate('X', xy=coords['line'],xytext=(925,670), ha='center', va='center',
                fontsize=13,color='white',fontweight='bold',
                bbox=dict(boxstyle='circle,pad=.28',fc=INK,ec='white',lw=1.4),
                arrowprops=dict(arrowstyle='-|>',lw=1.7,color='white',shrinkA=2,shrinkB=1))
    fig.text(.648,.946,'Сечение X · проба IV',fontsize=14,weight='bold',color=INK)
    fig.text(.648,.88,'Замена прокладки до 0,65 мм',fontsize=10,color=MUTED)
    rows=contact_data()
    for i,row in enumerate(rows):
        ax=fig.add_axes([.652+.174*i,.205,.14,.52])
        zg=float(row['gear_top_mm']); zl=float(row['lid_lower_mm'])
        ax.set_xlim(0,1);ax.set_ylim(.32,.92)
        ax.axhspan(.32,zg,facecolor='#af793a',alpha=.93)
        ax.axhspan(zl,.92,facecolor='#83969d',alpha=1)
        if zg>zl: ax.axhspan(zl,zg,facecolor=RUST,hatch='////',edgecolor='white',linewidth=0)
        for height in sorted({zg,zl}):ax.axhline(height,color=INK,lw=.9)
        ax.set_xticks([]);ax.set_yticks([.4,.55,.65,.8,.9] if i==0 else [])
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda y,_:decimal_label(y)))
        ax.tick_params(length=2.2,labelsize=8)
        ax.set_title(row['model'].replace('_',' '),fontsize=10,weight='bold',color=INK,pad=10)
        fig.text(.722+.174*i,.131,decimal_label(float(row['signed_section_gap_mm']))+' мм',
                 fontsize=12,ha='center',weight='bold',color=TEAL if i==0 else RUST)
        fig.text(.722+.174*i,.079,'зазор' if i==0 else 'пересечение',fontsize=9,ha='center')
    fig.text(.616,.742,'Z, мм',fontsize=8,color=MUTED)
    fig.text(.013,.975,'А',fontsize=12,weight='bold',va='top')
    fig.text(.608,.954,'Б',fontsize=12,weight='bold',va='top')
    fig.savefig(OUT/'section-and-contact.jpg',dpi=360,pil_kwargs={'quality':92,'optimize':True,'subsampling':0})
    plt.close(fig)


def probe_figure():
    with (ROOT/'Проверка'/'Проверка_корпусов.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    result=json.loads((ROOT/'data/probe-sets.json').read_text())
    fig, (ax,bx)=plt.subplots(1,2,figsize=(9.2,3.25),gridspec_kw={'width_ratios':[1.32,1]})
    fig.subplots_adjust(left=.09,right=.98,top=.76,bottom=.225,wspace=.36)
    fig.text(.018,.97,'А',va='top',weight='bold',fontsize=12)
    fig.text(.078,.96,'Торцевой зазор',va='top',weight='bold',fontsize=13)
    fig.text(.592,.97,'Б',va='top',weight='bold',fontsize=12)
    fig.text(.645,.96,'Сколько пар различает проба',va='top',weight='bold',fontsize=12)
    yy={model:[float(next(r['end_clearance_mm'] for r in rows if r['file']==model+'.FCStd' and r['state']==s)) for s in states]
        for model in ('Эталон_А','К53')}
    ax.axhspan(.08,.12,color='#e4f0ed',zorder=0)
    ax.axhline(0,color='#89999a',lw=.7)
    ax.plot(range(5),yy['Эталон_А'],color=TEAL,lw=1.4,marker='o',ms=7,mfc='white',label='Эталон А',zorder=4)
    ax.scatter(range(5),yy['К53'],color=RUST,marker='x',linewidth=1.8,s=55,label='К53',zorder=5)
    for x,y in ((2,yy['К53'][2]),(3,yy['К53'][3])):
        ax.annotate(decimal_label(y),(x,y),xytext=(3,7 if y>0 else -13),textcoords='offset points',color=RUST,fontsize=9,weight='bold')
    ax.set_xticks(range(5),['I\nисходное','II\nзубья','III\nширина','IV\nпрокладка','V\nвместе'],fontsize=8)
    ax.set_ylim(-.24,.47);ax.set_xlim(-.28,4.32)
    ax.set_yticks([-.15,0,.1,.25,.35])
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda y,_:decimal_label(y)))
    ax.tick_params(axis='both',length=0,pad=4)
    ax.set_axisbelow(True);ax.grid(axis='y',color=GRID,lw=.6)
    ax.set_ylabel('мм',rotation=0,ha='right',labelpad=3,fontsize=9)
    ax.legend(loc='upper right',fontsize=8,frameon=False,ncol=2,handlelength=1.2,columnspacing=.9)
    labels=list(result['pair_counts'])
    for j,s in enumerate(labels):
        val=result['pair_counts'][s]
        bx.barh(j,10,color='#edf1ef',height=.54)
        bx.barh(j,val,color=TEAL if s=='IV' else '#627d82',height=.54)
        bx.text(val-.18,j,f'{val} / 10',ha='right',va='center',fontsize=9,color='white',weight='bold')
    bx.set_xlim(0,10);bx.set_yticks(range(4),labels);bx.invert_yaxis();bx.set_xticks([]);bx.tick_params(length=0)
    bx.set_xlabel('Десять пар из пяти классов моделей',fontsize=8.5,labelpad=7)
    fig.savefig(OUT/'probe-selection.svg',metadata={'Date':None})
    fig.savefig(OUT/'probe-selection.png',dpi=350)
    plt.close(fig)


if __name__ == '__main__':
    cutaway()
    probe_figure()
