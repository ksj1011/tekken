"""rounds.json -> stats printed as markdown fragments (PINYA = P, opponent = O)."""
import json, collections, statistics as st
rows = [r for r in json.load(open('rounds.json')) if 'skip' not in r and 'dup_of' not in r]
meta = {l.split('|')[1]: l.rstrip('\n').split('|') for l in open('meta.txt')}

def link(r, t): return f"[{meta[r['vid']][4][:28]} {int(t)//60}:{int(t)%60:02d}](https://youtu.be/{r['vid']}?t={int(t)})"
def has(e, l): return l in e['labels']
def per_round(r, who):
    ev = [e for e in r['events'] if e['who'] == who]
    return dict(
        punish=sum(has(e, 'Punish') for e in ev),
        punish_dmg=[e['dmg'] for e in ev if has(e, 'Punish') and e['dmg']],
        counter=sum(has(e, 'Counter') for e in ev),
        counter_dmg=[e['dmg'] for e in ev if has(e, 'Counter') and e['dmg']],
        tornado=sum(has(e, 'Tornado') for e in ev),
        big=sum(1 for e in ev if (e['dmg'] or 0) >= 50),
        combo_dmg=[e['dmg'] for e in ev if e['dmg']],
    )

known = [r for r in rows if r['win'] is not None]
W = [r for r in known if r['win']]; L = [r for r in known if not r['win']]
print(f"## 표본\n- 집계 라운드 {len(rows)} (승패 판정됨 {len(known)}: 승 {len(W)} / 패 {len(L)}, 판정 불가 {len(rows)-len(known)})")
print(f"- 영상 {len(set(r['vid'] for r in rows))}개, 집계 시간 {sum(r['end']-r['start'] for r in rows)/60:.0f}분\n")

def mean(x): return f"{st.mean(x):.1f}" if x else '-'
def block(rs, title):
    P = [per_round(r, 'P') for r in rs]; O = [per_round(r, 'O') for r in rs]
    n = len(rs) or 1
    f = lambda xs, k: sum(x[k] for x in xs) / n
    fl = lambda xs, k: [v for x in xs for v in x[k]]
    print(f"| {title} ({len(rs)}R) | PINYA | 상대 |\n|---|---|---|")
    print(f"| 라운드당 딜캐 | {f(P,'punish'):.2f} | {f(O,'punish'):.2f} |")
    print(f"| 딜캐 평균 데미지 (콤보 표시분) | {mean(fl(P,'punish_dmg'))} | {mean(fl(O,'punish_dmg'))} |")
    print(f"| 라운드당 카운터 | {f(P,'counter'):.2f} | {f(O,'counter'):.2f} |")
    print(f"| 카운터 콤보 평균 데미지 | {mean(fl(P,'counter_dmg'))} | {mean(fl(O,'counter_dmg'))} |")
    print(f"| 라운드당 토네이도 콤보 | {f(P,'tornado'):.2f} | {f(O,'tornado'):.2f} |")
    print(f"| 라운드당 50+ 데미지 콤보 | {f(P,'big'):.2f} | {f(O,'big'):.2f} |")
    print(f"| 콤보 평균 데미지 | {mean(fl(P,'combo_dmg'))} | {mean(fl(O,'combo_dmg'))} |\n")

print("## 전체 / 승리 라운드 / 패배 라운드")
block(rows, '전체'); block(W, '승리 라운드'); block(L, '패배 라운드')

# first damage event of round -> win rate
fw = collections.Counter()
for r in known:
    first = next((e for e in r['events']), None)
    if first: fw[(first['who'], r['win'])] += 1
print("## 라운드 첫 타격과 승률")
for who, nm in [('P', 'PINYA 선타'), ('O', '상대 선타')]:
    w, l = fw[(who, True)], fw[(who, False)]
    print(f"- {nm}: {w}승 {l}패 ({w/(w+l)*100:.0f}% )" if w + l else f"- {nm}: 없음")
# first event type
ft = collections.Counter()
for r in rows:
    first = next((e for e in r['events'] if e['who'] == 'P'), None)
    if first: ft['+'.join(first['labels']) or '일반 콤보/히트'] += 1
print("- PINYA의 라운드 첫 타격 유형:", ', '.join(f"{k} {v}" for k, v in ft.most_common()), "\n")

print("## 상대 캐릭터별")
print("| 상대 | 라운드 | 승-패 | PINYA 딜캐/R | 상대 딜캐/R | PINYA 카운터/R | 상대 카운터/R | PINYA 콤보 평균 | 상대 콤보 평균 |\n|---|---|---|---|---|---|---|---|---|")
bc = collections.defaultdict(list)
for r in rows: bc[r['opp_char']].append(r)
for c, rs in sorted(bc.items(), key=lambda x: -len(x[1])):
    P = [per_round(r, 'P') for r in rs]; O = [per_round(r, 'O') for r in rs]; n = len(rs)
    w = sum(1 for r in rs if r['win']); l = sum(1 for r in rs if r['win'] is False)
    print(f"| {c} | {n} | {w}-{l} | {sum(x['punish'] for x in P)/n:.2f} | {sum(x['punish'] for x in O)/n:.2f} | "
          f"{sum(x['counter'] for x in P)/n:.2f} | {sum(x['counter'] for x in O)/n:.2f} | "
          f"{mean([v for x in P for v in x['combo_dmg']])} | {mean([v for x in O for v in x['combo_dmg']])} |")

