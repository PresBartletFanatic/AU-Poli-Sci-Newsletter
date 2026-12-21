#!/usr/bin/env python3
"""Local authoring tool for the Augusta University Political Science Club newsletter.

Run this on your own machine, then open http://localhost:8001/admin/ in a browser:

    python3 admin/server.py

This never gets deployed with the live site — it's a local editor that writes
the same plain HTML/CSS files you'd otherwise hand-edit. Review what it
generates, then commit and push through git as usual.
"""

import hmac
import json
import os
import re
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
ADMIN_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT / "issues" / "data"
ISSUES_DIR = ROOT / "issues"
IMG_DIR = ROOT / "assets" / "img" / "issues"
SECRET_FILE = ADMIN_DIR / ".admin-secret"
SITE_FILE = ROOT / "data" / "site.json"
PORT = 8001

DEFAULT_SITE = {
    "mission": "",
    "president": "",
    "vicePresident": "",
    "treasurer": "",
    "secretary": "",
    "facultyAdvisor1": "",
    "facultyAdvisor2": "",
    "facultyAdvisor3": "",
    "email": "",
    "meetingWhen": "",
    "meetingWhere": "",
    "instagram": "",
    "heroLede": "",
    "coversText": "",
    "involvedIntro": "",
}

DEFAULT_HERO_LEDE = (
    "The Political Science Club publishes a newsletter written by and for students "
    "who want to think seriously about government, current events, and civic life. "
    "No party line required."
)

DEFAULT_COVERS_TEXT = (
    "Each issue comes out of whatever members are already arguing about that week. "
    "Sometimes that's something happening right here at Augusta or around the CSRA; "
    "other times it's a national story everyone's texting each other about. Every so "
    "often someone writes something longer, working through an idea from class instead "
    "of just reacting to the news. It's written by the club, not assigned by an editor, "
    "so the mix shifts depending on who's got something to say."
)

DEFAULT_INVOLVED_INTRO = (
    "The club is open to any Augusta University student with an interest in politics, "
    "policy, or public affairs. No major required, no experience necessary."
)


def get_or_create_password():
    if SECRET_FILE.exists():
        return SECRET_FILE.read_text().strip()
    password = secrets.token_hex(4)
    SECRET_FILE.write_text(password)
    return password


def esc(text):
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def esc_attr(text):
    return esc(text).replace('"', "&quot;")


def paragraphs_html(paragraphs, indent="        "):
    return "\n\n".join(f"{indent}<p>{esc(p)}</p>" for p in paragraphs if p.strip())


def render_image_figure(image, css_class):
    if not image or not image.get("src"):
        return ""
    src = f"../{image['src']}"
    alt = esc_attr(image.get("alt", ""))
    return f'\n        <figure class="{css_class}">\n          <img src="{src}" alt="{alt}">\n        </figure>'


def load_site_data():
    if SITE_FILE.exists():
        data = dict(DEFAULT_SITE)
        data.update(json.loads(SITE_FILE.read_text()))
        return data
    return dict(DEFAULT_SITE)


def render_mission_fragment(site):
    mission = (site.get("mission") or "").strip()
    if mission:
        return f"        <p>{esc(mission)}</p>"
    default = (
        "The Augusta University Political Science Club is a student organization for anyone "
        "interested in government, policy, and current events. We publish a newsletter, host "
        "discussions, and give students a space to think through political questions together "
        "\u2014 adjust this mission statement in the admin tool to match how your club actually operates."
    )
    return f'        <p class="placeholder">{esc(default)}</p>'


def render_leadership_fragment(site):
    roles = [
        ("president", "President"),
        ("vicePresident", "Vice President"),
        ("treasurer", "Treasurer"),
        ("secretary", "Secretary"),
        ("facultyAdvisor1", "Faculty Advisor"),
        ("facultyAdvisor2", "Faculty Advisor"),
        ("facultyAdvisor3", "Faculty Advisor"),
    ]
    rows = []
    for key, label in roles:
        name = (site.get(key) or "").strip()
        if name:
            name_html = f'<span class="people-row__name">{esc(name)}</span>'
        else:
            name_html = f'<span class="people-row__name placeholder">[{esc(label)} name]</span>'
        rows.append(
            f'          <li class="people-row">\n'
            f'            {name_html}\n'
            f'            <span class="people-row__role">{esc(label)}</span>\n'
            f'          </li>'
        )
    return "\n".join(rows)


def _value_or_placeholder(value, placeholder):
    value = (value or "").strip()
    if value:
        return esc(value), ""
    return placeholder, ' class="placeholder"'


