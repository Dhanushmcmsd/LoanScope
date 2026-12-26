"""Exercise the running Compose stack with the runner's Chrome installation."""
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto("http://127.0.0.1:8000")
    def click(label):
        page.get_by_role("button", name=label, exact=True).click()

    click("Open workspace →")
    expect(page.get_by_text("24", exact=True)).to_be_visible()
    page.get_by_label("Loan status").select_option(label="Review")
    expect(page.get_by_text("Page 1 of 2")).to_be_visible()
    click("Next →")
    expect(page.get_by_text("Page 2 of 2")).to_be_visible()
    click("Test a restricted loan ↗")
    expect(page.get_by_role("alert")).to_contain_text("Access denied")
    click("Audit trail")
    expect(page.get_by_text("Denied",exact=True).first).to_be_visible()
    click("Policy desk")
    click("Ask →")
    expect(page.locator("h2")).to_contain_text("Early closure requires a signed request.")
    click("Evaluation")
    click("Run 10 cases →")
    expect(page.get_by_text("Refusals 3/3",exact=False)).to_be_visible()
    click("Sign out")
    page.get_by_label("Demo account").select_option("tara")
    click("Open workspace →")
    click("#2048")
    expect(page.get_by_text("LOAN #2048",exact=False)).to_be_visible()
    browser.close()
