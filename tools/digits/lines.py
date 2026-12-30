#!/usr/bin/env python3
"""Draws short lines, 32 points high, and writes down what stands in them from left to right.

    python3 tools/digits/lines.py OUT.npz SET COUNT SEED FONTS WORDS

SET is `train`, `val` or `test`: `fonts.txt` says which typeface is in which. FONTS is a folder with the files
named there, WORDS a text with one Arabic word a line. Needs Pillow with Raqm, numpy and fontTools.
"""
import os
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT, SET, N, SEED, FOLDER, WORDS = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
R = random.Random(SEED * 7919 + {"train": 1, "val": 2, "test": 3}[SET])
G = np.random.default_rng(R.randrange(1 << 40))


def typefaces():
    """Two lists of [file, Arabic signs that it has, has Western digits, has a weight to choose]."""
    from fontTools.ttLib import TTFont
    where = {p.name: str(p) for p in pathlib.Path(FOLDER).rglob("*.[to]tf")}
    arabic, western = [], []
    for line in (pathlib.Path(__file__).parent / "fonts.txt").read_text("utf8").splitlines():
        if line.startswith("#"):
            continue
        which, name, use = line.split("\t")
        if which != SET or name not in where:
            continue
        signs = "".join(c for c in "٫٬٪،" if ord(c) in TTFont(where[name], lazy=True).getBestCmap())
        if "arabic" in use:
            arabic.append([where[name], signs, "western" in use, "[" in name])
        else:
            western.append([where[name], "٫٬", True, "[" in name])
    return arabic, western


FONTS, LATIN = typefaces()
DEJAVU = next(str(p) for d in (FOLDER, "/usr/share/fonts") for p in pathlib.Path(d).rglob("DejaVuSans.ttf"))
AR=[w for w in open(WORDS,encoding="utf8").read().split("\n") if w and all("\u0621"<=c<="\u064a" for c in w)]
EN=[w for w in "the and for total price invoice date Visa Dubai number item paid cash tax VAT net USD AED TRN Tel Fax Ltd Co. PO Box street code qty kg ml No. www Email name bank card order ref amount due balance thank you please room floor PARK Hotel Cafe market gold line time page".split()]
SHORT=["هـ","م","ص","د.إ","ر.س","ج.م","د.ك","ريال","درهم","دينار","جنيه","و","في","من","رقم","عدد","سنة","عام","يوم","ساعة","كجم","مل","هاتف","ت:","ص.ب","التاريخ:","المجموع","الإجمالي","ضريبة","قطعة"]
#        0 is the blank
TOK={**{c:i+1 for i,c in enumerate("٠١٢٣٤٥٦٧٨٩")},".":11,",":12,":":13,"/":14,"-":15,"%":16,"(":17,")":18,"+":19," ":20,"X":21,**{c:i+22 for i,c in enumerate("0123456789")}}
# prices and years are full of zeros, and phone numbers of the same digit twice
def D(n):
    a="0123456789" if R.random()<.6 else "00000000112345678955"; return "".join(R.choice(a) for _ in range(n))
def whole(n):
    k=R.random()
    if k<.12: return str(R.randrange(1,10))+"0"*(n-1)
    if k<.22 and n==4: return str(R.randrange(1995,2036))
    if k<.35: return str(R.randrange(1,10))+D(n-1)
    return str(R.randrange(1,10**n))
def number():
    k=R.random()
    if k<.30: return whole(R.choice([1,2,2,3,3,4,5]))+R.choice([".",".",",","٫","٫"])+D(R.choice([2,2,2,2,1,3])) if R.random()<.8 else whole(R.choice([1,2,3,4]))+R.choice([".",",","٫"])+R.choice(["00","00","50","000"])
    if k<.38:
        a=whole(3); 
        for _ in range(R.choice([1,1,2])): a+=R.choice([",",",","٬","."])+D(3)
        return a+(R.choice([".","٫"])+D(2) if R.random()<.5 else "")
    if k<.52: return whole(1)
    if k<.70: return whole(R.choice([2,2,3,4,4]))
    if k<.75: return D(R.choice([5,6,7,8,10,12,15]))
    if k<.85:
        d,m,y=str(R.randrange(1,32)),str(R.randrange(1,13)),R.choice([str(R.randrange(1950,2036)),str(R.randrange(1380,1460)),D(2)])
        if R.random()<.5: d,m=d.zfill(2),m.zfill(2)
        s=R.choice(["/","/","/","-","."]); return s.join([d,m,y] if R.random()<.6 else [y,m,d])
    if k<.91: return f"{R.randrange(0,24):{R.choice(['','02'])}}:{R.randrange(60):02}"+(":"+D(2) if R.random()<.1 else "")
    if k<.95: return R.choice(["٪","%"])+whole(2) if R.random()<.6 else whole(2)+R.choice(["٪","%"])
    if k<.97: return "+"+D(R.choice([9,11,12]))
    return D(R.choice([2,3,4]))+"-"+D(R.choice([3,6,7]))
