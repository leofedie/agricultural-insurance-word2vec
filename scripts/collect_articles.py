"""Optional data collection. Run from a separate directory, Python 3.10+, pip install requests beautifulsoup4.
The two government feeds are updated regularly. The repository uses a compressed snapshot for reproducible experiments.
Información obtenida del Portal de la Junta de Andalucía. Also Junta de Castilla y León.
Both datasets are CC BY 4.0. See data/SOURCES.txt for the source catalogue links and changes.
"""
import csv
from pathlib import Path
import re
import unicodedata
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import requests

TOPICS = ['Seguros agrarios','Agricultura','Producción agrícola','Agricultura y Cambio Climático',
          'Prevención de inundaciones y gestión de la sequía','Regadíos e infraestructuras agrarias',
          'Agricultura y ganadería','Recuperación por desastres naturales']
AND = 'https://datos.juntadeandalucia.es/api/v0/news/paginated_search'
CYL = 'https://datosabiertos.jcyl.es/web/jcyl/risp/es/sector-publico/notas-prensa/1285018311044-{}.csv'
CUTOFF = '2026-12-11'
CACHE = Path('downloads')

def text(html):
    # Remove layout elements and multimedia. Keep the prose, accents, figures and punctuation.
    soup = BeautifulSoup(html or '', 'html.parser')
    for elem in soup.select('script, style, iframe, video, audio, noscript, figure'):
        elem.decompose()
    for elem in soup.select('br,p,li,div,h2,h3,td'):
        elem.insert_before(' ')
        elem.insert_after(' ')
    s = unicodedata.normalize('NFC', soup.get_text()).replace('\u200b', '').replace('\xad','')
    return ' '.join(s.split())

def andalucia():
    import json
    for i, topic in enumerate(TOPICS):
        page = 0
        while True:
            path = CACHE / f'{i}_{page}.json'
            if not path.exists():
                args = dict(provider='-', topic=topic, order_by='id', size=100, page=page)
                response = requests.get(AND,params=args, timeout=120)
                response.raise_for_status()
                path.write_bytes(response.content)
            data = json.loads(path.read_bytes())
            for a in data['results']:
                uri = (a.get('path') or {}).get('uri', '')
                url = urljoin('https://www.juntadeandalucia.es',uri) if uri else ''
                yield ['AN-'+str(a['id']),text(a['title']),text(a.get('body')),
                       a['publication_date'][:10],'Junta de Andalucía',url,topic]
            page += 1
            if page >= data['pagination']['total_pages']:
                break

def castilla():
    for i in (1,2):
        path = CACHE / f'cyl{i}.csv'
        if not path.exists():
            with requests.get(CYL.format(i),stream=True,timeout=240) as r:
                r.raise_for_status()
                with path.open('wb') as f:
                    for chunk in r.iter_content(262144):
                        f.write(chunk)
        with path.open(encoding='iso8859_15',newline='') as f:
            for row in csv.reader(f,delimiter=';'):
                if len(row)!=18 or not row[2].isdigit():
                    continue
                if 'Agricultura' not in row[6]:
                    continue
                # Some historical IDs are rounded scientific notation. Use the URL identifier instead.
                url = row[17].strip()
                match = re.search(r'/NotaPrensa/(\d+)/',url)
                if not match:
                    raise ValueError('Inspect the original link: '+url)
                date = row[2]
                yield ['CL-'+match[1], text(row[0]), text(row[3]),
                       f'{date[:4]}-{date[4:6]}-{date[6:]}','Junta de Castilla y León',url,row[6]]

def collect():
    CACHE.mkdir(exist_ok=True)
    from itertools import chain
    rows = sorted((r for r in chain(andalucia(),castilla()) if r[3]<=CUTOFF),
                  key=lambda r: (r[0],r[-1]))
    with open('agriculture.csv','w',encoding='utf-8',newline='') as f:
        out = csv.writer(f)
        out.writerow(['article_id','title','body','publication_date','source','url','collection'])
        out.writerows(rows)
    print(f'{len(rows):,} rows, including any overlaps. Cleaning takes place in PySpark.')
if __name__ == '__main__':
    collect()
