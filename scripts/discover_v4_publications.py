#!/usr/bin/env python3
"""Weekly review queue. No automatic publication, no AI-generated summaries."""
import argparse, json, os, sys, time, re
from datetime import date,timedelta,datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'content'
def norm(s):return re.sub(r'[^a-z0-9]+','',str(s).lower())
def doi_ok(s):return bool(re.fullmatch(r'10\.\d{4,9}/[^\s<>]+',s))
def dump(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def read_json(p,default):return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def fetch(url,email):
 for i in range(3):
  try:
   with urlopen(Request(url,headers={'User-Agent':f'MSCC-Research-Discovery/1.0 ({email or "https://www.mscc-researchgroup.com/"})','Accept':'application/json'}),timeout=35) as r:return json.load(r)
  except HTTPError as ex:
   if ex.code not in (429,500,502,503,504) or i==2:raise
   delay=ex.headers.get('Retry-After','');time.sleep(min(60,int(delay)) if delay.isdigit() else 5*(i+1))
  except (URLError,TimeoutError):
   if i==2:raise
   time.sleep(5*(i+1))

PI_ORCID="0000-0001-7007-357X"

def identify(a):
 fam=norm(a.get('family',''));given=norm(a.get('given',''))
 orcid=a.get('ORCID','').rstrip('/').split('/')[-1].upper()
 return orcid==PI_ORCID or (not orcid and fam=='alsaadi' and given.startswith('a'))

def convert(items,known):
 out=[];seen=set();known_titles={norm(p['title']):p for p in known};known_doi={p.get('doi','').lower() for p in known if p.get('doi')}
 for p in items:
  doi=p.get('DOI','').lower();title=(p.get('title') or [''])[0];authors=p.get('author') or [];journal=(p.get('container-title') or [''])[0]
  matching=[a for a in authors if identify(a)]
  if not doi_ok(doi) or not title or not journal or not matching or p.get('type')!='journal-article' or doi in known_doi or doi in seen:continue
  dates=(p.get('published') or p.get('published-online') or p.get('published-print') or {}).get('date-parts',[])
  parts=dates[0] if dates else [];year=parts[0] if parts else None
  if not isinstance(year,int) or not 1900<=year<=date.today().year+1:continue
  names=', '.join(' '.join(filter(None,[a.get('given',''),a.get('family','')])) for a in authors)
  if not names:continue
  aff=[x.get('name','') for a in matching for x in a.get('affiliation',[])];kfupm=any('king fahd university' in a.lower() or 'kfupm' in a.lower() for a in aff)
  existing=known_titles.get(norm(title));text=title.lower();keys=' '.join(x for x in ['dft','raman','sers','spectroscopy','catalysis','hydrogen','materials','adsorption','battery','co2','computational'] if x in text)
  out.append({'doi':doi,'title':title,'authors':names,'journal':f'{journal}, {p.get("volume", "")} {p.get("article-number") or p.get("page", "")} ({year})'.replace('  ',' ').strip(),'year':year,'keywords':keys,'matching_author_affiliations':aff,'matching_author_orcids':[a.get('ORCID') for a in matching if a.get('ORCID')],'verified_pi_orcid_in_metadata':any(a.get('ORCID','').rstrip('/').split('/')[-1].upper()==PI_ORCID for a in matching),'review_reason':'Existing citation — possible DOI enrichment' if existing else 'New candidate — verify group authorship and scope','kfupm_affiliation_in_metadata':kfupm,'source':'https://doi.org/'+doi});seen.add(doi)
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'review/publication-candidates.json');ap.add_argument('--fixture',type=Path,help='Offline test fixture, not a live search');args=ap.parse_args()
 known=read_json(DATA/'bibliography.json',{})['publications'];email=os.getenv('CROSSREF_MAILTO','');start=(date.today()-timedelta(days=365)).isoformat();end=(date.today()+timedelta(days=90)).isoformat()
 if args.fixture:items=json.loads(args.fixture.read_text())
 else:
  params={'query.author':'Abdulaziz A Al-Saadi','filter':f'from-pub-date:{start},until-pub-date:{end},type:journal-article','rows':100,'sort':'published','order':'desc'}
  if email:params['mailto']=email
  items=fetch('https://api.crossref.org/works?'+urlencode(params),email)['message']['items']
  # Complement fuzzy author search with the PI's KFUPM-verified ORCID.
  by_id={k:v for k,v in params.items() if k!='query.author'};by_id['filter']+=',orcid:'+PI_ORCID
  items=fetch('https://api.crossref.org/works?'+urlencode(by_id),email)['message']['items']+items
 candidates=convert(items,known);payload={'source':'Offline test fixture' if args.fixture else 'Crossref REST API','checked_at':datetime.now(timezone.utc).isoformat(),'query_window':[start,end],'review_required':True,'records_scanned':len(items),'candidates':candidates};dump(args.output,payload)
 report=args.output.with_suffix('.md');lines=['# MSCC publication review queue','',f'Source: {payload["source"]} | {len(items)} records examined | {len(candidates)} candidates','', 'Name matching is approximate; missing affiliation is not proof of identity. Confirm the author, KFUPM affiliation, DOI, status and relevance to MSCC. No record is published automatically. The two searches are capped at 100 returned records each and are not exhaustive. Matching ORCID improves identity confidence but does not establish MSCC ownership.','']
 for c in candidates:lines+=['## '+c['title'],c['authors'],c['journal'],c['source'],c['review_reason']+' | KFUPM in matching author metadata: '+str(c['kfupm_affiliation_in_metadata'])+' | Verified PI ORCID: '+str(c['verified_pi_orcid_in_metadata']),'']
 report.write_text('\n'.join(lines),encoding='utf-8');print(f'{len(candidates)} candidates; review {args.output} and {report}.')
if __name__=='__main__':main()