def render_contact_fragment(site):
    email = (site.get("email") or "").strip()
    if email:
        email_html = f'<a class="text-link" href="mailto:{esc_attr(email)}">{esc(email)}</a>'
    else:
        email_html = '<a class="text-link placeholder" href="mailto:polisciclub@augusta.edu">[polisciclub@augusta.edu]</a>'

    when = (site.get("meetingWhen") or "").strip()
    where = (site.get("meetingWhere") or "").strip()
    if when or where:
        meeting_text = esc(", ".join(p for p in (when, where) if p))
        meeting_cls = ""
    else:
        meeting_text = "[Add meeting day, time, and location]"
        meeting_cls = ' class="placeholder"'

    instagram_text, instagram_cls = _value_or_placeholder(site.get("instagram"), "[@handle]")

    return f"""        <div class="contact-item">
          <dt>Email</dt>
          <dd>{email_html}</dd>
        </div>
        <div class="contact-item">
          <dt>Meetings</dt>
          <dd{meeting_cls}>{meeting_text}</dd>
        </div>
        <div class="contact-item">
          <dt>Instagram</dt>
          <dd{instagram_cls}>{instagram_text}</dd>
        </div>"""


def render_meeting_fragment(site):
    when_text, when_cls = _value_or_placeholder(site.get("meetingWhen"), "[Add meeting day &amp; time]")
    where_text, where_cls = _value_or_placeholder(site.get("meetingWhere"), "[Add building &amp; room]")
    return f"""            <dt>When</dt>
            <dd{when_cls}>{when_text}</dd>
            <dt>Where</dt>
            <dd{where_cls}>{where_text}</dd>
            <dt>Contact</dt>
            <dd><a class="text-link" href="contact.html">Get in touch</a></dd>"""


def render_hero_lede_fragment(site):
    text = (site.get("heroLede") or "").strip() or DEFAULT_HERO_LEDE
    return f'        <p class="hero__lede">{esc(text)}</p>'


def render_covers_fragment(site):
    text = (site.get("coversText") or "").strip() or DEFAULT_COVERS_TEXT
    return f"        <p>{esc(text)}</p>"


def render_involved_intro_fragment(site):
    text = (site.get("involvedIntro") or "").strip() or DEFAULT_INVOLVED_INTRO
    return f"        <p>{esc(text)}</p>"


def publish_site(fields):
    data = dict(DEFAULT_SITE)
    for key in DEFAULT_SITE:
        if key in fields:
            data[key] = (fields[key] or "").strip()

    SITE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SITE_FILE.write_text(json.dumps(data, indent=2) + "\n")

    about_path = ROOT / "about.html"
    about_content = about_path.read_text()
    about_content = replace_between(about_content, "<!-- MISSION:START -->", "<!-- MISSION:END -->", render_mission_fragment(data))
    about_content = replace_between(about_content, "<!-- LEADERSHIP:START -->", "<!-- LEADERSHIP:END -->", render_leadership_fragment(data))
    about_path.write_text(about_content)

    contact_path = ROOT / "contact.html"
    contact_content = contact_path.read_text()
    contact_content = replace_between(contact_content, "<!-- CONTACT:START -->", "<!-- CONTACT:END -->", render_contact_fragment(data))
    contact_path.write_text(contact_content)

    index_path = ROOT / "index.html"
    index_content = index_path.read_text()
    index_content = replace_between(index_content, "<!-- MEETING:START -->", "<!-- MEETING:END -->", render_meeting_fragment(data))
    index_content = replace_between(index_content, "<!-- HERO_LEDE:START -->", "<!-- HERO_LEDE:END -->", render_hero_lede_fragment(data))
    index_content = replace_between(index_content, "<!-- COVERS:START -->", "<!-- COVERS:END -->", render_covers_fragment(data))
    index_content = replace_between(index_content, "<!-- INVOLVED_INTRO:START -->", "<!-- INVOLVED_INTRO:END -->", render_involved_intro_fragment(data))
    index_path.write_text(index_content)

    return data


def load_all_issues():
    issues = []
    if DATA_DIR.exists():
        for f in sorted(DATA_DIR.glob("issue-*.json")):
            try:
                issues.append(json.loads(f.read_text()))
            except Exception:
                continue
    issues.sort(key=lambda i: i.get("issueNumber", 0), reverse=True)
    return issues


