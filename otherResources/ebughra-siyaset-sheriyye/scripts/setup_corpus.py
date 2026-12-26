#!/usr/bin/env python3
"""Build or verify the local corpus.

  python setup_corpus.py --arabic DIR --uyghur DIR    copy books, download Quran and hadith, write manifest
  python setup_corpus.py --verify                     re-hash every file against the manifest
Source folders are only read, never changed.
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import shutil
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import CORPUS, HADITH_BOOKS, load_json

ARABIC = {  # folder number: slug, Arabic title, author (Uyghur), death year hijri/miladi, shamela id
    '01': ('edeb-dunya', 'أدب الدنيا والدين', 'ماۋەردىي'), '02': ('siraj-muluk', 'سراج الملوك', 'تۇرتۇشىي'),
    '03': ('ghiyasi', 'غياث الأمم في التياث الظلم', 'ئىمامۇلھەرەمەين جۇۋەينىي'),
    '04': ('tibr-mesbuk', 'التبر المسبوك في نصيحة الملوك', 'غەززالىي (نىسبەت بېرىلگەن)'),
    '05': ('emsal-hikem', 'الأمثال والحكم', 'ماۋەردىي'), '06': ('teshil-nezer', 'تسهيل النظر وتعجيل الظفر', 'ماۋەردىي'),
    '07': ('durer-suluk', 'درر السلوك في سياسة الملوك', 'ماۋەردىي'),
    '08': ('ehkam-mawerdi', 'الأحكام السلطانية', 'ماۋەردىي'), '09': ('ehkam-ebuyela', 'الأحكام السلطانية', 'ئەبۇ يەئلا فەررا'),
    '10': ('siyase-farabi', 'السياسة', 'فارابىي'), '11': ('jewher-nefis', 'الجوهر النفيس في سياسة الرئيس', 'ئىبنۇلھەدداد مەۋسىلىي'),
    '12': ('fexri', 'الفخري في الآداب السلطانية والدول الإسلامية', 'ئىبنۇتتىقتەقا'),
    '13': ('siyase-sheriyye', 'السياسة الشرعية في إصلاح الراعي والرعية', 'ئىبنى تەيمىييە'),
    '17': ('turuq-hukmiyye', 'الطرق الحكمية في السياسة الشرعية', 'ئىبنۇلقەييىم'),
    '18': ('tehrir-ehkam', 'تحرير الأحكام في تدبير أهل الإسلام', 'بەدرۇددىن ئىبنى جەمائە')}
UYGHUR = {  # folder: slug, title, author, year, kind
    'qutadghu_bilik_hezinisi': ('qb-xezine', '«قۇتادغۇ بىلىك» خەزىنىسى', 'ئابدۇشۈكۈر مۇھەممەتئىمىن', 1999, 'tetqiqat'),
    'qutadghubilik_heqqide_bayan_1': ('qb-bayan', None, None, None, 'tetqiqat'),
    'qutadghubilik_we_qanun': ('qb-qanun', '«قۇتادغۇبىلىك» ۋە قانۇن', 'يۈسۈپجان ئەلى ئىسلامى', 1993, 'tetqiqat'),
    'qutadghubilik_yusup_has_hajip_ymtt': ('qb-roman', 'قۇتادغۇبىلىك (پەلسەپىۋى رومان)', 'يارمۇھەممەت تايىر تۇغلۇق', 2000, 'roman'),
    'yusup_xas_hajipning_aile_terbiyisi': ('qb-aile', None, None, None, 'tetqiqat'),
    'uyghurlarda_islam_medeniyiti': ('uyghur-islam', None, None, None, 'tetqiqat'),
    'pezilet_menziliri': ('pezilet', 'پەزىلەت مەنزىلىرى', 'غەززالىي (تۈزگۈچى: روزىمۇھەممەت مۇتەللىپ)', 2008, 'terjime')}
PAGE_OFFSET = {  # [first file page, file page minus printed page], measured from the running headers
    'qb-xezine': [[1, 4]], 'qb-bayan': [[1, 11], [209, 9]], 'qb-qanun': [[1, 18]], 'qb-roman': [[1, 19]],
    'qb-aile': [[1, 8]], 'uyghur-islam': [[1, 0]], 'pezilet': [[1, 13]]}
WEB = {
    'quran/simple.txt': 'https://tanzil.net/pub/download/index.php?quranType=simple&outType=txt-2&agree=true&marks=true&sajdah=false&rub=false&tatweel=false',
    'quran/uthmani.txt': 'https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&agree=true&marks=true&sajdah=false&rub=false&tatweel=false',
    'quran/ug.saleh.txt': 'https://tanzil.net/trans/?transID=ug.saleh&type=txt-2'}
HADITH_URL = 'https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/ara-{}.min.json'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save(rel, data):
    path = os.path.join(CORPUS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def front(path):
    out = {}
    with open(path, encoding='utf-8') as f:
        for line in f.read(3000).split('\n'):
            k, _, v = line.partition(':')
            if v and k in ('book_title', 'author', 'publish_year'):
                out[k] = v.strip().strip('"')
    return out


def copy_books(arabic, uyghur):
    meta = {}
    for num, (slug, title, author) in ARABIC.items():
        src = glob.glob(os.path.join(glob.escape(arabic), num + '_*'))[0]
        dst = os.path.join(CORPUS, 'arabic', slug)
        shutil.copytree(src, dst, dirs_exist_ok=True)
        with open(os.path.join(dst, 'الفهرس.md'), encoding='utf-8') as f:
            url = next((w for w in f.read().split() if 'shamela.ws' in w), None)
        meta[slug] = {'lang': 'ar', 'path': f'arabic/{slug}', 'title': title, 'author': author, 'url': url, 'kind': 'esli'}
    for folder, (slug, title, author, year, kind) in UYGHUR.items():
        src, dst = os.path.join(uyghur, folder), os.path.join(CORPUS, 'uyghur', slug)
        for sub in ('chapters', 'raw_chapters'):
            shutil.copytree(os.path.join(src, sub), os.path.join(dst, sub), dirs_exist_ok=True)
        if os.path.exists(os.path.join(src, 'تەتقىقات.md')):
            shutil.copy2(os.path.join(src, 'تەتقىقات.md'), dst)
        fm = front(sorted(glob.glob(os.path.join(dst, 'chapters', '*.md')))[1])
        meta[slug] = {'lang': 'ug', 'path': f'uyghur/{slug}', 'title': fm.get('book_title') or title,
                      'author': fm.get('author') or author, 'year': fm.get('publish_year') or year, 'kind': kind,
                      'page_offset': PAGE_OFFSET[slug]}
    save('books.json', json.dumps(meta, ensure_ascii=False, indent=1).encode())


def compact(raw):
    out = []
    for h in json.loads(raw)['hadiths']:
        if h['text'].strip():
            out.append({'n': int(float(h.get('arabicnumber') or h['hadithnumber'])), 'sub': h.get('arabicnumber'),
                        't': h['text'], 'g': [[g['name'], g['grade']] for g in h['grades']]})
    return gzip.compress(json.dumps(out, ensure_ascii=False).encode(), mtime=0)


def digest():
    out = {}
    for d, _, names in os.walk(CORPUS):
        for n in names:
            p = os.path.join(d, n)
            rel = os.path.relpath(p, CORPUS).replace('\\', '/')
            if rel != 'manifest.json':
                with open(p, 'rb') as f:
                    out[rel] = hashlib.sha256(f.read()).hexdigest()
    return dict(sorted(out.items()))


ap = argparse.ArgumentParser()
ap.add_argument('--arabic')
ap.add_argument('--uyghur')
ap.add_argument('--verify', action='store_true')
a = ap.parse_args()
manifest = os.path.join(CORPUS, 'manifest.json')
if a.verify:
    old, new = load_json(manifest), digest()
    bad = [k for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
    print(f'{len(new)} ھۆججەت، {len(bad)} ئۆزگەرگەن', *bad, sep='\n')
    raise SystemExit(bool(bad))
if not (a.arabic and a.uyghur):
    ap.error('--arabic ۋە --uyghur كېرەك')
copy_books(a.arabic, a.uyghur)
with ThreadPoolExecutor(6) as pool:
    jobs = {rel: pool.submit(get, url) for rel, url in WEB.items()}
    had = {b: pool.submit(get, HADITH_URL.format(b)) for b in HADITH_BOOKS}
    for rel, j in jobs.items():
        save(rel, j.result())
    for b, j in had.items():
        save(f'hadith/{b}.json.gz', compact(j.result()))
save('manifest.json', json.dumps(digest(), ensure_ascii=False, indent=0).encode())
print('تەييار:', len(load_json(manifest)), 'ھۆججەت')
