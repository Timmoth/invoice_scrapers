import os
import configparser
from playwright.sync_api import sync_playwright

config = configparser.ConfigParser()
config.read('config.ini')

DIGITALOCEAN_PROFILE_BASE = config.get('paths', 'DIGITALOCEAN_PROFILE_PATH', fallback='./do_profile')
DIGITALOCEAN_PROFILE_PATH = os.path.expanduser(DIGITALOCEAN_PROFILE_BASE)

DOWNLOAD_DIR = "digitalocean_invoices"

BILLING_URL = "https://cloud.digitalocean.com/account/billing"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)

def download_invoices_on_page(page):

    # ... rest of the function

    rows = page.locator('[data-testid="billing-history-entry-row"]')
    count = rows.count()

    print(f"\nFound {count} billing rows")

    for i in range(count):

        row = rows.nth(i)

        description = row.locator('[data-label="Invoice"]').inner_text()

        if "Invoice for" not in description:
            print(f"Skipping non-invoice row: {description}")
            continue

        print(f"\nProcessing {description}")

        menu_button = row.locator('[aria-label="dropdown-trigger"]')

        menu_button.click()

        download_button = page.locator(
            'div:has-text("Download PDF")'
        ).last

        with page.expect_download() as download_info:

            download_button.click()

        download = download_info.value

        filename = download.suggested_filename

        save_path = os.path.join(DOWNLOAD_DIR, filename)

        download.save_as(save_path)

        print(f"Saved {filename}")


def wait_for_page_change(page, previous_page):

    print("\nChange page in browser, then press ENTER...")
    input()

    current_page = page.locator('[data-testid="paginator"]').input_value()

    if current_page == previous_page:
        print("Page number unchanged — continuing anyway")

    return current_page


def main():

    with sync_playwright() as p:

        context = p.chromium.launch_persistent_context(
            user_data_dir="./do_profile",
            channel="chrome",
            headless=False,
            accept_downloads=True
        )

        page = context.new_page()

        page.goto(BILLING_URL)

        print("\nLogin to DigitalOcean if needed.")
        input("Press ENTER when billing page is visible...")

        page.wait_for_selector('[data-testid="billing-history-entry-row"]')

        current_page = page.locator('[data-testid="paginator"]').input_value()

        while True:

            print(f"\n========== PAGE {current_page} ==========")

            download_invoices_on_page(page)

            previous_page = current_page

            current_page = wait_for_page_change(page, previous_page)

            page.wait_for_selector('[data-testid="billing-history-entry-row"]')


if __name__ == "__main__":
    main()