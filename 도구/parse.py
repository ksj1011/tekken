"""HUD OCR tsv -> rounds and events (one video). Usage: python3 parse.py ocr/<id>.tsv  -> prints JSON"""
import sys, re, json, collections

CHARS = ['ALISA','ANNA','ARMOR KING','ASUKA','AZUCENA','BOB','BRYAN','CLAUDIO','CLIVE','DEVIL JIN','DRAGUNOV','EDDY','FAHKUMRAM',
         'FENG','HEIHACHI','HWOARANG','JACK-8','JIN','JUN','KAZUYA','KING','KUMA','KUNIMITSU','LARS','LAW','LEE','LEO','LEROY','LIDIA',
         'LILI','MIARY ZO','NINA','PANDA','PAUL','RAVEN','REINA','ROGER JR','ROGER','SHAHEEN','STEVE','VICTOR','XIAOYU','YOSHIMITSU','ZAFINA','ANNA']
LABELS = ['Punish', 'Counter', 'Tornado', 'Heat', 'Power Crush', 'Homing', 'Wall', 'Floor', 'Balcony', 'Rage', 'Throw', 'Break']

def chars_in(s):
    import difflib
    found = []
    for seg in re.split(r'[|]', s.upper()):
        seg = re.sub(r'[^A-Z0-9 -]', '', seg).strip()
        if len(seg) < 3: continue
        best = max(CHARS, key=lambda c: difflib.SequenceMatcher(None, seg, c).ratio())
        if difflib.SequenceMatcher(None, seg, best).ratio() >= (0.65 if len(best) >= 6 else 0.8) and best not in found: found.append(best)
    return found

def is_pinya(s):
    return bool(re.search(r'pinya|ぴんや|ピニャ|ピンヤ', s, re.I))

def load(path):
    fr = collections.defaultdict(dict)
    for line in open(path, encoding='utf-8', errors='replace'):
        p = line.rstrip('\n').split('\t')
        if len(p) < 3: continue
        n = int(re.search(r'(\d+)\.jpg', p[0]).group(1))
        fr[n][p[1]] = p[2]
    return [(n / 4.0, fr[n]) for n in sorted(fr)]

def side_info(text):
    m = re.search(r'(\d+)\s*-?\s*Hit', text)
    d = re.search(r'(\d{1,3})\s*Dam', text)
    labels = [l for l in LABELS if l.lower() in text.lower()]
    return (int(m.group(1)) if m else None, int(d.group(1)) if d else None, labels)

