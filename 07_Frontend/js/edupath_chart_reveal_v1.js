(() => {
    "use strict";

    if (window.EduPathChartReveal) return;

    const cards = [
        "radarChart",
        "gapChart"
    ].map(id => {
        const canvas = document.getElementById(id);
        return canvas ? canvas.closest(".chart-card") : null;
    }).filter(Boolean);

    function reveal(card) {
        if (card.classList.contains("ep-chart-revealed")) {
            return;
        }

        card.classList.add("ep-chart-revealed");
    }

    if (!("IntersectionObserver" in window)) {
        cards.forEach(reveal);
    } else {
        const observer = new IntersectionObserver(
            entries => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        reveal(entry.target);
                        observer.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.1 }
        );

        cards.forEach(card => observer.observe(card));
    }

    window.EduPathChartReveal = {
        getCount: () => cards.length,
        getRevealedCount: () =>
            cards.filter(card =>
                card.classList.contains("ep-chart-revealed")
            ).length
    };

    console.log(
        "[EduPath Chart Reveal] READY:",
        cards.length,
        "cards"
    );
})();