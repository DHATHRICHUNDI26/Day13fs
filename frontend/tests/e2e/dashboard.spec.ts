import { expect, test } from "@playwright/test";

import { isoHoursFromNow, resetTickets, seedTickets } from "./fixtures";

test.beforeEach(async ({ request }) => {
  await resetTickets(request);
});

test("dashboard shows reconciled metrics, accessible labels, and UTC generated_at", async ({
  page,
  request,
}) => {
  await seedTickets(request, [
    {
      subject: "Within",
      priority: "critical",
      status: "open",
      created_at: isoHoursFromNow(-1),
    },
    {
      subject: "Overdue",
      priority: "high",
      status: "open",
      created_at: isoHoursFromNow(-10),
    },
    {
      subject: "Resolved late",
      priority: "medium",
      status: "resolved",
      created_at: isoHoursFromNow(-30),
      resolved_at: isoHoursFromNow(-2),
    },
  ]);

  await page.goto("/dashboard");

  await expect(page.getByRole("article", { name: "Total tickets" })).toContainText("3");
  await expect(page.getByRole("article", { name: "Within SLA" })).toContainText("1");
  await expect(page.getByRole("article", { name: "Overdue" })).toContainText("1");
  await expect(page.getByRole("article", { name: "Resolved late" })).toContainText("1");
  await expect(page.getByRole("article", { name: "Data quality exceptions" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Compliance" })).toContainText("33.3%");

  await expect(page.getByTestId("generated-at")).toContainText("UTC");

  await page.getByRole("button", { name: "Refresh dashboard" }).click();
  await expect(page.getByTestId("metric-total")).toContainText("3");
});

test("empty dashboard shows zero counts and compliance N/A", async ({ page }) => {
  await page.goto("/dashboard");

  await expect(page.getByRole("article", { name: "Total tickets" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Within SLA" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Overdue" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Resolved late" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Data quality exceptions" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Compliance" })).toContainText("N/A");
  await expect(page.getByText("No tickets yet.")).toBeVisible();
});

test("dashboard shows loading and error states", async ({ page }) => {
  await page.route(/\/api\/dashboard\/sla$/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 700));
    await route.continue();
  });

  await page.goto("/dashboard");
  await expect(page.getByText("Loading dashboard…")).toBeVisible();
  await expect(page.getByTestId("metric-total")).toBeVisible();

  await page.unroute(/\/api\/dashboard\/sla$/);
  await page.route(/\/api\/dashboard\/sla$/, async (route) => {
    await route.fulfill({ status: 500, contentType: "application/json", body: "{}" });
  });

  await page.goto("/dashboard");
  await expect(page.getByRole("alert")).toContainText("Unable to load dashboard.");
});

test("resolving an overdue ticket through the UI refreshes badge and dashboard", async ({
  page,
  request,
}) => {
  await seedTickets(request, [
    {
      subject: "Overdue flow ticket",
      priority: "high",
      status: "open",
      created_at: isoHoursFromNow(-10),
    },
  ]);

  await page.goto("/tickets");
  await page.getByRole("link", { name: "Overdue flow ticket" }).click();
  await expect(page.getByLabel("SLA status: Overdue")).toBeVisible();

  await page.getByLabel("Status", { exact: true }).selectOption("resolved");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByLabel("SLA status: Resolved late")).toBeVisible();

  await page.goto("/dashboard");
  await expect(page.getByRole("article", { name: "Total tickets" })).toContainText("1");
  await expect(page.getByRole("article", { name: "Overdue" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Resolved late" })).toContainText("1");
  await expect(page.getByRole("article", { name: "Within SLA" })).toContainText("0");
  await expect(page.getByRole("article", { name: "Compliance" })).toContainText("0.0%");

  await page.getByRole("button", { name: "Refresh dashboard" }).click();
  await expect(page.getByRole("article", { name: "Resolved late" })).toContainText("1");
});
