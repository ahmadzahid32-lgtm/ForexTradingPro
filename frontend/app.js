const API_EXECUTION =
    "/api/execution";

const API_ACCOUNT =
    "/api/account";

const API_HEALTH =
    "/api/health";

let selectedTimeframe =
    "M5";


function fmt(
    value,
    digits = 2
) {

    if (
        value === null
        || value === undefined
        || Number.isNaN(
            Number(value)
        )
    ) {
        return "--";
    }

    return Number(
        value
    ).toFixed(
        digits
    );
}


function setText(
    id,
    value
) {

    const el =
        document.getElementById(
            id
        );

    if (el) {
        el.textContent =
            value;
    }
}


function colorClass(
    text
) {

    const value =
        String(
            text || ""
        ).toUpperCase();

    if (
        value.includes(
            "BUY"
        )
        || value.includes(
            "BULLISH"
        )
        || value.includes(
            "VALID"
        )
    ) {
        return "positive";
    }

    if (
        value.includes(
            "SELL"
        )
        || value.includes(
            "BEARISH"
        )
        || value.includes(
            "MISSED"
        )
    ) {
        return "negative";
    }

    if (
        value.includes(
            "READY"
        )
        || value.includes(
            "WAIT"
        )
    ) {
        return "warning";
    }

    return "neutral";
}


function applyClass(
    id,
    value
) {

    const el =
        document.getElementById(
            id
        );

    if (!el) {
        return;
    }

    el.classList.remove(
        "positive",
        "negative",
        "warning",
        "neutral"
    );

    el.classList.add(
        colorClass(
            value
        )
    );
}


function renderList(
    id,
    values,
    emptyText
) {

    const container =
        document.getElementById(
            id
        );

    if (!container) {
        return;
    }

    container.innerHTML =
        "";

    if (
        !values
        || values.length === 0
    ) {

        const li =
            document.createElement(
                "li"
            );

        li.textContent =
            emptyText;

        container.appendChild(
            li
        );

        return;
    }

    values.forEach(
        item => {

            const li =
                document.createElement(
                    "li"
                );

            li.textContent =
                item;

            container.appendChild(
                li
            );
        }
    );
}


async function loadHealth() {

    try {

        const response =
            await fetch(
                API_HEALTH,
                {
                    cache:
                        "no-store"
                }
            );

        const data =
            await response.json();

        const dot =
            document.getElementById(
                "connection-dot"
            );

        const text =
            document.getElementById(
                "connection-text"
            );

        if (
            data.mt5_connected
        ) {

            dot.className =
                "status-dot connected";

            text.textContent =
                "MT5 Connected";
        }

        else {

            dot.className =
                "status-dot error";

            text.textContent =
                "MT5 Disconnected";
        }
    }

    catch (error) {

        const dot =
            document.getElementById(
                "connection-dot"
            );

        const text =
            document.getElementById(
                "connection-text"
            );

        dot.className =
            "status-dot error";

        text.textContent =
            "API Offline";
    }
}


async function loadAccount() {

    try {

        const response =
            await fetch(
                API_ACCOUNT,
                {
                    cache:
                        "no-store"
                }
            );

        if (!response.ok) {
            return;
        }

        const data =
            await response.json();

        setText(
            "balance",
            fmt(
                data.balance
            )
        );

        setText(
            "equity",
            fmt(
                data.equity
            )
        );

        setText(
            "floating-pnl",
            fmt(
                data.profit
            )
        );

        setText(
            "free-margin",
            fmt(
                data.margin_free
            )
        );

        applyClass(
            "floating-pnl",
            Number(
                data.profit
            ) >= 0
            ? "BUY"
            : "SELL"
        );
    }

    catch (error) {

        console.error(
            "Account load failed",
            error
        );
    }
}


function renderTimeframes(
    summary
) {

    const container =
        document.getElementById(
            "timeframe-cards"
        );

    container.innerHTML =
        "";

    const order = [
        "M1",
        "M5",
        "M15",
        "M30",
        "H1",
        "H4",
        "D1"
    ];

    order.forEach(
        timeframe => {

            const data =
                summary[
                    timeframe
                ] || {};

            const buyer =
                Number(
                    data
                        .buyer_pressure
                    || 0
                );

            const seller =
                Number(
                    data
                        .seller_pressure
                    || 0
                );

            const card =
                document.createElement(
                    "div"
                );

            card.className =
                "tf-card";

            card.innerHTML = `
                <div class="tf-name">
                    ${timeframe}
                </div>

                <div class="tf-line">
                    <span>Trend</span>
                    <strong class="${colorClass(data.trend)}">
                        ${data.trend || "--"}
                    </strong>
                </div>

                <div class="tf-line">
                    <span>Momentum</span>
                    <strong class="${colorClass(data.momentum)}">
                        ${data.momentum || "--"}
                    </strong>
                </div>

                <div class="tf-line">
                    <span>Location</span>
                    <strong>
                        ${data.price_location || "--"}
                    </strong>
                </div>

                <div class="tf-line">
                    <span>RVOL</span>
                    <strong>
                        ${fmt(data.rvol, 2)}
                    </strong>
                </div>

                <div class="tf-line">
                    <span>B / S</span>
                    <strong>
                        ${fmt(buyer, 0)} / ${fmt(seller, 0)}
                    </strong>
                </div>

                <div class="tf-volume">
                    <div class="volume-bar">
                        <div
                            class="volume-fill"
                            style="width:${Math.max(0, Math.min(100, buyer))}%"
                        ></div>
                    </div>
                </div>
            `;

            container.appendChild(
                card
            );
        }
    );
}


