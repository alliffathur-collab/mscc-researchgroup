#!/usr/bin/env python3
"""Build reviewed JSON into public HTML. Does not modify source content or assets."""
from pathlib import Path
from copy import deepcopy
import argparse, hashlib, html, json, re, shutil
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
DOMAIN='https://www.mscc-researchgroup.com/'
SECTIONS=['home','about','research','research-intelligence','publications','people','media','contact','footer']
def read(name):return json.loads((ROOT/'content'/f'{name}.json').read_text(encoding='utf-8'))
def text(x):return str(x or '')
def esc(x):return html.escape(text(x),quote=True)
def link(x,default='#'):
 x=text(x).strip()
 if not x:return default
 if re.match(r'^(https?://|mailto:|tel:|#)',x,re.I):return x
 if not re.match(r'^[a-z][a-z0-9+.-]*:',x,re.I) and not x.startswith('//') and not any(c in x for c in '\\<>') and '..' not in x.split('/'):return x
 raise ValueError(f'Unsafe URL: {x[:120]}')
def photo(x):
 x=link(x,'');return x.removeprefix(DOMAIN) if x.startswith(DOMAIN+'assets/') else x.lstrip('/') if x.startswith('/assets/') else x
def pid(p):return 'profile-'+hashlib.sha256(p['name'].encode()).hexdigest()[:14]
def paperid(p):return 'paper-'+hashlib.sha256(p['title'].encode()).hexdigest()[:14]
def tag(s,name,cls=None,txt=None,**attrs):
 n=s.new_tag(name,attrs=attrs)
 if txt is not None:n.string=text(txt)
 if cls:n['class']=cls
 return n
def attach(s,parent,name,cls,txt):
 n=tag(s,name,cls,txt);parent.append(n);return n
PROFILE_ICONS={'Google Scholar': '<svg fill="none" viewbox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">\n<path d="M12 3L1 9L5 11.18V17.18L12 21L19 17.18V11.18L21 10.09V17H23V9L12 3Z" fill="currentColor"></path>\n<path d="M12 12.5L5 9L12 5.5L19 9L12 12.5Z" fill="currentColor" opacity="0.7"></path>\n</svg>', 'LinkedIn': '<svg fill="none" viewbox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">\n<path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.32 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.79M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77z" fill="currentColor"></path>\n</svg>'}
def profile_links(s,p):
 box=tag(s,'div','person-links')
 for l in p.get('links',[]):
  label=l.get('label','Profile');kind='Google Scholar' if 'scholar' in label.lower() else 'LinkedIn' if 'linkedin' in label.lower() else label
  a=tag(s,'a',None,href=link(l.get('href')),target='_blank',rel='noopener noreferrer',**{'aria-label':p['name']+' — '+kind})
  if kind in PROFILE_ICONS:a.append(BeautifulSoup(PROFILE_ICONS[kind],'html.parser').svg)
  a.append(' '+label);box.append(a)
 return box
def people_card(s,p):
 a=tag(s,'div' if p['category']=='alumni' else 'article','alumni-item' if p['category']=='alumni' else 'person-card',**{'data-category':p['category']})
 if p['category']=='alumni':
  for k,v in [('name','name'),('degree','role'),('thesis','topic')]:attach(s,a,'span','alumni-'+k,p.get(v,''))
  if p.get('links'):a.append(profile_links(s,p))
  return a
 portrait=tag(s,'div','portrait');a.append(portrait);attach(s,portrait,'span','portrait-fallback',''.join(w[0] for w in p['name'].split()[:2]).upper())['aria-hidden']='true'
 if p.get('photo'):portrait.append(tag(s,'img','profile-photo',src=photo(p['photo']),alt=p['name'],loading='lazy'))
 body=tag(s,'div','person-body');a.append(body)
 for k in ['name','role','thesis']:attach(s,body,'div','person-'+k,p.get('topic' if k=='thesis' else k,''))
 tags=tag(s,'div','person-tags');body.append(tags)
 for x in text(p.get('tags')).split(','):
  if x.strip():attach(s,tags,'span','tag',x.strip())
 body.append(profile_links(s,p))
 return a
