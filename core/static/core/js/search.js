(function () {
    const form = document.getElementById("header-search");
    const input = document.getElementById("search-input");
    const results = document.getElementById("search-results");

    if (!form || !input || !results) {
        return;
    }

    let timer;
    let controller;

    function hideResults() {
        results.replaceChildren();
        results.hidden = true;
    }

    function cancelSearch() {
        clearTimeout(timer);

        if (controller) {
            controller.abort();
        }
    }

    function showMessage(message) {
        results.replaceChildren();

        const item = document.createElement("div");
        item.className = "list-group-item";
        item.textContent = message;

        results.appendChild(item);
        results.hidden = false;
    }

    async function search() {
        cancelSearch();

        const query = input.value.trim();

        if (!query) {
            hideResults();
            return;
        }

        controller = new AbortController();
        const signal = controller.signal;

        const url = new URL(form.dataset.searchUrl, window.location.origin);
        url.searchParams.set("q", query);

        try {
            const response = await fetch(url, {
                signal,
                headers: {
                    "Accept": "application/json",
                },
            });

            if (!response.ok) {
                throw new Error("Search request failed");
            }

            const data = await response.json();

            if (signal.aborted) {
                return;
            }

            results.replaceChildren();

            if (!data.results.length) {
                showMessage("No questions found.");
                return;
            }

            for (const question of data.results) {
                const link = document.createElement("a");

                link.className =
                    "list-group-item list-group-item-action text-break";
                link.href = question.url;
                link.textContent = question.title;

                results.appendChild(link);
            }

            results.hidden = false;
        } catch (error) {
            if (signal.aborted) {
                return;
            }

            console.error(error);
            showMessage("Search failed. Try again.");
        }
    }

    input.addEventListener("input", function () {
        cancelSearch();
        hideResults();

        if (input.value.trim()) {
            timer = setTimeout(search, 300);
        }
    });

    form.addEventListener("submit", function (event) {
        event.preventDefault();
        search();
    });

    document.addEventListener("click", function (event) {
        if (!form.contains(event.target)) {
            cancelSearch();
            hideResults();
        }
    });

    input.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            cancelSearch();
            hideResults();
        }
    });
})();