print("\n## 상대에게 맞은 큰 콤보 TOP 15 (실패 장면 확인용)")
big = sorted(((e['dmg'], r, e) for r in rows for e in r['events'] if e['who'] == 'O' and e['dmg']), key=lambda x: -x[0])[:15]
for d, r, e in big: print(f"- {d} 데미지 ({'+'.join(e['labels']) or '일반'}) vs {r['opp_char']}: {link(r, e['t'])}")
print("\n## PINYA 큰 콤보 TOP 15")
big = sorted(((e['dmg'], r, e) for r in rows for e in r['events'] if e['who'] == 'P' and e['dmg']), key=lambda x: -x[0])[:15]
for d, r, e in big: print(f"- {d} 데미지 ({'+'.join(e['labels']) or '일반'}) vs {r['opp_char']}: {link(r, e['t'])}")

# ---- extra: sets, comebacks, momentum, versions
import json as _j
vers = _j.load(open('versions.json'))
print("\n## 버전별 표본")
vc = collections.Counter(vers.get(r['vid'], '화면 미확인(게시일 기준 3.x)') for r in rows)
for k, v in vc.most_common(): print(f"- {k}: {v}R")

print("\n## 같은 상대 연전에서 라운드 순서별 승률")
seq = collections.defaultdict(lambda: [0, 0]); prev = None; idx = 0
for r in rows:
    key = (r['vid'], r['opp_char'])
    idx = idx + 1 if key == prev else 1; prev = key
    b = min(idx, 13); b = '1~3' if b <= 3 else '4~6' if b <= 6 else '7~12' if b <= 12 else '13+'
    if r['win'] is not None: seq[b][0 if r['win'] else 1] += 1
for b in ['1~3', '4~6', '7~12', '13+']:
    w, l = seq[b]
    if w + l: print(f"- 연전 {b}번째 라운드: {w}승 {l}패 ({w/(w+l)*100:.0f}%)")

print("\n## 큰 콤보(50+)를 먼저 맞은 라운드의 역전")
a = [r for r in known if (fb := next((e for e in r['events'] if (e['dmg'] or 0) >= 50), None)) and fb['who'] == 'O']
b = [r for r in known if (fb := next((e for e in r['events'] if (e['dmg'] or 0) >= 50), None)) and fb['who'] == 'P']
print(f"- 상대가 먼저 50+ 콤보: PINYA {sum(r['win'] for r in a)}승 {len(a)-sum(r['win'] for r in a)}패 ({sum(r['win'] for r in a)/max(len(a),1)*100:.0f}%)")
print(f"- PINYA가 먼저 50+ 콤보: PINYA {sum(r['win'] for r in b)}승 {len(b)-sum(r['win'] for r in b)}패 ({sum(r['win'] for r in b)/max(len(b),1)*100:.0f}%)")

print("\n## 흐름: 한쪽이 타격을 낸 직후 다음 타격은 누가 냈나")
nx = collections.Counter()
for r in rows:
    ev = r['events']
    for e1, e2 in zip(ev, ev[1:]):
        k1 = ('P' if e1['who'] == 'P' else 'O') + ('C' if 'Counter' in e1['labels'] else 'P' if 'Punish' in e1['labels'] else 'H')
        nx[(k1, e2['who'])] += 1
nm = {'PC': 'PINYA 카운터', 'PP': 'PINYA 딜캐', 'PH': 'PINYA 일반 히트', 'OC': '상대 카운터', 'OP': '상대 딜캐', 'OH': '상대 일반 히트'}
for k in ['PC', 'PP', 'PH', 'OC', 'OP', 'OH']:
    p, o = nx[(k, 'P')], nx[(k, 'O')]
    if p + o: print(f"- {nm[k]} 다음 → PINYA {p} / 상대 {o} (PINYA {p/(p+o)*100:.0f}%)")

print("\n## 라운드 길이 (초, 영상 기준)")
print(f"- 승리 라운드 평균 {mean([r['end']-r['start'] for r in W])}, 패배 라운드 평균 {mean([r['end']-r['start'] for r in L])}")
print(f"- Rage 표시(레이지 관련) PINYA {sum('Rage' in e['labels'] for r in rows for e in r['events'] if e['who']=='P')}회 / 상대 {sum('Rage' in e['labels'] for r in rows for e in r['events'] if e['who']=='O')}회")
