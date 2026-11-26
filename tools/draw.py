#!/usr/bin/env python3
"""Generate the lecture SVGs. Pillow measures each line; no slide text is
allowed to overflow its assigned rectangle. Run: python3 tools/draw.py.
Requires Pillow and DejaVu Sans (Debian: python3-pil fonts-dejavu-core).
"""
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import ImageFont
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'images'
OUT.mkdir(exist_ok=True)
W,H=1280,720
INK='#18293B'; MUTED='#526477'; BLUE='#1D5A97'; TEAL='#14776B'; GOLD='#8A5A13'; LINE='#D3DDE7'; BG='#F6F8FB'; PALE='#EDF4FC'; GREEN='#E3F4EC'; AMBER='#FFF1D8'; GRAY='#EFF2F5'; WHITE='#FFFFFF'
FONTS=Path('/usr/share/fonts/truetype/dejavu')
@lru_cache(None)
def font(size,kind):
    n={'normal':'DejaVuSans.ttf','bold':'DejaVuSans-Bold.ttf','mono':'DejaVuSansMono.ttf'}[kind]
    return ImageFont.truetype(str(FONTS/n),size)
def measure(t,size,kind): return font(size,kind).getlength(t)
def lines(t,width,size,kind='normal',wrap=True):
    res=[]
    for paragraph in t.split('\n'):
        if not wrap:
            assert measure(paragraph,size,kind) <= width-5, (paragraph,width,size,measure(paragraph,size,kind))
            res.append(paragraph); continue
        line=''
        for word in paragraph.split():
            assert measure(word,size,kind)<=width-5,(word,width,size)
            nxt=(line+' '+word).strip()
            if measure(nxt,size,kind)>width-5:
                res.append(line);line=word
            else: line=nxt
        res.append(line)
    return res

