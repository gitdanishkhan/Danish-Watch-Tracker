# Watch Stock Tracker

Checks watch product pages every 30 minutes and pings you on WhatsApp the
moment something goes from "out of stock" back to "in stock." Runs entirely
free on GitHub's infrastructure — nothing to host, nothing to keep running
on your own machine.

## How it works

- `watches.json` — the list of watches you're tracking, and which site URLs to check for each.
- `scraper.py` — opens each URL in a headless browser, reads the page, and decides in_stock / out_of_stock / unknown.
- `.github/workflows/check-stock.yml` — a free GitHub Actions job that runs `scraper.py` every 30 minutes automatically.
- `status.json` — the latest result for every watch, updated by that job.
- `dashboard/index.html` — a page (hosted free on GitHub Pages) that reads `status.json` and shows you a live dashboard.
- WhatsApp alerts are sent via **CallMeBot**, a free personal WhatsApp API — no business account needed.

## One-time setup (about 15 minutes)

### 1. Create the repo
1. Go to [github.com/new](https://github.com/new), create a **public** repository (public = unlimited free Actions minutes) named e.g. `watch-tracker`.
2. Upload all the files in this project to that repo (drag-and-drop on the GitHub web UI works fine, or `git push` if you're comfortable with git).

### 2. Get your free CallMeBot WhatsApp API key
1. Save this number in your phone contacts: **+34 644 59 71 30**
2. Send it this exact WhatsApp message: `I allow callmebot to send me messages`
3. Wait for their bot to reply with your personal API key (usually under a minute).

### 3. Add your WhatsApp details as GitHub secrets
In your repo: **Settings → Secrets and variables → Actions → New repository secret**
- `CALLMEBOT_PHONE` → your WhatsApp number with country code, e.g. `919876543210`
- `CALLMEBOT_APIKEY` → the API key CallMeBot sent you

### 4. Turn on GitHub Pages (for the dashboard)
**Settings → Pages → Source → Deploy from branch → main → /dashboard folder → Save**
GitHub will give you a URL like `https://your-username.github.io/watch-tracker/`
Open it, type your GitHub username and repo name into the two boxes, click Load.

### 5. Kick off the first run
**Actions tab → Check Watch Stock → Run workflow**
This runs it once immediately instead of waiting 30 minutes. Check the logs to
confirm it ran cleanly.

## Adding watches you want tracked

Edit `watches.json` directly on GitHub (click the file → pencil icon → edit → commit).
Add one entry per watch, with as many site URLs as you want checked:

```json
{
  "name": "Seiko Presage Cocktail SRPB41",
  "urls": [
    { "site": "Seiko India", "url": "https://paste-the-product-page-url-here" },
    { "site": "Amazon.in", "url": "https://paste-the-product-page-url-here" }
  ]
}
```

Use the **actual product page URL** for each site (not a search results page) —
that's what gets checked for "add to cart" vs "out of stock."

## Important limitations to know about

- **JS-heavy sites**: the scraper renders pages like a real browser (via Playwright), so most sites work, but a few very JS-heavy checkout flows may need their own tweak to `scraper.py`'s keyword patterns.
- **CAPTCHAs / bot-blocking**: some Indian retail sites detect automated browsers and may block or show a CAPTCHA. If a site consistently shows `error` or `unknown` in your dashboard, tell me which one and I can dig into a site-specific fix.
- **CallMeBot rate limits**: it's a free community service — very reliable for personal use, but not meant for high volume. Fine for a watch tracker.
- **Check frequency**: 30 minutes balances speed vs. GitHub's fair-use limits. You can change the cron schedule in `check-stock.yml` if you want it faster (minimum 5 min) — just don't set it too aggressive, GitHub throttles very frequent schedules.
