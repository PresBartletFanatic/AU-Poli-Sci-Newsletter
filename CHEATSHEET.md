# Running this site — quick reference

Keep this file. It's everything you need day-to-day, without digging through the full [README.md](README.md).

## The important links

- **Live site:** https://presbartletfanatic.github.io/AU-Poli-Sci-Newsletter/
- **GitHub repo:** https://github.com/PresBartletFanatic/AU-Poli-Sci-Newsletter
- **Local admin tool:** http://localhost:8001/admin/ (only works while it's running — see below)

## Editing an issue or the site info (About/Contact/homepage)

1. Open a Terminal and start the admin tool:
   ```bash
   cd /Users/matthewlackey/Documents/NCT/augusta-polisci-newsletter
   python3 admin/server.py
   ```
   Leave this Terminal window open — closing it stops the tool.

2. It prints a password in that Terminal. It's also saved in [ADMIN-PASSWORD.txt](ADMIN-PASSWORD.txt) — a file that stays only on this computer (it's git-ignored, so it never gets pushed to the public GitHub repo, unlike this file).

3. Go to **http://localhost:8001/admin/**, enter the password, and make your edits (Issues tab or Site info tab).

4. Click **Publish**. This only writes files on your own laptop — it does NOT touch the live site yet.

## Putting your changes live

After clicking Publish in the admin tool, go back to Terminal and run:

```bash
cd /Users/matthewlackey/Documents/NCT/augusta-polisci-newsletter
git add -A
git commit -m "Update site"
git push
```

That's the whole thing. Give it about a minute, then refresh the live site to confirm.

## If something goes wrong

- **"Address already in use" when starting the admin tool** — it's already running from earlier. Just go straight to http://localhost:8001/admin/, no need to start it again.
- **`git push` asks for a username/password** — username is `PresBartletFanatic`. For the password, paste your GitHub personal access token (not your actual account password — GitHub doesn't accept those for this anymore). If you don't have a token saved anywhere, generate a new one at github.com/settings/tokens (classic token, `repo` scope checked).
- **Forgot the admin password** — check [ADMIN-PASSWORD.txt](ADMIN-PASSWORD.txt). If that's out of date, run `cat admin/.admin-secret` in Terminal from the project folder and update it.
- **Site doesn't look updated** — GitHub Pages takes a minute or two to rebuild after a push. Hard-refresh (Cmd+Shift+R) if it still looks stale after that.
