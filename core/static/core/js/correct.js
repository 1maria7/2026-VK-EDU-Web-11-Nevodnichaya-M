(() => {
    function getCsrfToken() {
        const csrfInput = document.querySelector(
            'input[name="csrfmiddlewaretoken"]'
        );

        if (csrfInput) {
            return csrfInput.value;
        }

        const cookie = document.cookie
            .split("; ")
            .find((item) => item.startsWith("csrftoken="));

        return cookie
            ? decodeURIComponent(cookie.split("=")[1])
            : null;
    }

    const savedStates = new WeakMap();

    function initCorrectWidgets() {
        const widgets = document.querySelectorAll("[data-correct-widget]");

        widgets.forEach((widget) => {
            if (widget.dataset.correctInitialized === "true") {
                return;
            }

            widget.dataset.correctInitialized = "true";
            const checkbox = widget.querySelector(
                "[data-correct-checkbox]"
            );
            const errorElement = widget.querySelector(
                "[data-correct-error]"
            );
            const correctUrl = widget.dataset.correctUrl;

            if (!checkbox || !errorElement) {
                return;
            }

            savedStates.set(checkbox, checkbox.checked);



            function showError(message) {
                errorElement.textContent = message;
                errorElement.hidden = false;
            }

            checkbox.addEventListener("change", async () => {
                const relatedCheckboxes = Array.from(
                    document.querySelectorAll("[data-correct-widget]")
                )
                    .filter(
                        (item) =>
                            item.dataset.questionId === widget.dataset.questionId
                    )
                    .map(
                        (item) =>
                            item.querySelector("[data-correct-checkbox]")
                    )
                    .filter(Boolean);
                errorElement.textContent = "";
                errorElement.hidden = true;

                const csrfToken = getCsrfToken();

                if (!csrfToken || !correctUrl) {
                    checkbox.checked = savedStates.get(checkbox);
                    showError("Cannot send request. Refresh the page.");
                    return;
                }

                relatedCheckboxes.forEach((item) => {
                    item.disabled = true;
                });

                try {
                    const response = await fetch(correctUrl, {
                        method: "POST",
                        credentials: "same-origin",
                        headers: {
                            "X-CSRFToken": csrfToken,
                            "Content-Type": "application/x-www-form-urlencoded",
                            "Accept": "application/json",
                        },
                        body: new URLSearchParams({
                            question_id: widget.dataset.questionId,
                            is_correct: checkbox.checked ? "true" : "false",
                        }),
                    });

                    const data = await response.json().catch(() => ({}));

                    if (!response.ok) {
                        let message = data.error;

                        if (!message && data.errors) {
                            message = Object.values(data.errors)
                                .flat()
                                .map((error) => error.message)
                                .join(" ");
                        }

                        throw new Error(
                            message || `Request failed (HTTP ${response.status}).`
                        );
                    }

                    if (typeof data.is_correct !== "boolean") {
                        throw new Error("Invalid server response.");
                    }

                    if (data.is_correct) {
                        relatedCheckboxes.forEach((item) => {
                            item.checked = item === checkbox;
                            savedStates.set(item, item.checked);
                        });
                    } else {
                        checkbox.checked = false;
                        savedStates.set(checkbox, false);
                    }

                } catch (error) {
                    checkbox.checked = savedStates.get(checkbox);

                    showError(
                        error.message || "Failed to update correct answer."
                    );

                } finally {
                    relatedCheckboxes.forEach((item) => {
                        item.disabled = false;
                    });
                }
            });
        });
    }

    initCorrectWidgets();

    document.addEventListener("answers:updated", initCorrectWidgets);
})();