function renderExecution(
    data
) {

    const decision =
        data.decision || {};

    const execution =
        data.execution || {};

    const market =
        data.market || {};

    const entry =
        execution
            .entry_zone
        || {};

    const targets =
        execution
            .targets
        || {};

    const freshness =
        execution
            .trigger_freshness
        || {};

    const trigger =
        execution
            .trigger
        || {};

    const distance =
        execution
            .distance_from_entry
        || {};

    const rr =
        execution
            .remaining_risk_reward
        || {};


    setText(
        "gold-price",
        fmt(
            market.bid
        )
    );

    setText(
        "spread",
        `Spread ${fmt(
            market.spread,
            2
        )}`
    );


    setText(
        "brain-state",
        decision.state
        || "NO TRADE"
    );

    setText(
        "confidence",
        `${decision.confidence || 0}/100`
    );

    applyClass(
        "brain-state",
        decision.state
    );


    renderList(
        "brain-reasons",
        decision.reasons,
        "No confirmed reasons"
    );

    renderList(
        "brain-missing",
        decision.missing,
        "Nothing missing"
    );

    renderList(
        "brain-warnings",
        decision.warnings,
        "No warnings"
    );


    setText(
        "direction",
        decision.direction
        || "--"
    );

    applyClass(
        "direction",
        decision.direction
    );


    setText(
        "entry-status",
        execution.entry_status
        || "--"
    );

    applyClass(
        "entry-status",
        execution.entry_status
    );


    setText(
        "entry-low",
        fmt(
            entry.low
        )
    );

    setText(
        "entry-high",
        fmt(
            entry.high
        )
    );

    setText(
        "stop-loss",
        fmt(
            execution.stop_loss
        )
    );

    setText(
        "tp1",
        fmt(
            targets.tp1
        )
    );

    setText(
        "tp2",
        fmt(
            targets.tp2
        )
    );

    setText(
        "tp3",
        fmt(
            targets.tp3
        )
    );


    setText(
        "instruction",
        execution.instruction
        || "WAIT"
    );

    applyClass(
        "instruction",
        execution.instruction
    );


    setText(
        "entry-quality",
        execution.entry_quality
        || "--"
    );


    setText(
        "trigger-status",
        freshness.status
        || (
            trigger.found
            ? "FOUND"
            : "NO_TRIGGER"
        )
    );


    setText(
        "trigger-age",
        freshness.age_candles
        !== null
        && freshness.age_candles
        !== undefined
        ? `${freshness.age_candles} candles`
        : "--"
    );


    setText(
        "entry-relationship",
        distance.relationship
        || distance.state
        || "--"
    );


    setText(
        "entry-distance",
        distance
            .atr_distance
        !== undefined
        ? `${fmt(
            distance.atr_distance,
            2
        )} ATR`
        : "--"
    );


    setText(
        "do-not-chase",
        execution.do_not_chase
        ? "YES"
        : "NO"
    );

    applyClass(
        "do-not-chase",
        execution.do_not_chase
        ? "SELL"
        : "BUY"
    );


    const rrValues = [
        rr.tp1,
        rr.tp2,
        rr.tp3
    ]
        .filter(
            value =>
                value !== undefined
                && value !== null
        );

    setText(
        "remaining-rr",
        rrValues.length
        ? rrValues
            .map(
                value =>
                    fmt(
                        value,
                        2
                    )
            )
            .join(
                " / "
            )
        : "--"
    );


    renderTimeframes(
        data.timeframe_summary
        || {}
    );
}


async function loadExecution() {

    try {

        const response =
            await fetch(
                API_EXECUTION,
                {
                    cache:
                        "no-store"
                }
            );

        if (!response.ok) {

            throw new Error(
                `Execution API ${response.status}`
            );
        }

        const data =
            await response.json();

        renderExecution(
            data
        );
    }

    catch (error) {

        console.error(
            "Execution load failed",
            error
        );

        setText(
            "brain-state",
            "API ERROR"
        );

        applyClass(
            "brain-state",
            "SELL"
        );
    }
}


async function loadChart(
    timeframe
) {

    selectedTimeframe =
        timeframe;

    setText(
        "chart-label",
        `GOLD · ${timeframe}`
    );

    try {

        const response =
            await fetch(
                `/api/candles/${timeframe}?count=100`,
                {
                    cache:
                        "no-store"
                }
            );

        if (!response.ok) {
            return;
        }

        const data =
            await response.json();

        drawCandles(
            data.candles || []
        );

        drawVolume(
            data.candles || []
        );
    }

    catch (error) {

        console.error(
            "Chart load failed",
            error
        );
    }
}


