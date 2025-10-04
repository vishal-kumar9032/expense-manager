from playwright.sync_api import sync_playwright, expect

def run_verification(playwright):
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context()
    page = context.new_page()

    base_url = "http://localhost:8000"

    # --- 1. Sign Up ---
    page.goto(f"{base_url}/signup/")
    page.get_by_label("Username").fill("testadmin")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_label("Email").fill("admin@corp.com")
    page.get_by_label("First name").fill("Test")
    page.get_by_label("Last name").fill("Admin")
    page.get_by_role("button", name="Sign Up").click()
    expect(page).to_have_url(f"{base_url}/accounts/login/")
    page.screenshot(path="jules-scratch/verification/01_login_page.png")

    # --- 2. Log In as Admin ---
    page.get_by_label("Username").fill("testadmin")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_role("button", name="Log in").click()
    # After login, Django redirects to /accounts/profile/, which we haven't defined.
    # So we'll manually navigate to the user list.
    page.goto(f"{base_url}/users/")
    expect(page.get_by_role("heading", name="Users")).to_be_visible()
    page.screenshot(path="jules-scratch/verification/02_admin_dashboard.png")

    # --- 3. Create Manager and Employee ---
    # Create Manager
    page.get_by_role("link", name="Add User").click()
    page.get_by_label("Username").fill("testmanager")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_label("Role").select_option("Manager")
    page.get_by_role("button", name="Save").click()

    # Create Employee
    page.get_by_role("link", name="Add User").click()
    page.get_by_label("Username").fill("testemployee")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_label("Role").select_option("Employee")
    page.get_by_label("Manager").select_option(label="testmanager")
    page.get_by_role("button", name="Save").click()
    expect(page.get_by_text("testmanager - Manager")).to_be_visible()
    expect(page.get_by_text("testemployee - Employee")).to_be_visible()
    page.screenshot(path="jules-scratch/verification/03_user_list.png")

    # --- 4. Submit Expense as Employee ---
    page.get_by_role("link", name="Logout").click()
    page.get_by_label("Username").fill("testemployee")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_role("button", name="Log in").click()
    page.goto(f"{base_url}/expenses/submit/")
    page.get_by_label("Amount").fill("150.75")
    page.get_by_label("Currency").fill("CAD")
    page.get_by_label("Category").fill("Software")
    page.get_by_label("Description").fill("New IDE License")
    page.get_by_label("Date").fill("2024-07-26")
    page.get_by_role("button", name="Submit").click()
    expect(page.get_by_role("heading", name="Expense History")).to_be_visible()
    page.screenshot(path="jules-scratch/verification/04_expense_history.png")

    # --- 5. Approve Expense as Manager ---
    page.get_by_role("link", name="Logout").click()
    page.get_by_label("Username").fill("testmanager")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_role("button", name="Log in").click()
    page.goto(f"{base_url}/approvals/")
    expect(page.get_by_text("150.75 CAD")).to_be_visible()
    page.screenshot(path="jules-scratch/verification/05_approval_dashboard.png")
    page.get_by_role("link", name="Approve").click()
    expect(page.get_by_text("No pending approvals.")).to_be_visible()
    page.screenshot(path="jules-scratch/verification/06_approval_dashboard_empty.png")

    # --- 6. Set up an approval rule
    page.get_by_role("link", name="Logout").click()
    page.get_by_label("Username").fill("testadmin")
    page.get_by_label("Password").fill("testpassword")
    page.get_by_role("button", name="Log in").click()
    page.goto(f"{base_dir}/settings/approval-rule/")
    page.get_by_role("link", name="Manage Approval Steps").click()
    page.get_by_label("Approver").select_option(label="testmanager")
    page.get_by_label("Sequence").fill("1")
    page.get_by_role("button", name="Add Step").click()
    page.screenshot(path="jules-scratch/verification/07_approval_steps.png")

    browser.close()

with sync_playwright() as playwright:
    run_verification(playwright)