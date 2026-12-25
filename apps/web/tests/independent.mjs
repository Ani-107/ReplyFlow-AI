import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const p = await browser.newPage({ viewport: { width: 1440, height: 990 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.name));
  p.on("response", (r) => {
    if (
      r.status() >= 400 &&
      !(r.status() === 401 && r.url().endsWith("/api/state"))
    )
      errors.push(r.status() + " " + new URL(r.url()).pathname);
  });
  await p.goto("http://127.0.0.1:3000");
  await p.getByText("Enter Demo", { exact: true }).click();
  await p.getByText("Start Product Tour").waitFor();
  let failures = 0;
  assert.equal(await p.getByText("Administrator", { exact: true }).count(), 0);
  for (const i of [0, 1, 2, 3, 4, 5, 6, 7, 8]) {
    await p.locator("nav button").nth(i).click();
    await p.waitForTimeout(450);
    if (i === 7 || i === 8)
      await p.getByText("Audit trail and policy", { exact: true }).click();
    const text = await p.locator("article").innerText();
    const forbidden = await p.locator("article button").allInnerTexts();
    const denied = forbidden.filter((x) =>
      /Save review policy|Reindex|New document|Edit document|Edit draft version|Upload document/i.test(
        x,
      ),
    );
    console.log(i, await p.locator("h1").first().innerText(), denied);
    if (denied.length || text.includes("Administrator · Local SQLite"))
      failures++;
    if ([4, 7, 8].includes(i))
      await p.screenshot({ path: "../../audit-view-" + i + ".png" });
  }
  console.log("errors", errors, "permission mismatches", failures);
  assert.equal(failures + errors.length, 0);
} finally {
  await browser.close();
}
