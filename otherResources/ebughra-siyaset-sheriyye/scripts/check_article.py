#!/usr/bin/env python3
"""Gate for a finished article. Exit code 1 while there is an ERROR.

  check_article.py ARTICLE.md --ledger ledger.json [--validation validation.json] [--mode full|short] [--online]

What it proves: every Quran, hadith and book quotation is verbatim in the corpus; every number, link and
block quotation has a ledger entry; every entry was checked by someone other than its collector.
What it cannot prove: that a source is right, or that an inference is sound. Those are the validators' work.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import HADITH_BOOKS, HARAKAT, bare, books, find_in_book, hadith, key, load_json, quran

SECTIONS = ['mesile', 'xewer', 'dolet', 'nass', 'olima', 'doletchilik', 'qarshi', 'turkistan', 'xulase', 'chek', 'menbe']
SHORT = ['mesile', 'xewer', 'nass', 'doletchilik', 'qarshi', 'turkistan', 'xulase', 'chek', 'menbe']
GATES = ['G1-xewer', 'G2-dolet', 'G3-nass', 'G4-olima', 'G5-san', 'G6-mentiq', 'G7-qarshi', 'G8-til', 'G9-axirqi']
SHORT_GATES = ['G1-xewer', 'G3-nass', 'G5-san', 'G6-mentiq', 'G9-axirqi']
NEED = {'quran': ('ref', 'cite'), 'hadith': ('book', 'number', 'cite', 'grade'), 'scholar': ('book', 'cite'),
        'qb': ('book', 'couplet', 'page', 'cite'), 'fact': ('url', 'snippet', 'tier'), 'number': ('url', 'snippet', 'tier'),
        'view': ('url', 'snippet', 'who'), 'calc': ('method', 'inputs'), 'analysis': ('basis', 'confidence')}
MINIMUM = {'full': {'quran': 3, 'hadith': 2, 'scholar': 4, 'qb': 2, 'number': 12, 'analysis': 4},
           'short': {'quran': 1, 'hadith': 1, 'scholar': 1, 'qb': 1, 'number': 3, 'analysis': 1}}
NUM = re.compile(r'\d+(?:[.,:/]\d+)*')
LINK = re.compile(r'(?<!!)\[[^\]]*\]\((https?://(?:[^\s()]|\([^\s()]*\))+)\)|<(https?://[^\s>]+)>')
FILLER = ['ھەممىگە مەلۇم', 'شەكسىزكى', 'سىر ئەمەس', 'تارىخ شاھىتكى', 'دېمىسەكمۇ بولىدۇ', 'مۇتەخەسسىسلەر قارايدۇ', 'بەزىلەر دەيدۇ',
          'تەتقىقاتلار كۆرسىتىدۇ', 'ھېچكىم ئىنكار قىلالمايدۇ', 'خۇلاسە قىلىپ ئېيتقاندا']
errors, warnings, notes = [], [], []


def plain(s):
    s = re.sub(r'<!--.*?-->', ' ', s, flags=re.S)
    s = re.sub(r'\[\^[^\]]+\]', '', s)
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', s)
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[“”«»„"‘’\'`‹›*﴿﴾{}]', '', key(plain(s)))).strip().lower()


def squeeze(s):
    return re.sub(r'\s+', '', norm(s))


def ayah_text(ref, kind='simple'):
    s, _, r = ref.partition(':')
    a, _, z = r.partition('-')
    return ' '.join(quran(kind)[int(s), n] for n in range(int(a), int(z or a) + 1))


def check_nass(e, i):
    k, text = e['kind'], e['text']
    if k == 'quran':
        parts = [p for p in re.split(r'\s*(?:\.\.\.|…)\s*', text) if p]
        try:
            whole = [norm(ayah_text(e['ref'], v)) for v in ('simple', 'uthmani')]
        except (KeyError, ValueError):
            return errors.append(f"{i}: ئايەت نومۇرى خاتا: {e['ref']}")
        if not any(all(norm(p) in w for p in parts) for w in whole):
            errors.append(f"{i}: تېكىست {e['ref']} ئايەتكە ئەينەن ماس ئەمەس (ھەرىكىلەر بىلەن)")
        if e['ref'] not in e['cite']:
            errors.append(f"{i}: cite دا {e['ref']} يوق")
    elif k == 'hadith':
        if e['book'] not in HADITH_BOOKS:
            return errors.append(f"{i}: ھەدىس توپلىمى ئامباردا يوق: {e['book']}")
        hs = [h for h in hadith(e['book']) if h['n'] == int(e['number'])]
        hit = next((h for h in hs if norm(text) in norm(h['t'])), None)
        if not hit:
            return errors.append(f"{i}: ھەدىس {e['book']} {e['number']} دە ئەينەن يوق")
        if str(e['number']) not in e['cite']:
            errors.append(f'{i}: cite دا ھەدىس نومۇرى يوق')
        letters = len(re.findall('[ء-غف-ي]', text))
        if len(HARAKAT.findall(text)) < letters * 0.55:
            errors.append(f'{i}: ھەدىسنىڭ ھەرىكىسى تولۇق ئەمەس')
        weak = [n for n, g in hit['g'] if re.search("da'?if|daeef|mawdu|munkar", g, re.I)]
        if weak and not e.get('weak_noted'):
            errors.append(f"{i}: {', '.join(weak)} زەئىپ دېگەن. ماقالىدە ئېيتىپ، weak_noted غا شۇ جۈملىنى يېزىڭ")
        elif weak and norm(e['weak_noted']) not in flat:
            errors.append(f'{i}: weak_noted جۈملىسى ماقالىدە يوق')
        if hit['g'] and len(weak) == len(hit['g']):
            errors.append(f'{i}: بارلىق باھالىغۇچىلار زەئىپ دېگەن، دەلىل قىلىشقا بولمايدۇ')
    else:
        m = books().get(e['book'])
        if not m:
            return errors.append(f"{i}: كىتاب كورپۇستا يوق: {e['book']}")
        if k == 'qb' and m['kind'] == 'roman':
            return errors.append(f'{i}: رومان «قۇتادغۇ بىلىك» نىڭ ئەسلى بېيىتى ئەمەس')
        for line in (text.split('\n') if k == 'qb' else [text]):
            if line.strip() and not find_in_book(e['book'], line):
                errors.append(f"{i}: {e['book']} دا ئەينەن تېپىلمىدى: {line[:50]}")
        if k == 'scholar' and m.get('url') and m['url'] not in body_all:
            errors.append(f"{i}: كىتابنىڭ ئۇلانمىسى ماقالىدە يوق: {m['url']}")
        if k == 'qb':
            loc = find_in_book(e['book'], text.split('\n')[0]) or {}
            if loc.get('page') and str(loc['page']) != str(e['page']):
                errors.append(f"{i}: بەت {e['page']} ئەمەس، {loc['page']}")
            for v in (e['couplet'], e['page']):
                if str(v) not in e['cite']:
                    errors.append(f'{i}: cite دا {v} يوق')
        if k == 'scholar' and re.search('قال (النبي|رسول الله)|عن النبي', bare(text)):
            warnings.append(f'{i}: كىتاب ئىچىدىكى ھەدىس. ئۇنى ھەدىس توپلىمىدىن ئايرىم تەخرىج قىلىڭ')


def check_ledger(data):
    ids = {e.get('id') for e in data}
    if len(ids) != len(data):
        errors.append('id تەكرارلانغان ياكى يوق')
    for e in data:
        i, k = e.get('id', '?'), e.get('kind')
        if k not in NEED:
            errors.append(f'{i}: kind خاتا: {k}')
            continue
        miss = [f for f in ('text',) + NEED[k] if e.get(f) in (None, '', [])]
        if miss:
            errors.append(f"{i}: يوق: {', '.join(miss)}")
            continue
        lines = e['text'].split('\n') if k == 'qb' else [e['text']]
        if any(squeeze(x) not in squeezed for x in lines):
            errors.append(f"{i}: text ماقالىدە ئەينەن يوق: {e['text'][:60]}")
        if e.get('cite') and norm(e['cite']) not in flat:
            errors.append(f"{i}: cite ماقالىدە يوق: {e['cite'][:60]}")
        if k in ('quran', 'hadith', 'scholar', 'qb'):
            check_nass(e, i)
        if not e.get('verified_by') or e.get('verified_by') == e.get('collected_by'):
            errors.append(f'{i}: يىغقۇچىدىن باشقا بىرى تەستىقلىشى كېرەك')
        if k in ('fact', 'number'):
            if e['tier'] > 2 and not e.get('second_url'):
                errors.append(f"{i}: {e['tier']}-دەرىجىلىك مەنبە ئۈچۈن second_url كېرەك")
            if e.get('contested') and not e.get('second_url'):
                errors.append(f'{i}: تالاش-تارتىشلىق پاكىت ئۈچۈن ئىككىنچى مەنبە كېرەك')
        for ref in e.get('basis', []) + e.get('inputs', []):
            if ref not in ids:
                errors.append(f'{i}: ئاساس قىلىنغان {ref} جەدۋەلدە يوق')
        if k == 'analysis' and e['confidence'] not in ('yuqiri', 'ottura', 'towen'):
            errors.append(f'{i}: confidence: yuqiri، ottura ياكى towen')
    for k, n in MINIMUM[args.mode].items():
        have = sum(e.get('kind') == k for e in data)
        if not have:
            errors.append(f'{k} تۈرىدە بىرمۇ يازما يوق')
        elif have < n:
            warnings.append(f'{k}: {have} دانە، تەۋسىيە {n}')
    if args.mode == 'full' and len({books().get(e.get('book'), {}).get('author') for e in data if e.get('kind') == 'scholar'}) < 3:
        warnings.append('ئۆلىما نەقىللىرى 3 تىن ئاز مۇئەللىپتىن')


def check_coverage(data):
    texts = [norm(e.get('text') or '') for e in data]
    cites = [norm(e.get('cite') or '') for e in data]
    for run in re.findall(r'﴿(.*?)﴾|<p class="arabic-text"[^>]*>(.*?)</p>', body, re.S):
        t = norm(''.join(run))
        rest = t
        for x in sorted(texts, key=len, reverse=True):
            rest = rest.replace(x, ' ') if x else rest
        if re.search('[ء-ي]{2}', re.sub('صلى الله عليه وسلم', '', bare(rest))):
            errors.append(f'ئەرەبچە تېكىست جەدۋەلدە يوق: {t[:60]}')
    for run in re.findall(r'(?:[\u0621-\u06ff]*[\u064b-\u0652][\u0621-\u06ff]*[\s،؛]*){2,}', prose):
        if not any(norm(run) in x for x in texts + cites):
            errors.append(f'ھەرىكىلىك ئەرەبچە جەدۋەلدە يوق: {run[:50]}')
    for b in re.split(r'\n\s*\n', body):
        if b.lstrip().startswith('>'):
            q = squeeze(re.sub(r'^\s*>\s?', '', b, flags=re.M))
            if not any(squeeze(x) in q for t in data for x in [(t.get('text') or '').split('\n')[0]] if x):
                errors.append(f'نەقىل جەدۋەلدە يوق: {q[:60]}')
    covered = {n for t in texts + cites for n in NUM.findall(t)}
    dated = re.sub(r'^\*[^\n]*(?:مەلۇمات|ئوقۇش ۋاقتى)[^\n]*\*\s*$', '', prose, flags=re.M)  # masthead line
    clean_prose = re.sub(r'^\s*(#+\s*)?\d+[.)،]\s', '', plain(dated), flags=re.M)
    for n in sorted(set(NUM.findall(norm(clean_prose))) - covered):
        errors.append(f'سان جەدۋەلدە يوق: {n}')
    known = {e.get(k) for e in data for k in ('url', 'second_url')} | {m.get('url') for m in books().values()} | {'https://tanzil.net'}
    links = {a or b for a, b in LINK.findall(body_all)}
    for u in sorted(links - known - {None}):
        errors.append(f'ئۇلانما جەدۋەلدە يوق: {u}')
    for u in sorted({e['url'] for e in data if e.get('url')} - links):
        errors.append(f'مەنبە ماقالىدە ئۇلانما قىلىنمىغان: {u}')
    if any(e.get('kind') == 'quran' for e in data) and 'tanzil.net' not in body_all:
        errors.append('قۇرئان تېكىستى ئۈچۈن tanzil.net مەنبەسى كۆرسىتىلمىگەن')


def check_shape():
    for m in re.findall(r'⟦[^⟧]*⟧|TODO', text_all):
        errors.append(f'ھەل قىلىنمىغان ئورۇن: {m}')
    got = re.findall(r'<!--\s*sec:\s*(\w+)\s*-->', text_all)
    for s in SECTIONS if args.mode == 'full' else SHORT:
        if s not in got:
            errors.append(f'بۆلەك بەلگىسى يوق: <!-- sec: {s} -->')
    used, defined = set(re.findall(r'\[\^([^\]]+)\](?!:)', text_all)), set(re.findall(r'^\[\^([^\]]+)\]:', text_all, re.M))
    for x in sorted(used ^ defined):
        errors.append(f'ئىزاھات ماس ئەمەس: [^{x}]')
    if 'بِسْمِ اللَّهِ' not in key(text_all) and '﷽' not in text_all:
        warnings.append('بېشىدا بىسمىللاھ يوق')
    own = re.sub(r'«[^»]*»', '', plain(prose))
    for w, fix in (('جۇڭگو', 'خىتاي'), ('شىنجاڭ', 'شەرقىي تۈركىستان'), ('شنجاڭ', 'شەرقىي تۈركىستان'), ('رەنەسانس', 'گۈللىنىش')):
        if w in own:
            errors.append(f'ئاتالغۇ: «{w}» ئورنىغا «{fix}»')
    if 'دېموكراتى' in own:
        warnings.append('«دېموكراتىيە» تەشۋىق مەنىسىدە ئىشلىتىلمىگەنلىكىنى تەكشۈرۈڭ')
    for m in re.finditer(r'(پەيغەمبىرىمىز|رەسۇلۇللاھ|مۇھەممەد ئەلەيھىسسالام)\S*\s*(.{0,12})', own):
        if not re.search('ﷺ|ئەلەيھىسسالام|سەللەللاھۇ', m[0]):
            errors.append(f'ﷺ يوق: {m[0]}')
    for w in FILLER:
        if w in own:
            warnings.append(f'مەنبەسىز ياكى بوش ئىپادە: «{w}»')
    if len(re.findall('ئەمەس، بەلكى', own)) > 4:
        warnings.append('«ئەمەس، بەلكى» قېلىپى 4 تىن كۆپ')
    if re.search('[—–]', own):
        warnings.append('ئۇزۇن سىزىقچە (—) بار. پەش ياكى چېكىت ئىشلىتىڭ')
    paras = [p for p in re.split(r'\n\s*\n', plain(prose)) if p.strip() and not re.match(r'\s*[#>|\-]', p)]
    for p in paras:
        if len(p.split()) > 130:
            warnings.append(f'ئابزاس ئۇزۇن ({len(p.split())} سۆز): {p.strip()[:40]}')
        for s in re.split(r'[.!؟]\s', p):
            if len(s.split()) > 38 and not HARAKAT.search(s):
                warnings.append(f'جۈملە ئۇزۇن ({len(s.split())} سۆز): {s.strip()[:40]}')
    n = len(plain(prose).split())
    low, high = (2200, 6500) if args.mode == 'full' else (450, 1500)
    notes.append(f'ھەجىم: {n} سۆز')
    if not low <= n <= high:
        warnings.append(f'ھەجىم {n} سۆز، نىشان {low}–{high}')


def check_validation(path):
    runs = load_json(path)
    for g in GATES if args.mode == 'full' else SHORT_GATES:
        mine = [r for r in runs if r.get('gate') == g]
        if not mine:
            errors.append(f'دەرۋازا ئۆتۈلمىگەن: {g}')
        elif mine[-1].get('verdict') != 'pass' or not mine[-1].get('agent'):
            errors.append(f'دەرۋازا ئۆتمىدى: {g}')
        for r in mine[-1:]:
            for f in r.get('findings', []):
                if f.get('severity') in ('critical', 'major') and f.get('resolved') is not True:
                    errors.append(f"{g}: ھەل قىلىنمىغان مەسىلە: {f.get('issue', '')[:70]}")


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (source checker)'})
    with urllib.request.urlopen(req, timeout=40) as r:
        kind, raw, cs = r.headers.get_content_type(), r.read(8_000_000), r.headers.get_content_charset() or 'utf-8'
    if 'pdf' in kind or raw[:4] == b'%PDF':
        return None
    t = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', raw.decode(cs, 'replace'))
    return squeeze(t)


def check_online(data):
    def attempt(u):
        try:
            return fetch(u)
        except Exception as e:
            return e
    urls = sorted({e['url'] for e in data if e.get('url') and e.get('snippet')})
    with ThreadPoolExecutor(6) as pool:
        pages = dict(zip(urls, pool.map(attempt, urls)))
    ok = total = 0
    for e in data:
        if not e.get('snippet') or not e.get('url'):
            continue
        total, page = total + 1, pages[e['url']]
        if isinstance(page, str):
            if all(squeeze(p) in page for p in re.split(r'\s*\[?(?:\.\.\.|…)\]?\s*', e['snippet']) if p.strip()):
                ok += 1
            else:
                errors.append(f"{e['id']}: snippet بەتتە تېپىلمىدى")
        elif isinstance(page, urllib.error.HTTPError) and page.code in (404, 410):
            errors.append(f"{e['id']}: HTTP {page.code}: {e['url']}")
        else:
            warnings.append(f"{e['id']}: قولدا تەكشۈرۈڭ ({'PDF' if page is None else type(page).__name__}): {e['url']}")
    notes.append(f'توردا جەزملەشكەن snippet: {ok}/{total}')


ap = argparse.ArgumentParser()
ap.add_argument('article')
ap.add_argument('--ledger', required=True)
ap.add_argument('--validation')
ap.add_argument('--mode', choices=['full', 'short'], default='full')
ap.add_argument('--online', action='store_true')
args = ap.parse_args()
with open(args.article, encoding='utf-8-sig') as fh:
    text_all = fh.read()
body_all = re.sub(r'\A---\n.*?\n---\n', '', text_all, flags=re.S)
body = re.sub(r'^\[\^[^\]]+\]:.*$', '', body_all, flags=re.M)
prose = re.sub(r'<p class="arabic-text"[^>]*>.*?</p>|<!--.*?-->|﴿.*?﴾', ' ', body, flags=re.S)
flat, squeezed = norm(body_all), squeeze(body_all)
ledger = load_json(args.ledger)
check_shape()
check_ledger(ledger)
check_coverage(ledger)
if args.validation:
    check_validation(args.validation)
else:
    errors.append('--validation بېرىلمىدى: ئاگېنت تەكشۈرۈشى ئىسپاتلانمىغان')
if args.online:
    check_online(ledger)
else:
    notes.append('--online ئىشلىتىلمىدى: مەنبە بەتلىرى ئېچىپ تەكشۈرۈلمىدى')
for name, found in (('خاتالىق', errors), ('ئاگاھلاندۇرۇش', warnings), ('ئىزاھ', notes)):
    print(f'\n{name}: {len(found)}', *(' - ' + x for x in found), sep='\n')
print('\nنەتىجە:', 'ئۆتمىدى' if errors else 'ئۆتتى')
sys.exit(bool(errors))
