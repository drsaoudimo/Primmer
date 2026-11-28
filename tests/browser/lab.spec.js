import { test, expect } from "@playwright/test";

test("Arabic interface, exact factors, report and language switching", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await page.locator(".analyze-button").click();
  await expect(page.locator(".factor-number")).toHaveText(["101", "103"]);
  await expect(page.locator(".result-label")).toContainText("اكتمل");
  const download = page.waitForEvent("download");
  await page.locator('[data-action="export"]').click();
  expect((await download).suggestedFilename()).toBe(
    "primmer-factorization.json",
  );
  await page.locator('[data-action="lang"]').click();
  await expect(page.locator("html")).toHaveAttribute("lang", "fr");
  await expect(page.locator(".result-label")).toContainText("complète");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("dir", "ltr");
  expect(errors).toEqual([]);
});

test("invalid values are rejected without digit filtering", async ({
  page,
}) => {
  await page.goto("/");
  await page.locator("#number").fill("-15");
  await page.locator(".analyze-button").click();
  await expect(page.locator('[role="alert"]')).toBeVisible();
  await expect(page.locator(".result-box")).toHaveCount(0);
});

test("prime counting and nth prime are exact within documented bounds", async ({
  page,
}) => {
  await page.goto("/#primes");
  await page.locator('[data-action="prime"]').click();
  await expect(page.locator(".big-number")).toHaveText("78498");
  await page.locator('[data-prime-mode="nth"]').click();
  await page.locator('[data-action="prime"]').click();
  await expect(page.locator(".big-number")).toHaveText("104729");
  await page.locator("#prime-n").fill("1000000000001");
  await page.locator('[data-action="prime"]').click();
  await expect(page.locator('[role="alert"]')).toBeVisible();
  await page.locator('[value="approx"]').check();
  await page.locator('[data-action="prime"]').click();
  await expect(page.locator(".prime-answer .warning-label")).toBeVisible();
});

test("independent A1 audit displays all passing checks", async ({ page }) => {
  await page.goto("/#matrix");
  await page.locator('[data-action="audit"]').click();
  await expect(page.locator(".audit-list code")).toHaveCount(9);
  expect(await page.locator(".audit-list code").allTextContents()).toEqual(
    Array(9).fill("PASS"),
  );
  await expect(page.locator(".key-metric").first()).toContainText(
    "2791565409721962556837460",
  );
  await expect(page.locator(".katex-error")).toHaveCount(0);
});

test("spectral result is explicitly conditional, not a proof", async ({
  page,
}) => {
  await page.goto("/#riemann");
  await page.locator('[data-action="spectral"]').click();
  await expect(page.locator(".spectral-metrics")).toContainText(
    "0.047831017762643827",
  );
  await expect(page.locator(".zeros-chart>div")).toHaveCount(10);
  await expect(page.locator(".conditional-note").first()).toBeVisible();
  await expect(page.locator(".katex-error")).toHaveCount(0);
});

test("ECM and SAT really calculate", async ({ page }) => {
  await page.goto("/#research");
  await page.locator('[data-action="ecm"]').click();
  await expect(page.locator(".ecm-steps")).toContainText("731 = 17 × 43");
  await page.locator('[data-action="sat"]').click();
  await expect(page.locator(".sat-output")).toContainText("false");
  await page.locator("#cnf").fill("[[1],[-1]]");
  await page.locator('[data-action="sat"]').click();
  await expect(page.locator(".sat-output .badge")).toHaveClass(/amber/);
  await page.locator('[data-action="benchmark"]').click();
  await expect(page.locator(".benchmark-table tbody tr")).toHaveCount(6);
});

test("AI has no embedded secret and fails explicitly when unconfigured", async ({
  page,
  request,
}) => {
  await page.goto("/#ai");
  await expect(page.locator('[data-action="chat"]')).toBeDisabled();
  await page.locator('[data-action="verify"]').click();
  await expect(page.locator(".verify-output")).toContainText("N = 101 × 103");
  await page.locator("#candidate").fill("102");
  await page.locator('[data-action="verify"]').click();
  await expect(page.locator(".verify-output")).toContainText("N mod d = 101");
  await page.route("**/api/models", (route) =>
    route.fulfill({
      json: {
        ok: true,
        configured: false,
        models: [{ id: "test:free", name: "Test free model" }],
      },
    }),
  );
  await page.locator('[data-action="models"]').click();
  await page.locator("#prompt").fill("Explain Pollard rho");
  await page.locator('[data-action="chat"]').click();
  await expect(page.locator('[role="alert"]')).toBeVisible();
  const response = await request.get("/.env");
  expect(response.status()).toBe(404);
});