manifest=[]
class Slide:
    def __init__(self,id,title,sub,section=''):
        self.id=id; self.section=section
        self.s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<defs><marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0 0 L9 5 L0 10Z" fill="#1D5A97"/></marker></defs>']
        self.rect(0,0,W,H,WHITE,WHITE,0)
        self.rect(0,0,12,H,BLUE,BLUE,0)
        self.text(52,24,1120,27,section.upper(),18,'bold',BLUE)
        self.text(52,60,1176,60,title,39,'bold')
        self.text(52,119,1176,64,sub,24,'normal',MUTED)
        self.rect(52,675,1176,1,LINE,LINE,0)
        self.text(52,684,1050,25,'RISC-V  /  функции и стек вызовов',16,'normal',MUTED)
        self.text(1155,684,72,25,id.split('-')[0],16,'bold',BLUE,align='end')
        manifest.append((id,title,section))
    def rect(self,x,y,w,h,fill=WHITE,stroke=LINE,rx=14):
        assert 0<=x and 0<=y and x+w<=W and y+h<=H,(self.id,x,y,w,h)
        self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    def text(self,x,y,w,h,t,size=27,kind='normal',color=INK,wrap=True,align='start'):
        ls=lines(t,w,size,kind,wrap); step=round(size*1.35); needed=step*len(ls)
        assert needed<=h+1,(self.id,t,needed,h)
        assert x+w<=W and y+h<=H,(self.id,x,y,w,h)
        family='DejaVu Sans Mono' if kind=='mono' else 'DejaVu Sans'
        weight='700' if kind=='bold' else '400'
        xx=x if align=='start' else x+w if align=='end' else x+w/2
        anchor = 'middle' if align=='center' else align
        for i,l in enumerate(ls):
            self.s.append(f'<text x="{xx}" y="{y+size+i*step}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}" xml:space="preserve">{escape(l)}</text>')
    def arrow(self,x1,y1,x2,y2):
        self.s.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{BLUE}" stroke-width="3" fill="none" marker-end="url(#arr)"/>')
    def panel(self,x,y,w,h,title,body,kind='normal',fill=BG,size=27):
        self.rect(x,y,w,h,fill)
        self.text(x+22,y+17,w-44,42,title,25,'bold',BLUE)
        self.text(x+22,y+68,w-44,h-82,body,size,kind,wrap=kind!='mono')
    def banner(self,t):
        self.rect(52,605,1176,54,PALE,PALE,10)
        self.text(72,615,1136,35,t,24,'bold',BLUE)
    def pair(self,left,right,bottom=None):
        # (title, body, kind, fill, size)
        for x,v in [(52,left),(658,right)]: self.panel(x,191,570,392,*v)
        if bottom:self.banner(bottom)
    def save(self):
        self.s.append('</svg>'); (OUT/(self.id+'.svg')).write_text('\n'.join(self.s),encoding='utf-8')

def pair(id,title,sub,section,left,right,bottom=None):
    s=Slide(id,title,sub,section);s.pair(left,right,bottom);s.save()
def p(title,body,kind='normal',fill=BG,size=27):return (title,body,kind,fill,size)
def steps(id,title,sub,section,boxes,bottom=None):
    s=Slide(id,title,sub,section)
    n=len(boxes); gap=38; w=(1176-gap*(n-1))//n
    for i,(label,body) in enumerate(boxes):
        x=52+i*(w+gap);s.panel(x,225,w,310,label,body,'normal',[PALE,GREEN,AMBER,GRAY][i%4],25)
        if i<n-1:s.arrow(x+w+5,380,x+w+gap-5,380)
    if bottom:s.banner(bottom)
    s.save()

def state(id,title,sub,section,code,regs,slots,sp,fp=None,bottom=None):
    """One stack snapshot. Slots are actual address-labelled memory cells;
    their background denotes contents, not a byte value. Freed slots are dashed."""
    s=Slide(id,title,sub,section)
    code_bg='#E5E8FB'; data_bg='#DDEDFB'; saved_bg='#FFF0D2'; fresh_bg='#DDF3E8'; empty_bg='#EFF2F5'
    s.text(52,190,490,35,'Код · .text',25,'bold','#484F96')
    for i,cmd in enumerate(code.split('\n')):
        y=234+i*34
        s.rect(52,y,480,31,code_bg if not cmd.startswith('#') else empty_bg,LINE,5)
        s.text(66,y+2,450,28,cmd,20,'mono',INK,wrap=False)
    s.text(52,385,490,35,'Регистры после шага',24,'bold',BLUE)
    for i,val in enumerate(regs.split('\n')):
        y=426+i*39
        s.rect(52,y,480,34,fresh_bg if val.startswith(('a0 =','a1 =','a2 =','t0 =','t1 =')) else data_bg,LINE,5)
        s.text(65,y+3,454,29,val,20,'mono',wrap=False)
    s.text(594,190,634,35,'Стек · виртуальная память',25,'bold',BLUE)
    s.text(594,226,634,28,'↑ большие адреса     1 ячейка = 8 байт',18,'normal',MUTED)
    freed=not slots
    if freed:
        prev=[('0x0FF8','saved ra = 0x200C','save'),('0x0FF0','saved s1 = 77','save')] if id.startswith('20-') else [('0x0FF8','saved ra','save'),('0x0FF0','saved fp / s1','save'),('0x0FE8','локальные / saved s2','old'),('0x0FE0','локальные / saved s3','old')]
        if id.startswith('28a'): prev=[('0x0FF8','saved ra','save'),('0x0FF0','saved s1','save'),('0x0FE8','saved s2','save'),('0x0FE0','saved s3','save')]
        if id.startswith('36'): prev=[('0x0FF8','saved ra','save'),('0x0FF0','saved s0','save'),('0x0FE8','b','old'),('0x0FE0','a','old')]
        if id.startswith('48'): prev=[('0x0FF8','saved ra','save'),('0x0FF0','saved fp','save'),('0x0FE8','n = 3','old'),('0x0FE0','left = 1','old')]
        slots=prev
    if id=='45-fib-6':
        slots=slots+[('0x0FD8','fib(2) · saved ra','released'),('0x0FD0','fib(2) · saved fp','released'),('0x0FC8','fib(2) · n = 2','released'),('0x0FC0','fib(2) · left = 1','released')]
    h=37 if section.startswith('07') else 54
    y0=258
    # keep outer frame in exactly the same location in the whole fib sequence
    for i,(addr,val,kind) in enumerate(slots):
        y=y0+i*h
        fill={'save':saved_bg,'new':fresh_bg,'old':data_bg,'empty':empty_bg,'released':empty_bg}[kind]
        if freed: fill=empty_bg
        s.text(594,y+5,111,h-5,addr,19,'mono',MUTED,wrap=False)
        s.rect(710,y,407,h-3,fill,LINE,5)
        if freed or kind=='released':
            s.s.append(f'<rect x="710" y="{y}" width="407" height="{h-3}" rx="5" fill="none" stroke="#8795A4" stroke-dasharray="6 4"/>')
        v=val
        # distinguish each 32-byte recursion frame by a side stripe; no phantom leaf frame
        if section.startswith('07') and not freed and kind!='released':
            c='#484F96' if i<4 else '#14776B'
            s.rect(703,y,5,h-3,c,c,0)
        s.text(721,y+5,382,h-5,v,19,'normal',MUTED if freed or kind=='released' else INK,wrap=False)
        if addr==sp and not freed:
            s.arrow(1192,y+(h-3)/2,1123,y+(h-3)/2)
            s.text(1155,y+1,73,28,'sp',18,'bold',BLUE,align='end')
        if fp and addr==fp and addr!=sp and not freed:
            s.arrow(1192,y,1123,y)
            s.text(1152,y-22,76,24,'fp',17,'bold',TEAL,align='end')
    # fp at top boundary is not a saved slot. Old/new sp direction visible on allocations/frees.
    if freed or (fp=='0x1000'):
        s.s.append('<path d="M710 253 H1117" stroke="#14776B" stroke-width="2.5" stroke-dasharray="7 4"/>')
        s.text(1124,235,104,25,'sp ↑' if freed else 'fp ↑',17,'bold',TEAL,align='end')
    if freed:
        s.text(594,y0+len(slots)*h+9,634,30,'Серые слоты: кадр освобождён, байты не стёрты.',19,'normal',MUTED)
    elif id in ('17-stack-reserve','24-count-reserve','31-work-reserve'):
        s.arrow(1167,250,1167,y0+(len(slots)-1)*h-5)
    # Transfer arrows in the narrow gutter to the left of the address column.
    # The label is separate; arrows never cross address labels or register text.
    if id in ('33-work-addresses','34-work-scanf','35-work-sub'):
        for yy in (y0+2*h+h/2,y0+3*h+h/2):
            if id=='35-work-sub': s.arrow(588,yy,540,yy)
            else:s.arrow(540,yy,588,yy)
    if id in ('18-stack-save','25-count-save','32-work-save'):
        s.arrow(540,y0+h/2,588,y0+h/2)
    if id=='28-count-return':
        s.arrow(588,y0+h/2,540,y0+h/2)
    s.text(594,566,634,32,'sp = '+sp+('     fp = '+fp if fp else ''),22,'mono',BLUE,wrap=False)
    if id=='45-fib-6':s.banner('Серый пунктир: кадр fib(2) освобождён, но байты не стёрты.')
    elif bottom:s.banner(bottom)
    s.save()

A='01 / инструменты';B='02 / вызов';C='03 / стек и ABI';D='04 / count_digits';E='05 / work';F='06 / frame pointer';G='07 / fib';J='08 / отладка';X='дополнительные опыты'
steps('01-host-target','Кросс-компиляция: две архитектуры','Собираем на одной машине, получаем код для другой.',A,[('Хост · AArch64','Debian ARM64\nЗдесь работают GCC, QEMU и GDB.'),('Кросс-GCC','riscv64-linux-gnu-gcc\nГенерирует машинный код RISC-V.'),('Цель · RISC-V','Linux RV64\nМашинный код внутри нового файла.')],'Host — где работает инструмент. Target — для кого он создаёт код.')
steps('02-build','От исходников к программе','GCC — драйвер, который запускает нужные инструменты.',A,[('Исходный код','leaf_main.c → компилятор\nleaf.S → ассемблер'),('Объектные .o','Код RISC-V, символы, релокации.\nЕщё не программа.'),('Линкер ld','Объединяет .o, CRT и libc.\nПолучает исполняемый ELF.')],'Ключ -c останавливает сборку на объектном файле.')
pair('03-elf','ELF — контейнер кода и данных','Executable and Linkable Format: формат файлов, а не набор инструкций.',A,p('Объектный файл · REL','Заголовок: RISC-V, ELF64\nКод и данные секций\nСимволы и релокации\nНет готовой точки запуска'),p('Исполняемый файл · EXEC','Заголовок + точка входа\nСегменты загрузки PT_LOAD\nКод программы и библиотек\nМожно запускать',fill=GREEN),'readelf читает структуру ELF; objdump декодирует машинные инструкции.')
pair('04-qemu','Зачем нужен QEMU?','ARM64 не исполняет RISC-V инструкции напрямую.',A,p('Файл программы','file build/leaf\nqemu-riscv64 build/leaf\n\n42','mono',PALE,24),p('Что делает QEMU user mode','Переводит инструкции RISC-V для CPU хоста.\nПередаёт системные вызовы ядру Linux.\nГостевое ядро не требуется.',fill=GREEN,size=26),'QEMU запускает готовый ELF, а не компилирует исходный код.')
pair('05-tools','Какие инструменты и когда?','Все команды выполняются в терминале Debian AArch64.',A,p('Сборка и запуск','gcc — собрать и связать\nas — получить .o из asm\nld — связать объекты\nqemu-riscv64 — выполнить',size=26),p('Исследование','file — тип и архитектура\nreadelf — заголовки ELF\nobjdump — инструкции\ngdb-multiarch — отладка',fill=GREEN,size=26),'Для gcc, as, ld, readelf, objdump используем префикс riscv64-linux-gnu-.')
pair('06-leaf-contract','Первая функция: сложить два числа','C и ассемблер должны договориться о месте аргументов и результата.',B,p('C: объявление и вызов','long add_two(long, long);\n\nadd_two(19, 23);','mono',PALE,25),p('На входе / выходе','a0 = 19\na1 = 23\n\nadd a0, a0, a1\n\na0 = 42','mono',GREEN,26),'Вызов — по ABI: a0 и a1 содержат аргументы; a0 содержит результат.')
pair('07-leaf-file','Как устроен leaf.S','Сначала отделяем директивы сборки от исполняемых инструкций.',B,p('Начало исходника','.text\n.globl add_two\nadd_two:','mono',PALE,27),p('Что это значит','.text — секция кода.\n.globl — видимый линкеру символ.\nadd_two: — метка адреса.',size=27),'Эти три строки описывают размещение и имя кода, но не исполняются.')
pair('08-leaf-body','Тело leaf.S','Функция листовая: не вызывает другие функции и не нуждается в кадре.',B,p('Исходник (продолжение)','add a0, a0, a1\nret','mono',PALE,30),p('Две инструкции','add — вычисляет сумму.\nret — возвращает управление по адресу ra.',size=28),'В этом примере sp не меняется: функция не нуждается в кадре.')
pair('09-link-symbol','Как C находит add_two?','Оба объектных файла содержат таблицу символов.',B,p('leaf_main.o','add_two : UND\n\nВызов есть, определения нет.\nЛинкер должен найти адрес.',size=27),p('leaf.o','add_two : .text\n\nГлобальный символ определён.\nЛинкер связывает вызов с ним.',fill=GREEN,size=27),'Результат: один исполняемый ELF с main, add_two и нужным кодом libc.')
# Section 2: code-memory cells and register transitions.
# Colors match the ELF byte maps: indigo = code, amber = return address,
# green = new PC, blue = current PC / base register, gray = unchanged stack.
CODE_BG='#E5E8FB'; CODE_D='#484F96'; PC_BG='#DDEDFB'; RA_BG='#FFF0D2'; NEXT_BG='#DDF3E8'; NEXT_D='#14776B'; NEUTRAL='#EFF2F5'

def route(s,pts,color=BLUE,dashed=False):
    d='M'+' L'.join(f'{x} {y}' for x,y in pts)
    s.s.append(f'<path d="{d}" stroke="{color}" stroke-width="3" stroke-linejoin="round" fill="none"'+(' stroke-dasharray="6 5"' if dashed else '')+' marker-end="url(#arr)"/>')

def codecell(s,y,addr,cmd,fill=CODE_BG,tag='',x=52,w=505):
    s.rect(x,y,w,55,fill,LINE,6)
    s.text(x+12,y+13,115,31,addr,20,'mono',MUTED,wrap=False)
    s.text(x+139,y+12,w-150,35,cmd,23,'mono',INK,wrap=False)
    if tag:
        s.text(x+140,y-23,w-150,23,tag,16,'bold',BLUE,wrap=False)

def gapdots(s,y,x=52,w=505):
    s.text(x,y,w,32,'⋮',22,'bold',MUTED,align='center')

def reggrid(s, rows):
    s.text(666,188,135,35,'Регистр',22,'bold',BLUE)
    s.text(805,188,166,35,'До',22,'bold',BLUE,align='center')
    s.text(1017,188,210,35,'После',22,'bold',NEXT_D,align='center')
    for i,(name,old,new,fill) in enumerate(rows):
        y=234+66*i
        s.rect(666,y,132,54,NEUTRAL,LINE,6)
        s.text(679,y+12,106,35,name,23,'mono',INK,wrap=False)
        s.rect(806,y,164,54,PC_BG if name=='pc' else NEUTRAL,LINE,6)
        s.text(814,y+12,148,34,old,22,'mono',INK,wrap=False,align='center')
        s.arrow(976,y+27,1010,y+27)
        s.rect(1018,y,210,54,fill,LINE,6)
        s.text(1028,y+12,190,34,new,22,'mono',INK,wrap=False,align='center')

def stack_same(s,y=503):
    s.rect(666,y,562,79,NEUTRAL,LINE,8)
    s.text(679,y+8,538,25,'Стек: те же данные по тем же адресам',18,'bold',MUTED,wrap=False)
    for i,txt in enumerate(['sp = 0x8000','[sp]','[sp+8]','…']):
        x=679+[0,184,302,420][i];w=[176,110,110,105][i]
        s.rect(x,y+38,w,31,WHITE,LINE,4)
        s.text(x+3,y+43,w-6,24,txt,16,'mono',MUTED,wrap=False,align='center')

def memory_head(s):
    s.text(52,188,530,38,'Виртуальная память · .text',25,'bold',CODE_D)

s=Slide('10-jal','jal rd, label — прямой вызов','Переход по метке + сохранение адреса следующей инструкции.',B)
memory_head(s)
codecell(s,249,'0x1000','jal ra, twice',PC_BG,'PC до')
codecell(s,331,'0x1004','... продолжение',RA_BG,'адрес возврата')
gapdots(s,390)
codecell(s,454,'0x1020','add a0, a0, a0',NEXT_BG,'twice · PC после')
codecell(s,519,'0x1024','ret')
route(s,[(562,277),(602,277),(602,481),(565,481)])
reggrid(s,[('pc','0x1000','0x1020',NEXT_BG),('ra','старый','0x1004',RA_BG),('sp','0x8000','0x8000',NEUTRAL)])
s.text(666,440,562,54,'ra = PC + 4       PC = PC + 0x20',22,'mono',INK,wrap=False)
stack_same(s)
s.banner('rd = ra: сохраняем возврат. label = twice: выбираем цель.');s.save()

s=Slide('11-jalr','jalr rd, imm(rs) — косвенный вызов','rd = ra, rs = t0, imm = 8. Адрес цели берётся из регистра с поправкой.',B)
memory_head(s)
codecell(s,249,'0x2000','jalr ra, 8(t0)',PC_BG,'PC до')
codecell(s,331,'0x2004','... продолжение',RA_BG,'адрес возврата')
gapdots(s,390)
codecell(s,454,'0x3008','начало функции',NEXT_BG,'PC после')
route(s,[(562,277),(602,277),(602,481),(565,481)])
s.rect(52,523,505,59,PC_BG,LINE,8)
s.text(64,534,481,40,'t0 + 8 = 0x3000 + 8 = 0x3008',21,'mono',INK,wrap=False)
reggrid(s,[('pc','0x2000','0x3008',NEXT_BG),('ra','старый','0x2004',RA_BG),('t0','0x3000','0x3000',PC_BG)])
s.text(666,440,562,55,'PC = (t0 + 8) & ~1',23,'mono',INK,wrap=False)
stack_same(s)
s.banner('jalr очищает младший бит адреса цели. ra получает старый PC + 4.');s.save()

s=Slide('12-ret','ret — вернуться по адресу из ra','ret = jalr zero, 0(ra). Возврат не требует чтения стека.',B)
memory_head(s)
codecell(s,249,'0x1000','jal ra, twice')
codecell(s,331,'0x1004','... продолжение',NEXT_BG,'PC после')
gapdots(s,390)
codecell(s,454,'0x1020','add a0, a0, a0',CODE_BG,'twice')
codecell(s,536,'0x1024','ret',PC_BG,'PC до')
route(s,[(562,563),(602,563),(602,358),(565,358)])
reggrid(s,[('pc','0x1024','0x1004',NEXT_BG),('ra','0x1004','0x1004',RA_BG),('zero','0','0',NEUTRAL)])
s.text(666,440,562,55,'PC = ra & ~1 = 0x1004',23,'mono',INK,wrap=False)
stack_same(s)
s.banner('rd = zero: новый адрес возврата отбрасывается. sp не меняется.');s.save()

s=Slide('13-call','call label — что делает сборка?','GNU assembler создаёт пару инструкций; линкер уточняет адрес цели.',B)
for x,w,title in [(52,290,'Исходник .S'),(390,405,'Объектный ELF .o'),(843,385,'Исполняемый ELF')]:
    s.text(x,188,w,37,title,24,'bold',BLUE,wrap=False)
    s.rect(x,233,w,343,'#F6F8FB',LINE,10)
s.rect(67,307,260,69,PC_BG,LINE,8);s.text(79,324,236,38,'call target',26,'mono',INK,wrap=False,align='center')
s.text(72,401,250,86,'Одна запись в исходнике',24,'normal',MUTED)
s.arrow(350,341,382,341);s.arrow(803,341,835,341)
for y,cmd in [(271,'auipc ra, 0'),(338,'jalr ra, 0(ra)')]:
    s.rect(405,y,375,58,CODE_BG,LINE,6);s.text(419,y+13,347,34,cmd,25,'mono',INK,wrap=False)
s.rect(405,418,375,92,RA_BG,LINE,8)
s.text(419,429,347,32,'R_RISCV_CALL_PLT',22,'mono',GOLD,wrap=False)
s.text(419,462,347,42,'релокация к target',22,'bold',GOLD)
for y,cmd in [(271,'auipc ra, 2'),(338,'jalr ra, 0(ra)')]:
    s.rect(858,y,355,58,NEXT_BG,LINE,6);s.text(871,y+13,329,34,cmd,24,'mono',INK,wrap=False)
s.text(858,414,355,91,'Пример: target = 0x3000, auipc = 0x1000.',23,'normal',MUTED)
s.text(858,512,355,49,'Возможна оптимизация до jal.',19,'bold',NEXT_D)
s.banner('Релокация — указание линкеру, а не инструкция процессора.');s.save()

s=Slide('13a-call-execution','call: выполнение auipc + jalr','Условные адреса после компоновки; без сжатия и linker relaxation.',B)
memory_head(s)
codecell(s,249,'0x1000','auipc ra, 2',PC_BG,'шаг 1')
codecell(s,331,'0x1004','jalr ra, 0(ra)',PC_BG,'шаг 2')
codecell(s,413,'0x1008','... продолжение',RA_BG,'адрес возврата')
gapdots(s,470)
codecell(s,536,'0x3000','target: ...',NEXT_BG,'PC после вызова')
route(s,[(562,277),(582,277),(582,358),(565,358)])
route(s,[(562,358),(618,358),(618,563),(565,563)])
s.text(666,188,562,35,'Как меняются регистры',25,'bold',BLUE)
# Three time states, with a row of cells for each state.
for i,(label,pc,ra,pcfill,rafill) in enumerate([
 ('До вызова','0x1000','старый',PC_BG,NEUTRAL),
 ('1 · после auipc','0x1004','0x3000',PC_BG,PC_BG),
 ('2 · после jalr','0x3000','0x1008',NEXT_BG,RA_BG)]):
    y=241+i*80
    s.text(666,y+12,206,35,label,20,'bold',MUTED,wrap=False)
    for x,name,val,fill in [(882,'pc',pc,pcfill),(1059,'ra',ra,rafill)]:
        s.rect(x,y,169,66,fill,LINE,6)
        s.text(x+9,y+5,151,23,name,16,'bold',MUTED)
        s.text(x+9,y+29,151,31,val,22,'mono',INK,wrap=False)
s.text(666,484,562,39,'sp = 0x8000 на всех шагах',22,'mono',MUTED,wrap=False)
s.text(666,529,562,56,'auipc: 0x1000 + (2 << 12) = 0x3000',21,'mono',INK,wrap=False)
s.banner('jalr сначала читает старое ra (цель), затем записывает возврат.');s.save()

# one layout memory map, deliberately not proportionate
s=Slide('14-memory','Где находится стек?','Упрощённое виртуальное адресное пространство процесса Linux.',C)
s.text(52,193,550,38,'Большие адреса',23,'bold',MUTED)
segments=[('Стек','кадры вызовов · RW',AMBER),('mmap','отображения файлов и библиотек',PALE),('Куча','динамическая память · RW',GREEN),('.data / .bss','глобальные данные · RW',PALE),('.rodata','константы · R',GRAY),('.text','машинные инструкции · RX',GREEN)]
for i,(a,b,c) in enumerate(segments):
    y=236+i*60;s.rect(52,y,670,55,c,LINE,7);s.text(70,y+8,220,35,a,23,'bold');s.text(294,y+11,410,33,b,19)
s.text(52,606,670,34,'Малые адреса',23,'bold',MUTED)
s.arrow(753,248,753,352);s.text(786,247,430,92,'Стек растёт в сторону меньших адресов.',28,'bold',BLUE)
s.panel(786,372,442,207,'Не масштабная карта','Адреса зависят от загрузки и ASLR. Права задаются сегментами и страницами.',size=25)
s.save()
pair('15-ra-lost','Почему одного ra недостаточно?','outer вызывает twice. Оба вызова используют один аппаратный регистр ra.',C,p('main → outer','jal ra, outer\n\nra = R_main\n\nR_main — адрес продолжения main.','normal',PALE,27),p('outer → twice','jal ra, twice\n\nra = R_outer\n\nR_main потерян, если его не сохранили.',fill=AMBER,size=27),'Перед вложенным вызовом нужно сохранить исходный адрес возврата.')
pair('16-abi','Какие регистры переживают вызов?','ABI — договор между вызывающей и вызываемой функциями.',C,p('Caller-saved','a0–a7, t0–t6, ra\nМогут измениться при вызове.\n\nЕсли значение ещё нужно — сохраняет вызывающий.',size=26),p('Callee-saved','s0–s11, sp\nВызываемая функция обязана восстановить прежние значения.\nsp кратен 16.',fill=GREEN,size=26),'Сохраняем только изменяемые s-регистры, не все подряд.')
state('17-stack-reserve','Шаг 1. Выделить место на стеке','outer: на входе sp = 0x1000, ra = 0x200C, s1 = 77.',C,'addi sp, sp, -16','sp = 0x0FF0\nra = 0x200C\ns1 = 77',[('0x0FF8','?   место под ra','empty'),('0x0FF0','?   место под s1','empty')],'0x0FF0',bottom='addi меняет только указатель. Память ещё не записана.')
state('18-stack-save','Шаг 2. Сохранить регистры','Сохраняем именно старые значения, принадлежащие вызывающему коду.',C,'sd ra, 8(sp)\nsd s1, 0(sp)','sp = 0x0FF0\nra = 0x200C\ns1 = 77',[('0x0FF8','saved ra = 0x200C','save'),('0x0FF0','saved s1 = 77','save')],'0x0FF0',bottom='sd пишет восемь байт по адресу sp + смещение; sp не меняется.')
state('19-stack-nested','Шаг 3. Вызвать twice','Теперь можно менять s1 и ra: их старые значения защищены.',C,'li s1, 1\njal ra, twice','ra = R_outer\ns1 = 1\na0 = 40 после twice',[('0x0FF8','saved ra = 0x200C','save'),('0x0FF0','saved s1 = 77','save')],'0x0FF0',bottom='twice — листовая функция, не создаёт собственного кадра.')
state('20-stack-restore','Шаг 4. Восстановить и освободить','outer вычислила 40 + 1. Результат в a0, теперь возвращаем состояние caller.',C,'add a0, a0, s1\nld s1, 0(sp)\nld ra, 8(sp)\naddi sp, sp, 16','a0 = 41\ns1 = 77\nra = 0x200C',[],'0x1000',bottom='ret выполнится отдельно; старые байты не стираются, но кадр освобождён.')
pair('21-count-c','Задача 1. Сначала алгоритм на C','Посчитать ASCII-цифры в файле, вывести число и перевод строки.',D,p('C: цикл','int ch;\nwhile ((ch = fgetc(fin))\n       != EOF) {\n  if (ch >= 48 && ch <= 57)\n    ++count;\n}','mono',PALE,23),p('Что нужно помнить','fin — входной FILE *\nfout — выходной FILE *\ncount — счётчик (сначала 0)\n\nfprintf(fout, "%llu\\n", count)',size=25),'fgetc возвращает int: байт 0…255 или EOF (−1 в glibc).')
steps('22-count-start','Как управление доходит до count_digits?','Статический Linux ELF. В .text находятся инструкции, а не кадры стека.',D,[('Стартовый код','_start из CRT → libc startup.\nПодготовка вызова main.'),('C-драйвер main','count_digits(stdin, stdout);\nПередаёт два указателя.'),('Наша функция','count_digits → fgetc / fprintf.\nПосле ret — обратно в main.')],'Сборка с libc: точку входа _start создаёт CRT, мы не пишем её.')
s=Slide('22a-count-memory','Задача 1: код, данные и стек','Условные адреса для объяснения, не дамп конкретного ELF.',D)
s.text(52,192,665,40,'Машинный код · .text',25,'bold',BLUE)
for i,(addr,label,desc) in enumerate([('0x10000','_start','подготовка вызова main'),('0x11000','main','передаёт FILE *'),('0x12000','count_digits','наш цикл и вызовы libc'),('0x18000','fgetc / fprintf','код библиотеки')]):
    y=239+i*74;s.rect(52,y,670,62,PALE,LINE,8);s.text(67,y+11,137,37,addr,21,'mono');s.text(213,y+9,245,36,label,23,'bold');s.text(460,y+9,250,42,desc,17)
s.panel(773,192,455,163,'Константы · .rodata','0x20000   "%llu\\n"','mono',GREEN,24)
s.panel(773,379,455,181,'Стек · RW','sp → кадр count_digits\nСохранённые ra, s1, s2, s3',size=25,fill=AMBER)
s.banner('pc указывает в область кода; sp — в стек. Это разные адреса.');s.save()
pair('23-count-liveness','Что надо сохранить между вызовами?','fgetc получает fin в a0, но возвращает туда уже прочитанный байт.',D,p('До первого fgetc','a0 = fin\na1 = fout\n\nПереносим:\nmv s1, a0\nmv s2, a1\nli s3, 0','mono',PALE,25),p('На каждой итерации','s1 = fin\ns2 = fout\ns3 = count\n\na0 = ch после fgetc\nt0 = граница / EOF','mono',GREEN,25),'До изменения s1–s3 нужно сохранить их исходные значения в кадре.')
state('24-count-reserve','count_digits: выделить 32 байта','Входной sp = 0x1000. Четыре сохранения по 8 байт.',D,'addi sp, sp, -32','a0 = fin\na1 = fout\nra = R_main',[('0x0FF8','?   слот ra','empty'),('0x0FF0','?   слот s1','empty'),('0x0FE8','?   слот s2','empty'),('0x0FE0','?   слот s3','empty')],'0x0FE0',bottom='32 кратно 16 — сохраняем ABI-выравнивание.')
state('25-count-save','count_digits: заполнить кадр','Сохраняем прежние значения регистров, а не наши будущие fin/fout/count.',D,'sd ra, 24(sp)\nsd s1, 16(sp)\nsd s2, 8(sp)\nsd s3, 0(sp)','ra = R_main\ns1 = старое s1\ns2 = старое s2\ns3 = старое s3',[('0x0FF8','saved ra = R_main','save'),('0x0FF0','saved s1','save'),('0x0FE8','saved s2','save'),('0x0FE0','saved s3','save')],'0x0FE0')
pair('26-count-loop','count_digits: один проход цикла','Входной файл: «A7». В s3 сначала 0.',D,p('Код проверки','mv a0, s1\ncall fgetc\nli t0, -1\nbeq a0, t0, .Lprint\nli t0, 48\nblt a0, t0, .Lread\nli t0, 57\nblt t0, a0, .Lread\naddi s3, s3, 1','mono',PALE,23),p('Трассировка','A → 65 → не цифра, s3=0.\n7 → 55 → цифра, s3=1.\nEOF → −1 → выход к .Lprint.',fill=GREEN,size=26),'В полном коде j .Lread возвращает управление к чтению следующего байта.')
pair('27-count-print','count_digits: подготовить fprintf','Передаём три аргумента, как обычному вызову на C.',D,p('C → ассемблер','fprintf(fout, "%llu\\n", count);\n\nmv a0, s2\nla a1, .Lformat\nmv a2, s3\ncall fprintf','mono',PALE,22),p('Аргументы в регистрах','a0 = fout (FILE *)\na1 = адрес формата\na2 = count (число)\n\nСтрока "%llu\\n" лежит в .rodata.',fill=GREEN,size=26),'la получает адрес строки, а не её байты.')
state('28-count-return','count_digits: эпилог','После fprintf нам больше не нужны fin, fout и count.',D,'ld s3, 0(sp)\nld s2, 8(sp)\nld s1, 16(sp)\nld ra, 24(sp)','ra = R_main\ns1–s3 восстановлены'.replace('–','-'),[('0x0FF8','saved ra = R_main','save'),('0x0FF0','saved s1','save'),('0x0FE8','saved s2','save'),('0x0FE0','saved s3','save')],'0x0FE0',bottom='ld восстановили регистры, но кадр ещё существует. sp не менялся.')
state('28a-count-free','count_digits: освободить кадр','Все четыре регистра уже восстановлены. Теперь изменяем sp и возвращаемся.',D,'addi sp, sp, 32\nret','ra = R_main\npc = R_main\nsp = 0x1000',[],'0x1000',bottom='Кадр больше не принадлежит count_digits; байты памяти не стираются.')
pair('29-elf-sections','Секции задачи 1: что где лежит?','Объектный ELF — для линкера; исполняемый ELF — для загрузчика.',D,p('В count_digits.o','.text — инструкции\n.rodata — формат "%llu\\n"\n.symtab — имена символов\n.rela.text — исправления адресов',size=26),p('В готовом ELF','PT_LOAD — диапазоны загрузки.\n.text и .rodata попадают в сегменты.\nСтек создаётся при запуске, не является секцией ELF.',fill=GREEN,size=25),'readelf -SW показывает секции; readelf -lW — сегменты.')
pair('30-work-c','Задача 2. Сначала C','Считать два long long, вывести разность. Без глобальных переменных.',E,p('Алгоритм C','long long a, b;\nif (scanf("%lld %lld",\n          &a, &b) != 2)\n    return;\nprintf("%lld\\n", a-b);','mono',PALE,24),p('Почему нужна память','scanf получает адреса &a и &b.\nРегистры не имеют обычных адресов памяти.\nПоэтому два объекта размещаем на стеке.',fill=GREEN,size=26),'Переполнение разности — отдельный случай, разобранный в самоучителе.')
state('31-work-reserve','work: выделение кадра','32 байта: две переменные long long и два сохранённых регистра.',E,'addi sp, sp, -32','sp = 0x0FE0\nra = R_main\ns0 = старое fp',[('0x0FF8','?   место под ra','empty'),('0x0FF0','?   место под s0','empty'),('0x0FE8','?   b (8 байт)','empty'),('0x0FE0','?   a (8 байт)','empty')],'0x0FE0',bottom='Локальные a и b пока не инициализированы.')
state('32-work-save','work: пролог и новый fp','fp — альтернативное имя s0. Сначала сохраняем старый s0.',E,'sd ra, 24(sp)\nsd s0, 16(sp)\naddi s0, sp, 32','ra = R_main\nfp = 0x1000',[('0x0FF8','saved ra = R_main','save'),('0x0FF0','saved s0 = старый fp','save'),('0x0FE8','?   b','empty'),('0x0FE0','?   a','empty')],'0x0FE0','0x1000',bottom='fp указывает на sp при входе, а не на нижнюю границу кадра.')
state('33-work-addresses','work: передаём адреса в scanf','addi вычисляет адрес; ld прочитала бы содержимое (это не нужно).',E,'la a0, .Linput\naddi a1, sp, 0\naddi a2, sp, 8','a0 = адрес формата\na1 = 0x0FE0 (&a)\na2 = 0x0FE8 (&b)',[('0x0FF8','saved ra','save'),('0x0FF0','saved s0','save'),('0x0FE8','?   b  ← a2','empty'),('0x0FE0','?   a  ← a1','empty')],'0x0FE0','0x1000',bottom='scanf("%lld %lld", &a, &b) — передаются указатели.')
state('34-work-scanf','work: что изменила scanf?','Пользователь ввёл 19 и −6. Показываем состояние ПОСЛЕ возврата из libc.',E,'call scanf','a0 = 2\na1/a2 не гарантированы\nsp восстановлен',[('0x0FF8','saved ra','save'),('0x0FF0','saved s0','save'),('0x0FE8','b = -6','new'),('0x0FE0','a = 19','new')],'0x0FE0','0x1000',bottom='scanf пишет по адресам в нашем кадре. a0 — число присваиваний.')
state('35-work-sub','work: загрузить значения, вычислить','Сначала проверяем a0 == 2, иначе идём прямо в эпилог.',E,'ld t0, 0(sp)\nld t1, 8(sp)\nsub a1, t0, t1','t0 = 19\nt1 = -6\na1 = 25',[('0x0FF8','saved ra','save'),('0x0FF0','saved s0','save'),('0x0FE8','b = -6','old'),('0x0FE0','a = 19','old')],'0x0FE0','0x1000',bottom='Для printf: la a0, .Loutput; call printf. Передаём число 25, не адрес.')
state('36-work-free','work: вернуть стек вызывающему','Обе ветви (успешный и ошибочный ввод) сходятся в один эпилог.',E,'ld s0, 16(sp)\nld ra, 24(sp)\naddi sp, sp, 32','ra = R_main\ns0 = старое fp\nsp = 0x1000',[],'0x1000',bottom='ret вернёт управление. Освобождённые a и b больше не являются объектами.')
pair('37-fp','Зачем нужен frame pointer?','fp = s0 — стабильная точка отсчёта, если мы её установили.',F,p('В кадре work','sp = 0x0FE0\nfp = 0x1000\n\n& a = sp + 0\n    = fp - 32\n& b = sp + 8\n    = fp - 24','mono',PALE,25),p('Если sp временно изменится','Допустим, sp станет 0x0FD0.\nАдрес a теперь sp+16, но всё ещё fp−32.\nПри фиксированном sp fp не обязателен.',fill=GREEN,size=26),'s0 — callee-saved. Используя fp, сохраняем и восстанавливаем старый s0.')
# fib tree with explicit edges
s=Slide('38-fib-tree','Задача 3. Рекурсия на примере fib(3)','F(0)=0, F(1)=1. Для остальных: F(n)=F(n−1)+F(n−2).',G)
s.panel(52,191,520,340,'Алгоритм на C','if (n <= 1) return n;\nlong long left = fib(n-1);\nlong long right = fib(n-2);\nreturn left + right;','mono',PALE,22)
for x,y,t,c in [(850,205,'fib(3) = 2',GREEN),(697,342,'fib(2) = 1',PALE),(1003,342,'fib(1) = 1',AMBER),(618,479,'fib(1) = 1',AMBER),(827,479,'fib(0) = 0',AMBER)]:
    s.rect(x,y,190,66,c,LINE,9);s.text(x+8,y+13,174,42,t,23,'mono',align='center',wrap=False)
for a,b,c,d in [(945,271,792,342),(945,271,1098,342),(792,408,713,479),(792,408,922,479)]: s.arrow(a,b,c,d)
s.banner('Базовые вызовы возвращаются сразу; кадр создаётся только при n > 1.');s.save()
pair('39-fib-plan','Зачем сохранять n и left?','a0 — и аргумент, и результат. В рекурсии его значение постоянно меняется.',G,p('Первый вызов','sd a0, 8(sp)\naddi a0, a0, -1\ncall fib\nsd a0, 0(sp)  # R_left','mono',PALE,25),p('Второй вызов','ld a0, 8(sp)\naddi a0, a0, -2\ncall fib\nld t0, 0(sp)  # R_right\nadd a0, a0, t0','mono',GREEN,25),'R_left — адрес после первого call; R_right — после второго call.')
# Nine exact snapshots, using consistent return labels, no phantom base frame.
frame3=[('0x0FF8','fib(3) · saved ra = R_main','save'),('0x0FF0','fib(3) · saved fp = FP_main','save'),('0x0FE8','fib(3) · n = 3','old'),('0x0FE0','fib(3) · left = ?','empty')]
frame2=[('0x0FD8','fib(2) · saved ra = R_left','save'),('0x0FD0','fib(2) · saved fp = 0x1000','save'),('0x0FC8','fib(2) · n = 2','old'),('0x0FC0','fib(2) · left = ?','empty')]
state('40-fib-1','fib(3) · 1/9. Создать первый кадр','Входной sp = 0x1000. Пролог сохраняет ra, s0; затем сохраняем n=3.',G,'addi sp, sp, -32\n# сохранить ra, s0\n# установить fp\nsd a0, 8(sp)','a0 = 3\nra = R_main',frame3,'0x0FE0','0x1000')
state('41-fib-2','fib(3) · 2/9. Войти в fib(2)','Первый call передаёт n−1=2. Новый вызов выделяет свой кадр.',G,'addi a0, a0, -1\ncall fib\n# пролог fib(2)','a0 = 2\nra = R_left',frame3+frame2,'0x0FC0','0x0FE0')
state('42-fib-3','fib(3) · 3/9. База fib(1)','fib(2) вызывает fib(1). Условие n≤1 выполняется; пролога нет.',G,'li t0, 1\nble a0, t0, .Lbase\n.Lbase: ret','a0 = 1\nra = R_left',frame3+frame2,'0x0FC0','0x0FE0')
frame2left=frame2[:-1]+[('0x0FC0','fib(2) · left = 1','new')]
state('43-fib-4','fib(3) · 4/9. Запомнить F(1)','Возврат в fib(2). Сохраняем первый результат; готовим fib(0).',G,'sd a0, 0(sp)\nld a0, 8(sp)\naddi a0, a0, -2','a0 = 0\nra = R_left',frame3+frame2left,'0x0FC0','0x0FE0')
state('44-fib-5','fib(3) · 5/9. База fib(0)','Второй call внутри fib(2). Базовый путь снова не выделяет кадр.',G,'call fib\n# n=0: сразу ret','a0 = 0\nra = R_right',frame3+frame2left,'0x0FC0','0x0FE0')
state('45-fib-6','fib(3) · 6/9. Вернуться из fib(2)','0 + сохранённое 1 = 1. Эпилог восстанавливает внешний кадр.',G,'ld t0, 0(sp)\nadd a0, a0, t0\n# эпилог; ret','a0 = 1\nra = R_left\npc = R_left',frame3,'0x0FE0','0x1000')
frame3left=frame3[:-1]+[('0x0FE0','fib(3) · left = 1','new')]
state('46-fib-7','fib(3) · 7/9. Запомнить F(2)','Уже внутри fib(3). Используем его собственный слот left, не слот fib(2).',G,'sd a0, 0(sp)\nld a0, 8(sp)\naddi a0, a0, -2','a0 = 1\nra = R_left',frame3left,'0x0FE0','0x1000')
state('47-fib-8','fib(3) · 8/9. Второй результат','fib(1) возвращает 1 без кадра. Теперь можно сложить два результата.',G,'call fib\nld t0, 0(sp)\nadd a0, a0, t0','a0 = 2\nt0 = 1\nra = R_right',frame3left,'0x0FE0','0x1000')
state('48-fib-9','fib(3) · 9/9. Вернуться в main','Восстанавливаем старый fp, R_main и входное значение sp.',G,'ld s0, 16(sp)\nld ra, 24(sp)\naddi sp, sp, 32\nret','a0 = 2\nra = R_main\npc = R_main',[],'0x1000',bottom='Итог: F(3)=2. Все созданные кадры освобождены.')
pair('49-gdb-connect','GDB + QEMU: два терминала','QEMU остановит RISC-V программу до подключения отладчика.',J,p('Терминал 1','make build/fib\nqemu-riscv64 -g 1234 \\\n  build/fib 3','mono',PALE,24),p('Терминал 2','gdb-multiarch build/fib\n\ntarget remote :1234\nbreak *fib\ncontinue','mono',GREEN,24),'GCC -g добавляет отладочные данные; QEMU -g открывает порт отладки.')
pair('50-gdb-inspect','GDB: от схемы к реальной памяти','Остановка на входе fib: a0=3. Пролог ещё не выполнен.',J,p('Управляем выполнением','info registers a0 sp ra s0 pc\ndisplay/i $pc\nsi\n\ncontinue\nbt','mono',PALE,22),p('Исследуем кадр','После пролога и sd a0,8(sp):\nx/4gx $sp\n\n4 слова: left, n, saved fp, saved ra.\nleft пока не записан.',fill=GREEN,size=24),'Смотрите, какая инструкция выполнена; адреса в реальном GDB отличаются.')
pair('51-static-dynamic','Статическая и динамическая сборка','Одинаковый исходник; различается способ подключения libc.',X,p('Статически','gcc -static ...\n\nКод нужных библиотек входит в ELF.\nqemu-riscv64 build/hello',size=25),p('Динамически','gcc ... (без -static)\n\nЗагрузчик и libc нужны при запуске.\nQEMU: -L /usr/riscv64-linux-gnu',fill=GREEN,size=25),'Основные задачи статические; make dynamic показывает второй вариант.')
pair('52-dataptr','C и asm: общий объект данных','Указатель dataptr определён в asm, массив data1 — в C.',X,p('C','int data1[4] = {\n    100,200,300,400};\nextern int * const dataptr;\n\ndataptr[1]  // 200','mono',PALE,23),p('Asm','.globl dataptr\n.balign 8\ndataptr:\n    .dword data1\n\nR_RISCV_64','mono',GREEN,24),'В ячейке dataptr хранится адрес массива; линкер подставляет этот адрес.')
pair('53-bss','Чем .bss отличается от .data?','Два объекта одного размера: резерв 1 МиБ (1048576 байт).',X,p('.data (PROGBITS)','.data\narr: .skip 1048576\n\nВ ELF хранятся байты.\nФайл примерно на 1 МиБ больше.',size=26),p('.bss (NOBITS)','.bss\narr: .skip 1048576\n\nВ ELF описан размер.\nПри загрузке память нулевая.',fill=GREEN,size=26),'Размер ELF и объём памяти процесса — разные величины.')
# Mixed frame sizes, more compact table, separate from 8-byte state renderer.
s=Slide('54-mixed','48 байт: объекты разного размера','Три сохранения по 8 байт, long long и три int; плюс 4 байта заполнения.',X)
s.panel(52,191,500,370,'Расчёт','ra, fp, s1 = 24 байта\nv1 = 8 байт\ni1, i2, i3 = 12 байт\nВсего 44 → резерв 48\n\nld/sd: 8 байт; lw/sw: 4 байта',size=26)
for i,(o,t,c) in enumerate([('+40','saved ra · 8',AMBER),('+32','saved fp · 8',AMBER),('+24','saved s1 · 8',AMBER),('+16','v1 · 8',GREEN),('+12','i1 · 4',PALE),('+8','i2 · 4',PALE),('+4','i3 · 4',PALE),('+0','padding · 4',GRAY)]):
    y=202+i*46;s.rect(600,y,628,43,c,LINE,5);s.text(617,y+5,100,32,o,22,'mono');s.text(733,y+5,478,32,t,22)
s.banner('sp = 0x0FD0 при входном sp = 0x1000; все адреса естественно выровнены.');s.save()
pair('55-fp-chain','Цепочка frame pointer','Если функции создают frame record по принятому соглашению.',X,p('Внутренний кадр','fp = 0x0FE0\n\n-8(fp)  saved ra\n-16(fp) saved fp = 0x1000','mono',PALE,24),p('Предыдущий кадр','fp = 0x1000\n\n-8(fp)  saved ra\n-16(fp) saved fp = ...','mono',GREEN,24),'GDB может раскручивать стек и без fp, используя DWARF CFI.')
# ELF visual sequence: actual object-file offsets, illustrative runtime addresses.
# Section colours remain stable on every slide.
CODE='#E5E8FB'; CODE_D='#484F96'; RO='#FFF0D2'; RO_D='#956111'; DATA='#DDEDFB'; DATA_D='#1D5A97'; BSS='#DDF3E8'; BSS_D='#14776B'

def bytecells(s,x,y,vals,fill=DATA,width=64,height=58,addresses=None):
    for i,v in enumerate(vals):
        xx=x+i*width
        s.rect(xx,y,width,height,fill,WHITE,0)
        s.text(xx+2,y+int((height-34)/2),width-4,35,v,25,'mono',align='center',wrap=False)
        if addresses:
            s.text(xx,y+height+6,width,23,addresses[i],16,'mono',MUTED,align='center',wrap=False)

def block(s,x,y,w,h,fill,section,name):
    s.rect(x,y,w,h,fill,LINE,8)
    s.text(x+14,y+8,w-28,32,section,23,'bold')
    s.text(x+14,y+40,w-28,32,name,21,'mono',wrap=False)

def dashbox(s,x,y,w,h):
    s.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{WHITE}" stroke="{BSS_D}" stroke-width="2" stroke-dasharray="7 5"/>')

s=Slide('03a-elf-c','От C-кода к секциям ELF','Четыре сущности одной программы; цвет сохраняется на следующих схемах.',A)
s.text(52,192,490,35,'Исходник · elf_layout.c',25,'bold',BLUE)
s.text(740,192,488,35,'Объектный файл · секции',25,'bold',BLUE)
for y,h,fill,code,sec,name in [(240,58,DATA,'int seed = 19;','.data','seed · 4 байта'),(307,58,RO,'const int bonus = 23;','.rodata','bonus · 4 байта'),(374,58,BSS,'int result;','.bss','result · 4 байта'),(441,132,CODE,'int main(void) {\n  result = seed + bonus;\n  return result;\n}','.text','main · машинный код')]:
    s.rect(52,y,615,h,fill,LINE,8)
    s.text(72,y+8,570,h-10,code,22,'mono',wrap=False)
    s.arrow(680,y+h/2,724,y+h/2)
    s.rect(740,y,488,h,fill,LINE,8)
    s.text(760,y+13,145,35,sec,23,'bold',wrap=False)
    s.text(912,y+13,302,35,name,20,'mono',wrap=False)
    if sec=='.text':
        for i in range(7): s.rect(760+i*62,y+68,57,38,CODE_D,CODE,3)
    if sec=='.bss':
        pass
s.banner('Это секции файла .o, а не адреса объектов в работающем процессе.');s.save()

s=Slide('03b-elf-object','Внутри elf_layout.o: карта байтов','Фрагмент реального ELF64 RISC-V (Clang). Ширина блоков условная.',A)
s.text(52,190,1176,35,'Смещения от начала файла →',25,'bold',BLUE)
# Header, code, padding, data, rodata, further metadata. Labels shown on top.
xs=[52,243,568,640,823,1006,1228]
for i,(label,sub,fill) in enumerate([('ELF header','64 байта',GRAY),('.text','main · 46 байт',CODE),('pad','2 B',GRAY),('.data','seed · 4 B',DATA),('.rodata','bonus · 4 B',RO),('…','метаданные',GRAY)]):
    x,w=xs[i],xs[i+1]-xs[i]
    s.rect(x,270,w,105,fill,WHITE,0)
    sz=17 if i==2 else 22
    s.text(x+2,283,w-4,31,label,sz,'bold',align='center',wrap=False)
    s.text(x+2,323,w-4,29,sub,15 if i==2 else 18,'mono',align='center',wrap=False)
for x,t in zip(xs[:-1],['0x00','0x40','0x6E','0x70','0x74','0x78']):
    s.text(x,234,100,26,t,19,'mono',MUTED,wrap=False)
# zoom in on data and rodata below; use 4 visible cells each
s.arrow(730,378,350,429);s.arrow(910,378,820,429)
s.text(140,432,430,33,'seed = 19',23,'bold',DATA_D,align='center')
bytecells(s,226,474,['13','00','00','00'],DATA,64,58,['0x70','0x71','0x72','0x73'])
s.text(630,432,400,33,'bonus = 23',23,'bold',RO_D,align='center')
bytecells(s,702,474,['17','00','00','00'],RO,64,58,['0x74','0x75','0x76','0x77'])
s.text(52,572,1176,29,'0x78: .bss имеет размер 4, но не занимает байтов файла; далее идут другие секции.',21,'normal',BSS_D)
s.banner('Каждая ячейка — 1 байт. Little Endian: младший байт находится первым.');s.save()

s=Slide('03b1-elf-text','В .text лежат байты инструкций','Начало main из реального elf_layout.o; RV64GC допускает 16-битные инструкции.',A)
s.text(52,190,1176,35,'Фрагмент .text · файловые смещения слева направо',25,'bold',BLUE)
# Actual 8 bytes of the Clang-generated prologue; disassembly is illustrative of these bytes.
for i,(vals,label,addr) in enumerate([(['01','11'],'c.addi sp, -32',0x40),(['06','EC'],'c.sdsp ra, 24(sp)',0x42),(['22','E8'],'c.sdsp s0, 16(sp)',0x44),(['00','10'],'c.addi4spn s0, sp, 32',0x46)]):
    x=52+i*296
    s.rect(x,254,270,151,CODE,LINE,9)
    bytecells(s,x+11,268,vals,CODE,124,75,[hex(addr).upper().replace('X','x'),hex(addr+1).upper().replace('X','x')])
    s.text(x+12,378,246,25,'2 байта',18,'normal',CODE_D,align='center')
    s.arrow(x+135,413,x+135,453)
    s.rect(x,465,270,76,WHITE,CODE_D,8)
    s.text(x+10,486,250,37,label,18,'mono',align='center',wrap=False)
s.text(52,556,1176,35,'Показаны только первые 8 из 46 байтов. Дизассемблер переводит их в мнемоники.',22,'normal',MUTED)
s.banner('objdump -d декодирует байты машинных инструкций.');s.save()

s=Slide('03c-elf-symbols','Таблица символов — карта к объектам','Реальные записи elf_layout.o: Value = смещение внутри секции, не адрес.',A)
s.text(52,190,590,35,'.symtab · записи (метаданные)',25,'bold',BLUE)
s.text(746,190,480,35,'Секции · содержимое',25,'bold',BLUE)
# table and connections to graphical byte storage
for x,w,t in [(70,140,'Name'),(220,95,'Ndx'),(320,120,'Value'),(460,95,'Size')]: s.text(x,236,w,28,t,20,'mono',MUTED,wrap=False)
for y,fill,name,idx,size,sec in [(272,CODE,'main','2','46','.text'),(350,DATA,'seed','4','4','.data'),(428,RO,'bonus','5','4','.rodata'),(506,BSS,'result','6','4','.bss')]:
    s.rect(52,y,580,68,fill,LINE,6)
    for x,w,t in [(70,140,name),(220,90,idx),(320,120,'0'),(460,95,size)]: s.text(x,y+17,w,35,t,24,'mono',wrap=False)
    s.arrow(647,y+34,728,y+34)
    s.rect(746,y,482,68,fill,LINE,6)
    s.text(760,y+18,125,32,sec,22,'bold',wrap=False)
    if name=='main':
        for i in range(6): s.rect(913+i*42,y+15,37,38,CODE_D,CODE,3)
    elif name=='result':
        dashbox(s,913,y+10,256,47);s.text(922,y+19,238,30,'нет байтов в .o',19,'normal',BSS_D,align='center')
    else: bytecells(s,913,y+10,['13' if name=='seed' else '17','00','00','00'],fill,64,47)
s.banner('Ndx выбирает секцию, Value — позицию в ней, Size — размер объекта.');s.save()

s=Slide('03c1-elf-offsets','Как найти seed внутри файла?','Реальный пример Clang: номера и смещения при сборке GCC могут отличаться.',A)
# two small metadata cards above the file strip
s.panel(52,190,535,155,'readelf -sW · символ','seed   Ndx=4   Value=0   Size=4','mono',DATA,21)
s.panel(693,190,535,155,'readelf -SW · секция','[4] .data    Off=0x70    Size=4','mono',DATA,21)
s.arrow(319,351,565,393);s.arrow(960,351,700,393)
s.text(444,406,400,42,'0x70 + 0 = 0x70',30,'mono',BLUE,align='center',wrap=False)
s.text(52,474,220,35,'Файл .o',24,'bold')
s.rect(52,517,305,65,GRAY,LINE,6);s.text(64,536,281,34,'предыдущие байты …',21,align='center')
bytecells(s,370,517,['13','00','00','00'],DATA,105,65,['0x70','0x71','0x72','0x73'])
s.rect(803,517,425,65,RO,LINE,6);s.text(818,536,395,34,'следующая секция .rodata',21,align='center')
s.banner('0x70 — смещение в файле. Виртуальный адрес назначается при компоновке.');s.save()

s=Slide('03d-elf-load','Из ELF в виртуальную память','После линковки: условные адреса, показаны только объекты нашего C-примера.',A)
s.text(52,187,540,36,'Исполняемый ELF · PT_LOAD',25,'bold',BLUE)
s.text(738,187,490,36,'Виртуальная память процесса',25,'bold',BLUE)
# memory high at top, compact contiguous blocks, left mirrors file contents
for y,h,fill,seg,sec,nam,addr,vals in [(244,83,BSS,'RW','.bss','result','0x12004',['00']*4),(327,83,DATA,'RW','.data','seed','0x12000',['13','00','00','00']),(423,83,RO,'R','.rodata','bonus','0x11000',['17','00','00','00']),(519,70,CODE,'RX','.text','main','0x10000',None)]:
    s.rect(52,y,540,h,fill,LINE,5)
    s.text(66,y+9,75,32,seg,22,'bold')
    s.text(145,y+9,150,32,sec,23,'mono',wrap=False)
    if sec=='.bss':
        dashbox(s,300,y+9,275,60);s.text(306,y+22,263,31,'только размер',22,'normal',BSS_D,align='center')
    elif vals: bytecells(s,300,y+12,vals,fill,68,55)
    else:
        for i in range(6): s.rect(300+i*45,y+15,40,40,CODE_D,CODE,3)
    s.arrow(606,y+h/2,723,y+h/2)
    s.rect(738,y,490,h,fill,LINE,5)
    s.text(750,y+7,200,30,addr,19,'mono',MUTED,wrap=False)
    s.text(750,y+39,200,30,nam,23,'bold',wrap=False)
    if vals: bytecells(s,962,y+16,vals,fill,62,52)
    else:
        for i in range(5): s.rect(962+i*49,y+15,44,40,CODE_D,CODE,3)
# outline combined data and bss PT_LOAD in both columns
for xx,ww in [(52,540),(738,490)]:
    s.s.append(f'<rect x="{xx}" y="244" width="{ww}" height="166" rx="6" fill="none" stroke="{TEAL}" stroke-width="2.5"/>')
s.text(738,220,490,23,'↑ большие адреса',17,'normal',MUTED)
s.banner('Один RW-сегмент объединяет .data и .bss.');s.save()

s=Slide('03e-elf-zero','Почему .bss не занимает байты в ELF?','Условный RW-сегмент: 4 байта в файле, 8 байт в памяти.',A)
s.text(52,194,570,35,'Файл ELF · p_offset = 0x2000',24,'bold',BLUE,wrap=False)
s.text(658,194,570,35,'Память · p_vaddr = 0x12000',24,'bold',BLUE,wrap=False)
s.text(52,250,570,32,'p_filesz = 4',24,'mono')
s.text(658,250,570,32,'p_memsz = 8',24,'mono')
s.text(52,302,570,31,'.data / seed = 19',23,'bold',DATA_D)
s.text(658,302,570,31,'.data / seed = 19',23,'bold',DATA_D)
bytecells(s,52,345,['13','00','00','00'],DATA,128,63,['0x2000','0x2001','0x2002','0x2003'])
bytecells(s,658,345,['13','00','00','00'],DATA,128,63,['0x12000','0x12001','0x12002','0x12003'])
s.arrow(577,375,646,375)
s.text(52,451,570,31,'.bss / result',23,'bold',BSS_D)
dashbox(s,52,492,512,63);s.text(64,508,488,34,'Байтов в файле нет',24,'normal',BSS_D,align='center')
s.text(658,451,570,31,'.bss / result = 0',23,'bold',BSS_D)
bytecells(s,658,492,['00','00','00','00'],BSS,128,63,['0x12004','0x12005','0x12006','0x12007'])
s.arrow(577,525,646,525)
s.banner('Загрузчик отображает 4 байта из файла и обнуляет ещё 4 байта памяти.');s.save()

s=Slide('03f-elf-gdb','Что меняется при выполнении main?','Адреса условные. В GDB можно прочитать эти же объекты по настоящим адресам.',A)
for x,head,result in [(52,'До main',0),(658,'После main',42)]:
    s.text(x,190,520,42,head,28,'bold',BLUE)
    for i,(label,fill,addr,values) in enumerate([('result',BSS,'0x12004',['2A' if result else '00','00','00','00']),('seed',DATA,'0x12000',['13','00','00','00']),('bonus',RO,'0x11000',['17','00','00','00'])]):
        y=248+i*95
        s.rect(x,y,530,82,fill,LINE,8)
        s.text(x+12,y+7,180,28,addr,17,'mono',MUTED,wrap=False)
        s.text(x+12,y+37,180,34,label,24,'bold')
        bytecells(s,x+215,y+15,values,fill,73,53)
    s.text(x,546,530,38,'x/wd &result  →  '+str(result),23,'mono',BLUE,wrap=False)
s.arrow(595,288,645,288)
s.banner('В памяти result: 00 → 2A. ELF на диске не меняется.');s.save()
steps('09a-crt','CRT: кто вызывает main?','C Runtime — стартовый код и поддержка выполнения программы на C.',B,[('Загрузчик ELF','Отображает PT_LOAD.\nГотовит начальный стек.\nПередаёт управление _start.'),('_start и libc','Стартовый код из CRT.\n__libc_start_main готовит окружение и вызывает main.'),('main → exit','Наш код выполняется.\nРезультат main становится статусом завершения.')],'Обычный GCC сам подключает CRT. Собственную _start писать не нужно.')
pair('09b-type','Нужна ли .type add_two,@function?','Эксперимент: два объектных файла с одинаковым машинным кодом.',B,p('С .type','.globl add_two\n.type add_two,@function\nadd_two:\n  add a0, a0, a1\n  ret\n\nreadelf: FUNC','mono',PALE,23),p('Без .type','.globl add_two\nadd_two:\n  add a0, a0, a1\n  ret\n\nreadelf: NOTYPE','mono',GREEN,23),'Для этого статического вызова .type необязательна. В leaf.S её нет.')
# Shared visual language for the rest of the seminar.
# Diagram coordinates are fixed; text is measured by Slide.text.
def tile(s,x,y,w,h,top,detail='',fill=CODE_BG,sz=23):
    s.rect(x,y,w,h,fill,LINE,9)
    s.text(x+12,y+9,w-24,33,top,sz,'bold',INK,wrap=False,align='center')
    if detail: s.text(x+12,y+45,w-24,h-50,detail,20,'normal',MUTED,align='center')
def chip(s,x,y,w,t,fill=PC_BG,sz=21):
    s.rect(x,y,w,42,fill,LINE,5);s.text(x+7,y+3,w-14,39,t,sz,'mono',INK,wrap=False,align='center')
def heading(s,x,y,w,t): s.text(x,y,w,37,t,25,'bold',BLUE)
def flow(s,items,y=258):
    n=len(items); gap=52; w=(1176-gap*(n-1))//n
    for i,(a,b,c) in enumerate(items):
        x=52+i*(w+gap);tile(s,x,y,w,148,a,b,c)
        if i<n-1:s.arrow(x+w+7,y+74,x+w+gap-7,y+74)
def diagram(id,title,sub,sec,items,bottom):
    s=Slide(id,title,sub,sec);flow(s,items);s.banner(bottom);s.save()
def codeblock(s,x,y,w,cmds):
    for i,cmd in enumerate(cmds):
        yy=y+i*43;s.rect(x,yy,w,39,CODE_BG,LINE,5);s.text(x+10,yy+5,w-20,31,cmd,21,'mono',wrap=False)
def memrow(s,x,y,w,addr,name,fill):
    s.rect(x,y,w,50,fill,LINE,5);s.text(x+10,y+9,130,33,addr,19,'mono',MUTED,wrap=False);s.text(x+146,y+9,w-155,33,name,21,'mono',wrap=False)
def mapped(id,title,sub,sec,left,right,bottom):
    s=Slide(id,title,sub,sec)
    heading(s,52,190,500,left[0]);heading(s,716,190,512,right[0])
    for i,(a,b,c) in enumerate(left[1]):
        y=248+i*84;tile(s,52,y,500,67,a,'',c,23);s.arrow(568,y+33,698,y+33);tile(s,716,y,512,67,b,'',c,23)
    s.banner(bottom);s.save()
# Intro diagrams, leaving the ELF and call examples previously approved intact.
diagram('01-host-target','Кросс-компиляция: две архитектуры','Инструмент и получившаяся программа работают с разными ISA.',A,[('Debian AArch64','Хост: здесь запущен GCC',PC_BG),('cross-GCC','riscv64-linux-gnu-gcc',NEXT_BG),('ELF RISC-V','Машинный код для RV64',CODE_BG)],'Хост исполняет компилятор; target задаёт архитектуру результата.')
s=Slide('02-build','От исходников к программе','Две единицы трансляции становятся одним исполняемым ELF.',A)
for i,(src,tool,obj) in enumerate([('leaf_main.c','GCC → as','leaf_main.o'),('leaf.S','as','leaf.o')]):
    y=231+i*116
    tile(s,52,y,246,85,src,'',PC_BG);s.arrow(305,y+42,351,y+42);tile(s,360,y,214,85,tool,'',NEXT_BG);s.arrow(581,y+42,627,y+42);tile(s,636,y,239,85,obj,'',CODE_BG);route(s,[(881,y+42),(916,y+42),(916,331),(954,331)])
tile(s,962,282,266,98,'ld → leaf','ELF',RA_BG);chip(s,636,484,239,'CRT + libc',RA_BG);route(s,[(882,505),(928,505),(928,360),(954,360)])
s.banner('gcc -c создаёт .o; обычная линковка добавляет CRT и libc.');s.save()
s=Slide('03-elf','ELF — контейнер кода и данных','Объектный файл и исполняемый файл имеют один формат, но разные роли.',A)
for x,head,labels in [(52,'Объектный ELF · REL',[('ELF header',NEUTRAL),('.text / .data',CODE_BG),('.symtab',PC_BG),('.rela.text',RA_BG)]),(714,'Исполняемый ELF · EXEC',[('ELF header + entry',NEUTRAL),('Program headers',RA_BG),('PT_LOAD · RX',CODE_BG),('PT_LOAD · RW',NEXT_BG)])]:
    heading(s,x,190,514,head)
    for i,(lab,c) in enumerate(labels):tile(s,x,242+i*76,514,67,lab,'',c)
s.arrow(582,390,696,390);s.text(590,347,106,32,'ld',24,'bold',BLUE,align='center');s.banner('Секции нужны линкеру; сегменты PT_LOAD описывают загрузку.');s.save()
diagram('04-qemu','Зачем нужен QEMU?','На ARM64 нельзя непосредственно исполнять машинный код RISC-V.',A,[('ELF RISC-V','build/leaf',CODE_BG),('qemu-riscv64','Трансляция инструкций',NEXT_BG),('Linux AArch64','CPU и ядро хоста',PC_BG)],'qemu-riscv64 build/leaf → 42. Гостевое ядро не требуется.')
s=Slide('05-tools','Какие инструменты и когда?','Один файл можно исследовать разными инструментами.',A)
for i,(a,b,c) in enumerate([('gcc / as / ld','исходники → ELF',CODE_BG),('file / readelf','ELF → структура',RA_BG),('objdump','байты → инструкции',PC_BG),('QEMU / GDB','ELF → выполнение',NEXT_BG)]):
    y=237+i*83;tile(s,52,y,510,66,a,'',c);s.arrow(575,y+33,690,y+33);tile(s,704,y,524,66,b,'',c)
s.banner('Для GNU-инструментов используем префикс riscv64-linux-gnu-.');s.save()
s=Slide('06-leaf-contract','Первая функция: сложить два числа','По ABI аргументы и результат передаются через регистры.',B)
heading(s,52,190,500,'C: add_two(19, 23)');chip(s,52,245,225,'a0 = 19');chip(s,310,245,225,'a1 = 23');route(s,[(164,295),(164,345),(292,345)]);route(s,[(422,295),(422,345),(306,345)]);tile(s,125,356,338,82,'add a0, a0, a1','',CODE_BG);s.arrow(470,396,695,396);tile(s,710,350,518,96,'a0 = 42','Результат',NEXT_BG);s.banner('add_two не вызывает другие функции: sp и ra не меняются.');s.save()
s=Slide('07-leaf-file','Как устроен leaf.S','Директивы описывают размещение, а инструкции выполняет процессор.',B)
heading(s,52,190,560,'Исходник');heading(s,730,190,498,'ELF leaf.o')
for i,(a,b,c) in enumerate([('.text','секция .text',CODE_BG),('.globl add_two','глобальный символ',RA_BG),('add_two:','адрес начала функции',PC_BG),('add + ret','машинные инструкции',NEXT_BG)]):
    y=244+i*81;chip(s,52,y,522,a,c,23);s.arrow(586,y+21,716,y+21);tile(s,730,y-9,498,61,b,'',c)
s.banner('Метка и директивы не становятся машинными инструкциями.');s.save()
s=Slide('08-leaf-body','Тело leaf.S','Две инструкции — результат и возврат.',B)
codecell(s,245,'0x1020','add a0, a0, a1',CODE_BG);codecell(s,340,'0x1024','ret',CODE_BG);s.arrow(300,306,300,333)
reggrid(s,[('a0','19','42',NEXT_BG),('a1','23','23',NEUTRAL),('sp','0x8000','0x8000',NEUTRAL)])
s.text(52,453,520,93,'ret = jalr zero, 0(ra)',26,'mono',BLUE,wrap=False);s.banner('Листовая функция не создаёт стековый кадр в этом примере.');s.save()
s=Slide('09-link-symbol','Как C находит add_two?','Линкер сопоставляет внешний символ с его определением.',B)
tile(s,52,232,500,76,'leaf_main.o','',PC_BG);chip(s,52,324,500,'add_two : UND',RA_BG);tile(s,728,232,500,76,'leaf.o','',CODE_BG);chip(s,728,324,500,'add_two : .text',NEXT_BG);s.arrow(565,345,714,345);route(s,[(978,373),(978,450),(640,450),(640,477)]);tile(s,389,486,502,77,'ELF: main + add_two','',NEXT_BG);s.banner('UND в C-объекте — нормальная внешняя ссылка, которую разрешает ld.');s.save()
diagram('09a-crt','CRT: кто вызывает main?','Обычная сборка GCC подключает стартовый код.',B,[('Загрузчик ELF','PT_LOAD и начальный стек',PC_BG),('_start + libc','Настраивают C-окружение',RA_BG),('main → exit','Наш код и статус выхода',NEXT_BG)],'CRT создаёт точку входа _start; сами её не определяем.')
s=Slide('09b-type','Нужна ли .type add_two,@function?','Машинный код не меняется. Отличается тип символа.',B)
for x,t,v in [(52,'С .type','FUNC'),(708,'Без .type','NOTYPE')]:
    heading(s,x,190,520,t);chip(s,x,249,520,'add a0, a0, a1',CODE_BG);chip(s,x,300,520,'ret',CODE_BG);s.arrow(x+260,354,x+260,405);tile(s,x,418,520,88,v,'Тип в .symtab',RA_BG)
s.banner('Для простого статического вызова .type необязательна.');s.save()
# Memory and ABI: actual cells and return-address flow rather than prose panels.
s=Slide('14-memory','Где находится стек?','Виртуальное адресное пространство процесса Linux (условная карта).',C)
heading(s,52,190,580,'↑ Большие адреса');
for i,(name,example,c) in enumerate([('stack · RW','кадр main, кадр outer',RA_BG),('mmap','библиотеки / файлы',NEUTRAL),('heap · RW','malloc(...)',NEXT_BG),('.data / .bss','глобальные данные',PC_BG),('.rodata','строка формата',RA_BG),('.text · RX','main, outer, twice',CODE_BG)]):
    y=236+i*55;s.rect(52,y,700,50,c,LINE,5);s.text(66,y+8,260,32,name,23,'bold',wrap=False);chip(s,339,y+4,400,example,WHITE,19)
s.arrow(790,253,790,351);s.text(812,244,400,120,'Стек растёт вниз: новые кадры получают меньшие адреса.',26,'bold',BLUE);s.text(812,410,404,155,'Код и стек — разные области памяти. Адреса и размеры зависят от загрузки.',24,'normal',MUTED);s.text(52,575,580,30,'↓ Малые адреса',19,'bold',MUTED);s.banner('Права доступа задаются сегментами и страницами, схема не в масштабе.');s.save()
s=Slide('15-ra-lost','Почему одного ra недостаточно?','Два вложенных вызова записывают в один и тот же аппаратный регистр.',C)
for i,(a,b,c) in enumerate([('main','jal ra, outer','R_main'),('outer','jal ra, twice','R_outer')]):
    y=244+i*145;tile(s,52,y,203,85,a,'',CODE_BG);chip(s,282,y+22,373,b,PC_BG);s.arrow(666,y+43,748,y+43);tile(s,763,y,465,85,'ra = '+c,'',RA_BG)
s.arrow(155,337,155,378);s.text(763,493,465,71,'R_main потерян, если его не сохранили.',25,'bold',GOLD);s.banner('Перед вложенным вызовом сохраняем адрес возврата в память.');s.save()
s=Slide('16-abi','Какие регистры переживают вызов?','Вызванная функция не обязана сохранять a*, t* и ra.',C)
for x,head,items,c in [(52,'Caller-saved',['a0','a1','…','a7','t0','t1','…','t6','ra'],PC_BG),(662,'Callee-saved',['s0','s1','…','s11','sp'],NEXT_BG)]:
    heading(s,x,190,555,head)
    for i,reg in enumerate(items): chip(s,x+(i%4)*133,245+(i//4)*56,122,reg,c,23)
    s.text(x,435,540,121,'Сохраняет вызывающий, если значение ещё нужно.' if x==52 else 'Вызываемая функция восстанавливает прежние значения. sp кратен 16.',25)
s.banner('Сохраняем только изменяемые s-регистры; gp и tp не трогаем.');s.save()
# Count task
s=Slide('21-count-c','Задача 1. Сначала алгоритм на C','Пример файла: A7. Читаем один байт за вызов fgetc.',D)
heading(s,52,190,520,'Цикл на C');codeblock(s,52,242,560,['while ((ch = fgetc(fin)) != EOF)', '  if (ch >= 48 && ch <= 57)', '    ++count;']);heading(s,683,190,545,'Входной поток')
for i,(v,c) in enumerate([('A',NEUTRAL),('7',NEXT_BG),('EOF',RA_BG)]):chip(s,683+i*179,242,163,v,c,27)
for i,v in enumerate(['65','55','−1']):s.arrow(764+i*179,289,764+i*179,335);chip(s,683+i*179,345,163,v,PC_BG)
for i,v in enumerate(['count = 0','count = 1','вывод 1']):tile(s,683+i*179,429,163,72,v,'',NEXT_BG if i else NEUTRAL,19)
s.banner('fgetc возвращает int: байт 0…255 или EOF (−1 в glibc).');s.save()
diagram('22-count-start','Как управление доходит до count_digits?','Статический ELF: CRT и нужные функции libc входят в исполняемый файл.',D,[('_start / CRT','Подготовить main',RA_BG),('main','Передать fin и fout',PC_BG),('count_digits','Вызвать fgetc и fprintf',CODE_BG)],'После ret из count_digits управление возвращается в main.')
s=Slide('22a-count-memory','Задача 1: код, данные и стек','Условные адреса, показаны только сущности нашей программы.',D)
heading(s,52,190,590,'.text · RX');
for i,(a,b) in enumerate([('0x10000','_start'),('0x11000','main'),('0x12000','count_digits'),('0x18000','fgetc / fprintf')]):memrow(s,52,238+i*70,555,a,b,CODE_BG)
heading(s,686,190,542,'Память данных');tile(s,686,240,542,65,'.rodata · R','',RA_BG);chip(s,686,313,542,'0x20000   "%llu\\n"',RA_BG,22)
for i,v in enumerate(['saved ra','saved s1','saved s2','saved s3']):chip(s,686,390+i*42,542,v,RA_BG,19)
s.text(52,538,555,33,'pc → машинная инструкция',23,'bold',BLUE);s.text(686,566,542,31,'sp → нижняя ячейка кадра',21,'bold',BLUE);s.banner('Код, строка формата и сохранения лежат в разных областях.');s.save()
s=Slide('23-count-liveness','Что надо сохранить между вызовами?','fin, fout и count нужны после каждого fgetc.',D)
heading(s,52,190,500,'Перед вызовами');heading(s,710,190,518,'Долгоживущие значения')
for i,(a,b) in enumerate([('a0 = fin','s1 = fin'),('a1 = fout','s2 = fout'),('0','s3 = count')]):
    y=243+i*80;chip(s,52,y,500,a,PC_BG);s.arrow(566,y+21,696,y+21);chip(s,710,y,518,b,NEXT_BG)
chip(s,52,507,500,'a0 = ch после fgetc',RA_BG);s.text(710,507,518,76,'s1–s3 остаются неизменными при вызове libc.',24,'bold',TEAL);s.banner('До изменения s1–s3 сохраняем их старые значения в кадре.');s.save()
s=Slide('26-count-loop','count_digits: один проход цикла','Для файла A7 последовательно проверяем 65, 55 и EOF.',D)
heading(s,52,190,600,'Проверки на ассемблере');codeblock(s,52,240,566,['call fgetc','beq a0, t0, .Lprint  # EOF','blt a0, t0, .Lread   # <48','blt t0, a0, .Lread   # >57','addi s3, s3, 1']);heading(s,681,190,547,'Трассировка')
for i,(a,b,c) in enumerate([('A → 65','s3 = 0',NEUTRAL),('7 → 55','s3 = 1',NEXT_BG),('EOF → −1','печать',RA_BG)]):
    y=240+i*100;chip(s,681,y,236,a,c);s.arrow(925,y+21,971,y+21);chip(s,980,y,248,b,c)
s.text(52,485,566,80,'Перед beq/blt загружаем t0: −1, 48, 57 соответственно.',23,'normal',MUTED);s.banner('Обе границы ASCII включены. j .Lread начинает следующую итерацию.');s.save()
s=Slide('27-count-print','count_digits: подготовить fprintf','Передаём три аргумента через a0, a1 и a2.',D)
heading(s,52,190,500,'Источники');heading(s,710,190,518,'Регистры ABI')
for i,(a,b,c) in enumerate([('s2 = fout','a0 = fout',PC_BG),('.rodata: "%llu\\n"','a1 = адрес формата',RA_BG),('s3 = 1','a2 = 1',NEXT_BG)]):
    y=240+i*85;chip(s,52,y,500,a,c,22);s.arrow(565,y+21,696,y+21);chip(s,710,y,518,b,c,22)
route(s,[(969,455),(969,495),(640,495),(640,509)]);tile(s,392,515,496,65,'call fprintf','',CODE_BG);s.banner('la загружает адрес строки, а не её байты.');s.save()
s=Slide('29-elf-sections','Секции задачи 1: что где лежит?','Объектный ELF содержит и данные, и служебные записи для линкера.',D)
heading(s,52,190,550,'count_digits.o');heading(s,724,190,504,'В памяти процесса')
for i,(a,b,c) in enumerate([('.text','код · RX',CODE_BG),('.rodata','формат · R',RA_BG),('.symtab / .rela.text','не нужны загрузчику',NEUTRAL)]):
    y=244+i*90;tile(s,52,y,530,65,a,'',c);
    if i<2:s.arrow(596,y+32,710,y+32)
    else:s.text(596,y+8,114,42,'×',30,'bold',MUTED,align='center')
    tile(s,724,y,504,65,b,'',c)
chip(s,724,525,504,'stack · создаётся при запуске',PC_BG,20);s.banner('readelf -SW: секции. readelf -lW: сегменты загрузки.');s.save()
# Work, frame pointer, recursion planning
s=Slide('30-work-c','Задача 2. Сначала C','scanf получает указатели, printf — уже вычисленное число.',E)
heading(s,52,190,550,'Ввод');heading(s,700,190,528,'Локальные объекты')
chip(s,52,244,550,'scanf("%lld %lld", &a, &b)',CODE_BG,22)
for i,(addr,v) in enumerate([('&a','19'),('&b','−6')]):
    y=330+i*78;chip(s,52,y,240,addr,PC_BG);s.arrow(306,y+21,686,y+21);chip(s,700,y,528,v,NEXT_BG,26)
s.text(52,518,550,48,'printf("%lld\\n", a-b)',23,'mono',wrap=False);chip(s,700,514,528,'19 − (−6) = 25',NEXT_BG,26);s.banner('a и b нужны в памяти, чтобы scanf могла записать значения по их адресам.');s.save()
s=Slide('37-fp','Зачем нужен frame pointer?','fp = s0 остаётся опорной точкой, даже если sp временно меняется.',F)
for x,head,spv,offs in [(52,'До временного резерва','0x0FE0','sp + 0'),(664,'После addi sp, sp, -16','0x0FD0','sp + 16')]:
    heading(s,x,190,565,head)
    for i,(addr,v,c) in enumerate([('0x0FF8','saved ra',RA_BG),('0x0FF0','saved fp',RA_BG),('0x0FE8','b',PC_BG),('0x0FE0','a',NEXT_BG),('0x0FD8','…',NEUTRAL),('0x0FD0','…',NEUTRAL)]):
        if x==52 and i>3:continue
        s.rect(x,244+i*47,535,43,c,LINE,5);s.text(x+10,250+i*47,130,30,addr,19,'mono',MUTED,wrap=False);s.text(x+146,250+i*47,380,30,v,21,'mono',wrap=False)
    s.text(x,532,560,31,'&a = '+offs+' = fp - 32',22,'mono',wrap=False)
    s.text(x,565,560,29,'sp='+spv+'    fp=0x1000',20,'mono',BLUE,wrap=False)
s.banner('fp необязателен: при постоянном sp достаточно смещений от sp.');s.save()
s=Slide('39-fib-plan','Зачем сохранять n и left?','Пример fib(3). Результат каждого вызова заменяет аргумент в a0.',G)
heading(s,52,190,500,'Первый вызов');heading(s,700,190,528,'Второй вызов')
for x,entries in [(52,[('a0 = 3',PC_BG),('sd a0, 8(sp)',CODE_BG),('fib(2) → a0 = 1',NEXT_BG),('sd a0, 0(sp)',CODE_BG)]),(700,[('ld a0, 8(sp) → 3',CODE_BG),('fib(1) → a0 = 1',NEXT_BG),('ld t0, 0(sp) → 1',CODE_BG),('a0 = 1 + 1 = 2',NEXT_BG)])]:
    for i,(v,c) in enumerate(entries):chip(s,x,245+i*74,528,v,c,23)
    for i in range(3):s.arrow(x+264,293+i*74,x+264,311+i*74)
s.arrow(590,486,687,486);s.banner('Слот n хранит исходный аргумент, слот left — результат первого вызова.');s.save()
# Debug and optional exercises
s=Slide('49-gdb-connect','GDB + QEMU: два терминала','QEMU исполняет гостевой код; GDB управляет выполнением через TCP.',J)
heading(s,52,190,540,'Терминал 1 · QEMU');heading(s,678,190,550,'Терминал 2 · GDB')
codeblock(s,52,240,540,['qemu-riscv64 -g 1234 build/fib 3']);codeblock(s,678,240,550,['gdb-multiarch build/fib','target remote :1234','break *fib','continue']);tile(s,52,438,540,100,'RISC-V ELF','Остановлен до подключения',CODE_BG);s.arrow(604,489,666,489);tile(s,678,438,550,100,'TCP :1234','Регистры, память, шаги',NEXT_BG);s.banner('GCC -g: отладочные данные. QEMU -g: порт отладчика.');s.save()
s=Slide('50-gdb-inspect','GDB: от схемы к реальной памяти','После пролога fib(3) и сохранения n. Адреса условные.',J)
heading(s,52,190,540,'Команды');codeblock(s,52,240,540,['info registers a0 sp ra s0 pc','x/4gx $sp','si','bt']);heading(s,678,190,550,'x/4gx $sp · 4 слова')
for i,(a,b,c) in enumerate([('0x0FE0','left = ?',NEUTRAL),('0x0FE8','n = 3',PC_BG),('0x0FF0','saved fp',RA_BG),('0x0FF8','saved ra',RA_BG)]):memrow(s,678,240+i*69,550,a,b,c)
s.text(678,536,550,43,'GDB выводит адреса по возрастанию.',21,'normal',MUTED);s.banner('Сверяйте значения и смещения, а не условные адреса слайда.');s.save()
s=Slide('51-static-dynamic','Статическая и динамическая сборка','В обоих случаях итог — исполняемый ELF для RISC-V.',X)
for x,title in [(52,'Статическая'),(664,'Динамическая')]:heading(s,x,190,550,title)
for x,blocks in [(52,[('main',CODE_BG),('CRT',RA_BG),('libc · нужный код',NEXT_BG)]),(664,[('main',CODE_BG),('CRT',RA_BG),('ссылки на libc',PC_BG)])]:
    for i,(t,c) in enumerate(blocks):tile(s,x,240+i*68,550,58,t,'',c)
s.arrow(940,451,940,488);tile(s,664,500,550,66,'ld-linux + libc.so','',NEXT_BG);s.text(52,493,550,70,'qemu-riscv64 build/hello',23,'mono',wrap=False);s.banner('Для динамической сборки QEMU получает sysroot через -L.');s.save()
s=Slide('52-dataptr','C и asm: общий объект данных','dataptr содержит адрес data1, а не элементы массива.',X)
heading(s,52,190,550,'Объект-указатель (8 байт)');chip(s,52,252,550,'dataptr = 0x20000',RA_BG,25);s.arrow(615,273,685,273);heading(s,700,190,528,'Массив data1 (4 × int)')
for i,(a,v) in enumerate([('0x20000','100'),('0x20004','200'),('0x20008','300'),('0x2000C','400')]):memrow(s,700,240+i*67,528,a,v,NEXT_BG if i==1 else PC_BG)
codeblock(s,52,365,550,['.dword data1','R_RISCV_64']);s.text(52,492,550,78,'Линкер подставляет адрес массива.',24);s.banner('dataptr[1] читает 4 байта по адресу 0x20004 → 200.');s.save()
s=Slide('53-bss','Чем .bss отличается от .data?','Оба объекта требуют 1 МиБ памяти; размер файла различается.',X)
for x,head,c in [(52,'.data · PROGBITS',PC_BG),(664,'.bss · NOBITS',NEXT_BG)]:
    heading(s,x,190,550,head);tile(s,x,242,550,104,'ELF','1 МиБ нулевых байтов' if x==52 else 'Только описание размера',c if x==52 else NEUTRAL);s.arrow(x+275,356,x+275,408);tile(s,x,420,550,125,'Память','1 МиБ нулевых байтов',c)
s.banner('Для .bss загрузчик создаёт нулевую область, байты не хранятся в ELF.');s.save()
s=Slide('54-mixed','48 байт: объекты разного размера','Слоты сохранений и long long по 8 байт, int по 4 байта.',X)
heading(s,52,190,560,'Распределение 48 байт');
for i,(a,v,c,h) in enumerate([('+40','saved ra',RA_BG,54),('+32','saved fp',RA_BG,54),('+24','saved s1',RA_BG,54),('+16','v1 = 100',PC_BG,54),('+12','i1 = 1',NEXT_BG,30),('+8','i2 = 2',NEXT_BG,30),('+4','i3 = 3',NEXT_BG,30),('+0','padding',NEUTRAL,30)]):
    y=240+sum([54,54,54,54,30,30,30,30][:i]);s.rect(52,y,570,h-2,c,LINE,4);s.text(64,y+2,112,h-2,a,19,'mono',wrap=False);s.text(190,y+2,420,h-2,v,19,'mono',wrap=False)
heading(s,708,190,520,'Размеры операций');chip(s,708,242,520,'ld / sd : 8 байт',PC_BG);chip(s,708,306,520,'lw / sw : 4 байта',NEXT_BG);s.text(708,391,520,120,'24 + 8 + 12 = 44 байта. Округляем до 48 ради выравнивания sp по 16.',27);s.banner('При sp на входе 0x1000 новый sp = 0x0FD0.');s.save()
s=Slide('55-fp-chain','Цепочка frame pointer','Связь кадров, если функции используют стандартный frame record.',X)
heading(s,52,190,550,'Внутренний кадр');heading(s,700,190,528,'Предыдущий кадр')
for x,fp,vals in [(52,'fp = 0x0FE0',[('0x0FD8','saved ra'),('0x0FD0','saved fp = 0x1000')]),(700,'fp = 0x1000',[('0x0FF8','saved ra'),('0x0FF0','saved fp = …')])]:
    chip(s,x,240,528,fp,PC_BG);memrow(s,x,330,528,*vals[0],RA_BG);memrow(s,x,399,528,*vals[1],RA_BG)
route(s,[(586,424),(638,424),(638,261),(686,261)]);s.text(52,510,1176,67,'По -16(fp) читаем предыдущее fp; по -8(fp) — сохранённый ra.',26,'mono',wrap=False);s.banner('GDB также может раскручивать стек по DWARF CFI без цепочки fp.');s.save()

# Detailed pointer and byte-level diagrams, matching the ELF zoom-in style.
s=Slide('06a-leaf-memory-map','leaf_main.c + leaf.S в памяти','Статическая сборка: _start, main, add_two и нужный код libc в одном ELF.',B)
heading(s,52,190,530,'Что попадает в ELF?');heading(s,720,190,508,'Виртуальная память')
for i,(a,b,c) in enumerate([('main + add_two','.text',CODE_BG),('строка "%ld\\n"','.rodata',RA_BG),('CRT + libc','.text / данные',PC_BG)]):
    yy=240+i*100;chip(s,52,yy,300,a,c,19);s.arrow(365,yy+21,407,yy+21);chip(s,420,yy,220,b,c,20)
for i,(a,b,c) in enumerate([('stack · RW','кадр main',RA_BG),('heap / mmap','среда libc',NEUTRAL),('.data / .bss','данные CRT / libc',PC_BG),('.rodata','"%ld\\n"',RA_BG),('.text · RX','_start, main, add_two, printf',CODE_BG)]):
    yy=240+i*67;s.rect(720,yy,508,61,c,LINE,6);s.text(733,yy+5,481,26,a,19,'bold');s.text(733,yy+31,481,28,b,19,'mono',wrap=False)
s.text(52,553,610,44,'После add_two: a0 = 42 (регистр).',22,'bold',TEAL);s.banner('add_two не выделяет кадр; стек создаётся отдельно от ELF.');s.save()

s=Slide('22a-count-memory','Задача 1: код, данные и стек','Условные адреса статического ELF (без сжатия инструкций) и кадра.',D)
heading(s,52,190,625,'.text · RX');
for i,(a,b) in enumerate([('0x10000','_start: ...'),('0x11000','main: ...'),('0x12000','count_digits: addi sp, sp, -32'),('0x12004','sd ra, 24(sp)'),('0x18000','fgetc: ...'),('0x19000','fprintf: ...')]):
    yy=237+i*55;s.rect(52,yy,629,50,CODE_BG,LINE,5);s.text(64,yy+10,112,30,a,18,'mono',MUTED,wrap=False);s.text(181,yy+10,490,30,b,20,'mono',wrap=False)
heading(s,736,190,492,'.rodata · R');s.text(736,233,492,30,'0x20000  .Lformat',20,'mono',MUTED);bytecells(s,736,272,['25','6C','6C','75','0A','00'],RA_BG,81,49)
heading(s,736,348,492,'Стек · RW');
for i,(a,b) in enumerate([('0x0FF8','saved ra'),('0x0FF0','saved s1'),('0x0FE8','saved s2'),('0x0FE0','saved s3')]):
    yy=389+i*44;s.rect(736,yy,492,40,RA_BG,LINE,4);s.text(746,yy+6,117,28,a,17,'mono',MUTED,wrap=False);s.text(875,yy+6,341,28,b,19,'mono',wrap=False)
s.banner('pc указывает в код, sp — на нижнюю ячейку текущего кадра.');s.save()

s=Slide('33-work-addresses','work: передаём адреса в scanf','Текущий sp = 0x0FE0. Ни a, ни b пока не инициализированы.',E)
heading(s,52,190,610,'Подготовка аргументов');heading(s,766,190,462,'Память стека')
for i,(addr,v,c) in enumerate([('0x0FF8','saved ra',RA_BG),('0x0FF0','saved s0',RA_BG),('0x0FE8','b = ?',NEUTRAL),('0x0FE0','a = ?',NEUTRAL)]):memrow(s,766,241+i*80,462,addr,v,c)
chip(s,52,241,614,'la a0, .Linput  # &format',CODE_BG,21)
chip(s,52,401,345,'addi a2, sp, 8',CODE_BG,22);chip(s,450,401,236,'0x0FE8',PC_BG,22);s.arrow(405,422,440,422);s.arrow(697,422,755,422)
chip(s,52,481,345,'addi a1, sp, 0',CODE_BG,22);chip(s,450,481,236,'0x0FE0',PC_BG,22);s.arrow(405,502,440,502);s.arrow(697,502,755,502)
s.text(52,312,610,66,'a1 и a2 — адреса, а не значения переменных.',24,'bold',BLUE);s.banner('scanf("%lld %lld", &a, &b). Ни одной загрузки ld для &a и &b.');s.save()

s=Slide('34-work-scanf','work: что изменила scanf?','Ввод: 19 −6. После возврата из libc в a0 находится число присваиваний: 2.',E)
for x,head,vals in [(52,'До вызова',[('0x0FF8','saved ra',RA_BG),('0x0FF0','saved s0',RA_BG),('0x0FE8','b = ?',NEUTRAL),('0x0FE0','a = ?',NEUTRAL)]),(684,'После вызова',[('0x0FF8','saved ra',RA_BG),('0x0FF0','saved s0',RA_BG),('0x0FE8','b = −6',NEXT_BG),('0x0FE0','a = 19',NEXT_BG)])]:
    heading(s,x,190,544,head)
    for i,(a,b,c) in enumerate(vals):memrow(s,x,240+i*77,544,a,b,c)
for i in range(4):s.arrow(606,265+i*77,673,265+i*77)
chip(s,52,555,544,'call scanf',CODE_BG,22);chip(s,684,555,544,'a0 = 2   sp = 0x0FE0',NEXT_BG,22)
# chips end at 597, banner starts at 605
s.banner('Записаны именно две локальные переменные; сохранения не изменились.');s.save()

s=Slide('35-work-sub','work: загрузить значения, вычислить','Проверка a0 == 2 уже выполнена; теперь нужны значения, а не адреса.',E)
heading(s,52,190,485,'Стек после scanf');heading(s,739,190,489,'Регистры')
for i,(addr,val,cmd,reg) in enumerate([('0x0FE8','b = −6','ld t1, 8(sp)','t1 = −6'),('0x0FE0','a = 19','ld t0, 0(sp)','t0 = 19')]):
    yy=245+i*100;memrow(s,52,yy,375,addr,val,PC_BG);s.arrow(439,yy+25,483,yy+25);chip(s,496,yy+4,226,cmd,CODE_BG,20);s.arrow(730,yy+25,767,yy+25);chip(s,780,yy+4,448,reg,NEXT_BG,22)
route(s,[(1230,270),(1249,270),(1249,430),(1150,430),(1150,449)]);route(s,[(1004,392),(1004,445)]);tile(s,773,455,455,79,'sub a1, t0, t1','',CODE_BG);chip(s,52,474,680,'a1 = 19 − (−6) = 25',NEXT_BG,25);s.arrow(768,495,740,495)
s.banner('la a0, .Loutput; call printf — передаём число 25, не &a или &b.');s.save()

manifest = list({x[0]:x for x in manifest}.values())
(OUT/'manifest.txt').write_text('\n'.join(f'{a}.svg\t{b}\t{c}' for a,b,c in sorted(manifest))+'\n',encoding='utf-8')
print(f'Generated {len(manifest)} SVG slides; all text bounds checked.')
