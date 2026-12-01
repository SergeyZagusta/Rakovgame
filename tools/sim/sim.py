import random, collections, math, statistics as st

RAW=[(0,2,'end'),(1,1,'swamp',1),(1,3,'road'),(2,0,'field'),(2,2,'forest'),(2,4,'road'),(3,1,'road'),(3,3,'road'),
 (4,0,'field'),(4,2,'forest'),(4,4,'forest'),(5,1,'river'),(5,3,'swamp',2),(6,0,'river'),(6,2,'field'),(6,4,'field'),
 (7,1,'river'),(7,3,'river'),(8,0,'forest'),(8,2,'swamp',3),(8,4,'river'),(9,1,'forest'),(9,3,'field'),(10,2,'start')]
HEX=[dict(r=x[0],c=x[1],t=x[2],n=x[3] if len(x)>3 else None) for x in RAW]
N=len(HEX); START=N-1; END=0
ADJ=[[j for j in range(N) if j!=i and ((abs(HEX[i]['r']-HEX[j]['r'])==1 and abs(HEX[i]['c']-HEX[j]['c'])==1) or (HEX[i]['r']==HEX[j]['r'] and abs(HEX[i]['c']-HEX[j]['c'])==2))] for i in range(N)]
# distance to END
DIST=[None]*N; DIST[END]=0; q=[END]
while q:
    i=q.pop(0)
    for j in ADJ[i]:
        if DIST[j] is None: DIST[j]=DIST[i]+1; q.append(j)
SWAMP={HEX[i]['n']:i for i in range(N) if HEX[i]['t']=='swamp'}
d6=lambda R: R.randint(1,6)

# event table: returns dict(name,bad,again,choices=[effects],shop,portal)
def EV(t,r):
    if t=='field': return dict(n='Разъезд',bad=1,ch=[{'hp':-3},{'tr':-1}]) if r<=3 else dict(n='Воз',ch=[{'tr':1}])
    if t=='forest':
        if r<=2: return dict(n='Волки',bad=1,ch=[{'hp':-2}])
        if r<=4: return dict(n='Хлопцы',bad=1,again=1,ch=[{'gold':-1}])
        return dict(n='Лесник',ch=[{'hp':1},{'gold':'d6'}])
    if t=='river':
        if r==1: return dict(n='Брод',bad=1,ch=[{'gem':-1}])
        if r==2: return dict(n='Тюк',bad=1,ch=[{'tr':-1}])
        if r==3: return dict(n='Перевозчик',bad=1,again=1,ch=[{'gold':-1}])
        if r==4: return dict(n='Ледяная вода',bad=1,again=1,ch=[{'hp':-1}])
        return dict(n='Рыбаки',ch=[{'hp':2},{'gold':2}])
    if t=='road':
        if r<=2: return dict(n='Налётчики',bad=1,ch=[{'hp':-2},{'tr':-1}])
        if r<=4: return dict(n='Объездчик',bad=1,ch=[{'gold':'-d6'}])
        return dict(n='Корчма',shop=1)
    if t=='swamp':
        if r==1: return dict(n='Застава',bad=1,ch=[{'hp':'-d6'},{'gem':-1}])
        if r==2: return dict(n='Трясина',bad=1,ch=[{'hp':-3},{'tr':-1}])
        if r==3: return dict(n='Провал',bad=1,again=1,ch=[{'hp':-2}])
        if r==4: return dict(n='Схрон',ch=[{'tr':1}])
        if r==5: return dict(n='Клад',ch=[{'gem':1}])
        return dict(n='Гать',portal=1)

VAL={'gem':10,'tr':5,'gold':1}

