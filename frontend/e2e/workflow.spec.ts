import { test, expect, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";

async function connect(page: Page, from: number, to: number) {
  const nodes = page.locator(".react-flow__node");
  const source = nodes.nth(from).locator(".source").first();
  const target = nodes.nth(to).locator(".target");
  await expect(target).toBeVisible();
  const a = (await source.boundingBox())!,
    b = (await target.boundingBox())!;
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  await page.mouse.down();
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 20 });
  await page.mouse.up();
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.getByText("Create an account").click();
  await page.getByLabel("Display name").fill("Demo");
  await page.getByLabel("Email").fill(randomUUID() + "@example.com");
  await page.getByLabel("Password").fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Workflows" })).toBeVisible();
});

test("save, reload and execute connected nodes and reject a cycle", async ({
  page,
}) => {
  await page.getByText("New workflow").click();
  await page.getByLabel("Workflow name").fill("Welcome message");
  const palette = page.locator(".palette");
  await palette.getByText("Manual trigger").click();
  await page.locator("textarea").fill('{"name":"Ada"}');
  await palette.getByText("Transform data").click();
  await palette.getByText("Output").click();
  await expect(page.locator(".react-flow__node")).toHaveCount(3);
  await page.waitForTimeout(600);
  await connect(page, 0, 1);
  await connect(page, 1, 2);
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);
  await page.getByText("Test run").click();
  await expect(page.locator(".log .status").first()).toHaveText("SUCCEEDED", {
    timeout: 20000,
  });
  await expect(page.locator(".log details").last()).toContainText(
    "Hello, Ada!",
  );
  await page.getByText("History", { exact: true }).click();
  await expect(page.getByRole("heading", { name: "Executions" })).toBeVisible();
  await expect(page.locator(".log details").last()).toContainText(
    "Hello, Ada!",
  );
  await page.getByText("Open workflow").first().click();
  await page.waitForTimeout(700);
  await connect(page, 2, 1);
  await expect(page.locator(".react-flow__edge")).toHaveCount(3);
  await page.getByText("Test run").click();
  await expect(page.getByRole("alert")).toContainText("cycle");
});

test("open a branching template and require a credential", async ({ page }) => {
  await page.getByText("Templates").click();
  await page
    .locator("section")
    .filter({ hasText: "Smart Notification" })
    .getByText("Use template")
    .click();
  await expect(page.locator(".react-flow__node")).toHaveCount(4);
  await page.waitForTimeout(500);
  await page
    .locator(".react-flow__node")
    .filter({ hasText: "Is it urgent?" })
    .click();
  if (process.env.CAPTURE)
    await page.screenshot({ path: "../docs/editor.png" });
  await page.getByText("Activate", { exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("credential");
});
