(function () {
    const script = document.currentScript;
    const url = script.dataset.url;
    const interval = Number(script.dataset.interval) * 1000;

    const battle = document.querySelector("[data-live-battle]");
    const tournament = document.querySelector("[data-live-tournament]");
    const inbox = document.querySelector("[data-live-inbox]");
    let unread = null;
    let timer = null;

    function buildUrl() {
        const params = new URLSearchParams();
        if (battle) params.set("battle", battle.dataset.liveBattle);
        if (tournament) params.set("tournament", tournament.dataset.liveTournament);
        return url + "?" + params.toString();
    }

    function show(name, value) {
        document.querySelectorAll(`[data-live="${name}"]`).forEach(function (el) {
            el.textContent = value;
            if (name === "unread") el.classList.toggle("d-none", value === 0);
        });
    }

    async function poll() {
        try {
            const response = await fetch(buildUrl(), { headers: { Accept: "application/json" } });
            if (!response.ok) return;
            const state = await response.json();

            show("unread", state.unread);
            if (state.gold !== null) show("gold", state.gold);

            if (battle && state.battle !== battle.dataset.liveStatus) location.reload();
            if (tournament && state.tournament !== tournament.dataset.liveStatus) location.reload();
            if (inbox && unread !== null && state.unread > unread) location.reload();
            unread = state.unread;
        } catch {
        }
    }

    function start() {
        if (!timer) timer = setInterval(poll, interval);
    }

    function stop() {
        clearInterval(timer);
        timer = null;
    }

    document.addEventListener("visibilitychange", function () {
        if (document.hidden) {
            stop();
        } else {
            poll();
            start();
        }
    });

    if (!document.hidden) start();
})();
