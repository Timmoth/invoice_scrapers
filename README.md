# Invoice Scrapers

Just simple scripts to help download invoices whilst I wait for companies to add a "download all" button.

## Quick start

```bash
pip install -r requirements.txt
playwright install
```

## Usage

**Amazon UK:**
```bash
python download_amazon_invoices.py
```

**DigitalOcean:**
```bash
python download_digitalocean_invoices.py
```

Both scripts use a visible Chrome window and ask for your existing login session or prompt you to log in.
