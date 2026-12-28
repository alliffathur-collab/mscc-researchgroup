"""Set the repository and OAuth proxy without exposing secrets. Optional GitHub web-editor fallback."""
import argparse,json,re,subprocess
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--repo',help='owner/repository; default: origin remote');p.add_argument('--oauth-base-url',help='HTTPS Decap-compatible OAuth proxy origin. Omit for GitHub web editor only.');p.add_argument('--branch',default='main');args=p.parse_args()
repo=args.repo
if not repo:
 remote=subprocess.check_output(['git','remote','get-url','origin'],cwd=ROOT,text=True).strip();m=re.search(r'github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$',remote);repo=m.group(1) if m else None
if not repo or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo):raise SystemExit('Specify --repo OWNER/REPOSITORY')
if not re.fullmatch(r'[A-Za-z0-9_.-]+',args.branch):raise SystemExit('Unsupported branch name')
url=args.oauth_base_url
if url:
 u=urlparse(url)
 if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:raise SystemExit('Use the HTTPS OAuth proxy base URL; no secrets')
 template=(ROOT/'admin/config.template.yml').read_text();(ROOT/'admin/config.yml').write_text(template.replace('OWNER/REPOSITORY',repo).replace('https://YOUR-OAUTH-PROXY.example',url.rstrip('/')).replace('branch: main','branch: '+args.branch),encoding='utf-8')
else:
 (ROOT/'admin/config.yml').unlink(missing_ok=True)
(ROOT/'admin/settings.json').write_text(json.dumps({'repo':repo,'branch':args.branch,'cmsConfigured':bool(url)},indent=2),encoding='utf-8')
print('Configured',repo,'on',args.branch,'| Decap OAuth' if url else '| GitHub web editor fallback')
