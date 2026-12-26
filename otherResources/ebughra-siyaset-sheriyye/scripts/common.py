"""Shared helpers: paths, normalisation, Quran, hadith and book access. Standard library only."""
import functools
import gzip
import json
import os
import re
import sys
import unicodedata

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, 'corpus')
INVISIBLE = re.compile('[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]')
MARKS = re.compile('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
HARAKAT = re.compile('[\u064b-\u0652\u0670]')
DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
HADITH_BOOKS = {
    'bukhari': 'سەھىھۇلبۇخارىي', 'muslim': 'سەھىھ مۇسلىم', 'abudawud': 'سۇنەن ئەبۇ داۋۇد',
    'tirmidhi': 'سۇنەن تىرمىزىي', 'nasai': 'سۇنەن نەسائىي', 'ibnmajah': 'سۇنەن ئىبنى ماجە',
    'malik': 'مۇۋەتتا مالىك'}


def clean(s):
    """Remove invisible marks and collapse whitespace; keep every haraka."""
    return re.sub(r'\s+', ' ', INVISIBLE.sub('', s)).strip()


def key(s):
    """Comparison form: like clean(), but with harakat in canonical order (shadda+fatha == fatha+shadda)."""
    return clean(unicodedata.normalize('NFC', s))


def bare(s):
    """Search form: no harakat, unified alef/hamza carriers, no punctuation."""
    s = MARKS.sub('', clean(s)).translate(DIGITS)
    s = re.sub('[أإآٱ]', 'ا', s).replace('ى', 'ي').replace('ی', 'ي')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', s)).strip().lower()


def load_json(path):
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


@functools.lru_cache(None)
def quran(kind='simple'):
    out = {}
    with open(os.path.join(CORPUS, 'quran', f'{kind}.txt'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'(\d+)\|(\d+)\|(.*)', line)
            if m:
                text = clean(m[3].replace('۞', '').replace('۩', ''))
                if m[2] == '1' and m[1] not in ('1', '9') and kind != 'ug.saleh':
                    text = text.split(' ', 4)[4]  # Tanzil puts the basmala in front of verse 1; it is not part of it
                out[int(m[1]), int(m[2])] = text
    return out


@functools.lru_cache(None)
def hadith(book):
    with gzip.open(os.path.join(CORPUS, 'hadith', f'{book}.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


@functools.lru_cache(None)
def books():
    return load_json(os.path.join(CORPUS, 'books.json'))


@functools.lru_cache(None)
def book_files(slug, raw=False):
    folder = os.path.join(CORPUS, books()[slug]['path'])
    if books()[slug]['lang'] == 'ug':
        folder = os.path.join(folder, 'raw_chapters' if raw else 'chapters')
    out = []
    for name in sorted(os.listdir(folder)):
        if name.endswith('.md') and 'الفهرس' not in name:
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                out.append((name, f.read()))
    return out


def printed(slug, page):
    """File page -> page number printed in the book (offsets measured from the running headers)."""
    if page is None:
        return None
    off = next((o for start, o in reversed(books()[slug].get('page_offset', [])) if page >= start), 0)
    return page - off


def book_text(name, text, slug):
    """Yield (printed page, heading, paragraph)."""
    page, head = None, name[:-3]
    text = re.sub(r'\A---\n.*?\n---\n', '', text, flags=re.S)
    buf = []
    for line in text.split('\n') + ['']:
        m = re.match(r'<!--\s*page:?\s*(\d+)\s*-->', line)
        if m or not line.strip() or line.startswith('#'):
            if buf:
                yield page, head, ' '.join(buf)
                buf = []
            if m:
                page = printed(slug, int(m[1]))
            elif line.startswith('#'):
                head = line.strip('# ').strip()
        elif not line.startswith('<!--'):
            buf.append(line.strip())


def find_in_book(slug, fragment, raw=False):
    """First place where the fragment stands verbatim (whitespace aside)."""
    want = key(fragment)
    for name, text in book_files(slug, raw):
        flat = key(re.sub(r'<!--.*?-->', ' ', text))
        if want in flat:
            for page, head, par in book_text(name, text, slug):
                if want[:40] in key(par):
                    return {'file': name, 'page': page, 'heading': head}
            return {'file': name, 'page': None, 'heading': name[:-3]}
    return None
