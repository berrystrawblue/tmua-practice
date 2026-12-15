#!/usr/bin/python3
"""Cut Tyler Mock Sets C, D, E (Series 1) out of the merged PDFs into stem + option images.
Run with /usr/bin/python3 (has PyMuPDF + Pillow). Output: ../img/<set><paper>/ and ../data/sets.js
The source PDFs are third-party: the output must stay private (see README)."""
import fitz, re, json, os, sys
from PIL import Image, ImageChops
import io

BASE = '/Users/mw/TUTORIO/Outside_Material/TMUA/Tyler_Tutoring/Inbox/Merged/'
QPDF = BASE + 'TMUA Mock Papers Questions.pdf'
SPDF = BASE + 'TMUA Mock Papers Solutions.pdf'
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DPI = 220
Q = fitz.open(QPDF); S = fitz.open(SPDF)

# 1-based page ranges in the merged PDFs
RANGES = {
 ('C',1):(35,42), ('C',2):(43,52),
 ('D',1):(53,60), ('D',2):(61,70),
 ('E',1):(72,91), ('E',2):(94,113),
}

def trim(img, pad=6):
    bg = Image.new(img.mode, img.size, (255,255,255))
    diff = ImageChops.difference(img, bg).convert('L').point(lambda v: 255 if v > 40 else 0)
    bb = diff.getbbox()
    if not bb: return None
    x0,y0,x1,y1 = bb
    return img.crop((max(0,x0-pad),max(0,y0-pad),min(img.width,x1+pad),min(img.height,y1+pad)))

def crop(page, rect, path):
    if rect.height < 2 or rect.width < 2: return False
    pix = page.get_pixmap(dpi=DPI, clip=rect)
    img = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
    t = trim(img)
    if t is None: return False
    t.save(path, optimize=True)
    return True

def rows_of(words):
    """words: list of (x0,y0,x1,y1,text). cluster into rows by y centre."""
    ws = sorted(words, key=lambda w:((w[1]+w[3])/2, w[0]))
    rows=[]
    for w in ws:
        c=(w[1]+w[3])/2
        if rows and abs(rows[-1]['c']-c) < 6:
            rows[-1]['w'].append(w)
        else:
            rows.append({'c':c,'w':[w]})
    for r in rows: r['w'].sort(key=lambda w:w[0])
    return rows

def find_options(words):
    """Return list of letter words in order A.. forming the option letters."""
    cands=[]
    for r in rows_of([w for w in words if w[4] in list('ABCDEFGH')]):
        cands += r['w']
    def consec(seq):
        out=[]
        for w in seq:
            if w[4]==chr(ord('A')+len(out)): out.append(w)
            elif out: break
        return out if len(out)>=4 and out[0][4]=='A' else None
    best=None
    for i,w in enumerate(cands):
        if w[4]!='A': continue
        vert=sorted([c for c in cands if abs(c[0]-w[0])<4 and c[1]>=w[1]-1], key=lambda c:c[1])
        ok=consec(vert)
        if not ok:
            row=sorted([c for c in cands if abs((c[1]+c[3])/2-(w[1]+w[3])/2)<6 and c[0]>=w[0]-1], key=lambda c:c[0])
            ok=consec(row)
        if not ok: ok=consec(cands[i:])
        if ok: best=ok
    return best

def cut_question(page, y_top, y_bot, x_left, x_right, outdir, qn, words, stem_top=None):
    ws=[w for w in words if y_top-1 <= (w[1]+w[3])/2 <= y_bot]
    letters=find_options([w for w in ws if w[0] > x_left-2])
    if not letters: return None
    # group letters into rows
    lrows=rows_of(letters)
    first_c=lrows[0]['c']
    row_top=[first_c-16]
    for a,b in zip(lrows,lrows[1:]): row_top.append((a['c']+b['c'])/2)
    row_bot=row_top[1:]+[y_bot]
    stem_bottom=row_top[0]
    # a stacked fraction may start slightly higher than first letter row: use words
    cand=[w for w in ws if (w[1]+w[3])/2 >= first_c-16 and w[0] > letters[0][2]]
    if cand: stem_bottom=min(stem_bottom, min(w[1] for w in cand)-2)
    n=f'q{qn:02d}'
    stem_ok=crop(page, fitz.Rect(x_left-4, stem_top if stem_top else y_top, x_right, stem_bottom), f'{outdir}/{n}_stem.png')
    opts=[]
    for r,t,b in zip(lrows,row_top,row_bot):
        for i,l in enumerate(r['w']):
            xr = r['w'][i+1][0]-3 if i+1<len(r['w']) else x_right
            ok=crop(page, fitz.Rect(l[2]+2, t if r is not lrows[0] else stem_bottom, xr, b), f"{outdir}/{n}_{l[4].lower()}.png")
            opts.append((l[4], ok, fitz.Rect(l[0]-2,l[1]-2,l[2]+2,l[3]+2)))
    return {'stem':stem_ok,'opts':opts,'n':len(opts)}

