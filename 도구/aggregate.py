"""All parsed videos -> PINYA-perspective round table (rounds.tsv) + duplicate check.
Usage: python3 aggregate.py  (reads ocr/*.tsv.done, meta.txt)"""
import glob, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse

meta = {l.split('|')[1]: l.rstrip('\n').split('|') for l in open('meta.txt')}
rows = []
# matches confirmed to be outside Ver.3.x
EXCLUDE = {'FbDfuUd5iJM': 'TWT2025 LCQ special match (Ver.2.x era)'}
for done in sorted(glob.glob('ocr/*.tsv.done')):
    vid = done[4:-9]
    if vid in EXCLUDE: continue
    for r in parse.main(f'ocr/{vid}.tsv'):
        side = r['pinya_side']
        if side is None:
            # fallback: the only Raven on screen is PINYA (compilations of PINYA's Raven)
            if r['char_L'] == 'RAVEN' and r['char_R'] != 'RAVEN': side = 'L'
            elif r['char_R'] == 'RAVEN' and r['char_L'] != 'RAVEN': side = 'R'
        if side is None: rows.append(dict(vid=vid, n=r['n'], start=r['start'], skip='side unknown')); continue
        opp = 'R' if side == 'L' else 'L'
        my_char, opp_char = r['char_' + side], r['char_' + opp]
        # only PINYA's own streams mix characters (Raven/Roger); other sources are Raven-only compilations/matches
        if vid in ('ts5d33AvFIU', '8a9oJfWOIy0') and my_char and my_char != 'RAVEN':
            rows.append(dict(vid=vid, n=r['n'], start=r['start'], skip=f'PINYA uses {my_char}')); continue
        ev = r['events']
        def mine(e): return e['side'] == side
        row = dict(vid=vid, n=r['n'], start=r['start'], end=r['end'], opp_char=opp_char or 'UNKNOWN',
                   opp_name=r['name_' + opp], win=None if r['winner_side'] is None else r['winner_side'] == side,
                   events=[dict(e, who='P' if mine(e) else 'O') for e in ev])
        rows.append(row)

# fill unknown opponent from the neighbouring round of the same video (same set)
for i, r in enumerate(rows):
    if r.get('opp_char') == 'UNKNOWN':
        for j in (i - 1, i + 1):
            if 0 <= j < len(rows) and rows[j]['vid'] == r['vid'] and rows[j].get('opp_char') not in (None, 'UNKNOWN') \
               and abs(rows[j]['start'] - r['start']) < 90:
                r['opp_char'] = rows[j]['opp_char']; break
# duplicates: same opponent, similar start time inside the video is not required (compilations shift);
# compare multisets of combo damages between rounds of different videos
from collections import Counter
def sim(a, b):
    A, B = Counter(a), Counter(b)
    return sum((A & B).values()) / max(sum(A.values()), sum(B.values()), 1)
kept = []
for r in rows:
    if 'skip' in r: continue
    d = [e['dmg'] for e in r['events'] if e['dmg']]
    for k in kept:
        if k['vid'] != r['vid'] and k['opp_char'] == r['opp_char'] and len(d) >= 2 and sim(d, k['_d']) >= 0.6:
            r['dup_of'] = f"{k['vid']}#{k['n']}"; break
    else:
        r['_d'] = d; kept.append(r)
# if a video's rounds vs one opponent largely match another video's set, it is a re-upload of that set: drop the rest too
pairs = Counter((r['vid'], r['opp_char'], r['dup_of'].split('#')[0]) for r in rows if r.get('dup_of'))
for (vid, oc, other), n in pairs.items():
    same = [r for r in rows if r['vid'] == vid and r.get('opp_char') == oc and 'skip' not in r]
    if n / len(same) >= 0.3:
        for r in same: r.setdefault('dup_of', other + '#set')
for r in rows: r.pop('_d', None)
json.dump(rows, open('rounds.json', 'w'), ensure_ascii=False, indent=1, default=list)
ok = [r for r in rows if 'skip' not in r and 'dup_of' not in r]
print('rounds', len(rows), 'usable', len(ok), 'skipped', sum('skip' in r for r in rows), 'dups', sum('dup_of' in r for r in rows))