def main(path):
    frames = load(path)
    # --- who is where: names/characters per side over time
    seg = []  # (t, pinya_side, char_left, char_right, name_left, name_right)
    for t, f in frames:
        if 'NL' in f or 'NR' in f:
            nl, nr = f.get('NL', ''), f.get('NR', '')
            cl, cr = chars_in(nl), chars_in(nr)
            side = 'L' if is_pinya(nl) and not is_pinya(nr) else 'R' if is_pinya(nr) and not is_pinya(nl) else None
            seg.append((t, side, cl[0] if cl else None, cr[0] if cr else None, nl, nr))
    def ctx(t):
        best = None
        for s in seg:
            if s[0] <= t + 5 and (s[1] or s[2] or s[3]): best = s
        return best
    # --- rounds from timer + health
    H = [(t, float(f.get('HL', -1)), float(f.get('HR', -1))) for t, f in frames]
    import bisect
    Ht = [h[0] for h in H]
    def full_soon(t):
        i = bisect.bisect_left(Ht, t - 1)
        return any(min(h[1], h[2]) > 0.85 for h in H[i:i + 16] if h[0] <= t + 3)
    rounds, cur = [], None
    prevT = None
    for t, f in frames:
        nums = re.findall(r'(?<!\d)\d{1,2}(?!\d)', f.get('T', '').replace(' ', ''))
        T = int(nums[-1]) if nums else None
        hl, hr = float(f.get('HL', -1)), float(f.get('HR', -1))
        if T is not None and T >= 59 and full_soon(t) and (prevT is None or prevT < 55 or (cur and t - cur['last'] > 8)):
            if cur and t - cur['start'] > 8: rounds.append(cur)
            cur = {'start': t, 'last': t, 'hl': [], 'hr': [], 'events': []}
        if T is not None: prevT = T
        if cur:
            cur['last'] = t
            if hl >= 0: cur['hl'].append((t, hl, hr))
    if cur: rounds.append(cur)
    # --- combo instances per side
    events = []
    for side in 'LR':
        inst = None
        for t, f in frames:
            hits, dmg, labels = side_info(f.get(side, ''))
            if hits:
                if inst and (hits < inst['hits'] or t - inst['t_last'] > 1.5):
                    events.append(inst); inst = None
                if not inst:
                    inst = {'side': side, 't': t, 'hits': hits, 'dmg': dmg or 0, 'labels': set(labels), 't_last': t}
                inst['hits'] = max(inst['hits'], hits); inst['t_last'] = t
                if dmg and dmg < 400 and dmg >= inst['dmg'] and dmg - inst['dmg'] < 120: inst['dmg'] = dmg
                inst['labels'] |= set(labels)
            elif labels:
                # standalone label (single hit) unless part of a running combo
                if inst and t - inst['t_last'] <= 1.0:
                    inst['labels'] |= set(labels); continue
                if inst: events.append(inst); inst = None
                last = events[-1] if events and events[-1]['side'] == side else None
                if last and last.get('single') and t - last['t_last'] <= 1.5 and set(labels) <= last['labels'] | {'Counter', 'Punish'}:
                    last['labels'] |= set(labels); last['t_last'] = t; continue
                events.append({'side': side, 't': t, 'hits': 1, 'dmg': None, 'labels': set(labels), 't_last': t, 'single': True})
            else:
                if inst and t - inst['t_last'] > 1.5: events.append(inst); inst = None
        if inst: events.append(inst)
    events.sort(key=lambda e: e['t'])
    # a lone label right before a combo on the same side is that combo's first hit
    merged = []
    for e in events:
        for m in reversed(merged[-3:]):
            if m.get('single') and m['side'] == e['side'] and not e.get('single') and 0 <= e['t'] - m['t_last'] <= 1.0:
                e['labels'] |= m['labels']; e['t'] = m['t']; merged.remove(m); break
        merged.append(e)
    events = merged
    for e in events:
        if e['hits'] and e['hits'] > 30: e['hits'] = None
        if e['dmg'] and e['dmg'] > 140: e['dmg'] = None  # OCR misread; no real combo goes this high
    # the HUD keeps showing a finished combo's result; a re-read of the same numbers is not a new combo
    dedup = []
    for e in events:
        prev = next((p for p in reversed(dedup[-4:]) if p['side'] == e['side']), None)
        if prev and not e.get('single') and not prev.get('single') and e['dmg'] == prev['dmg'] \
           and e['hits'] == prev['hits'] and e['t'] - prev['t_last'] <= 6:
            prev['t_last'] = e['t_last']; prev['labels'] |= e['labels']; continue
        dedup.append(e)
    events = dedup
    # attach to rounds
    out = []
    for i, r in enumerate(rounds):
        end = rounds[i + 1]['start'] if i + 1 < len(rounds) else r['last'] + 1
        c = ctx(r['start'] + 10)
        hs = [h for h in r['hl'] if h[0] > r['start'] + 3]
        tail = hs[-12:] if hs else []
        hl = min(x[1] for x in tail) if tail else None
        hr = min(x[2] for x in tail) if tail else None
        winner = None
        # KO state: one bar empty while the other still has health; take the last such frame
        ko = [h for h in hs if (h[1] < 0.1) != (h[2] < 0.1) and max(h[1], h[2]) > 0.25]
        if ko:
            lose_l = sum(1 for h in ko if h[1] < 0.1); lose_r = len(ko) - lose_l
            if lose_l != lose_r: winner = 'R' if lose_l > lose_r else 'L'
        evs = [dict(e, labels=sorted(e['labels'])) for e in events if r['start'] <= e['t'] < end]
        out.append({'n': i + 1, 'start': r['start'], 'end': r['last'], 'pinya_side': c[1] if c else None,
                    'char_L': c[2] if c else None, 'char_R': c[3] if c else None,
                    'name_L': c[4][:60] if c else '', 'name_R': c[5][:60] if c else '',
                    'winner_side': winner, 'events': evs})
    return out

if __name__ == '__main__':
    r = main(sys.argv[1])
    json.dump(r, sys.stdout, ensure_ascii=False, indent=1, default=list)
