#!/usr/bin/env python3
"""Country dossier: fill what official APIs give, list what must still be found, check the result.

  country_facts.py SYR -o syr.json        ISO3 code; downloads World Bank, WGI and UNHCR figures
  country_facts.py --check syr.json       fails while a required field is empty or badly sourced
Standard library only.
"""
import argparse
import datetime
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding='utf-8')
WB = 'https://api.worldbank.org/v2/country/{}/indicator/{}?source={}&format=json&mrnev=1'
INDICATORS = {  # section: {field: (indicator, World Bank source id, unit)}
    'jughrapiye': {'yer_meydani': ('AG.SRF.TOTL.K2', 2, 'km2'), 'terilghu_yer': ('AG.LND.ARBL.ZS', 2, '% of land')},
    'nopus': {'nopus': ('SP.POP.TOTL', 2, 'people'), 'eshish': ('SP.POP.GROW', 2, '%/year'),
              'sheher': ('SP.URB.TOTL.IN.ZS', 2, '%'), 'yash_0_14': ('SP.POP.0014.TO.ZS', 2, '%'),
              'omur': ('SP.DYN.LE00.IN', 2, 'years'), 'sawat': ('SE.ADT.LITR.ZS', 2, '% of adults')},
    'iqtisad': {'gdp': ('NY.GDP.MKTP.CD', 2, 'current US$'), 'gdp_jan_beshi': ('NY.GDP.PCAP.CD', 2, 'current US$'),
                'gdp_ppp': ('NY.GDP.MKTP.PP.CD', 2, 'current intl $'), 'gdp_eshish': ('NY.GDP.MKTP.KD.ZG', 2, '%'),
                'pul_pahallighi': ('FP.CPI.TOTL.ZG', 2, '%'), 'ishsizliq': ('SL.UEM.TOTL.ZS', 2, '% (ILO model)'),
                'eksport': ('NE.EXP.GNFS.ZS', 2, '% of GDP'), 'tashqi_qerz': ('DT.DOD.DECT.CD', 2, 'current US$')},
    'mudapie': {'herbiy_chiqim': ('MS.MIL.XPND.GD.ZS', 2, '% of GDP (SIPRI)'), 'qoral_kuch': ('MS.MIL.TOTL.P1', 2, 'people')},
    'bashqurush': {'hokumet_unumi': ('GOV_WGI_GE.EST', 3, '-2.5..2.5'), 'qanun': ('GOV_WGI_RL.EST', 3, '-2.5..2.5'),
                   'chiriklik_kontrol': ('GOV_WGI_CC.EST', 3, '-2.5..2.5'), 'siyasiy_muqimliq': ('GOV_WGI_PV.EST', 3, '-2.5..2.5')}}
BY_HAND = {  # figures and descriptions that need a researcher; every one is required
    'jughrapiye': ['chegra_we_qoshnilar', 'istratigiyelik_orun', 'su_we_bayliq'],
    'nopus': ['etnik_terkib', 'din_we_mezheb', 'til'],
    'siyaset': ['tuzum_we_asasiy_qanun', 'rehberler', 'asasiy_partiye_we_kuchler', 'eng_axirqi_saylam_yaki_almishish'],
    'ichki_ziddiyet': ['asasiy_ziddiyetler', 'qoralliq_guruppilar', 'kontrol_qilinghan_rayonlar', 'olum_yarilinish_sani', 'jawabkarliq_we_adalet'],
    'tashqi_munasiwet': ['ittipaqdash_we_reqib', 'chetel_eskiri', 'jaza_tedbiri', 'xitay_bilen_munasiwet'],
    'tarix': ['muhim_burulushlar'],
    'uyghur_baghlinishi': ['uyghurlar_we_sherqiy_turkistan_meydani']}
STALE = 3


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def world_bank(iso, item):
    section, field, (code, source, unit) = item
    url = WB.format(iso, code, source)
    base = {'unit': unit, 'source': 'World Bank ' + code, 'url': url, 'tier': 1}
    try:
        row = get(url)[1][0]
        year = int(row['date'])
        out = {**base, 'value': row['value'], 'year': year, 'snippet': f'"date":"{year}","value":{json.dumps(row["value"])}', 'status': 'collected'}
        if datetime.date.today().year - year > STALE:
            out['warning'] = f'{year}-يىلنىڭ سانى، كونا. يېڭىراق مەنبە ئىزدەڭ'
    except Exception as e:
        out = {**base, 'value': None, 'status': 'missing', 'reason': f'API: {type(e).__name__}. باشقا مەنبەدىن تېپىڭ'}
    return section, field, out


