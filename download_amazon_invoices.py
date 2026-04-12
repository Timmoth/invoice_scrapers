import os
import re
import hashlib
import configparser
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

config = configparser.ConfigParser()
config.read('config.ini')

CHROME_PROFILE_BASE = config.get('paths', 'CHROME_PROFILE_PATH', fallback='~/Library/Application Support/Google/Chrome/Default')
CHROME_PROFILE = os.path.expanduser(CHROME_PROFILE_BASE)

BASE = "https://www.amazon.co.uk"
ORDERS = BASE + "/gp/your-account/order-history"

DOWNLOAD_DIR = "amazon_invoices"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def debug(msg):
    print(f"[DEBUG] {msg}")


def extract_links(html):

    invoice_links = re.findall(r'href="([^"]+invoice\.pdf[^"]*)"', html)
    summary_links = re.findall(r'href="([^"]+summary/print\.html[^"]*)"', html)

    invoice_links = [l.replace("&amp;", "&") for l in invoice_links]
    summary_links = [l.replace("&amp;", "&") for l in summary_links]

    return invoice_links, summary_links


def extract_order_id(url):

    match = re.search(r'orderID=([0-9\-]+)', url)
    if match:
        return match.group(1)

    match = re.search(r'orderId=([0-9\-]+)', url)
    if match:
        return match.group(1)

    return hashlib.md5(url.encode()).hexdigest()[:10]


def download_invoice(context, url, order_id):

    if url.startswith("/"):
        url = urljoin(BASE, url)

    filename = f"{order_id}_invoice.pdf"
    path = os.path.join(DOWNLOAD_DIR, filename)

    if os.path.exists(path):
        print("  ⏩ Invoice already exists:", filename)
        return

    debug(f"Downloading invoice: {url}")

    response = context.request.get(url)

    if not response.ok:
        print("  ❌ Invoice download failed:", response.status)
        return

    with open(path, "wb") as f:
        f.write(response.body())

    print("  ✅ Saved invoice:", filename)


def save_summary_pdf(context, url, order_id):

    if url.startswith("/"):
        url = urljoin(BASE, url)

    filename = f"{order_id}_order_summary.pdf"
    path = os.path.join(DOWNLOAD_DIR, filename)

    if os.path.exists(path):
        print("  ⏩ Summary already exists:", filename)
        return

    print("  Creating summary PDF...")

    summary_page = context.new_page()

    summary_page.goto(url)

    summary_page.wait_for_load_state("domcontentloaded")

    summary_page.pdf(
        path=path,
        format="A4",
        print_background=True
    )

    summary_page.close()

    print("  ✅ Saved summary:", filename)


def process_page(page, context, download_invoices, download_summaries):

    popovers = page.locator(
        "a[href*='/your-orders/invoice/popover?orderId=']"
    )

    count = popovers.count()

    debug(f"Found {count} invoice popovers")

    urls = popovers.evaluate_all(
        "els => els.map(e => e.getAttribute('href'))"
    )

    urls = [urljoin(BASE, u) for u in urls if u]

    for idx, pop_url in enumerate(urls, start=1):

        print(f"\nOrder {idx}/{len(urls)}")

        response = context.request.get(pop_url)

        if not response.ok:
            print("  ❌ Failed to fetch popover")
            continue

        html = response.text()

        invoice_links, summary_links = extract_links(html)

        if download_summaries:
            for summary in summary_links:
                order_id = extract_order_id(summary)
                save_summary_pdf(context, summary, order_id)

        if download_invoices:
            for invoice in invoice_links:
                order_id = extract_order_id(invoice)
                download_invoice(context, invoice, order_id)


def wait_for_page_change(page, previous_url):

    print("Waiting for page change...")

    for _ in range(30):

        if page.url != previous_url:
            return

        page.wait_for_timeout(1000)

    print("⚠ Page URL did not change, continuing anyway...")


def ask_yes_no(question):

    while True:
        answer = input(question + " (y/n): ").strip().lower()

        if answer in ["y", "yes"]:
            return True
        if answer in ["n", "no"]:
            return False


def main():

    download_invoices = ask_yes_no("Download invoices?")
    download_summaries = ask_yes_no("Download printable order summaries?")

    if not download_invoices and not download_summaries:
        print("Nothing selected. Exiting.")
        return

    with sync_playwright() as p:

        context = p.chromium.launch_persistent_context(
            CHROME_PROFILE,
            channel="chrome",
            headless=False
        )

        page = context.new_page()

        print("\nOpening Amazon Orders page...")
        page.goto(ORDERS)

        input(
            "\nEnsure you are logged in and the Orders page is visible.\n"
            "Press ENTER to start..."
        )

        page_num = 1

        while True:

            print("\n==============================")
            print(f"PROCESSING PAGE {page_num}")
            print("==============================")

            page.wait_for_selector(
                "a[href*='/your-orders/invoice/popover?orderId=']",
                timeout=15000
            )

            process_page(page, context, download_invoices, download_summaries)

            previous_url = page.url

            user = input(
                "\nGo to the NEXT page in the browser.\n"
                "Press ENTER when ready\n"
                "or type 'q' to quit: "
            )

            if user.lower() == "q":
                break

            wait_for_page_change(page, previous_url)

            page.wait_for_selector(
                "a[href*='/your-orders/invoice/popover?orderId=']",
                timeout=15000
            )

            page_num += 1


if __name__ == "__main__":
    main()