import { expect, test } from "@playwright/test";
import path from "path";

const SCREENSHOTS_DIR = path.resolve(__dirname, "../../docs/screenshots");

test("Complete FinGuard 14-step user journey & RBAC verification", async ({ page }) => {
  const consoleErrors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });

  // Landing Page
  await page.goto("/");
  await expect(page.getByText("FinGuard — Banking Transaction Fraud Detection & Risk Analytics")).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "01-landing.png"), fullPage: false });

  // 1. User logs in (Demo Risk Analyst)
  await page.getByRole("link", { name: /Launch Dashboard/i }).first().click();
  await expect(page).toHaveURL(/\/login/);
  await page.getByRole("button", { name: /Risk Analyst/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  // 2. User opens the dashboard & verifies dynamic KPIs
  await expect(page.getByRole("heading", { name: "Executive Risk Dashboard" })).toBeVisible();
  await expect(page.getByText("Total Transactions")).toBeVisible();
  await expect(page.locator(".recharts-area").first()).toBeVisible();
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "02-dashboard.png"), fullPage: false });

  // 3. User filters transactions
  await page.getByRole("link", { name: /Transaction Monitoring/i }).click();
  await expect(page).toHaveURL(/\/transactions/);
  await page.getByLabel("Filter by risk level").selectOption("CRITICAL");
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "03-transactions.png"), fullPage: false });

  // 4. User opens a transaction detail page
  const firstRow = page.locator("tbody tr").first();
  await firstRow.click();
  await expect(page).toHaveURL(/\/transactions\/\d+/);
  await expect(page.getByText("Explainable Risk Assessment")).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "04-transaction-detail.png"), fullPage: false });

  // 5. User simulates a normal transaction
  await page.getByRole("link", { name: /Transaction Simulator/i }).click();
  await expect(page).toHaveURL(/\/simulator/);
  await expect(page.getByRole("button", { name: "Normal Transaction" })).toBeEnabled({ timeout: 15_000 });
  await page.getByRole("button", { name: "Normal Transaction" }).click();
  await expect(page.getByRole("button", { name: /Run Fraud Detection Simulation/i })).toBeEnabled({ timeout: 10_000 });
  await page.getByRole("button", { name: /Run Fraud Detection Simulation/i }).click();
  await expect(page.getByText(/No risk rules triggered/i)).toBeVisible();

  // 6 & 7 & 8. User simulates a suspicious transaction -> explanation + alert generated
  await page.getByRole("button", { name: "Critical-Risk Takeover" }).click();
  await page.getByRole("button", { name: /Run Fraud Detection Simulation/i }).click();
  await expect(page.getByText(/Triggered Rules & Contributions/i)).toBeVisible();
  await expect(page.getByText(/automatically created for analyst review/i)).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "05-simulator-critical.png"), fullPage: false });

  // 9 & 10. Analyst reviews the generated alert & changes investigation status
  await page.getByRole("link", { name: /Investigate/i }).click();
  await expect(page).toHaveURL(/\/alerts/);
  await page.getByLabel("Update investigation status").selectOption("CONFIRMED_FRAUD");
  await page.getByPlaceholder(/Confirmed takeover/i).fill("Verified via E2E automated audit");
  await page.getByRole("button", { name: /Update Investigation Status/i }).click();
  await expect(page.getByText(/Alert status updated/i)).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "06-alerts-investigation.png"), fullPage: false });

  // Check Analytics & Model Evaluation + Customer Risk Profiles
  await page.getByRole("link", { name: /Risk & ML Analytics/i }).click();
  await expect(page.getByText(/Isolation Forest/i).first()).toBeVisible();
  await expect(page.getByText("HIGH_AMOUNT_DEVIATION").first()).toBeVisible();
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "07-analytics-ml.png"), fullPage: false });

  // 13. Export a report
  await page.getByRole("link", { name: /Reports/i }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download CSV/i }).first().click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toContain(".csv");

  // 14. Analyst logs out
  await page.getByRole("button", { name: /Sign Out/i }).click();
  await expect(page).toHaveURL(/\/login/);

  // 11 & 12. Auditor logs in, verifies audit trail recorded actions, and is prevented from modifications
  await page.getByRole("button", { name: /Auditor/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.getByRole("link", { name: /Audit Logs/i }).click();
  await expect(page.locator("tbody").getByText("TRANSACTION_SIMULATED").first()).toBeVisible();
  await expect(page.locator("tbody").getByText("ALERT_STATUS_UPDATED").first()).toBeVisible();
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "08-audit-logs.png"), fullPage: false });

  // Auditor blocked from modifying alerts or simulating
  await page.getByRole("link", { name: /Fraud Alerts/i }).click();
  await expect(page.getByText(/Read-only Auditor role/i)).toBeVisible();

  await page.getByRole("link", { name: /Transaction Simulator/i }).click();
  await expect(page.getByText(/Auditor accounts have read-only access/i)).toBeVisible();

  // Mobile viewport check
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("link", { name: /Executive Dashboard/i }).or(page.getByLabel("Open menu")).first().click().catch(() => {});
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Executive Risk Dashboard" })).toBeVisible();

  expect(consoleErrors).toEqual([]);
});
