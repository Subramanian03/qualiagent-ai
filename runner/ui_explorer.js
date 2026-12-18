"use strict";

const { chromium } = require("@playwright/test");

async function exploreHtml(html) {
    const browser = await chromium.launch({
        headless: true,
    });

    try {
        const context = await browser.newContext({
            serviceWorkers: "block",
        });

        try {
            await context.route("**/*", async (route) => {
                await route.abort();
            });

            const page = await context.newPage();

            await page.setContent(html, {
                waitUntil: "domcontentloaded",
                timeout: 10000,
            });

            const result = await page.evaluate(() => {
                const visible = (element) => {
                    const style = window.getComputedStyle(element);

                    return (
                        style.display !== "none" &&
                        style.visibility !== "hidden" &&
                        element.getClientRects().length > 0
                    );
                };

                const describe = (element) => {
    const tag = element.tagName.toLowerCase();

    const label = (
        element.getAttribute("aria-label") ||
        element.labels?.[0]?.innerText ||
        element.getAttribute("placeholder") ||
        (
            tag === "button" || tag === "a"
                ? element.innerText
                : ""
        ) ||
        ""
    ).trim().slice(0, 150);

    const role = (
        element.getAttribute("role") ||
        (
            tag === "button"
                ? "button"
                : tag === "a"
                    ? "link"
                    : null
        )
    );

    const locator = element.id
        ? {
            strategy: "id",
            value: element.id,
        }
        : element.getAttribute("data-testid")
            ? {
                strategy: "testid",
                value: element.getAttribute("data-testid"),
            }
            : label && role
                ? {
                    strategy: "role",
                    role,
                    name: label,
                }
                : element.getAttribute("name")
                    ? {
                        strategy: "name",
                        value: element.getAttribute("name"),
                    }
                    : null;

    return {
        tag,
        type: element.getAttribute("type") || null,
        id: element.id || null,
        name: element.getAttribute("name") || null,
        label: label || null,
        role,
        locator,
    };
};

                return {
                    title: document.title,
                    inputs: Array.from(
                        document.querySelectorAll(
                            "input, textarea, select"
                        )
                    ).filter(visible).map(describe),
                    buttons: Array.from(
                        document.querySelectorAll("button")
                    ).filter(visible).map(describe),
                    links: Array.from(
                        document.querySelectorAll("a[href]")
                    ).filter(visible).map(describe),
                    forms: document.querySelectorAll("form").length,
                };
            });

            return result;
        } finally {
            await context.close();
        }
    } finally {
        await browser.close();
    }
}

module.exports = {
    exploreHtml,
};
