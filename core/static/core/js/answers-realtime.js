(() => {
    const container = document.getElementById("answers-realtime");

    if (!container) {
        return;
    }

    const questionId = container.dataset.questionId;
    const page = Number(container.dataset.page);

    const answersContent = document.getElementById("answers-content");
    const answersCount = document.getElementById("answers-count");
    const newAnswerAlert = document.getElementById("new-answer-alert");

    const centrifuge = new Centrifuge(
        container.dataset.centrifugoUrl,
        {
            token: container.dataset.centrifugoToken,
        }
    );

    const subscription = centrifuge.newSubscription(
        `questions:${questionId}`
    );

    async function refreshAnswers(answerId) {
        if (page !== 1) {
            newAnswerAlert.hidden = false;
            return;
        }

        const url = new URL(window.location.href);

        url.searchParams.set("page", "1");
        url.searchParams.set("answers_only", "1");
        url.searchParams.set("answer_id", answerId);

        const response = await fetch(url, {
            cache: "no-store",
            headers: {
                "Accept": "application/json",
            },
        });

        if (!response.ok) {
            throw new Error("Failed to load answers");
        }

        const data = await response.json();

        const extraAnswers = Array.from(
            answersContent.querySelectorAll("[data-realtime-extra]")
        );

        answersContent.innerHTML = data.html;

        for (const answer of extraAnswers.reverse()) {
            if (!document.getElementById(answer.id)) {
                answersContent.prepend(answer);
            }
        }

        if (
            data.new_answer_html &&
            !document.getElementById(`answer-${answerId}`)
        ) {
            const answer = document.createElement("div");

            answer.id = `answer-${answerId}`;
            answer.dataset.realtimeExtra = "true";
            answer.innerHTML = data.new_answer_html;

            answersContent.prepend(answer);
        }

        answersCount.textContent = `Answers: ${data.answers_count}`;

        document.dispatchEvent(new Event("answers:updated"));
    }

    let pending = Promise.resolve();

    subscription.on("publication", (ctx) => {
        pending = pending
            .then(() => refreshAnswers(ctx.data.answer_id))
            .catch((error) => {
                console.error("Failed to update answers:", error);
                newAnswerAlert.hidden = false;
            });
    });

    subscription.subscribe();
    centrifuge.connect();
})();