def render_issue_html(data):
    hero_fig = render_image_figure(data.get("heroImage"), "article__hero")

    secondary = data.get("secondary")
    secondary_block = ""
    if secondary:
        sec_image = render_image_figure(secondary.get("image"), "secondary-piece__image")
        secondary_block = f"""
      <div class="secondary-pieces">
        <article class="secondary-piece">
          <p class="secondary-piece__eyebrow">{esc(secondary.get("eyebrow", ""))}</p>
          <h2>{esc(secondary.get("headline", ""))}</h2>{sec_image}

{paragraphs_html(secondary.get("body", []))}
        </article>
      </div>
"""

    briefs = data.get("briefs", [])
    briefs_html = ""
    if briefs:
        items = "\n".join(
            f'          <li class="briefs__item"><strong>{esc(b["label"])}:</strong> {esc(b["text"])}</li>'
            for b in briefs
        )
        briefs_html = f"""
      <div class="briefs">
        <h2>Briefs</h2>
        <ul class="briefs__list">
{items}
        </ul>
      </div>
"""

    sources = data.get("sources", [])
    sources_html = ""
    if sources:
        items = "\n".join(
            f'          <li><a class="text-link" href="{esc_attr(s["url"])}">{esc(s["label"])}</a></li>'
            for s in sources
        )
        sources_html = f"""
      <div class="sources">
        <h2 class="sources__title">Sources</h2>
        <ul class="sources__list">
{items}
        </ul>
      </div>
"""

    draft_note_html = ""
    if data.get("draftNote"):
        draft_note_html = f"""
      <div class="draft-note">
        {esc(data["draftNote"])}
      </div>
"""

    title = esc(data["title"])
    byline = esc(data.get("byline") or "[Your name]")
    date = esc(data["date"])

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Issue No. {data['issueNumber']} — Augusta University Political Science Club</title>
<meta name="description" content="Issue No. {data['issueNumber']} of the Augusta University Political Science Club newsletter.">
<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#003359">
<link rel="stylesheet" href="../assets/fonts/public-sans/font.css">
<link rel="stylesheet" href="../assets/css/base.css">
<link rel="stylesheet" href="../assets/css/components.css">
<link rel="stylesheet" href="../assets/css/article.css">
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>

<header class="site-header">
  <div class="wrap site-header__row">
    <a class="brand" href="../index.html">
      <span class="brand__name">Augusta University Political Science Club</span>
    </a>
    <button class="nav-toggle" type="button" data-nav-toggle aria-expanded="false" aria-controls="site-nav">
      Menu
    </button>
    <nav class="site-nav" id="site-nav" aria-label="Primary">
      <ul class="site-nav__list">
        <li><a href="../index.html">Home</a></li>
        <li><a href="../newsletter.html" aria-current="page">Newsletter</a></li>
        <li><a href="../about.html">About</a></li>
        <li><a href="../contact.html">Contact</a></li>
      </ul>
    </nav>
  </div>
</header>

<main id="main">

  <section class="issue-masthead">
    <div class="wrap">
      <a class="issue-masthead__back text-link" href="../newsletter.html">← Back to all issues</a>
      <p class="issue-masthead__kicker">Issue No. {data['issueNumber']}</p>
      <h1 class="issue-masthead__title">{title}</h1>
      <p class="issue-masthead__meta">By {byline} · {date}</p>
    </div>
  </section>

  <section class="article">
    <div class="wrap">
      <div class="article__body">
        <p class="article__dek">{esc(data.get("dek", ""))}</p>{hero_fig}

{paragraphs_html(data.get("body", []))}
      </div>
{draft_note_html}{secondary_block}{briefs_html}{sources_html}
    </div>
  </section>

</main>

<footer class="site-footer">
  <div class="wrap site-footer__row">
    <p>&copy; <span id="year"></span> Augusta University Political Science Club. A student organization, not an official publication of Augusta University.</p>
    <nav aria-label="Footer">
      <ul class="site-footer__links">
        <li><a href="../newsletter.html">Newsletter</a></li>
        <li><a href="../about.html">About</a></li>
        <li><a href="../contact.html">Contact</a></li>
      </ul>
    </nav>
  </div>
</footer>