def abs_asset(x):return x if re.match(r'^https?://',x) else '/'+x.lstrip('/')
def directory(s,people):
 t=s.select_one('template[data-preview-page="people/"] main')
 if not t:return
 for x in list(t.select('h2,.ri-catalog')):x.decompose()
 for cat,label in [('pi','Principal investigator'),('postdoc','Postdoctoral fellows'),('grad','Graduate students'),('alumni','Alumni')]:
  attach(s,t,'h2',None,label);g=tag(s,'div','ri-catalog');t.append(g)
  for p in people:
   if p['category']!=cat:continue
   c=tag(s,'article','ri-card',id=p['id']);g.append(c);attach(s,c,'h3',None,p['name']);attach(s,c,'p','ri-note',p['role']);attach(s,c,'p',None,p.get('topic',''))
   if p.get('links'):c.append(profile_links(s,p))
def catalogue(s,records):
 g=s.select_one('#pub-list');g.clear()
 for p in records:
  a=tag(s,'article','publication-card',id=p['id'],**{'data-keywords':text(p.get('keywords'))});g.append(a);d=tag(s,'div','pub-info');a.append(d)
  for cls,key,name in [('pub-title','title','h4'),('pub-authors','authors','p'),('pub-journal','journal','p')]:attach(s,d,name,cls,p.get(key,''))
  if p.get('doi'):d.append(tag(s,'a',None,'DOI ↗',href='https://doi.org/'+p['doi'],rel='noopener noreferrer',target='_blank'))
def rebuild(s):
 d=json.loads(s.select_one('#ri-data').string);fields={}
 for name in SECTIONS:fields.update(read(name))
 for n in s.select('[data-edit-field]'):
  k=n['data-edit-field'];v=fields.get(k)
  if v is not None and text(v)!=n.get_text(' ',strip=True):n.clear();n.append(text(v))
  if n.name=='a' and k+'-url' in fields:n['href']=link(fields[k+'-url'])
 for n in s.select('[data-edit-image]'):
  k=n['data-edit-image'];n['src']=photo(fields.get(k,n['src']));n['alt']=text(fields.get(k+'-alt',n.get('alt')))
 video=s.select_one('#research-hero-video')
 video.select_one('source')['src']=photo(fields.get('hero-video','assets/hero/mscc-research-perspective.mp4'))
 video['poster']=photo(fields.get('hero-video-poster') or 'assets/hero/hero-video-poster.webp')
 people=read('profiles')['people'];bibli=read('bibliography');records=bibli['publications'];imported=bibli.get('imported',[]);removed=bibli.get('removed',[])
 for p in people:
  if not p.get('name') or p.get('category') not in ['pi','postdoc','grad','alumni']:raise ValueError('Invalid profile')
  p['id']=p.get('id') or pid(p);p['photo']=photo(p.get('photo'));p['tags']=text(p.get('tags'))
  for l in p.get('links',[]):link(l.get('href'))
 if len({p['id'] for p in people})!=len(people):raise ValueError('Duplicate profile IDs')
 for p in records+imported:
  if not p.get('title'):raise ValueError('Publication title is required')
  p['id']=p.get('id') or paperid(p)
  if p.get('doi') and not re.fullmatch(r'10\.\d{4,9}/[^\s<>]+',p['doi']):raise ValueError('Invalid DOI '+p['doi'])
 for p in imported:p['imported']=True
 d.update(people=[p for p in people if p['category']!='alumni']+[p for p in people if p['category']=='alumni'],publications=records,imported=imported,removed=removed)
 for i,card in enumerate(s.select('.research-area-card')):
  if i<len(d['topics']):d['topics'][i]['title']=card.select_one('h4').get_text(' ',strip=True);d['topics'][i]['description']=card.select_one('p').get_text(' ',strip=True)
 d['pillars']=len(s.select('.research-area-card'))
 for g in s.select('.people-grid,.alumni-list'):g.clear()
 for p in d['people']:
  s.select_one('.alumni-list' if p['category']=='alumni' else '.people-grid').append(people_card(s,p))
 catalogue(s,records)
 groups=s.select('.photo-slide .gallery-grid')
 for g in groups:g.clear()
 for p in read('gallery')['photos']:
  ix=int(p['collection'])-1
  if not 0<=ix<len(groups) or not p.get('caption') or not p.get('src'):raise ValueError('Invalid gallery record')
  b=tag(s,'button','gallery-item',type='button',**{'aria-label':'Enlarge photo: '+p['caption']});groups[ix].append(b);b.append(tag(s,'img',src=photo(p['src']),alt=p['caption'],loading='lazy',decoding='async'));attach(s,b,'div','gallery-overlay','↗')
 s.select_one('#ri-data').string=json.dumps(d,ensure_ascii=False).replace('<','\\u003c')
 directory(s,d['people'])
 # regenerate research subpages from the reviewed homepage instead of stale preview snapshots
 for i,t in enumerate(s.select('template[data-preview-page^="research/"]')):
  main=t.select_one('main');path=t['data-preview-page'];main.clear()
  if path=='research/':
   attach(s,main,'h1',None,s.select_one('#research .section-title').get_text(' ',strip=True));attach(s,main,'p','ri-lead',s.select_one('[data-edit-field="research-03"]').get_text(' ',strip=True))
   for topic in d['topics']:main.append(tag(s,'h2',None,topic['title']));attach(s,main,'p',None,topic['description']);main.append(tag(s,'a',None,'Explore topic ↗',href='/'+topic['path']))
  else:
   topic=next((x for x in d['topics'] if x['path']==path),None)
   if not topic:continue
   attach(s,main,'h1',None,topic['title']);attach(s,main,'p','ri-lead',topic['description']);attach(s,main,'h2',None,'Related featured research')
   for p in records:
    if topic['key'] in p.get('topics',[]) or any(k.lower() in (p['title']+' '+text(p.get('keywords'))).lower() for k in topic['match']):
     c=tag(s,'article','ri-card');main.append(c);attach(s,c,'h3',None,p['title']);attach(s,c,'p',None,p.get('journal'));c.append(tag(s,'a',None,'View record ↗',href='/#'+p['id']))
 t=s.select_one('template[data-preview-page="people/principal-investigator/"] main')
 if t:
  t.clear();p=next((p for p in people if p['category']=='pi'),None)
  if p:
   attach(s,t,'h1',None,p['name']);attach(s,t,'p','ri-lead',p['role']);attach(s,t,'p',None,p.get('topic'));attach(s,t,'p',None,p.get('tags'))
   for l in p.get('links',[]):
    para=tag(s,'p');t.append(para);para.append(tag(s,'a',None,l['label']+' ↗',href=link(l['href'])))
 return d

