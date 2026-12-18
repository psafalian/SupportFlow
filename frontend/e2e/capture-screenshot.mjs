import { chromium } from "playwright";

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:5173";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
await page.goto(baseURL);
await page.getByLabel("Email").fill("acme.agent@example.com");
await page.getByLabel("Password").fill("SupportFlow!Demo1");
await page.getByRole("button", { name: "Sign in" }).click();
await page.getByRole("heading", { name: "Support overview" }).waitFor();
await page.screenshot({ path: "../docs/screenshots/dashboard.png", fullPage: true });
await browser.close();

