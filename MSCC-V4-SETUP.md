# MSCC Reborn V4.1 — Collaborative Research Intelligence & Video

This is an overlay for the **existing** MSCC GitHub repository. It contains the last V3.2 design, eight supplied photographs, a 1080p muted hero video and poster, updated alumni profile links, reviewed profile changes, content files, an HTML builder, a browser CMS configuration template, and GitHub Actions. It does not contain the existing photo folders or change DNS. It does not include passwords or API tokens. Review local changes before installing: the source is the last shared V3.2, not unshared edits in VS Code.

## 1. Install and review locally (PowerShell)

1. Confirm you are in the MSCC repository with `git status` and `git remote -v`. Back up the entire existing folder. Ensure there are no unintended local changes. Extract the overlay into that folder, retaining all existing `assets/gallery`, `assets/image`, `assets/hero`, `CNAME` and other original files. Do not delete the old homepage yet; the new builder produces `_site/index.html`.
2. Create a feature branch: `git switch -c mscc-v4-collaboration`.
3. Run:

```powershell
py -3 -m pip install -r requirements-mscc.txt
py -3 scripts/configure_admin.py
py -3 scripts/build_mscc.py
py -3 -m http.server 8000 --directory _site
```

Open `http://localhost:8000` in a browser. Verify all old images, all eight new images, the 23-photo gallery, publications, Alumni, contact links and `/admin/`. Stop server with Ctrl+C. Configure_admin uses the existing GitHub origin; it does not access GitHub or need a token. The supplied site and workflow assume the existing custom domain and `main` publishing branch.

## 2. Member collaboration without an OAuth server

The default admin page links to authenticated GitHub web editing for every content file. Members sign in with individual GitHub accounts; they can propose changes via forks or branches and upload media. They must submit a pull request, not commit to main. This fallback is functional after repository configuration, but edits raw JSON rather than visual form controls. Do not ask members to use a shared password.

## 3. Enable the visual CMS (Decap)

A real visual editor needs a Decap-compatible GitHub OAuth service. The supplied `admin/config.template.yml` uses GitHub backend and `publish_mode: editorial_workflow`. Use an administrator-controlled HTTPS OAuth proxy following https://decapcms.org/docs/github-backend/ and https://decapcms.org/docs/backends-overview/ (or a supported hosted provider with its documented configuration; hosted services may charge). Configure a GitHub OAuth application with the proxy's exact callback URL and keep its client secret solely in the proxy's secret store. Never add the secret to the repository. Each member needs appropriate GitHub access. Then run:

```powershell
py -3 scripts/configure_admin.py --oauth-base-url https://YOUR-REAL-OAUTH-PROXY
py -3 scripts/build_mscc.py
```

Replace the example with the actual HTTPS proxy origin, using `/auth` endpoint compatibility. `admin/config.yml` and `admin/settings.json` contain public configuration only. The admin landing page then opens `studio.html`, whose CMS script is pinned to Decap 3.20.0. Test the CDN load and login, media upload, draft creation and submission with a test member before enabling group-wide access. The preview password is **not** used on the live site. The OAuth service is not provided or activated by this overlay.

## 4. Protect publishing

In GitHub Settings → Collaborators and teams, invite approved people individually only if needed. In Settings → Rules → Rulesets (or Branches → branch protection), protect `main`, require a pull request and at least one approving review, require review from the designated CODEOWNERS, dismiss stale approvals, and require the V4 build check. Do not give members admin/bypass permissions. For public repos, members can instead use the web-editor fork route with no write access. Configure the designated reviewer, e.g. create or extend `.github/CODEOWNERS` with `* @YOUR_GITHUB_USERNAME` (replace with your actual GitHub username). Verify that the account can approve and merge, and that a test member cannot publish directly. A reviewer cannot approve their own PR; arrange a second trusted reviewer for admin-authored changes if required. GitHub plan and repository type determine which rules are available. Public branches/PRs may be visible before approval; never submit confidential or unpublished research.

## 5. Push and activate deployment

```powershell
git status
git add _mscc content admin scripts/build_mscc.py scripts/configure_admin.py scripts/discover_v4_publications.py scripts/import_scholar_csv.py requirements-mscc.txt assets/gallery/2026-highlights assets/hero/mscc-research-perspective.mp4 assets/hero/hero-video-poster.webp assets/uploads/.gitkeep .github/workflows/mscc-v4-pages.yml .github/workflows/mscc-v4-research-review.yml MSCC-V4-SETUP.md
git diff --cached --stat
git commit -m "Introduce MSCC V4.1 collaborative research intelligence and hero video"
git push -u origin mscc-v4-collaboration
```

