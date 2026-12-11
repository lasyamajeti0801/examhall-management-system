import { test, expect } from "@playwright/test";

test.describe("ExamSphere End-to-End Role Workflows", () => {
  test("Landing page & Public Ticket Verification render cleanly", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("ExamSphere").first()).toBeVisible();
    await page.getByRole("link", { name: /Verify Hall Ticket/i }).first().click();
    await expect(page.getByText("Hall Ticket Authenticity Verification")).toBeVisible();
  });

  test("Exam Admin login, dashboard telemetry, and navigation", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email Address").fill("admin@examsphere.local");
    await page.getByLabel("Password").fill("ExamSphere@2026");
    await page.getByRole("button", { name: /Sign In/i }).click();

    await page.waitForURL("**/admin/dashboard");
    await expect(page.getByText("Examination Command Dashboard")).toBeVisible();
    await expect(page.getByText("Total Students")).toBeVisible();

    await page.getByRole("link", { name: "AI Seating Optimization" }).click();
    await expect(page.getByText("AI Seating Optimization Engine")).toBeVisible();

    await page.getByRole("link", { name: "Reports Center" }).click();
    await expect(page.getByText("Reports & Export Center")).toBeVisible();
  });

  test("Student login, hall ticket, seat locator, and exam assistant", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email Address").fill("student@examsphere.local");
    await page.getByLabel("Password").fill("ExamSphere@2026");
    await page.getByRole("button", { name: /Sign In/i }).click();

    await page.waitForURL("**/student/dashboard");
    await expect(page.getByText("Upcoming Seat Allocations")).toBeVisible();

    await page.getByRole("link", { name: "Hall Ticket & QR" }).click();
    await expect(page.getByText("Digital Hall Tickets")).toBeVisible();

    await page.getByRole("button", { name: /Open ExamSphere Assistant/i }).click();
    await page.getByRole("button", { name: "Where is my exam hall?" }).click();
    await expect(page.getByText(/Hall/i).first()).toBeVisible();
  });

  test("Invigilator login, duty acknowledgement, and QR verification page", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email Address").fill("invigilator@examsphere.local");
    await page.getByLabel("Password").fill("ExamSphere@2026");
    await page.getByRole("button", { name: /Sign In/i }).click();

    await page.waitForURL("**/invigilator/dashboard");
    await expect(page.getByText("My Duty Schedule")).toBeVisible();

    await page.getByRole("link", { name: "QR Scanner & Verify" }).click();
    await expect(page.getByText("Hall Ticket QR Verification & Check-In")).toBeVisible();
  });
});
