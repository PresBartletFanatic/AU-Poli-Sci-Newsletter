# Augusta University Political Science Club — Website

A static site for the club's newsletter. No build step, no backend — just HTML, CSS, and a little vanilla JS.

## Structure

```
index.html          Home page
newsletter.html      Newsletter archive
about.html           Mission + leadership
contact.html         Contact info
assets/
  css/base.css        Colors, type, resets
  css/components.css  Header, hero, cards, footer, etc.
  js/nav.js            Mobile menu toggle
  fonts/public-sans/   Self-hosted type (see OFL.txt for license)
  img/favicon.svg      Tab icon
```

## Things to fill in before launch

Search each page for text in `[brackets]` — those are placeholders, not real content:

- **about.html** — mission statement wording, leadership names/roles
- **contact.html** — real email, meeting day/time/location, social handles
- **index.html** — latest issue title/blurb/date, meeting day/time/location
- **newsletter.html** — replace the sample issue with the club's actual first issue, then add new `<li class="issue-row">` entries above it (newest first) as more issues come out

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
