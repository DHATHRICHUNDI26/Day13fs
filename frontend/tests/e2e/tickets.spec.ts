import { expect, test } from "@playwright/test";

import { dueLabel, isoHoursFromNow, resetTickets, seedTickets } from "./fixtures";

test.beforeEach(async ({ request }) => {
  await resetTickets(request);
});

test("seeded tickets show UTC due dates and accessible SLA badges", async ({ page, request }) => {
  const withinCreated = isoHoursFromNow(-1);
  const overdueCreated = isoHoursFromNow(-10);
  const lateCreated = isoHoursFromNow(-30);

  await seedTickets(request, [
    {
      subject: "Within SLA ticket",
      priority: "critical",
      status: "open",
      created_at: withinCreated,
    },
    {
      subject: "Overdue ticket",
      priority: "high",
      status: "open",
      created_at: overdueCreated,
    },
    {
      subject: "Resolved late ticket",
      priority: "medium",
      status: "resolved",
      created_at: lateCreated,
      resolved_at: isoHoursFromNow(-2),
    },
  ]);

  await page.goto("/tickets");

  const withinRow = page.getByRole("row").filter({ hasText: "Within SLA ticket" });
  const overdueRow = page.getByRole("row").filter({ hasText: "Overdue ticket" });
  const lateRow = page.getByRole("row").filter({ hasText: "Resolved late ticket" });

  await expect(withinRow.getByLabel("SLA status: Within SLA")).toBeVisible();
  await expect(withinRow.getByText(dueLabel(withinCreated, 4))).toBeVisible();

  await expect(overdueRow.getByLabel("SLA status: Overdue")).toBeVisible();
  await expect(overdueRow.getByText(dueLabel(overdueCreated, 8))).toBeVisible();

  await expect(lateRow.getByLabel("SLA status: Resolved late")).toBeVisible();
  await expect(lateRow.getByText(dueLabel(lateCreated, 24))).toBeVisible();

  await expect(withinRow).toContainText("UTC");
});

test("data-quality tickets show the SLA-unavailable state", async ({ page }) => {
  await page.route(/\/api\/tickets$/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        {
          id: 1,
          subject: "Legacy ticket",
          description: null,
          priority: null,
          status: "open",
          created_at: "2026-01-05T09:00:00Z",
          resolved_at: null,
          updated_at: "2026-01-05T09:00:00Z",
          sla_due_at: null,
          sla_classification: "data_quality_exception",
          data_quality_reason: "missing_or_invalid_priority",
          is_overdue: false,
          is_resolved_late: false,
        },
      ]),
    });
  });

  await page.goto("/tickets");

  const row = page.getByRole("row").filter({ hasText: "Legacy ticket" });
  await expect(row.getByLabel("SLA status: SLA unavailable")).toBeVisible();
  await expect(row.getByText("SLA unavailable", { exact: true })).toHaveCount(2);
});

test("create and edit flow updates priority and resolves on time", async ({ page }) => {
  await page.goto("/tickets");

  await page.getByLabel("Subject").fill("Printer offline");
  await page.getByLabel("Description").fill("Second floor");
  await page.getByLabel("Priority").selectOption("medium");
  await page.getByRole("button", { name: "Create ticket" }).click();

  await expect(page.getByRole("link", { name: "Printer offline" })).toBeVisible();
  await page.getByRole("link", { name: "Printer offline" }).click();

  const due = page.getByTestId("sla-due");
  await expect(due).toContainText("UTC");
  const originalDue = (await due.textContent()) ?? "";

  await page.getByLabel("Priority").selectOption("critical");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(due).not.toHaveText(originalDue);

  await page.getByLabel("Status", { exact: true }).selectOption("resolved");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByLabel("SLA status: Resolved on time")).toBeVisible();
});

test("ticket list shows loading and empty states", async ({ page }) => {
  await page.route(/\/api\/tickets$/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 700));
    await route.continue();
  });

  await page.goto("/tickets");

  await expect(page.getByText("Loading tickets…")).toBeVisible();
  await expect(page.getByText("No tickets yet.")).toBeVisible();
});

test("ticket list shows an error state", async ({ page }) => {
  await page.route(/\/api\/tickets$/, async (route) => {
    await route.fulfill({ status: 500, contentType: "application/json", body: "{}" });
  });

  await page.goto("/tickets");

  await expect(page.getByRole("alert")).toContainText("Unable to load tickets.");
});

test("ticket detail shows not-found for a missing ticket id", async ({ page }) => {
  await page.goto("/tickets/999999");

  await expect(page.getByRole("heading", { name: "Ticket not found" })).toBeVisible();
});

test("ticket detail shows loading and error states", async ({ page, request }) => {
  await seedTickets(request, [
    {
      subject: "Detail state ticket",
      priority: "high",
      status: "open",
      created_at: isoHoursFromNow(-1),
    },
  ]);

  await page.route(/\/api\/tickets\/\d+$/, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 700));
    await route.continue();
  });

  await page.goto("/tickets");
  await page.getByRole("link", { name: "Detail state ticket" }).click();
  await expect(page.getByText("Loading ticket…")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Detail state ticket" })).toBeVisible();

  await page.unroute(/\/api\/tickets\/\d+$/);
  await page.route(/\/api\/tickets\/\d+$/, async (route) => {
    await route.fulfill({ status: 500, contentType: "application/json", body: "{}" });
  });
  await page.goto("/tickets");
  await page.getByRole("link", { name: "Detail state ticket" }).click();
  await expect(page.getByRole("alert")).toContainText("Unable to load ticket.");
});