<script src="../assets/js/nav.js"></script>
<script>document.getElementById('year').textContent = new Date().getFullYear();</script>
</body>
</html>
"""


def render_newsletter_fragment(issues):
    rows = []
    for data in issues:
        tag_html = ""
        if data.get("status") == "draft":
            tag_html = '\n            <span class="sample-tag">Draft</span>'
        blurb = data.get("teaser") or data.get("dek", "")
        rows.append(
            f"""        <li class="issue-row">
          <p class="issue-row__date">{esc(data["date"])}</p>
          <div>{tag_html}
            <p class="issue-row__title">{esc(data["title"])}</p>
            <p class="issue-row__blurb">{esc(blurb)}</p>
            <a class="text-link issue-row__link" href="issues/{data['id']}.html">Read issue →</a>
          </div>
        </li>"""
        )
    return "\n".join(rows)


def render_featured_fragment(latest):
    if not latest:
        return ""
    blurb = latest.get("teaser") or latest.get("dek", "")
    return f"""        <p class="issue-feature__kicker">Latest issue</p>
        <p class="issue-feature__title" id="latest-issue-heading">{esc(latest["title"])}</p>
        <p class="issue-feature__blurb">{esc(blurb)}</p>
        <p class="issue-feature__meta">{esc(latest.get("dateShort") or latest["date"])} · Issue No. {latest['issueNumber']}</p>
        <a class="text-link issue-feature__link" href="issues/{latest['id']}.html">Read the issue →</a>"""


def replace_between(content, start_marker, end_marker, new_inner):
    pattern = re.compile(re.escape(start_marker) + r".*?" + re.escape(end_marker), re.DOTALL)
    if not pattern.search(content):
        raise ValueError(f"Markers {start_marker!r}/{end_marker!r} not found")
    replacement = f"{start_marker}\n{new_inner}\n{end_marker}"
    return pattern.sub(lambda m: replacement, content, count=1)


def save_image(file_info, issue_id, slot):
    if not file_info or not file_info.get("data"):
        return None
    ext = os.path.splitext(file_info["filename"])[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        ext = ".jpg"
    issue_img_dir = IMG_DIR / issue_id
    issue_img_dir.mkdir(parents=True, exist_ok=True)
    dest = issue_img_dir / f"{slot}{ext}"
    dest.write_bytes(file_info["data"])
    return f"assets/img/issues/{issue_id}/{slot}{ext}"


def publish_issue(fields, files):
    issue_id = fields.get("id", "").strip()
    if not re.match(r"^issue-\d+$", issue_id):
        raise ValueError("Issue id must look like issue-02")

    existing_path = DATA_DIR / f"{issue_id}.json"
    existing = json.loads(existing_path.read_text()) if existing_path.exists() else {}

    hero_src = (existing.get("heroImage") or {}).get("src")
    if files.get("heroImage"):
        hero_src = save_image(files["heroImage"], issue_id, "hero")
    elif fields.get("removeHeroImage") == "1":
        hero_src = None
    hero_image = {"src": hero_src, "alt": fields.get("heroImageAlt", "")} if hero_src else None

    secondary_image_src = ((existing.get("secondary") or {}).get("image") or {}).get("src")
    if files.get("secondaryImage"):
        secondary_image_src = save_image(files["secondaryImage"], issue_id, "secondary")
    elif fields.get("removeSecondaryImage") == "1":
        secondary_image_src = None
    secondary_image = (
        {"src": secondary_image_src, "alt": fields.get("secondaryImageAlt", "")} if secondary_image_src else None
    )

    briefs = json.loads(fields.get("briefsJson") or "[]")
    sources = json.loads(fields.get("sourcesJson") or "[]")
    def split_paragraphs(text):
        normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
        return [p.strip() for p in normalized.split("\n\n") if p.strip()]

    body = split_paragraphs(fields.get("body"))
    secondary_body = split_paragraphs(fields.get("secondaryBody"))

    data = {
        "id": issue_id,
        "issueNumber": int(fields["issueNumber"]),
        "status": fields.get("status", "draft"),
        "title": fields["title"].strip(),
        "byline": fields.get("byline", "").strip(),
        "date": fields["date"].strip(),
        "dateShort": fields.get("dateShort", "").strip(),
        "dek": fields.get("dek", "").strip(),
        "teaser": fields.get("teaser", "").strip(),
        "heroImage": hero_image,
        "body": body,
        "draftNote": fields.get("draftNote", "").strip(),
        "secondary": None,
        "briefs": briefs,
        "sources": sources,
    }

    if (fields.get("secondaryHeadline") or "").strip():
        data["secondary"] = {
            "eyebrow": fields.get("secondaryEyebrow", "").strip(),
            "headline": fields.get("secondaryHeadline", "").strip(),
            "image": secondary_image,
            "body": secondary_body,
        }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    existing_path.write_text(json.dumps(data, indent=2) + "\n")

    issue_html = render_issue_html(data)
    (ISSUES_DIR / f"{issue_id}.html").write_text(issue_html)

    all_issues = load_all_issues()

    newsletter_path = ROOT / "newsletter.html"
    nl_content = newsletter_path.read_text()
    nl_content = replace_between(
        nl_content, "<!-- ISSUES:START -->", "<!-- ISSUES:END -->", render_newsletter_fragment(all_issues)
    )
    newsletter_path.write_text(nl_content)

    index_path = ROOT / "index.html"
    idx_content = index_path.read_text()
    idx_content = replace_between(
        idx_content,
        "<!-- FEATURED:START -->",
        "<!-- FEATURED:END -->",
        render_featured_fragment(all_issues[0] if all_issues else None),
    )
    index_path.write_text(idx_content)

    return issue_id


def parse_multipart(body, boundary):
    fields = {}
    files = {}
    marker = b"--" + boundary
    for part in body.split(marker):
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue
        if b"\r\n\r\n" not in part:
            continue
        header_blob, content = part.split(b"\r\n\r\n", 1)
        content = content[:-2] if content.endswith(b"\r\n") else content
        headers = {}
        for line in header_blob.split(b"\r\n"):
            if b":" in line:
                k, v = line.split(b":", 1)
                headers[k.strip().lower()] = v.strip()
        disp = headers.get(b"content-disposition", b"").decode("utf-8", "replace")
        name_match = re.search(r'name="([^"]*)"', disp)
        filename_match = re.search(r'filename="([^"]*)"', disp)
        if not name_match:
            continue
        name = name_match.group(1)
        if filename_match and filename_match.group(1):
            files[name] = {
                "filename": filename_match.group(1),
                "content_type": headers.get(b"content-type", b"").decode("utf-8", "replace"),
                "data": content,
            }
        else:
            fields[name] = content.decode("utf-8", "replace")
    return fields, files


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, rel_path, base_dir=ADMIN_DIR):
        path = (base_dir / rel_path).resolve()
        if base_dir.resolve() not in path.parents or not path.is_file():
            self.send_error(404)
            return
        content_type = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css",
            ".js": "application/javascript",
            ".woff2": "font/woff2",
            ".svg": "image/svg+xml",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
            ".gif": "image/gif",
        }.get(path.suffix, "application/octet-stream")
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/admin", "/admin/"):
            self._serve_static("index.html")
        elif path == "/admin/admin.css":
            self._serve_static("admin.css")
        elif path == "/admin/admin.js":
            self._serve_static("admin.js")
        elif path == "/admin/api/verify":
            password = get_or_create_password()
            supplied = self.headers.get("X-Admin-Password", "")
            ok = hmac.compare_digest(supplied, password)
            self._send_json({"ok": ok})
        elif path == "/admin/api/issues":
            issues = load_all_issues()
            self._send_json(
                [{"id": i["id"], "issueNumber": i["issueNumber"], "title": i["title"], "status": i.get("status")} for i in issues]
            )
        elif path.startswith("/admin/api/issues/"):
            issue_id = path.rsplit("/", 1)[-1]
            f = DATA_DIR / f"{issue_id}.json"
            if f.exists():
                self._send_json(json.loads(f.read_text()))
            else:
                self._send_json({"error": "not found"}, 404)
        elif path == "/admin/api/site":
            self._send_json(load_site_data())
        elif path.startswith("/assets/"):
            self._serve_static(path.lstrip("/"), base_dir=ROOT)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/admin/api/publish":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            content_type = self.headers.get("Content-Type", "")
            m = re.search(r"boundary=(.+)", content_type)
            if not m:
                self._send_json({"ok": False, "error": "Bad request"}, 400)
                return
            boundary = m.group(1).strip('"').encode()
            fields, files = parse_multipart(body, boundary)

            password = get_or_create_password()
            if not hmac.compare_digest(fields.get("password", ""), password):
                self._send_json({"ok": False, "error": "Wrong password"}, 401)
                return

            try:
                issue_id = publish_issue(fields, files)
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
                return

            self._send_json({"ok": True, "id": issue_id})
        elif self.path == "/admin/api/publish-site":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                payload = json.loads(body.decode("utf-8"))
            except Exception:
                self._send_json({"ok": False, "error": "Bad request"}, 400)
                return

            password = get_or_create_password()
            if not hmac.compare_digest(payload.get("password", ""), password):
                self._send_json({"ok": False, "error": "Wrong password"}, 401)
                return

            try:
                publish_site(payload)
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 400)
                return

            self._send_json({"ok": True})
        else:
            self.send_error(404)


def main():
    password = get_or_create_password()
    print(f"Admin tool running at http://localhost:{PORT}/admin/")
    print(f"Password: {password}")
    print("(stored in admin/.admin-secret — delete that file to generate a new one)")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
