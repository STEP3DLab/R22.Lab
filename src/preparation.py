from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle
from xml.sax.saxutils import escape

RULE = 'Выясните, с каким элементом связана функция метки и движется ли этот элемент при изменении габарита.'
CASE = 'У двух упаковок ширина створки равна 60 мм. Левый край каждой створки принят за начало отсчёта. На обеих упаковках центр этикетки находится в 30 мм от левого края. На первой упаковке этикетку нужно совместить с серединой створки. На второй её должен считать неподвижный считыватель, установленный в 30 мм от левого края. Створки удлиняют вправо до 90 мм. Где окажется центр каждой этикетки, если упаковки по-прежнему выполняют своё назначение?'
BASE_INSTR = 'В привычной CAD-системе постройте прямоугольный брусок длиной 20 мм, шириной 10 мм и высотой 5 мм. Сохраните первую копию под своим кодом с окончанием _1. Измените высоту этого бруска до 8 мм, сохранив длину и ширину. Сохраните вторую копию с окончанием _2. Передайте обе копии и этот лист по сигналу.'
for n,s in [('DS','DejaVuSans.ttf'),('DSB','DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/'+s))
ink='#1B2B33'; secondary='#42515A'; accent='#175E65'; tint='#EAF3F3'; line='#A8BABC'
W,H=A4
class Sheet:
    def __init__(self,path,banner,title):
        self.c=canvas.Canvas(str(path),pagesize=A4)
        self.c.setTitle(title)
        self.c.setAuthor('Рабочие материалы исследования')
        self.left=20*mm; self.width=W-2*self.left
        self.start(banner,title)
    def start(self,banner,title):
        self.y=H-17*mm
        self.c.setFont('DSB',9); self.c.setFillColor(colors.HexColor(accent)); self.c.drawString(self.left,self.y,banner)
        self.y-=9*mm
        self.p(title,22,font='DSB',lead=27,gap=5)
        self.c.setStrokeColor(colors.HexColor(accent)); self.c.setLineWidth(1.2)
        self.c.line(self.left,self.y,self.left+self.width,self.y); self.y-=7*mm
    def p(self,s,size=11,font='DS',lead=None,gap=5):
        sty=ParagraphStyle('_',fontName=font,fontSize=size,leading=lead or size*1.48,textColor=colors.HexColor(ink),spaceAfter=0)
        pp=Paragraph(escape(s),sty)
        _,height=pp.wrap(self.width,1000)
        pp.drawOn(self.c,self.left,self.y-height)
        self.y-=height+gap
    def sub(self,s):
        self.y-=3
        self.p(s,12,'DSB',gap=5)
    def rules(self,n,spacing=24):
        self.c.setStrokeColor(colors.HexColor(line)); self.c.setLineWidth(.6)
        for _ in range(n):
            self.y-=spacing; self.c.line(self.left,self.y,self.left+self.width,self.y)
        self.y-=8
    def tbl(self,rows,widths,sz=8,ht=None):
        textstyle=lambda i:ParagraphStyle('c',fontName='DSB' if i==0 else 'DS',fontSize=sz,leading=sz*1.35,textColor=colors.HexColor(ink))
        para=[[Paragraph(escape(str(v)),textstyle(i)) for v in row] for i,row in enumerate(rows)]
        t=Table(para,colWidths=[w*mm for w in widths],rowHeights=ht,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(tint)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('GRID',(0,0),(-1,-1),.45,colors.HexColor(line)),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
        _,height=t.wrap(self.width,2000); t.drawOn(self.c,self.left,self.y-height); self.y-=height+10
    def end_page(self,n):
        if self.y<16*mm: raise ValueError(f'Переполнение PDF на стр. {n}: {self.y}')
        self.c.setFillColor(colors.HexColor(secondary)); self.c.setFont('DS',8.4)
        self.c.drawString(self.left,12*mm,'Цифровое производство • редакция 30 ноября 2026')
        self.c.drawRightString(W-self.left,12*mm,str(n))
        self.c.showPage()
    def save(self,n=1):
        self.end_page(n); self.c.save()


def write_preparation(hand):
    s=Sheet(hand/'Входная_проба.pdf','ИНДИВИДУАЛЬНЫЙ ЛИСТ','До начала занятия')
    s.p('Код ________________________     CAD-система __________________________')
    s.sub('Опыт до сегодняшнего задания')
    s.p('Как часто вы работали в CAD за последние три месяца? Отметьте один ответ.')
    s.p('□ Ни разу     □ Реже раза в неделю     □ Еженедельно или чаще')
    s.p('Приходилось ли вам изменять размеры ранее построенной детали в CAD?')
    s.p('□ Да     □ Нет     □ Трудно сказать')
    s.p('Приходилось ли вам самостоятельно задавать зависимости между размерами?')
    s.p('□ Да     □ Нет     □ Трудно сказать')
    s.sub('Практическое задание • 5 минут')
    s.p(BASE_INSTR)
    s.p('Названия двух файлов (без фамилии)');s.rules(2)
    s.save()
    
    s=Sheet(hand/'Два_случая.pdf','ИНДИВИДУАЛЬНЫЙ ЛИСТ','Метки на упаковках')
    s.p('Код ________________________');s.p(CASE,12)
    s.sub('Первая упаковка');s.p('Расстояние от левого края __________ мм. Объясните свой ответ.');s.rules(3)
    s.sub('Вторая упаковка');s.p('Расстояние от левого края __________ мм. Объясните свой ответ.');s.rules(3)
    s.p('Сдайте лист по сигналу.');s.save()
    s=Sheet(hand/'Правило.pdf','ДЛЯ ИНДИВИДУАЛЬНОГО ЧТЕНИЯ','Правило для задачи с метками')
    s.p('Прочитайте правило. Сдайте карточку по сигналу.');s.y-=9*mm
    s.p(RULE,16,lead=26);s.save()
