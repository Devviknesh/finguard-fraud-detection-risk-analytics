import { expect, test } from "@playwright/test";

const PROD_URL = "https://finguard-fraud-detection-risk-analy.vercel.app";

test("Live production verification: full E2E, RBAC, demo isolation, and mobile", async ({ browser }) => {
  test.setTimeout(120_000);

  // Context A: Analyst -> Simulate -> Investigate -> Export -> Logout -> Auditor
  const contextA = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await contextA.newPage();
  const consoleErrors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });

  await page.goto(PROD_URL);
  await expect(page.getByText("FinGuard — Banking Transaction Fraud Detection & Risk Analytics")).toBeVisible({
    timeout: 15_000,
  });

  // 1. Login as Demo Risk Analyst
  await page.getByRole("link", { name: /Launch Dashboard/i }).first().click();
  await expect(page).toHaveURL(/\/login/);
  await page.getByRole("button", { name: /Risk Analyst/i }).click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });

  // 2. Dashboard KPIs & charts
  await expect(page.getByRole("heading", { name: "Executive Risk Dashboard" })).toBeVisible();
  await expect(page.getByText("Total Transactions")).toBeVisible({ timeout: 15_000 });
  await expect(page.locator(".recharts-area").first()).toBeVisible({ timeout: 15_000 });

  // 3. Transaction Monitoring & filter
  await page.getByRole("link", { name: /Transaction Monitoring/i }).click();
  await expect(page).toHaveURL(/\/transactions/);
  await page.getByLabel("Filter by risk level").selectOption("CRITICAL");
  await expect(page.locator("tbody tr").first()).toContainText("CRITICAL", { timeout: 15_000 });

  // 4. Transaction Detail
  await page.locator("tbody tr").first().click();
  await expect(page).toHaveURL(/\/transactions\/\d+/, { timeout: 15_000 });
  await expect(page.getByText("Explainable Risk Assessment")).toBeVisible({ timeout: 15_000 });

  // 5 & 6 & 7 & 8. Transaction Simulator (Normal + Critical)
  await page.getByRole("link", { name: /Transaction Simulator/i }).click();
  await expect(page).toHaveURL(/\/simulator/);
  await expect(page.getByRole("button", { name: "Normal Transaction" })).toBeEnabled({ timeout: 15_000 });
  await page.getByRole("button", { name: "Normal Transaction" }).click();
  await expect(page.getByRole("button", { name: /Run Fraud Detection Simulation/i })).toBeEnabled({ timeout: 10_000 });
  await expect(page.getByLabel("City")).toHaveValue("Chandigarh", { timeout: 5_000 });
  await page.getByRole("button", { name: /Run Fraud Detection Simulation/i }).click();
  await expect(page.getByText(/No risk rules triggered/i)).toBeVisible({ timeout: 15_000 });

  await page.getByRole("button", { name: "Critical-Risk Takeover" }).click();
  await page.getByRole("textbox").nth(1).fill("IsolatedProdMerchant");
  await page.getByRole("button", { name: /Run Fraud Detection Simulation/i }).click();
  await expect(page.getByText(/Triggered Rules & Contributions/i)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/automatically created for analyst review/i)).toBeVisible({ timeout: 15_000 });

  // 9 & 10. Alert investigation + private note
  await page.getByRole("link", { name: /Investigate/i }).click();
  await expect(page).toHaveURL(/\/alerts/);
  await page.getByLabel("Update investigation status").selectOption("CONFIRMED_FRAUD");
  await page.getByPlaceholder(/Confirmed takeover/i).fill("Session A production verification");
  await page.getByRole("button", { name: /Update Investigation Status/i }).click();
  await expect(page.getByText(/Alert status updated/i)).toBeVisible({ timeout: 15_000 });

  await page.getByPlaceholder(/Add an investigation note/i).fill("SessionA_Secret_Note_991");
  await page.getByRole("button", { name: /Add Note/i }).click();
  await expect(page.getByText("SessionA_Secret_Note_991")).toBeVisible({ timeout: 15_000 });

  // 13. Export CSV
  await page.getByRole("link", { name: /Reports/i }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download CSV/i }).first().click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toContain(".csv");

  // 14. Logout -> Auditor login -> Audit Logs + Read-only check
  await page.getByRole("button", { name: /Sign Out/i }).click();
  await expect(page).toHaveURL(/\/login/);
  await page.getByRole("button", { name: /Auditor/i }).click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });

  await page.getByRole("link", { name: /Audit Logs/i }).click();
  await expect(page.locator("tbody").getByText("TRANSACTION_SIMULATED").first()).toBeVisible({ timeout: 15_000 });
  await expect(page.locator("tbody").getByText("ALERT_STATUS_UPDATED").first()).toBeVisible({ timeout: 15_000 });

  await page.getByRole("link", { name: /Fraud Alerts/i }).click();
  await expect(page.getByText(/Read-only Auditor role/i)).toBeVisible({ timeout: 15_000 });

  await page.getByRole("link", { name: /Transaction Simulator/i }).click();
  await expect(page.getByText(/Auditor accounts have read-only access/i)).toBeVisible({ timeout: 15_000 });

  // Context B: Completely separate browser session must NOT see Context A's simulated merchant or note,
  // and Demo Admin Preview must NOT be able to modify global settings.
  const contextB = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const pageB = await contextB.newPage();
  await pageB.goto(`${PROD_URL}/login`);
  await pageB.getByRole("button", { name: /Admin Preview/i }).click();
  await expect(pageB).toHaveURL(/\/dashboard/, { timeout: 20_000 });

  await pageB.getByRole("link", { name: /Transaction Monitoring/i }).click();
  await pageB.getByPlaceholder(/Search TXN ref/i).fill("IsolatedProdMerchant");
  await expect(pageB.getByText("No transactions match the selected filters.")).toBeVisible({ timeout: 15_000 });

  await pageB.getByRole("link", { name: /Settings & Admin/i }).click();
  await expect(pageB.getByText(/Demo users cannot modify global configuration/i)).toBeVisible({ timeout: 15_000 });

  // Mobile responsiveness check
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${PROD_URL}/dashboard`);
  await expect(page.getByRole("heading", { name: "Executive Risk Dashboard" })).toBeVisible({ timeout: 15_000 });

  expect(consoleErrors).toEqual([]);
  await contextA.close();
  await contextB.close();
});
