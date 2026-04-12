# Invoice Scrapers

Python scripts for bulk downloading PDF invoices from Amazon and DigitalOcean using Playwright.

## Quick start

```bash
pip install -r requirements.txt
playwright install
```

## Running scripts

```bash
python download_amazon_invoices.py   # Amazon UK
python download_digitalocean_invoices.py  # DigitalOcean
```

## Key details

**Amazon script:**
- Uses `~/.config/Google/Chrome/Default` Chrome profile (macOS) for auth
- Runs non-headless in user's Chrome window
- Interactive: asks whether to download invoices, order summaries, and page navigation
- Saves to `amazon_invoices/`

**DigitalOcean script:**
- Uses `./do_profile` for browser session
- Runs non-headless, requires manual login when prompted
- Interactive: manual page advancement
- Saves to `digitalocean_invoices/`

**Config:** `config.ini` overrides Chrome profile path or DO profile path.

## Gotchas

- Scripts are non-headless; they interact with visible Chrome windows
- Requires existing login sessions or manual auth
- Amazon: relies on `.pdf` and `.html` link patterns in order history
- DO: relies on `billing-history-entry-row` data-testid selectors
- Amazon: uses `context.request.get()` for API calls, `page.pdf()` for summaries
- DO: uses `page.expect_download()` for PDF saves