class Game:
    def __init__(s,bot,R,deck=None):
        s.R=R; s.bot=bot; s.deck_mode=deck
        s.hp=10; s.gem=d6(R); s.tr=d6(R); s.gold=d6(R)*5; s.guide=0
        s.start_score=s.score()
        s.pos=START; s.turn=0; s.path=[START]; s.dead=False
        s.choices=0; s.killer=None; s.branch=0; s.events=collections.Counter(); s.cards=collections.Counter()
        s.fullmoon=False; s.rumor=False; s.boat=False; s.freeskip=0
        s.deck=[]; s.refill()
    def refill(s):
        s.deck=list(range(1,25 if s.deck_mode=='every' else 13)); s.R.shuffle(s.deck)
    def score(s): return s.gem*10+s.tr*5+s.gold
    def apply(s,f,extra_hp=0):
        for k,v in f.items():
            if isinstance(v,str):
                r=d6(s.R); v=-r if v[0]=='-' else r
            if k=='hp': v-=extra_hp if v<0 else 0
            cur=getattr(s,k); nv=max(0,cur+v)
            if k=='hp': nv=min(10,nv)
            setattr(s,k,nv)
    def can(s,f):
        for k,v in f.items():
            if k in ('gem','tr') and isinstance(v,int) and v<0 and getattr(s,k)<1: return False
        return True
    def play(s,maxturns=200):
        while s.turn<maxturns:
            fw=[j for j in ADJ[s.pos] if DIST[j]<DIST[s.pos]]
            if len(set(HEX[j]['t'] for j in fw))>1: s.branch+=1
            nxt=s.bot.move(s)
            s.pos=nxt; s.path.append(nxt); s.turn+=1
            t=HEX[nxt]['t']
            if t=='end': return
            if t in ('forest','swamp'): s.fullmoon=False
            if t=='start': continue
            skip=False; forced=None
            if s.deck_mode and s.card_trigger():
                if not s.deck: s.refill()
                c=s.deck.pop(); s.cards[c]+=1
                res=s.do_card(c)
                if s.hp<=0: s.dead=True; s.killer='карта %d'%c; return
                if res=='skip': skip=True
                elif res=='rain': forced=4
                elif res=='moved': continue
            if skip: continue
            if t=='river' and s.boat: s.boat=False; continue
            s.resolve(t,forced)
            if s.dead: return
        s.dead=True  # timeout counts as loss
    def card_trigger(s):
        m=s.deck_mode; R=s.R
        if m=='d6': return d6(R)==6
        if m=='every': return True   # deck of 12 + 12 blanks handled in do_card
        if m=='border': return HEX[s.pos]['r'] in (4,5)
        if m=='third': return s.turn%3==0
        return False
    def do_card(s,c):
        b=s.bot; R=s.R
        if s.deck_mode=='every' and c>12: return None
        if c==1: return 'skip'
        if c==2: s.fullmoon=True; return None
        if c==3: return 'rain' if HEX[s.pos]['t']=='river' else None
        if c==4:
            if s.gold>=3 and b.take_guard(s): s.gold-=3; s.freeskip+=1; s.choices+=1
            return None
        if c==5:
            s.choices+=1
            if b.take_sexot(s):
                tgt=[j for j in range(N) if DIST[j]==max(0,DIST[s.pos]-2) and HEX[j]['r']<HEX[s.pos]['r']]
                # reachable within 2 steps
                two=set(k for j in ADJ[s.pos] for k in ADJ[j])
                tgt=[j for j in tgt if j in two] or tgt
                s.pos=R.choice(tgt); s.path.append(s.pos)
                if d6(R)<=3: s.apply({'hp':-3})
                return 'moved' if HEX[s.pos]['t']!='end' else 'moved'
            return None
        if c==6:
            s.choices+=1
            if b.take_companion(s): s.gem+=1; s.apply({'hp':-2})
            return None
        if c==7:
            if s.hp<10 and (s.gold>=2 or s.tr>=1):
                s.choices+=1
                if b.take_lodging(s):
                    if s.gold>=2: s.gold-=2
                    else: s.tr-=1
                    s.apply({'hp':2})
            return None
        if c==8: s.rumor=True; return None
        if c==9: s.apply({'gold':'d6'}); return None
        if c==10:
            if s.gold>=2: s.gold-=2
            elif s.tr>=1: s.tr-=1
            return None
        if c==11: s.boat=True; return None
        if c==12:
            s.choices+=1
            if b.step_back(s):
                prev=s.path[-2]; s.pos=prev; s.path.append(prev); return 'moved'
            s.apply({'gold':'-d6'}); return None
    def resolve(s,t,forced=None):
        r=forced or d6(s.R)
        ev=EV(t,r); s.events[(t,ev['n'])]+=1
        if ev.get('shop'):
            s.bot.shop(s); return
        if ev.get('portal'):
            s.pos=SWAMP[(d6(s.R)+1)//2]; s.path.append(s.pos); return
        if ev.get('bad') and (s.guide>0 or s.freeskip>0) and s.bot.use_guide(s,t,ev):
            if s.freeskip>0: s.freeskip-=1
            else: s.guide-=1
            return
        opts=[c for c in ev['ch'] if s.can(c)] if len(ev['ch'])>1 else ev['ch']
        if len(opts)>1: s.choices+=1
        f=s.bot.choose(s,ev,opts) if len(opts)>1 else opts[0]
        extra=0
        if ev.get('bad') and s.fullmoon and t in ('field','road'): extra=1
        if s.rumor and ev['n'] in ('Объездчик','Застава'):
            f=dict(f); k=list(f)[0]
            if f[k]=='-d6': f[k]='-d6'; s.apply(f); s.apply({k:-1}); f={}
        if f: s.apply(f,extra)
        elif extra: s.apply({'hp':-extra})
        if s.hp<=0: s.dead=True; s.killer=ev['n']; return
        if ev.get('again'): s.resolve(t)

# ---------- bots
EXP_HP={}  # expected hp loss per terrain (approx, filled below)
class RandomWalk:
    name='Случайный'
    def move(s,g): return g.R.choice(ADJ[g.pos])
    def choose(s,g,ev,opts): return g.R.choice(opts)
    def shop(s,g):
        if g.gold>=5 and g.R.random()<.5: g.gold-=5; g.guide+=1
    def use_guide(s,g,t,ev): return g.R.random()<.5
    def take_guard(s,g): return g.R.random()<.5
    def take_sexot(s,g): return g.R.random()<.5
    def take_companion(s,g): return g.R.random()<.5
    def take_lodging(s,g): return g.R.random()<.5
    def step_back(s,g): return g.R.random()<.5

class Direct(RandomWalk):
    name='Напрямик'
    def move(s,g):
        best=min(DIST[j] for j in ADJ[g.pos]); return g.R.choice([j for j in ADJ[g.pos] if DIST[j]==best])
    def choose(s,g,ev,opts):
        # pay hp if it leaves >=4, else goods
        for o in opts:
            if 'hp' in o:
                loss=3.5 if isinstance(o['hp'],str) else -o['hp']
                if loss<0: return o if g.hp<=7 else [x for x in opts if x is not o][0]
                if g.hp-loss>=4: return o
        nonhp=[o for o in opts if 'hp' not in o]
        return nonhp[0] if nonhp else opts[0]
    def shop(s,g): pass
    def use_guide(s,g,t,ev): return True
    def take_guard(s,g): return False
    def take_sexot(s,g): return False
    def take_companion(s,g): return False
    def take_lodging(s,g): return g.hp<=6
    def step_back(s,g): return False

RISK={'field':1.5,'forest':1.0,'river':0.6,'road':0.8,'swamp':2.2,'start':0,'end':-99}
GAIN={'field':2.5,'forest':1.2,'river':-2.5,'road':-1.5,'swamp':2.5,'start':0,'end':0}
class Careful(Direct):
    name='Осторожный'
    def move(s,g):
        best=min(DIST[j] for j in ADJ[g.pos]); c=[j for j in ADJ[g.pos] if DIST[j]==best]
        w=lambda j: RISK[HEX[j]['t']]*(11-g.hp)/5 - 0.15*GAIN[HEX[j]['t']] + g.R.random()*0.05
        return min(c,key=w)
    def choose(s,g,ev,opts):
        for o in opts:
            if 'hp' in o:
                loss=3.5 if isinstance(o['hp'],str) else -o['hp']
                if loss<0: return o if g.hp<=8 else [x for x in opts if x is not o][0]
                need=2+DIST[g.pos]*0.6
                if g.hp-loss>=need: return o
        nonhp=[o for o in opts if 'hp' not in o]
        return nonhp[0] if nonhp else opts[0]
    def shop(s,g):
        while g.hp<9 and g.gold>=2: g.gold-=2; g.hp+=1
        if g.guide==0 and g.gold>=5: g.gold-=5; g.guide+=1
    def use_guide(s,g,t,ev): return ev['n'] in ('Застава','Трясина','Разъезд','Налётчики','Волки','Провал','Брод') or g.hp<=3
    def take_guard(s,g): return True
    def take_sexot(s,g): return g.hp>=7
    def take_companion(s,g): return g.hp>=8
    def take_lodging(s,g): return g.hp<=8
    def step_back(s,g): return g.hp<=4

class Greedy(Careful):
    name='Жадный'
    def move(s,g):
        best=min(DIST[j] for j in ADJ[g.pos]); c=[j for j in ADJ[g.pos] if DIST[j]==best]
        w=lambda j: -GAIN[HEX[j]['t']] + RISK[HEX[j]['t']]*(1 if g.hp<=4 else 0.2) + g.R.random()*0.05
        return min(c,key=w)
    def choose(s,g,ev,opts):
        for o in opts:
            if 'hp' in o:
                loss=3.5 if isinstance(o['hp'],str) else -o['hp']
                if loss<0: return o if g.hp<=4 else [x for x in opts if x is not o][0]
                if g.hp-loss>=1+DIST[g.pos]*0.3: return o
        nonhp=[o for o in opts if 'hp' not in o]
        return nonhp[0] if nonhp else opts[0]
    def shop(s,g):
        if g.hp<=5:
            while g.hp<7 and g.gold>=2: g.gold-=2; g.hp+=1
    def use_guide(s,g,t,ev): return ev['n'] in ('Застава','Трясина','Разъезд','Брод')
    def take_companion(s,g): return g.hp>=5
    def take_sexot(s,g): return g.hp>=5

BOTS=[RandomWalk(),Direct(),Careful(),Greedy()]

def run(bot,n,deck=None,seed=1):
    R=random.Random(seed); out=[]
    for _ in range(n):
        g=Game(bot,R,deck); g.play(); out.append(g)
    return out

def summary(gs):
    n=len(gs)
    dead=sum(g.dead for g in gs)
    fin=[g for g in gs if not g.dead]
    win=sum(g.score()>=50 for g in fin)
    sc=[0 if g.dead else g.score() for g in gs]
    return dict(n=n,win=win/n,dead=dead/n,poor=(len(fin)-win)/n,
                mean_score=st.mean([g.score() for g in fin]) if fin else 0,
                sd=st.pstdev([g.score() for g in fin]) if fin else 0,
                turns=st.mean([g.turn for g in gs]),
                choices=st.mean([g.choices for g in gs]),
                delta=st.mean([g.score()-g.start_score for g in fin]) if fin else 0,
                cards=st.mean([sum(g.cards.values()) for g in gs]))
