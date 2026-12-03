import csv,re,sys
D={'u':'8','uf':'9','f':'6','df':'3','d':'2','db':'1','b':'4','ub':'7','n':'N'}
B={'1':'lp','2':'rp','3':'lk','4':'rk'}
def btn(s):
    ks=s.split('+')
    C={('1','2'):'ap',('3','4'):'ak',('1','3'):'al',('2','4'):'ar',('1','2','3','4'):'ap+ak'}
    if tuple(ks) in C: return C[tuple(ks)]
    return '+'.join(B.get(k,k) for k in ks)
def dirs(s):
    if s.lower() in D: return D[s.lower()]+('' if s.islower() else '(홀드)')
    return s
def step(tok):
    # tok like 'df+1+2', '4~3', 'F', 'qcf+1', 'P'
    if tok=='P': return '손(lp 또는 rp)'
    if '~' in tok and re.fullmatch(r'[\d+]+(~[\d+]+)+',tok): return '~'.join(btn(x) for x in tok.split('~'))
    m=re.fullmatch(r'(qcf|[udfbnUDFBN]{1,2})(?:\+(.*))?',tok)
    if m:
        d='236' if m.group(1)=='qcf' else dirs(m.group(1))
        rest=m.group(2)
        if rest is None: return d,True
        if '~' in rest: rest='~'.join(btn(x) if x[0].isdigit() else dirs(x) for x in rest.split('~'))
        else: rest=btn(rest)
        return d+rest
    if re.fullmatch(r'[\d+]+',tok): return btn(tok)
    return tok
def conv(i):
    pre=''
    for p,k in [('H.','[히트] '),('BT.','뒤자세 '),('SZN.','SZN '),('FC.','완전 앉은 상태 ')]:
        if i.startswith(p): pre+=k; i=i[len(p):]
    if i.startswith('ws'): pre+='기상 '; i=i[2:]
    out=[]; buf=''
    toks=i.split(',')
    for n,t in enumerate(toks):
        t=t.replace('H.','[히트] ') if t.startswith('H.') else t
        h=''
        if t.startswith('[히트] '): h='[히트] '; t=t[5:]
        r=step(t)
        if isinstance(r,tuple):  # direction only -> merge into next
            d=r[0]
            if buf and d.endswith('(홀드)') and buf[-1]==d[0]: d=d[0]
            buf+=d; continue
        if buf:
            if r[1:5]=='(홀드)' and buf[-1]==r[0]: r=r[0]+r[5:]  # dash: f,F -> 66
            r=buf+r; buf=''
        out.append(h+r)
    if buf: out.append(buf)
    return pre+' '.join(out)
if __name__=='__main__':
    for x in sys.argv[1:]: print(x,'->',conv(x))
