"""Import a professor-authorized Google Scholar CSV to the reviewable bibliography JSON. No scraping."""
from pathlib import Path
import argparse,csv,json,re
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('csv_file',type=Path);p.add_argument('--apply',action='store_true',help='Actually replace imported list; then review git diff and open a PR.');a=p.parse_args()
with a.csv_file.open(encoding='utf-8-sig',newline='') as f:
 rows=csv.DictReader(f);records=[];seen=set()
 for raw in rows:
  r={str(k).strip().lower():str(v or '').strip() for k,v in raw.items()};title=r.get('title','');key=re.sub(r'\W+','',title.lower())
  if not title or key in seen:continue
  seen.add(key);year=r.get('publication year') or r.get('year') or '';doi=(r.get('doi') or '').removeprefix('https://doi.org/').lower()
  if doi and not re.fullmatch(r'10\.\d{4,9}/[^\s<>]+',doi):raise ValueError('Invalid DOI: '+doi)
  records.append(dict(title=title,authors=r.get('authors') or r.get('author') or '',journal=', '.join(v for v in [r.get('publication') or r.get('journal'),r.get('volume'),r.get('pages'),year] if v),year=int(year) if year.isdigit() else 0,doi=doi,keywords=r.get('keywords',''),imported=True))
if not records:raise SystemExit('No titled records. Check the CSV headers.')
print(f'{len(records)} unique title records; verify author identity and scope before approval.')
if a.apply:
 dest=ROOT/'content/bibliography.json';d=json.loads(dest.read_text(encoding='utf-8'));d['imported']=records;dest.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');print('Updated draft bibliography. Review git diff; do not push directly to main.')
else:print('Dry run only. Add --apply to write the reviewed import.')
