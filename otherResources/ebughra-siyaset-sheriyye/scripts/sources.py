#!/usr/bin/env python3
"""Look up primary texts. Everything printed is copied from the corpus.

  sources.py ayah 4:58 [4:59-60 ...]            Arabic (full harakat) + Muhammad Saleh translation
  sources.py ayah-search "ۇيغۇرچە ياكى عربي"      search the Quran and its translation
  sources.py hadith muslim 1829                 every narration under that number, with grades
  sources.py hadith-search "كلكم راع" [--book muslim]
  sources.py book "العدل أساس" [--book siraj-muluk] [--lang ar|ug] [--max 20]
  sources.py verify --book ghiyasi "..."        is this fragment verbatim in the book?
  sources.py bank [mewzu]                       verified quote bank, by theme (no theme: list the themes)
  sources.py bank-check                         re-check every bank entry against the corpus
  sources.py list                               books in the corpus
Several words separated by + must all occur in one paragraph: "قانۇن+ئادالەت"
"""
import argparse

import os

from common import HADITH_BOOKS, ROOT, bare, book_files, book_text, books, clean, find_in_book, hadith, key, load_json, quran


def hit(query, text):
    b = bare(text)
    return all(bare(q) in b for q in query.split('+'))


def ayat(ref):
    s, _, r = ref.partition(':')
    a, _, z = r.partition('-')
    return [(int(s), n) for n in range(int(a), int(z or a) + 1)]


def show_hadith(book, h):
    print(f"[{book} {h['n']} | {h['sub']}] {HADITH_BOOKS[book]}")
    print(clean(h['t']))
    print('دەرىجە:', '؛ '.join(f'{n}: {g}' for n, g in h['g']) or ('سەھىھ توپلام' if book in ('bukhari', 'muslim') else 'ئامباردا يوق'), '\n')


def locate(e):
    """Where a bank entry stands in the corpus, or None."""
    if e['kind'] == 'quran':
        return {'سۈرە:ئايەت': e['src']} if all(k in quran() for k in ayat(e['src'])) else None
    if e['kind'] == 'hadith':
        b, n = e['src'].split()
        h = next((h for h in hadith(b) if h['n'] == int(n) and key(e['text']) in key(h['t'])), None)
        return h and {'توپلام': HADITH_BOOKS[b], 'نومۇر': n, 'دەرىجە': h['g'] or 'سەھىھ توپلام'}
    if e['kind'] == 'qb':
        lines = [x for part in (e['text'], e['meaning']) for x in part.split('\n') if x]
        hits = [find_in_book(e['src'], x) for x in lines]
        return None if None in hits else hits[-1]
    return find_in_book(e['src'], e['text'])


def show_bank(e):
    text, meaning = e['text'], e['meaning']
    if e['kind'] == 'quran':
        text = '\n'.join(quran()[k] for k in ayat(e['src']))
        meaning = '\n'.join(quran('ug.saleh')[k] for k in ayat(e['src']))
    m = books().get(e['src'], {})
    print(f"[{e['id']}] {e['kind']} | {e['src']} {('بېيىت ' + e['couplet']) if 'couplet' in e else ''}{m.get('title', '')} | {m.get('author', '')} | {m.get('url', '')}\n  ئورنى: {locate(e)}")
    print(text or '(خاقانىيەچە تېكىست بۇ كىتابتا يوق، پەقەت بۈگۈنكى ئۇيغۇرچىسى)', '\nمەنىسى:', meaning)
    for k, label in (('use', 'ئىشلىتىش'), ('caution', '⚠')):
        if e.get(k):
            print(f'{label}: {e[k]}')
    print()


ap = argparse.ArgumentParser()
ap.add_argument('cmd', choices=['ayah', 'ayah-search', 'hadith', 'hadith-search', 'book', 'verify', 'list', 'bank', 'bank-check'])
ap.add_argument('args', nargs='*')
ap.add_argument('--book')
ap.add_argument('--lang')
ap.add_argument('--max', type=int, default=12)
o = ap.parse_args()
found = 0
if o.cmd == 'ayah':
    for ref in o.args:
        for k in ayat(ref):
            print(f'[{k[0]}:{k[1]}]\n{quran()[k]}\nتەرجىمە (مۇھەممەد سالىھ): {quran("ug.saleh")[k]}\n')
elif o.cmd == 'ayah-search':
    for k, t in quran().items():
        if (hit(o.args[0], t) or hit(o.args[0], quran('ug.saleh')[k])) and found < o.max:
            found += 1
            print(f'[{k[0]}:{k[1]}] {t}\n   {quran("ug.saleh")[k]}')
elif o.cmd == 'hadith':
    for h in hadith(o.args[0]):
        if h['n'] == int(o.args[1]):
            show_hadith(o.args[0], h)
elif o.cmd == 'hadith-search':
    for b in ([o.book] if o.book else HADITH_BOOKS):
        for h in hadith(b):
            if hit(o.args[0], h['t']) and found < o.max:
                found += 1
                show_hadith(b, h)
elif o.cmd == 'book':
    for slug, m in books().items():
        if (o.book and slug != o.book) or (o.lang and m['lang'] != o.lang):
            continue
        for name, text in book_files(slug):
            for page, head, par in book_text(name, text, slug):
                if found < o.max and hit(o.args[0], par):
                    found += 1
                    p = clean(par)
                    print(f"[{slug} | {name} | {head[:70]} | بەت: {page or 'يوق'}]{'  ⚠ رومان، ئەسلى بېيىت ئەمەس' if m['kind'] == 'roman' else ''}\n{p[:900]}\n")
elif o.cmd == 'verify':
    r = find_in_book(o.book, o.args[0])
    print(r or 'تېپىلمىدى')
    raise SystemExit(r is None)
elif o.cmd == 'bank':
    bank = load_json(os.path.join(ROOT, 'references', 'quote-bank.json'))
    if not o.args:
        print(*sorted({t for e in bank for t in e['theme']}))
    for e in bank:
        if o.args and set(o.args) & (set(e['theme']) | {e['id']}):
            show_bank(e)
elif o.cmd == 'bank-check':
    bank = load_json(os.path.join(ROOT, 'references', 'quote-bank.json'))
    bad = [e['id'] for e in bank if not locate(e)]
    print(f'{len(bank) - len(bad)}/{len(bank)} نەقىل كورپۇستا ئەينەن تېپىلدى', *bad)
    raise SystemExit(bool(bad))
else:
    for slug, m in books().items():
        print(slug, '|', m['title'], '|', m['author'], '|', m.get('year', ''), '|', m['kind'], '|', m.get('url', ''))
