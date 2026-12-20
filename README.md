# Augusta University Political Science Club — Website

A static site for the club's newsletter. No build step, no backend — just HTML, CSS, and a little vanilla JS.

## Structure

```
index.html          Home page
newsletter.html      Newsletter archive
about.html           Mission + leadership
contact.html         Contact info
issues/
  issue-01.html, ...   Generated issue pages (don't hand-edit — see Admin below)
  data/issue-01.json   The actual content behind each issue page
assets/
  css/base.css        Colors, type, resets
  css/components.css  Header, hero, cards, footer, etc.
  css/article.css      Single-issue page layout
  js/nav.js            Mobile menu toggle
  fonts/public-sans/   Self-hosted type (see OFL.txt for license)
  img/favicon.svg      Tab icon
  img/issues/          Uploaded hero/secondary-piece images, per issue
admin/
  server.py            Local-only authoring tool (see Admin below)
```

## Admin: writing and publishing issues

Instead of hand-editing HTML, there's a small local admin tool for writing issues (title, byline, body text, briefs, sources, and optional hero/secondary images) through a form.

```bash
python3 admin/server.py
```

This prints a password and a URL (`http://localhost:8001/admin/`) — open that in a browser, enter the password, and use the form. **Publish** writes:

- `issues/data/issue-0X.json` — the issue's content (source of truth)
- `issues/issue-0X.html` — regenerated from that JSON
- the archive list in `newsletter.html` and the featured card in `index.html` — regenerated from *all* issues' JSON files, newest first

It only runs on your own machine — nothing in `admin/` is part of the live site's functionality (even if it ends up visible on GitHub Pages, there's no server there to answer its requests, so it's inert). The password lives in `admin/.admin-secret`, which is gitignored; delete that file to generate a new one.

**Still review what it generates and commit with git yourself** — publishing doesn't do that automatically.

To hand-edit `newsletter.html` or `index.html` directly instead, keep the `<!-- ISSUES:START -->`/`<!-- FEATURED:START -->` marker comments intact, or the admin tool won't know where to insert generated content next time.

## Things to fill in before launch

Search each page for text in `[brackets]` — those are placeholders, not real content:

- **about.html** — mission statement wording, leadership names/roles
- **contact.html** — real email, meeting day/time/location, social handles
- **index.html** — meeting day/time/location (the latest-issue card is managed by the admin tool, see below)
- **issues/issue-01.html** — still a draft; add a byline and verify facts before calling it final (see the note on the page itself), then set its status to "published" in the admin tool

## Brand colors

Pulled from Augusta University's own brand pages (brand.augusta.edu, web2.augusta.edu):

| Token | Hex | Use |
|---|---|---|
| `--color-brand` | `#003359` | Primary — headers, buttons, links |
| `--color-accent` | `#00aeef` | Athletic blue — small accents only |
| `--color-accent-soft` | `#64a0c8` | Accent blue — hover tints, bullets |
| `--color-muted` | `#a5acaf` | AU grey — borders, dividers |

## Preview locally

Open `index.html` directly in a browser, or serve it so relative links behave exactly like production:

```bash
cd augusta-polisci-newsletter
python3 -m http.server 8000
```

Then visit `http://localhost:8000`.

## Deploy to GitHub Pages

1. Create a new GitHub repository and push this folder's contents to it.
2. In the repo, go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to "Deploy from a branch," pick the `main` branch and `/ (root)` folder.
4. Save — GitHub will publish the site at `https://<your-username>.github.io/<repo-name>/`.

No build step is needed since this is plain HTML/CSS/JS.