def page_head(s,path,title,css):
 head=BeautifulSoup('<head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/></head>','html.parser')
 for node in s.head.select('title, meta[name="description"], meta[property^="og:"], meta[name^="twitter:"], link[rel="canonical"], link[rel="icon"], link[rel="apple-touch-icon"], script[type="application/ld+json"]'):
  head.head.append(deepcopy(node))
 page_title=title+' | MSCC Research Group';url=DOMAIN+path
 head.title.string=page_title
 for selector in ['meta[property="og:title"]','meta[name="twitter:title"]']:head.select_one(selector)['content']=page_title
 head.select_one('meta[property="og:url"]')['content']=url
 head.select_one('link[rel="canonical"]')['href']=url
 style=head.new_tag('style');style.string=css;head.head.append(style)
 return str(head.head)

def render(out):
 s=BeautifulSoup((ROOT/'_mscc/template.html').read_text(encoding='utf-8'),'html.parser');d=rebuild(s)
 out.mkdir(parents=True,exist_ok=True)
 # Render actual, crawlable topic and directory pages; retain homepage interaction.
 css='\n'.join(x.string or '' for x in s.select('style'))
 for t in s.select('template[data-preview-page]'):
  path=t['data-preview-page'];body=BeautifulSoup(t.decode_contents(),'html.parser');title=body.select_one('h1').get_text(' ',strip=True) if body.select_one('h1') else 'MSCC research'
  for a in body.select('a[href]'):
   h=a['href'];a['href']='/'+h[2:] if h.startswith('./') else '/'+h if h.startswith(('research/','people/','publications/')) else h
  for im in body.select('img[src]'):im['src']=abs_asset(im['src'])
  dest=out/path/'index.html';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(f'<!doctype html><html lang="en" data-theme="dark">{page_head(s,path,title,css)}<body>{body}</body></html>',encoding='utf-8')
  t.decompose()
 # public pages link to the authenticated CMS, not the preview password gate.
 s.select_one('#admin-open').name='a';s.select_one('#admin-open')['href']='admin/';s.select_one('#admin-open').attrs.pop('type',None);s.select_one('#admin-open').string='Member workspace ↗'
 # Remove inline preview page interception and disable demo unlock. Retain inert DOM for shared script dependencies.
 scripts=s.select('script');scripts[3].decompose();js=scripts[4].string
 js=js.replace("let removed=new Set(),indexed=[],imported=[]", "let removed=new Set(data.removed||[]),indexed=[],imported=data.imported||[]")
 js=js.replace("const demoPass='MSCC2026';", "const demoPass=null;")
 js=re.sub(r"\$\('#admin-open'\)\.onclick=\(\)=>\{admin\.showModal\(\);admin\.scrollTop=0\};",'',js)
 js=re.sub(r"\$\('#admin-open'\)\.onclick=\(\)=>\{lockEditor\(\);admin\.showModal\(\);admin\.scrollTop=0;\$\('#admin-password'\)\.focus\(\)\};",'',js)
 js=js.replace("if($('#admin-password').value!==demoPass)","if(true)")
 scripts[4].string=js
 s.select_one('#admin-unlock p').string='This preview editor is disabled on the published site. Use the Member workspace link to sign in through GitHub.'
 s.select_one('#admin-dialog')['hidden']='';s.select_one('#admin-dialog')['inert']=''
 # Use the public root catalogue; individual links from subpages also resolve there.
 (out/'index.html').write_text(str(s),encoding='utf-8')
 pub=out/'publications';pub.mkdir(exist_ok=True)
 rows=''.join(f'<article class="ri-card"><h2>{esc(p["title"])}</h2><p>{esc(p.get("authors"))}</p><p>{esc(p.get("journal"))}</p>'+ (f'<a href="https://doi.org/{esc(p["doi"])}">DOI ↗</a>' if p.get('doi') else '')+'</article>' for p in d['publications'])
 (pub/'index.html').write_text(f'<!doctype html><html lang="en" data-theme="dark">{page_head(s,"publications/","Featured publications",css)}<body><div class="ri-wrap"><header class="ri-header"><a href="/">MSCC / KFUPM</a><a href="/#publications">Interactive catalogue ↗</a></header><main><h1>Featured publications</h1><p>Reviewed website records. The homepage also offers an automatically retrieved Crossref author index.</p><div class="ri-catalog">{rows}</div></main></div></body></html>',encoding='utf-8')
 paths=['','research/','research/molecular-spectroscopy/','research/computational-chemistry/','research/materials-design/','people/','people/principal-investigator/','publications/']
 (out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+DOMAIN+p+'</loc></url>' for p in paths)+'</urlset>',encoding='utf-8')
 (out/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: '+DOMAIN+'sitemap.xml\n',encoding='utf-8')
 for name in ['assets','admin']:
  if (ROOT/name).exists():shutil.copytree(ROOT/name,out/name,dirs_exist_ok=True)
 for name in ['CNAME','404.html']:
  if (ROOT/name).exists():shutil.copy2(ROOT/name,out/name)
 from xml.etree.ElementTree import Element,SubElement,ElementTree
 rss=Element('rss',version='2.0');channel=SubElement(rss,'channel');SubElement(channel,'title').text='MSCC featured research';SubElement(channel,'link').text=DOMAIN+'publications/';SubElement(channel,'description').text='Reviewed MSCC publication records'
 for paper in sorted(d['publications'],key=lambda p:(p.get('year') or 0,str(p.get('date') or '')),reverse=True):
  item=SubElement(channel,'item');SubElement(item,'title').text=paper['title'];url='https://doi.org/'+paper['doi'] if paper.get('doi') else DOMAIN+'#'+paper['id'];SubElement(item,'link').text=url;SubElement(item,'guid').text=url;SubElement(item,'description').text=text(paper.get('journal'))
 ElementTree(rss).write(out/'assets/rss.xml',encoding='utf-8',xml_declaration=True)
 (out/'.nojekyll').touch()
 print(f'Built {len(d["people"])} profiles and {len(d["publications"])} featured papers into {out}')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',default='_site');args=p.parse_args();out=(ROOT/args.output).resolve();assert out!=ROOT,'Use separate output folder';render(out)
