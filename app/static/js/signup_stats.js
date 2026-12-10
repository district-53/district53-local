(function () {
    const box = document.getElementById("stats-box");
    if (!box) return;

    const TOTAL = parseInt(box.dataset.total, 10);
    const inputs = box.querySelectorAll(".stat-input");
    const left = document.getElementById("points-left");
    const badge = document.getElementById("points-badge");
    const hint = document.getElementById("points-hint");
    const submit = box.closest("form").querySelector("button[type='submit']");

    function update() {
        const used = Array.from(inputs).reduce(
            (sum, el) => sum + (parseInt(el.value, 10) || 0), 0
        );
        const remaining = TOTAL - used;
        const ok = remaining === 0;

        left.textContent = remaining;
        badge.className = "badge fs-6 " + (ok ? "text-bg-success" : remaining < 0 ? "text-bg-danger" : "text-bg-warning");
        hint.textContent = ok
            ? "All points distributed."
            : remaining < 0
                ? "Too many points: remove " + (-remaining) + "."
                : "You still have " + remaining + " points to spend.";
        submit.disabled = !ok;
    }

    inputs.forEach(el => el.addEventListener("input", update));
    update();
})();
