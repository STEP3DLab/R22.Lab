"""Build the two-panel figure from measured values. Run python extension/plot_clearances.py."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D

ROOT=Path(__file__).resolve().parents[1]
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as fh:
        return list(csv.DictReader(fh,delimiter=';'))

def values(rows,model,states):
    by_state={r['state']:float(r['end_clearance_mm']) for r in rows if Path(r.get('file') or r['model']).stem==model}
    return [by_state[state] for state in states]

def draw():
    scenarios=[(read(ROOT/'Проверка/Проверка_корпусов.csv'),'К53',['I','II','III','IV','V'],['I','II','III','IV','V'],'А. Компенсация ошибок','Состояние сборки'),
               (read(ROOT/'extension/measurements.csv'),'К71',['I','VI','VII','IV'],['0,40','0,50','0,55','0,65'],'Б. Выбор по каталогу','Сжатая толщина прокладки, мм')]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.4,'svg.fonttype':'none','axes.unicode_minus':False})
    fig,axes=plt.subplots(1,2,figsize=(7.15,2.62),sharey=True,gridspec_kw={'wspace':.20})
    for ax,(rows,model,states,labels,title,xlabel) in zip(axes,scenarios):
        xs=list(range(len(states))); reference=values(rows,'Эталон_А',states); measured=values(rows,model,states)
        ax.axhspan(.08,.12,color='#e4ece7',zorder=0)
        ax.axhline(0,color='#60736f',lw=.65)
        ax.grid(axis='y',color='#c3cdc9',linewidth=.5,zorder=0)
        ax.scatter(xs,reference,edgecolors='#12695e',facecolors='white',s=66,lw=1.6,zorder=3)
        ax.scatter(xs,measured,marker='x',color='#8d360f',s=24,lw=1.5,zorder=4)
        for x,ref,val in zip(xs,reference,measured):
            if abs(ref-val)>.0001: ax.vlines(x,min(ref,val),max(ref,val),color='#a0aaa4',linestyles=':',linewidth=1.6)
        ax.set_title(title,loc='left',fontsize=10.8,fontweight='bold',pad=7)
        ax.set_xticks(xs,labels);ax.set_xlabel(xlabel);ax.set_xlim(-.4,len(states)-.6)
        ax.set_ylim(-.199,.405);ax.set_yticks([-.15,0,.10,.20,.35]);ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f'{v:.2f}'.replace('.',',').replace('-','−')))
        ax.spines[['top','right']].set_visible(False);ax.spines[['bottom','left']].set_color('#92a09c');ax.tick_params(length=2)
    axes[0].set_ylabel('Торцевой зазор, мм')
    handles=[Line2D([],[],marker='o',linestyle='',color='#12695e',markerfacecolor='white',label='Эталон А'),Line2D([],[],marker='x',linestyle='',color='#8d360f',label='Контроль К53 (А) или К71 (Б)')]
    fig.subplots_adjust(left=.113,right=.985,bottom=.27,top=.81);fig.legend(handles=handles,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,-.035))
    for ext in ('png','svg'): fig.savefig(ROOT/('figures/clearance-experiments.'+ext),dpi=320,facecolor='white',bbox_inches='tight',pad_inches=.045)
    plt.close(fig)
if __name__=='__main__': draw()