T=str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")
def tokens(s): return [32 if c=="٫" else TOK[{"٬":",","،":",","٪":"%"}.get(c,c)] for c in s]
cache={}; cmaps={}
def has(f,c):
    if f not in cmaps:
        from fontTools.ttLib import TTFont
        cmaps[f]=set(TTFont(f,lazy=True).getBestCmap())
    return ord(c) in cmaps[f]
def font(e,size,w):
    k=(e[0],size,w)
    if k not in cache:
        if len(cache)>1500: cache.clear()
        f=ImageFont.truetype(e[0],size,layout_engine=ImageFont.Layout.RAQM)
        if e[3] and w is not None:
            try: f.set_variation_by_axes([ (a["minimum"]+(a["maximum"]-a["minimum"])*w if a["name"] in (b"Weight","Weight") else a["default"]) for a in f.get_variation_axes()])
            except Exception: pass
        cache[k]=f
    return cache[k]
def line():
    e=R.choice(FONTS); size=R.choice([11,12,13,14,15,16,17,18,20,22,24,27,30,34,40,46,54]); w=R.choice([None,0,.3,.5,.75,1]); f=font(e,size,w)
    latin=e if e[2] and R.random()<.45 else R.choice(LATIN); fl=font(latin,size,w)
    alone=R.random()<.42; words=[]; west=R.random()<.42; N=lambda: ("l" if (R.random()<.08) != west else "n",number())
    if alone: words=[N()] if R.random()<.8 else [N(),N()]
    else:
        for _ in range(R.choice([1,2,2,3,3,4])):
            k=R.random()
            words.append(N() if k<.48 else ("a",R.choice(AR)) if k<.80 else ("a",R.choice(SHORT)) if k<.90 else ("e",R.choice(EN)))
    # room to the left and right of a number: a full stop, a comma, brackets
    parts=[]; lab=[]
    for i,(k,t) in enumerate(words):
        if i: lab.append(TOK[" "])
        if k=="n":
            t=t.translate(T); t="".join((c if c in e[1] or c not in "٫٬٪" else {"٫":",","٬":",","٪":"%"}[c]) for c in t)
            if R.random()<.06: t="("+t+")"
            if R.random()<.07 and not alone: t=R.choice([".",":","،" if "،" in e[1] else ","])+t
            parts.append((t,f,"ltr")); lab+=tokens(t)
        elif k=="l":
            t=t.replace("٫",".").replace("٬",",").replace("٪","%")
            if t[0]=="%": t=t[1:]+"%"
            if R.random()<.06: t="("+t+")"
            parts.append((t,fl,"ltr")); lab+=tokens(t)
        elif k=="e": parts.append((t,fl,"ltr")); lab.append(TOK["X"])
        else:
            if not all(has(e[0],c) for c in t): t=R.choice(["من","رقم","درهم"])
            parts.append((t,f,"rtl")); lab.append(TOK["X"])
    # most often the blank of the typeface itself, which is narrow
    k=R.random(); space=f.getlength(" ")*R.uniform(.8,1.25) if k<.6 else size*R.uniform(.18,.7) if k<.88 else size*R.uniform(.7,2.5)
    track=size*R.uniform(0,.12) if R.random()<.12 else 0
    mono=R.uniform(1.0,1.35) if R.random()<.24 else 0  # a receipt printer gives every sign the same room
    if mono: space=size*R.uniform(.55,1.6)
    pad=size; X=pad; boxes=[]; W=int(sum(p[1].getlength(p[0],direction=p[2])+len(p[0])*(track+(size*.8 if mono else 0))+space*1.0 for p in parts)+3*pad); H=int(size*3.6)
    im=Image.new("L",(max(W,8),H),0); d=ImageDraw.Draw(im); base=int(size*2)
    small=R.random()<.12  # the time in a chat stands smaller next to the words
    for i,(t,ff,dr) in enumerate(parts):
        if i: X+=space
        if small and dr=="ltr" and len(parts)>1: ff=font(e if any(c in "٠١٢٣٤٥٦٧٨٩" for c in t) else latin,max(8,int(size*.7)),w)
        me=e if dr=="rtl" or any(c in "٠١٢٣٤٥٦٧٨٩" for c in t) else latin
        if mono and dr=="ltr" and any(c.isdigit() for c in t):
            ds="٠١٢٣٤٥٦٧٨٩" if any(c in "٠١٢٣٤٥٦٧٨٩" for c in t) else "0123456789"; cw=mono*max(ff.getlength(c,direction="ltr") for c in ds)
            for c in t: q=ff if has(me[0],c) else font([DEJAVU,"",True,False],ff.size,w); d.text((X+(cw-q.getlength(c,direction="ltr"))/2,base),c,font=q,fill=255,anchor="ls",direction="ltr"); X+=cw
            continue
        gone=[c for c in t if dr=="ltr" and not has(me[0],c)]
        if gone:
            other=font(latin if all(has(latin[0],c) for c in gone) else [DEJAVU,"",True,False],ff.size,w)
            for c in t: q=other if c in gone else ff; d.text((X,base),c,font=q,fill=255,anchor="ls",direction="ltr"); X+=q.getlength(c,direction="ltr")+track
        elif track and dr=="ltr":
            for c in t: d.text((X,base),c,font=ff,fill=255,anchor="ls",direction="ltr"); X+=ff.getlength(c,direction="ltr")+track
        else: d.text((X,base),t,font=ff,fill=255,anchor="ls",direction=dr); X+=ff.getlength(t,direction=dr)
    if R.random()<.15: im=im.transform(im.size,Image.AFFINE,(1,R.uniform(-.22,.22),0,0,1,0),Image.BICUBIC)
    if R.random()<.35: im=im.rotate(R.uniform(-1.6,1.6),Image.BICUBIC,True)
    if R.random()<.35: im=im.resize((max(8,int(im.width*R.uniform(.8,1.25))),im.height),Image.BICUBIC)
    b=im.point(lambda v:255 if v>90 else 0).getbbox()
    if not b: return None
    h=b[3]-b[1]; top=R.uniform(-.02,.32) if R.random()<.8 else R.uniform(.3,.8); low=R.uniform(-.02,.36) if R.random()<.8 else R.uniform(.3,.8)
    a=np.asarray(im).astype(np.float32)/255
    y0,y1=int(b[1]-h*top)-1,int(b[3]+h*low)+1; m=max(1,int(h*R.uniform(.02,.3))); x0,x1=b[0]-m,b[2]+m
    P=np.zeros((y1-y0,x1-x0),np.float32); sy,sx=max(0,y0),max(0,x0); ey,ex=min(a.shape[0],y1),min(a.shape[1],x1); P[sy-y0:ey-y0,sx-x0:ex-x0]=a[sy:ey,sx:ex]
    # what paper, printer and camera do
    k=R.random()
    if k<.62:
        im=Image.fromarray((P*255).astype(np.uint8))
        if R.random()<.12 and h>17: im=im.filter(ImageFilter.MaxFilter(3))
        elif R.random()<.10 and h>22: im=im.filter(ImageFilter.MinFilter(3))
        s=R.uniform(0,.055)*h if R.random()<.6 else R.uniform(0,.03)*h
        im=im.filter(ImageFilter.GaussianBlur(min(s,2.6))); P=np.asarray(im).astype(np.float32)/255
        if R.random()<.35: # fading and streaks
            P=P*np.clip(1-np.abs(G.normal(0,R.uniform(0,.35),(1,P.shape[1]))),.25,1)
        if R.random()<.7: P=P+G.normal(0,R.uniform(.01,.11),P.shape)
        if R.random()<.3: # specks
            for _ in range(R.randrange(1,6)): y,x=R.randrange(P.shape[0]),R.randrange(P.shape[1]); P[y:y+R.choice([1,1,2]),x:x+R.choice([1,1,2])]=R.uniform(.3,1)
        if R.random()<.22: P=(P>R.uniform(.3,.6)).astype(np.float32)
    if R.random()<.10: # remains of a rule or of the next line
        y=R.choice([0,P.shape[0]-1]); x=R.randrange(P.shape[1]); P[y,x:x+R.randrange(2,40)]=R.uniform(.3,1)
    P=np.clip(P,0,1)
    w32=max(6,round(P.shape[1]*32/P.shape[0]))
    if w32>280: return None
    im=Image.fromarray((P*255).astype(np.uint8)); im=im.resize((w32,32),Image.BOX if P.shape[0]>46 else Image.BILINEAR)
    a=np.asarray(im).astype(np.float32); hi=np.percentile(a,99.5); lo=np.median(a); a=np.clip((a-lo)/max(hi-lo,20),0,1)
    return (a*255).astype(np.uint8),lab
xs,ls=[],[]
while len(xs)<N:
    try: r=line()
    except OSError as ex: continue
    if r is None or 2*len(r[1])+2>r[0].shape[1]//2: continue
    xs.append(r[0]); ls.append(r[1])
w=np.array([x.shape[1] for x in xs]); np.savez(OUT,w=w,px=np.concatenate([x.T.reshape(-1) for x in xs]),n=np.array([len(l) for l in ls]),lab=np.concatenate([np.array(l,np.uint8) for l in ls]))