function drawCandles(
    candles
) {

    const canvas =
        document.getElementById(
            "price-chart"
        );

    const ctx =
        canvas.getContext(
            "2d"
        );

    const width =
        canvas.width;

    const height =
        canvas.height;

    ctx.clearRect(
        0,
        0,
        width,
        height
    );


    if (
        !candles
        || candles.length === 0
    ) {
        return;
    }


    const highs =
        candles.map(
            c => c.high
        );

    const lows =
        candles.map(
            c => c.low
        );

    const maxPrice =
        Math.max(
            ...highs
        );

    const minPrice =
        Math.min(
            ...lows
        );

    const range =
        Math.max(
            maxPrice
            - minPrice,
            0.01
        );


    const leftPad =
        15;

    const rightPad =
        65;

    const topPad =
        20;

    const bottomPad =
        25;

    const plotWidth =
        width
        - leftPad
        - rightPad;

    const plotHeight =
        height
        - topPad
        - bottomPad;


    function yFor(
        price
    ) {

        return (
            topPad
            + (
                maxPrice
                - price
            )
            / range
            * plotHeight
        );
    }


    ctx.strokeStyle =
        "#1d3445";

    ctx.lineWidth =
        1;


    for (
        let i = 0;
        i <= 5;
        i++
    ) {

        const y =
            topPad
            + (
                plotHeight
                / 5
            )
            * i;

        ctx.beginPath();

        ctx.moveTo(
            leftPad,
            y
        );

        ctx.lineTo(
            width
            - rightPad,
            y
        );

        ctx.stroke();


        const price =
            maxPrice
            - (
                range
                / 5
            )
            * i;

        ctx.fillStyle =
            "#8ba3b5";

        ctx.font =
            "11px Segoe UI";

        ctx.fillText(
            price.toFixed(
                2
            ),
            width
            - rightPad
            + 8,
            y + 4
        );
    }


    const step =
        plotWidth
        / candles.length;

    const candleWidth =
        Math.max(
            2,
            step * 0.55
        );


    candles.forEach(
        (
            candle,
            index
        ) => {

            const x =
                leftPad
                + index
                * step
                + step
                / 2;

            const openY =
                yFor(
                    candle.open
                );

            const closeY =
                yFor(
                    candle.close
                );

            const highY =
                yFor(
                    candle.high
                );

            const lowY =
                yFor(
                    candle.low
                );


            const bullish =
                candle.close
                >= candle.open;

            const color =
                bullish
                ? "#20cf86"
                : "#ff5366";


            ctx.strokeStyle =
                color;

            ctx.fillStyle =
                color;


            ctx.beginPath();

            ctx.moveTo(
                x,
                highY
            );

            ctx.lineTo(
                x,
                lowY
            );

            ctx.stroke();


            const bodyTop =
                Math.min(
                    openY,
                    closeY
                );

            const bodyHeight =
                Math.max(
                    1,
                    Math.abs(
                        closeY
                        - openY
                    )
                );


            ctx.fillRect(
                x
                - candleWidth
                / 2,
                bodyTop,
                candleWidth,
                bodyHeight
            );
        }
    );
}


function drawVolume(
    candles
) {

    const canvas =
        document.getElementById(
            "volume-chart"
        );

    const ctx =
        canvas.getContext(
            "2d"
        );

    const width =
        canvas.width;

    const height =
        canvas.height;


    ctx.clearRect(
        0,
        0,
        width,
        height
    );


    if (
        !candles
        || candles.length === 0
    ) {
        return;
    }


    const volumes =
        candles.map(
            candle =>
                Number(
                    candle.volume
                    || 0
                )
        );


    const maxVolume =
        Math.max(
            ...volumes,
            1
        );


    const step =
        width
        / candles.length;

    const barWidth =
        Math.max(
            2,
            step * 0.65
        );


    candles.forEach(
        (
            candle,
            index
        ) => {

            const volume =
                Number(
                    candle.volume
                    || 0
                );

            const barHeight =
                (
                    volume
                    / maxVolume
                )
                * (
                    height - 10
                );


            const bullish =
                candle.close
                >= candle.open;


            ctx.fillStyle =
                bullish
                ? "#1b9e6b"
                : "#bb4153";


            ctx.fillRect(

                index
                * step
                + step
                / 2
                - barWidth
                / 2,

                height
                - barHeight,

                barWidth,

                barHeight
            );
        }
    );
}


document
    .getElementById(
        "timeframe-select"
    )
    .addEventListener(
        "change",
        event => {

            loadChart(
                event.target.value
            );
        }
    );


async function refreshAll() {

    await Promise.all(
        [
            loadHealth(),
            loadAccount(),
            loadExecution(),
            loadChart(
                selectedTimeframe
            )
        ]
    );
}


refreshAll();


setInterval(
    loadExecution,
    3000
);


setInterval(
    loadAccount,
    5000
);


setInterval(
    loadHealth,
    5000
);


setInterval(
    () => {

        loadChart(
            selectedTimeframe
        );

    },
    5000
);