Stage any separate CODEOWNERS changes if created. Open a pull request into main. Before merging, go to GitHub Settings → Pages → Build and deployment, select **GitHub Actions** as the publishing source. Keep the existing custom domain in Settings → Pages; do not change DNS. Review existing workflows, particularly any older Pages deployment workflow; disable conflicting deployments and obsolete V3 research-review workflow if installed. Merge the PR after review, then check Actions → MSCC V4 validate and publish. The workflow builds on PRs but publishes only on pushes to main or a manual run on main. It rebuilds and deploys the reviewed JSON, regenerates the permanent pages and sitemap, and copies existing assets. Check the live site and `/admin/`. Protect the `github-pages` environment to main if available.

## 6. Daily use

- Visual CMS (once OAuth is configured): edit a section, save a draft, move it to review. Administrator reviews and merges its GitHub pull request. Do not use the direct Publish control unless the approved GitHub rules permit it and you intend to merge.
- GitHub fallback: edit the relevant JSON file via `/admin/`, choose a new branch and propose changes; administrator reviews and merges. Photo uploads and changed references should be on the same PR. A gallery record's collection `1` is the latest highlights; `2`–`6` is the archived collection. Removing a gallery/profile record hides its reference; unused image binaries are retained for history unless separately removed.
- Website content is now in `content/`. Design changes belong in `_mscc/template.html`, not the old root `index.html` or generated `_site/`. Regenerate locally after edits. Never stage `_site/`, Python caches, or secrets.
- `MSCC V4 weekly publication review`: Monday at 08:23 Saudi time (GitHub schedules may delay). Download the candidate artifact, verify DOI, authors, affiliation and relevance, and add approved records to `content/bibliography.json` through CMS or PR. This is a separate editorial review queue. Live browser discovery remains ORCID-linked Crossref metadata, explicitly marked separately from featured papers; it may be incomplete, cached or unavailable. It does not represent the complete Google Scholar profile or a permanent approved list. No generative chatbot is used.
- For a professor-authorized Google Scholar CSV: `py -3 scripts/import_scholar_csv.py path/to/export.csv` (dry run); add `--apply` to update the imported list in the current branch, then review and submit a PR. Imported records feed the shared index after publishing. Do not scrape Scholar.
- Undo a published mistake by reverting the merged pull request in GitHub and reviewing the revert. GitHub Pages redeploys it.

## Search and social previews

The homepage metadata and structured data are maintained in `_mscc/template.html`. The builder reuses these for public research, people and publication pages, with a page-specific title and canonical URL. Social previews and favicon files are in `assets/brand/` and are copied into the published site during the build. After changing them, rebuild and run `py -3 -m unittest discover -s tests`. Search engines and social platforms may cache earlier previews until they recrawl the site.

## 7. What was tested and what remains

Local build and headless Chromium preview passed the 8/23 gallery visibility, gallery lightbox (actual new photographs), 13 alumni and 10 current profiles, search, counter totals, reduced motion, local preview editor and responsive widths 320/390/1440. Original image URLs and filenames are preserved but old images are not present in this overlay. Browser tests used unavailable-network behavior for external services. CMS OAuth, CDN, real GitHub permissions, scheduled API calls and live GitHub Pages deployment must be verified after configuration. The supplied build is intentionally separate from your current root homepage. No live repository modifications were made.

## V4.1 video and profile changes

The 32-second film is a single 1920 × 1080 H.264 MP4, with no audio track. It uses native autoplay, inline playback and looping; reduced motion and manual pause are supported. The four text captions rotate on their own eight-second timer. The original source film has a distinct opening and closing, so the native loop retains the original visual cut. Replace the video via the `hero-video` field or repository file and the fallback image via `hero-video-poster`. Preserve any prior OAuth settings when regenerating your admin configuration.

Alumni profile links are stored in `content/profiles.json` and regenerated by the builder. Supplied Google redirect URLs are preserved, but their destinations have not been independently verified. Abduljalal and Reem retain their last confirmed graduate roles; Abduljalal’s LinkedIn is added. Missing links are omitted. No other roles changed. The V4.1 preview was tested in embedded Chromium at 1440, 390 and 320 px with actual video playback, looping, independent caption navigation and pause/resume. Original externally hosted images, mobile Safari and live authentication remain to be verified.