test("mobile Arabic and French have no horizontal overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  for (const lang of ["ar", "fr"]) {
    if (lang === "fr") await page.locator('[data-action="lang"]').click();
    await expect(page.locator("html")).toHaveAttribute("lang", lang);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBeTruthy();
    await page.locator(".mobile-menu").click();
    await expect(page.locator("body")).toHaveClass(/menu-open/);
    await page.locator('.nav-link[href="#primes"]').click();
    await expect(page.locator("body")).not.toHaveClass(/menu-open/);
    await page.goto("/");
  }
});

test("all mathematical workspaces remain readable on a narrow screen", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [route, action] of [
    ["matrix", "audit"],
    ["riemann", "spectral"],
    ["research", "ecm"],
    ["ai", "verify"],
  ]) {
    await page.goto("/#" + route);
    await page.locator('[data-action="' + action + '"]').click();
    await expect(page.locator(".loading")).toHaveCount(0);
    await expect(page.locator(".katex-error")).toHaveCount(0);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBeTruthy();
  }
});

test("A1-Gram dynamic map is computed, N-dependent and connected to rho", async ({
  page,
}) => {
  await page.goto("/#research");
  await page.locator('[data-action="a1-map"]').click();
  await expect(page.locator(".dynamic-output")).toContainText("9426");
  await expect(page.locator(".map-vectors")).toContainText("-454913463");
  const before = await page.locator(".parameter-list").textContent();
  await page.locator("#dynamic-n").fill("10404");
  await expect(page.locator(".dynamic-output")).toHaveCount(0);
  await page.locator('[data-action="a1-map"]').click();
  await expect(page.locator(".parameter-list")).not.toHaveText(before);
  await page.goto("/");
  await page.locator("#number").fill("10000000089000000133");
  await page.locator(".analyze-button").click();
  await expect(page.locator(".result-label")).toContainText("اكتمل");
  await expect(page.locator(".engine-diagnostics")).toContainText("Brent–GMP");
  await expect(page.locator(".engine-diagnostics small")).toContainText(
    "استُخدم",
  );
});

test("RH checks distinguish proved algebra from two missing hypotheses", async ({
  page,
}) => {
  await page.goto("/#riemann");
  await page.locator('[data-action="criterion"]').click();
  await expect(page.locator(".criterion-checks")).toContainText("1602");
  await expect(page.locator(".criterion-checks .verified-check")).toHaveCount(
    2,
  );
  await expect(page.locator(".criterion-checks .unproved-check")).toHaveCount(
    2,
  );
  await page.locator('[data-action="defect"]').click();
  await expect(page.locator(".defect-output .badge")).toContainText("سالب");
  await page.locator("#defectDelta").fill("0");
  await page.locator('[data-action="defect"]').click();
  await expect(page.locator(".defect-output .badge")).toContainText("صفر");
  await page.locator('[data-action="li-study"]').click();
  await expect(page.locator(".li-coefficients>div")).toHaveCount(8);
  await expect(page.locator(".katex-error")).toHaveCount(0);
  await page.locator('[data-action="lang"]').click();
  await expect(page.locator(".criterion-checks")).toContainText(
    "non démontrée",
  );
  await expect(page.locator(".criterion-checks .warning-label")).toContainText(
    "pas une preuve",
  );
});

test("new research panels fit narrow screens and expose no fake certificates", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#riemann");
  for (const action of ["criterion", "defect", "li-study"]) {
    await page.locator('[data-action="' + action + '"]').click();
    await expect(page.locator(".loading")).toHaveCount(0);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  }
  await page.goto("/#research");
  await page.locator('[data-action="a1-map"]').click();
  await expect(page.locator(".dynamic-output")).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});

test("bounded ECM compares both schedules without claiming A1 superiority", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#research");
  await page.locator('[data-action="ecm-compare"]').click();
  await expect(page.locator(".ecm-search-output")).toContainText("1000003");
  await expect(page.locator(".ecm-search-output")).toContainText("A1-Gram");
  await expect(page.locator(".ecm-search-output")).toContainText("PRNG");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await page.locator('[data-action="lang"]').click();
  await expect(page.locator(".ecm-search-card")).toContainText(
    "pas un certificat",
  );
  await page.locator("#ecm-search-n").fill("101");
  await expect(page.locator(".ecm-search-output")).toHaveCount(0);
  await page.locator('[data-action="ecm-compare"]').click();
  await expect(page.locator(".ecm-search-output")).toContainText(
    "Aucun facteur",
  );
});

test("Li enclosures expose rational endpoints, not an RH certificate", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#riemann");
  await page.locator('[data-action="li-study"]').click();
  await expect(page.locator(".li-coefficients>div")).toHaveCount(8);
  await page.locator(".li-coefficients summary").first().click();
  await expect(
    page.locator(".li-coefficients details p").first(),
  ).toContainText("L =");
  await expect(page.locator(".li-study-card")).not.toContainText("undefined");
  await expect(page.locator(".li-study-card")).toContainText("256");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});
