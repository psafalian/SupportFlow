import { expect, test, type Page } from "@playwright/test";

const password = "SupportFlow!Demo1";

async function login(page: Page, email: string) {
  await page.goto("/");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Support overview" })).toBeVisible();
}

test("requester opens a ticket and agent replies, notes, and resolves it", async ({ browser }) => {
  const subject = `E2E synthetic request ${Date.now()}`;
  const requester = await browser.newContext();
  const requesterPage = await requester.newPage();
  await login(requesterPage, "acme.requester@example.com");
  await requesterPage.getByRole("link", { name: "Ticket inbox", exact: true }).click();
  await requesterPage.getByRole("link", { name: "Open a ticket" }).click();
  await requesterPage.getByLabel("Subject").fill(subject);
  await requesterPage.getByLabel("Description").fill("Synthetic browser test: the status page is not refreshing.");
  await requesterPage.getByLabel("Priority").selectOption("high");
  await requesterPage.getByLabel("Category").fill("Browser test");
  await requesterPage.getByRole("button", { name: "Open ticket" }).click();
  await expect(requesterPage.getByRole("heading", { name: subject })).toBeVisible();
  await requester.close();

  const agent = await browser.newContext();
  const agentPage = await agent.newPage();
  await login(agentPage, "acme.agent@example.com");
  await agentPage.getByRole("link", { name: "Ticket inbox", exact: true }).click();
  await agentPage.getByLabel("Search tickets").fill(subject);
  await agentPage.getByRole("link", { name: new RegExp(subject) }).click();
  await agentPage.getByLabel("Customer-visible reply").fill("We found the refresh delay and are working on it.");
  await agentPage.getByRole("button", { name: "Send reply" }).click();
  await expect(agentPage.getByText("We found the refresh delay")).toBeVisible();
  await agentPage.getByLabel("Private note").fill("Synthetic private note: cache key reproduced.");
  await agentPage.getByRole("button", { name: "Add internal note" }).click();
  await expect(agentPage.getByText("Synthetic private note")).toBeVisible();
  await agentPage.getByRole("button", { name: "Triaged" }).click();
  await agentPage.getByRole("button", { name: "In progress" }).click();
  await agentPage.getByRole("button", { name: "Resolved" }).click();
  await expect(agentPage.getByText("Resolved", { exact: true }).first()).toBeVisible();
  await agent.close();
});

