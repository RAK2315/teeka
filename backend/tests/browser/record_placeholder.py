"""Record the placeholder replay from a mock drill (server needs TEEKA_RECORD=1)."""
import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    page = b.new_page(); page.goto(sys.argv[1]); page.locator("select").select_option("wavering")
    page.locator("button.bg-ink").click(); page.locator("button", has=page.locator("span.bg-calm")).click()
    page.wait_for_selector("[data-testid=verdict]", timeout=170000); b.close()