def unhcr(iso, side):
    y = datetime.date.today().year
    url = f'https://api.unhcr.org/population/v1/population/?limit=20&yearFrom={y - 4}&yearTo={y}&{side}={iso}'
    try:
        row = max(get(url)['items'], key=lambda r: r['year'])
        keys = ('refugees', 'asylum_seekers', 'returned_refugees', 'idps', 'returned_idps')
        note = {'warning': 'يىل تېخى تۈگىمىگەن، يېرىم يىللىق سان؛ 0 «مەلۇمات يوق» مۇ بولۇشى مۇمكىن'} if row['year'] == y else {}
        return {**note, 'value': {k: int(row[k] or 0) if str(row[k]).isdigit() else None for k in keys}, 'year': row['year'], 'unit': 'people',
                'source': 'UNHCR Refugee Data Finder', 'url': url, 'tier': 1, 'status': 'collected'}
    except Exception as e:
        return {'value': None, 'status': 'missing', 'reason': f'API: {type(e).__name__}', 'url': url}


def build(iso):
    d = {'country': iso, 'collected': datetime.date.today().isoformat(), 'sections': {}}
    todo = [(s, f, v) for s, fs in INDICATORS.items() for f, v in fs.items()]
    with ThreadPoolExecutor(8) as pool:
        for s, f, v in pool.map(lambda i: world_bank(iso, i), todo):
            d['sections'].setdefault(s, {})[f] = v
        moves = {'chiqqan_musapir': pool.submit(unhcr, iso, 'coo'), 'qobul_qilghan_musapir': pool.submit(unhcr, iso, 'coa')}
        d['sections']['kochush'] = {k: v.result() for k, v in moves.items()}
    for s, fs in BY_HAND.items():
        for f in fs:
            d['sections'].setdefault(s, {})[f] = {'value': None, 'status': 'missing', 'sources': []}
    return d


def check(d):
    bad, soft = [], []
    for s, fs in d['sections'].items():
        for f, v in fs.items():
            name, st = f'{s}.{f}', v.get('status')
            if st == 'unavailable':
                if not v.get('reason') or len(v.get('searched', [])) < 2:
                    bad.append(f'{name}: «تېپىلمىدى» دېيىش ئۈچۈن reason ۋە كەم دېگەندە 2 searched كېرەك')
                continue
            if v.get('value') in (None, '', []):
                bad.append(f'{name}: قۇرۇق')
                continue
            if st != 'verified' or not v.get('verified_by') or v.get('verified_by') == v.get('collected_by', 'country_facts.py'):
                bad.append(f'{name}: مۇستەقىل تەستىقلانمىغان')
            src = v.get('sources') or [v]
            if not all(x.get('url') for x in src):
                bad.append(f'{name}: ئۇلانما يوق')
            if s == 'ichki_ziddiyet' and len({x.get('url', '').split('/')[2] for x in src if '//' in x.get('url', '')}) < 2:
                bad.append(f'{name}: زىددىيەت ئۇچۇرى ئۈچۈن 2 مۇستەقىل مەنبە كېرەك')
            if not v.get('year'):
                bad.append(f'{name}: يىل يوق')
            if v.get('warning'):
                soft.append(f"{name}: {v['warning']}")
    return bad, soft


ap = argparse.ArgumentParser()
ap.add_argument('iso', nargs='?')
ap.add_argument('-o', '--out')
ap.add_argument('--check')
a = ap.parse_args()
if a.check:
    with open(a.check, encoding='utf-8-sig') as fh:
        bad, soft = check(json.load(fh))
    for label, xs in (('خاتالىق', bad), ('ئاگاھلاندۇرۇش', soft)):
        print(f'{label}: {len(xs)}', *(' - ' + x for x in xs), sep='\n')
    sys.exit(bool(bad))
if not a.iso or not a.out:
    ap.error('ISO3 كودى ۋە -o كېرەك')
data = build(a.iso.upper())
with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
    json.dump(data, fh, ensure_ascii=False, indent=1)
got = [v for fs in data['sections'].values() for v in fs.values()]
print(a.out, '| تېپىلدى:', sum(v['status'] == 'collected' for v in got), '| ئىزدەش كېرەك:', sum(v['status'] == 'missing' for v in got))
for s, fs in data['sections'].items():
    for f, v in fs.items():
        print(f"{s}.{f}: {v.get('value')} ({v.get('year', '-')}) {v.get('warning') or v.get('reason') or ''}")
