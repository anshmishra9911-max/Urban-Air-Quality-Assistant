
"use strict";

(() => {
    const root = document.body;
    const themeButton = document.getElementById("theme-toggle");

    function applyTheme(theme) {
        const selected = theme === "dark" ? "dark" : "light";

        root.dataset.theme = selected;

        if (themeButton) {
            themeButton.setAttribute(
                "aria-label",
                selected === "dark"
                    ? "Switch to light mode"
                    : "Switch to dark mode"
            );
        }
    }

    let savedTheme = "light";

    try {
        savedTheme = localStorage.getItem("urban-air-theme") || "light";
    } catch {
        savedTheme = "light";
    }

    applyTheme(savedTheme);

    if (themeButton) {
        themeButton.addEventListener("click", () => {
            const nextTheme =
                root.dataset.theme === "dark" ? "light" : "dark";

            applyTheme(nextTheme);

            try {
                localStorage.setItem("urban-air-theme", nextTheme);
            } catch {
                // Theme remains functional for the current page.
            }
        });
    }

    document.querySelectorAll(".flash-dismiss").forEach((button) => {
        button.addEventListener("click", () => {
            const message = button.closest(".flash-message");

            if (message) {
                message.remove();
            }
        });
    });

    const note = document.getElementById("free_note");

    if (note) {
        const counter = document.createElement("small");

        counter.className = "field-hint";
        counter.setAttribute("aria-live", "polite");

        note.insertAdjacentElement("afterend", counter);

        function updateCounter() {
            counter.textContent =
                `${note.value.length}/500 characters`;
        }

        note.addEventListener("input", updateCounter);
        updateCounter();
    }

    // Avoid accidental duplicate submissions while a form is processing.
    document.querySelectorAll(
        "form.onboarding-form"
    ).forEach((form) => {
        form.addEventListener("submit", () => {
            const button = form.querySelector(
                'button[type="submit"]'
            );

            if (button) {
                button.disabled = true;
                button.setAttribute("aria-busy", "true");
                button.textContent = "Preparing your plan…";
            }
        });
    });
})();
