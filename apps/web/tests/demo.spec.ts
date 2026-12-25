import { test, expect } from "@playwright/test";
import { spawn } from "node:child_process";
import path from "node:path";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import os from "node:os";
const api = "http://127.0.0.1:8127";
let server: ReturnType<typeof spawn>;
test.beforeAll(async () => {
  const scratch = mkdtempSync(path.join(os.tmpdir(), "rf-"));
  server = spawn("python", ["-m", "uvicorn", "main:app", "--port", "8127"], {
    cwd: path.resolve("../../services"),
    env: {
      ...process.env,
      REPLYFLOW_MODE: "mock",
      AI_MODE: "mock",
      REPLYFLOW_DB: path.join(scratch, "test.sqlite"),
    },
  });
  server.once("exit", () =>
    rmSync(scratch, { recursive: true, force: true, maxRetries: 3 }),
  );
  await expect
    .poll(
      async () =>
        fetch(api + "/api/state")
          .then((r) => r.status)
          .catch(() => 0),
      { timeout: 15000 },
    )
    .toBe(200);
});
test.afterAll(() => server.kill());
test.afterEach(async ({ page }) => {
  await page.unrouteAll({ behavior: "wait" });
});
test.beforeEach(async ({ page }) => {
  await page.route("**/api/**", async (route) => {
    const response = await route.fetch({
      url: api + new URL(route.request().url()).pathname,
    });
    await route.fulfill({ response });
  });
  await page.goto("/");
  await expect(page.locator("h1")).toHaveText("Dashboard");
});
test("follow-up approval, delivery, and reply suppression", async ({
  page: p,
}) => {
  await p.locator("nav button").nth(3).click();
  await p.getByText("Simulate outgoing quotation").click();
  await expect(p.getByText("Engagement timeline")).toBeVisible();
  await p.getByText("+7 days", { exact: true }).click();
  await expect(p.getByText("Generate follow-up")).toBeEnabled();
  await p.getByRole("button", { name: "Process jobs" }).click();
  await expect(p.getByLabel("Follow-up body")).toBeVisible();
  await expect(p.getByText("Approve follow-up")).toBeDisabled();
  for (const box of await p.locator("fieldset input").all()) await box.check();
  await p.getByText("Approve follow-up").click();
  await expect(p.getByText("Simulate approved delivery")).toBeVisible();
  await p.screenshot({ path: "../../phase8-center.png", fullPage: true });
  await p.getByText("Simulate approved delivery").click();
  await expect(p.getByText(/Follow-up delivered in simulation/)).toBeVisible();
  await p.getByText("Simulate customer reply").click();
  await expect(p.getByText(/reply .*Inbox/)).toBeVisible();
  await p.reload();
  await p.locator("nav button").nth(3).click();
  await expect(p.getByText(/reply .*Inbox/)).toBeVisible();
});
test("approval queue, feedback and escalations", async ({ page: p }) => {
  await p.locator("nav button").nth(7).click();
  await p.getByPlaceholder("Search reviews").fill("M0005");
  await p.locator("button.task").first().click();
  await expect(p.getByText("Approve acknowledgment")).toBeDisabled();
  await p.getByText("Reviewer notes and feedback").click();
  await p
    .getByPlaceholder("Internal note or edit reason")
    .fill("Verify service details");
  await p.getByText("Add note").click();
  await expect(p.getByText(/Compare changes .*1 review events/)).toBeVisible();
  await p.screenshot({ path: "../../phase6-review.png", fullPage: true });
  await p.locator("nav button").nth(8).click();
  await expect(p.locator("button.task").first()).toBeVisible();
  await p.setViewportSize({ width: 390, height: 844 });
  expect(
    await p.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
test("search, edit, save, reload, approve and schedule", async ({
  page: p,
}) => {
  await p.getByPlaceholder("Search inquiries...").fill("Olivia");
  await expect(p.locator("button.tablerow")).toHaveCount(1);
  await p.locator("button.tablerow").click();
  const draft = p.getByLabel("Response draft");
  await draft.fill((await draft.inputValue()).replace("Hi ", "Hello "));
  await p.getByText("Save draft", { exact: true }).click();
  await expect(p.getByText(/save · Alex/i)).toBeVisible();
  await p.reload();
  await p.getByText("Olivia Bennett").click();
  await expect(draft).toHaveValue(/^Hello/);
  await p.getByRole("group", { name: "Approval checklist" }).waitFor();
  for (const box of await p.locator("fieldset input").all()) await box.check();
  await p.getByText("Approve", { exact: true }).click();
  await expect(p.getByText(/Simulation only/)).toBeVisible();
  await p.getByLabel("Follow-up date").fill("2099-01-02T11:00");
  await p.getByText("Schedule", { exact: true }).click();
  await expect(p.getByText(/Scheduled for/)).toBeVisible();
  await p.getByText("Simulate customer reply").click();
  await expect(p.getByText("Reminders paused")).toBeVisible();
});
test("categories, rejection, escalation and status", async ({ page: p }) => {
  await p.getByText("View inbox").click();
  await p.getByLabel("Category", { exact: true }).selectOption("Booking");
  await p.getByText("James Wilson").click();
  await p.getByText("Reject", { exact: true }).click();
  await expect(p.getByText("Rejected", { exact: true })).toBeVisible();
  await p.getByText("Mark in review").click();
  await expect(p.locator(".heading .badge")).toHaveText("In review");
  await p.getByText("Escalate", { exact: true }).click();
  await expect(p.locator(".heading .badge")).toHaveText("Escalated");
});
for (const width of [1440, 820, 390])
  test("navigation " + width, async ({ page: p }) => {
    await p.setViewportSize({ width, height: 890 });
    for (let i = 0; i < 7; i++) {
      if (width <= 1030) await p.getByLabel("Toggle navigation").click();
      await p.locator("nav button").nth(i).click();
      await expect(p.locator("h1")).toBeVisible();
      expect(
        await p.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      if (i === 5) {
        await p.getByText("Run checks").click();
        await expect(p.getByText(/Last run at/)).toBeVisible();
      }
      if (i === 1) {
        await p.locator("button.tablerow").first().click();
        expect(
          await p.evaluate(() => document.documentElement.scrollWidth),
        ).toBeLessThanOrEqual(width);
      }
    }
  });
test("keyboard drill-down and status filtering", async ({ page: p }) => {
  const card = p.locator(".stat").first();
  const n = Number(await card.locator("b").innerText());
  await card.focus();
  await p.keyboard.press("Enter");
  await expect(p.locator("button.tablerow")).toHaveCount(Math.min(25, n));
  await expect(p.getByText(n + " inquiries")).toBeVisible();
  await p.getByText(/Clear filter/).click();
  await expect(p.locator("button.tablerow")).toHaveCount(25);
  await expect(p.getByText("500 inquiries")).toBeVisible();
  await p.getByLabel("Status", { exact: true }).selectOption("Approved");
  await expect(
    p.locator("button.tablerow").first().locator(".badge"),
  ).toHaveText("Approved");
});

test("page, search by thread and view prior conversation", async ({
  page: p,
}) => {
  await p.getByText("View inbox").click();
  await p.getByText("Next", { exact: true }).click();
  await expect(p.getByText(/Page 2 of 20/)).toBeVisible();
  await p.getByPlaceholder("Search inquiries...").fill("T0003");
  await p.locator("button.tablerow").click();
  await expect(p.getByText("Conversation history")).toBeVisible();
  await expect(p.getByText(/Hello Sophia/)).toBeVisible();
});
test("edit, persist and inspect knowledge revisions", async ({ page: p }) => {
  await p.getByText("Knowledge Base", { exact: true }).first().click();
  await p.getByText("Edit document").click();
  const area = p.getByLabel("Document text");
  await area.fill((await area.inputValue()) + "\nLocal review only.");
  await p.getByText("Save draft", { exact: true }).click();
  await expect(p.getByText(/Local review only/)).toBeVisible();
  await p.reload();
  await p.locator("nav button").nth(4).click();
  await expect(p.getByText(/Local review only/)).toBeVisible();
  await p.getByRole("button", { name: /Version 1/ }).click();
  await expect(p.getByText(/Local review only/)).toHaveCount(0);
  await p.getByLabel("Search documents").fill("refund policy");
  await expect(p.getByRole("heading", { name: "Refund policy" })).toBeVisible();
  await p.locator("nav button").nth(5).click();
  await expect(p.getByText(/500 primary emails/)).toBeVisible();
  await p.getByText(/Source distribution/).click();
  await expect(p.getByText("Multiple requests")).toBeVisible();
});

test("AI analysis, generation, regeneration and human draft protection", async ({
  page: p,
}) => {
  await p.getByPlaceholder("Search inquiries...").fill("M0004");
  await p.locator("button.tablerow").click();
  await p.getByRole("button", { name: "Analyze Email" }).click();
  await expect(
    p.getByRole("heading", { name: "Missing information", exact: true }),
  ).toBeVisible();
  await p.getByRole("button", { name: "Generate Draft" }).click();
  await expect(
    p.getByText("Re: Your service question", { exact: true }),
  ).toBeVisible();
  await p.getByRole("button", { name: "Regenerate" }).click();
  await expect(
    p.locator("summary").filter({ hasText: "AI history (3)" }),
  ).toBeVisible();
  await p.getByLabel("Response draft").fill("Local changes");
  await p.getByRole("button", { name: "Regenerate" }).click();
  await expect(p.getByText("Save your edits before running AI.")).toBeVisible();
  await expect(p.getByLabel("Response draft")).toHaveValue("Local changes");
  await p.reload();
  await p.getByPlaceholder("Search inquiries...").fill("M0004");
  await p.locator("button.tablerow").click();
  await expect(p.getByText("AI history (3)")).toBeVisible();
});

test("playground and publication", async ({ page: p }) => {
  await p.locator("nav button").nth(4).click();
  await p.getByText("Retrieval playground").click();
  await p.getByText("Search evidence").click();
  await expect(p.getByText("Grounded", { exact: true })).toBeVisible();
  await p
    .locator("summary")
    .filter({ hasText: "Cancellation policy" })
    .first()
    .click();
  await p.getByText("Open source document").first().click();
  await p.screenshot({ path: "../../phase5-playground.png", fullPage: true });
  await p.setViewportSize({ width: 390, height: 840 });
  await p.screenshot({ path: "../../phase5-mobile.png", fullPage: true });
  expect(await p.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(
    390,
  );
  await p.getByText("Create or upload").click();
  await p.getByLabel("Title", { exact: true }).fill("Test policy");
  await p.getByLabel("Preview text").fill("Synthetic test guidance");
  await p.getByText("Create draft").click();
  await p.getByText("Submit for approval").click();
  await p.getByText("Approve version").click();
  await expect(p.getByText(/BN-17 .*Indexed/)).toBeVisible();
});

test("benchmark comparison and append-only case review", async ({ page }) => {
  test.skip(!existsSync(path.resolve("../../evaluation")), "Private evaluation overlay required");
  await page.goto("/?view=evaluation");
  await page.getByLabel("Benchmark sample").selectOption("validation");
  for (let i = 0; i < 2; i++) {
    await page.getByRole("button", { name: "Run benchmark" }).click();
    await expect(page.getByText(/of 310 cases/)).toBeVisible({
      timeout: 20000,
    });
    await expect(
      page.getByRole("button", { name: "Run benchmark" }),
    ).toBeEnabled({ timeout: 20000 });
  }
  await page.getByLabel("Compare run").selectOption({ index: 1 });
  await expect(page.getByText("0 pp", { exact: true }).first()).toBeVisible();
  await page.getByLabel("Case filter").selectOption("All");
  await page.getByRole("button", { name: "Record review" }).click();
  await expect(page.getByText(/Review 1 · Needs expert review/)).toBeVisible();
  await page.reload();
  await page.getByLabel("Case filter").selectOption("All");
  await expect(page.getByText(/Review 1 · Needs expert review/)).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