def circle_scores(pg_q, pg_s, rects):
    """ink added around each option letter on the solutions page"""
    sc=[]
    for L,ok,r in rects:
        rr=fitz.Rect(r.x0-5,r.y0-4,r.x1+5,r.y1+4)
        a=pg_q.get_pixmap(dpi=100,clip=rr); b=pg_s.get_pixmap(dpi=100,clip=rr)
        A=Image.open(io.BytesIO(a.tobytes('png'))).convert('L'); B=Image.open(io.BytesIO(b.tobytes('png'))).convert('L')
        dif=ImageChops.subtract(A,B)  # ink added in B
        sc.append(sum(1 for v in dif.getdata() if v>80))
    return sc

def answers_E(paper):
    """read 'Answer: X' from solutions PDF for set E"""
    ans={}
    cur=None; inpaper=False
    for p in list(S)[70:130]:
        t=p.get_text()
        m=re.search(r'Mock Set E Paper (\d) Solutions',t)
        if m: inpaper=(int(m.group(1))==paper)
        if not inpaper: continue
        qm=re.search(r'Question (\d+)',t)
        am=re.search(r'Answer:\s*([A-H])',t)
        if qm and am: ans[int(qm.group(1))]=am.group(1)
    return ans

def main():
    result={}
    only=sys.argv[1:] 
    for (st,pp),(a,b) in RANGES.items():
        key=f'{st}{pp}'
        if only and key not in only: continue
        outdir=f'{OUT}/img/{key}'; os.makedirs(outdir,exist_ok=True)
        qs={}; problems=[]
        if st=='E':
            ans=answers_E(pp)
            for pno in range(a,b+1):
                pg=Q[pno-1]; words=[w[:5] for w in pg.get_text('words')]
                m=[w for w in words if w[4]=='Question']
                if not m: continue
                qn=int([w for w in words if abs(w[1]-m[0][1])<2 and w[4].isdigit()][0][4])
                res=cut_question(pg, m[0][3]+6, 735, 66, 545, outdir, qn, words)
                if not res: problems.append((qn,'no options')); continue
                qs[qn]={'opts':[o[0] for o in res['opts']],'ans':ans.get(qn),'page':pno}
        else:
            for pno in range(a,b+1):
                pg=Q[pno-1]; raw=pg.get_text('words')
                words=[w[:5] for w in raw]
                marks=[w for w in raw if re.fullmatch(r'\d{1,2}\.',w[4]) and w[0]<60 and w[7]==0]
                marks.sort(key=lambda w:w[1])
                for i,mk in enumerate(marks):
                    qn=int(mk[4][:-1])
                    y_bot=(marks[i+1][1]-3) if i+1<len(marks) else 785
                    res=cut_question(pg, mk[1]-2, y_bot, mk[0]-2, 560, outdir, qn, words, stem_top=mk[3]+1)
                    if not res: problems.append((qn,f'no options p{pno}')); continue
                    sc=circle_scores(pg,S[pno-1],res['opts'])
                    best=max(range(len(sc)),key=lambda i:sc[i])
                    srt=sorted(sc,reverse=True)
                    qs[qn]={'opts':[o[0] for o in res['opts']],'ans':res['opts'][best][0],'conf':[srt[0],srt[1]],'page':pno}
        miss=[n for n in range(1,21) if n not in qs]
        result[key]={'questions':qs,'missing':miss,'problems':problems}
        print(key,'found',len(qs),'missing',miss,'problems',problems)
    rp=f'{OUT}/tools/extract_report.json'
    old=json.load(open(rp)) if os.path.exists(rp) else {}
    old.update(result)
    json.dump(old,open(rp,'w'),indent=1)
    write_sets(json.load(open(rp)))

def write_sets(rep):
    os.makedirs(f'{OUT}/data',exist_ok=True)
    sets={}
    for key,v in sorted(rep.items()):
        qs=[]
        for n in range(1,21):
            q=v['questions'][str(n)]
            d=f'img/{key}/q{n:02d}'
            def info(path):
                im=Image.open(f'{OUT}/{path}'); return {'src':path,'w':im.width,'h':im.height}
            qs.append({'n':n,'stem':info(d+'_stem.png'),'opts':[dict(info(f'{d}_{L.lower()}.png'),l=L) for L in q['opts']],'ans':q['ans']})
        sets[key]={'set':key[0],'paper':int(key[1]),'dpi':DPI,'questions':qs}
    open(f'{OUT}/data/sets.js','w').write('window.TMUA_SETS='+json.dumps(sets)+';\n')
main()
