"""Visual theme and icon markup for Flow's Streamlit interface."""

import html

import streamlit as st


def icon(name: str) -> str:
    """Render a decorative Material symbol next to a visible label."""
    return f'<span class="flow-icon" aria-hidden="true">{html.escape(name)}</span>'


def apply_theme() -> None:
    st.html(f"<style>{_THEME}</style>")


_THEME = """
:root {
    --flow-bg: #101512;
    --flow-sidebar: #141a16;
    --flow-surface: #191f1b;
    --flow-raised: #202823;
    --flow-line: #2b362e;
    --flow-text: #f2f7f3;
    --flow-muted: #a1aea4;
    --flow-subtle: #88988b;
    --flow-accent: #78eea5;
    --flow-ink: #122219;
    --flow-negative: #f5a1a1;
    --flow-font: Inter, 'Aptos', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

[data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background: var(--flow-bg);
    color: var(--flow-text);
    font-family: var(--flow-font);
}

[data-testid="stMainBlockContainer"] {
    max-width: 1330px;
    padding: 2.45rem clamp(1.5rem, 3.7vw, 3.9rem) 3.5rem;
}

[data-testid="stHeader"] {
    background: transparent;
    height: 2.85rem;
    z-index: 20;
}

[data-testid="stDecoration"], [data-testid="stStatusWidget"], [data-testid="stMainMenu"], #MainMenu {
    display: none;
}

[data-testid="stSidebar"] {
    background: var(--flow-sidebar);
    border-right: 1px solid var(--flow-line);
}

@media (min-width: 850px) {
    [data-testid="stSidebar"]:is([aria-expanded="true"], [data-collapsed="false"]) {
        width: 15rem !important;
        min-width: 15rem !important;
        max-width: 15rem !important;
    }

    [data-testid="stSidebarUserContent"] {
        display: flex;
        flex-direction: column;
        min-height: 100%;
    }

    [data-testid="stSidebarUserContent"] > :has(> [data-testid="stVerticalBlock"]) {
        display: flex;
        flex-direction: column;
        flex: 1 1 auto;
    }

    [data-testid="stSidebarHeader"] {
        position: absolute;
        top: 0.6rem;
        right: 0.1rem;
        opacity: .8;
    }
}

[data-testid="stSidebarContent"] {
    padding-inline: .62rem;
}

[data-testid="stSidebarUserContent"] {
    margin-inline: 0;
    padding: 2.15rem .58rem 1.4rem;
}

[data-testid="stSidebarContent"] [data-testid="stVerticalBlock"] {
    gap: .75rem;
}

[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stExpandSidebarButton"] {
    color: var(--flow-muted);
    border-radius: .6rem;
}

[data-testid="stSidebarCollapseButton"] button:focus-visible,
[data-testid="stSidebarCollapsedControl"] button:focus-visible,
[data-testid="stExpandSidebarButton"]:focus-visible {
    outline: 2px solid var(--flow-accent);
    outline-offset: 2px;
}

.flow-brand {
    display: inline-flex;
    align-items: center;
    gap: .7rem;
    margin: .15rem 0 1.45rem .3rem;
    color: var(--flow-text);
    white-space: nowrap;
}

.flow-brand-mark {
    flex: none;
    position: relative;
    display: grid;
    place-items: center;
    width: 2.2rem;
    height: 2.2rem;
    color: var(--flow-ink);
    background: var(--flow-accent);
    border-radius: .72rem;
    box-shadow: inset 0 1px 0 rgb(255 255 255 / 27%);
    font-size: 1.18rem;
}

.flow-brand-mark:empty::after {
    content: '';
    width: .75rem;
    height: .75rem;
    border: 2px solid currentColor;
    border-radius: .15rem .65rem .15rem .65rem;
    transform: rotate(-24deg);
}

.flow-brand-name {
    font-size: 1.54rem;
    font-weight: 720;
    letter-spacing: -.052em;
    line-height: 1;
}

.flow-icon, .st-key-flow_nav [role="radiogroup"] label::before {
    font-family: 'Material Symbols Rounded', 'Material Symbols Outlined';
    font-weight: 400;
    font-style: normal;
    font-size: 1.2em;
    line-height: 1;
    letter-spacing: normal;
    text-transform: none;
    display: inline-block;
    white-space: nowrap;
    overflow: hidden;
    width: 1em;
    height: 1em;
    flex: none;
    vertical-align: middle;
    word-wrap: normal;
    direction: ltr;
    font-feature-settings: 'liga';
    font-variation-settings: 'FILL' 0, 'wght' 460, 'GRAD' 0, 'opsz' 24;
    -webkit-font-smoothing: antialiased;
    user-select: none;
}

.flow-eyebrow {
    margin: 0 0 .45rem;
    color: var(--flow-muted);
    font-size: .73rem;
    font-weight: 680;
    letter-spacing: .078em;
    line-height: 1.4;
    text-transform: uppercase;
}

[data-testid="stSidebar"] .flow-eyebrow {
    margin-left: .72rem;
    margin-bottom: 0;
    color: var(--flow-subtle);
}

.st-key-flow_nav {
    width: 100%;
}

.st-key-flow_nav [role="radiogroup"] {
    gap: .23rem;
    align-items: stretch;
}

.st-key-flow_nav [role="radiogroup"] > div {
    width: 100%;
}

.st-key-flow_nav [role="radiogroup"] label {
    position: relative;
    display: flex;
    align-items: center;
    gap: .72rem;
    min-height: 2.76rem;
    width: 100%;
    margin: 0;
    padding: .52rem .7rem;
    border: 1px solid transparent;
    border-radius: .72rem;
    color: var(--flow-muted);
    cursor: pointer;
    transition: color .16s ease, background .16s ease, border-color .16s ease;
}

.st-key-flow_nav [role="radiogroup"] label:hover {
    background: var(--flow-raised);
    color: var(--flow-text);
}

.st-key-flow_nav [role="radiogroup"] label:has(input:checked) {
    background: #20352a;
    border-color: #2d4938;
    color: var(--flow-accent);
}

.st-key-flow_nav [role="radiogroup"] label:has(input:focus-visible) {
    outline: 2px solid var(--flow-accent);
    outline-offset: 2px;
}

.st-key-flow_nav [role="radiogroup"] label:not([data-testid="stRadioOption"]) > div:first-child:not(:last-child),
.st-key-flow_nav [data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]) {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
}

.st-key-flow_nav [role="radiogroup"] label p {
    color: inherit;
    font: 560 .88rem/1.2 var(--flow-font);
}

.st-key-flow_nav [role="radiogroup"] > :nth-child(1):is(label)::before,
.st-key-flow_nav [role="radiogroup"] > :nth-child(1) label::before { content: 'space_dashboard'; }
.st-key-flow_nav [role="radiogroup"] > :nth-child(2):is(label)::before,
.st-key-flow_nav [role="radiogroup"] > :nth-child(2) label::before { content: 'receipt_long'; }
.st-key-flow_nav [role="radiogroup"] > :nth-child(3):is(label)::before,
.st-key-flow_nav [role="radiogroup"] > :nth-child(3) label::before { content: 'account_balance_wallet'; }
.st-key-flow_nav [role="radiogroup"] > :nth-child(4):is(label)::before,
.st-key-flow_nav [role="radiogroup"] > :nth-child(4) label::before { content: 'pie_chart'; }
.st-key-flow_nav [role="radiogroup"] > :nth-child(5):is(label)::before,
.st-key-flow_nav [role="radiogroup"] > :nth-child(5) label::before { content: 'settings'; }

.flow-page-title {
    margin: 0;
    padding: 0;
    color: var(--flow-text);
    font: 695 clamp(2.35rem, 3.8vw, 3.34rem)/1.05 var(--flow-font);
    letter-spacing: -.066em;
}

.flow-page-subtitle, .flow-section-subtitle {
    margin: .48rem 0 0;
    color: var(--flow-muted);
    font: 420 .9rem/1.5 var(--flow-font);
}

.flow-section-title {
    margin: 0;
    padding: 0;
    color: var(--flow-text);
    font: 670 1.23rem/1.2 var(--flow-font);
    letter-spacing: -.029em;
}

.flow-section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: .4rem .85rem;
    flex-wrap: wrap;
    padding-bottom: .15rem;
}

.flow-section-head .flow-section-subtitle {
    margin: 0;
    font-size: .79rem;
}

.flow-hero {
    position: relative;
    isolation: isolate;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 11.7rem;
    margin-top: .2rem;
    padding: 1.65rem clamp(1.2rem, 3.1vw, 2.35rem);
    background: radial-gradient(ellipse at 86% 89%, #286746 0, transparent 56%), linear-gradient(108deg, #1a3125 13%, #1c412e 72%, #214d38);
    border: 1px solid #335c43;
    border-radius: 1.32rem;
    box-shadow: 0 12px 30px rgb(3 12 7 / 15%), inset 0 1px rgb(211 255 225 / 4%);
}

.flow-hero-art {
    position: absolute;
    z-index: -1;
    inset: -62% -12% -83% 36%;
    transform: rotate(-17deg);
    pointer-events: none;
    opacity: .8;
    background: repeating-radial-gradient(ellipse at 64% 58%, transparent 0 12px, rgb(136 241 166 / 30%) 13px, transparent 14px 21px);
    mask-image: radial-gradient(ellipse at 66% 56%, #000 4%, rgb(0 0 0 / 88%) 31%, transparent 74%);
}

.flow-hero-label {
    display: flex;
    align-items: center;
    gap: .48rem;
    margin: 0 0 .55rem;
    color: #d3efda;
    font: 590 .9rem/1.3 var(--flow-font);
}

.flow-hero-label .flow-icon {
    color: #a6e2b9;
}

.flow-hero-value {
    margin: 0;
    color: #f5fff7;
    font: 710 clamp(2.6rem, 5vw, 4.1rem)/1.04 var(--flow-font);
    letter-spacing: -.067em;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}

.flow-hero-meta {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: .55rem;
    margin-top: .8rem;
    color: #c1e1ca;
    font: 470 .82rem/1.35 var(--flow-font);
}

.flow-hidden-amount {
    letter-spacing: .12em;
}

.st-key-flow_balance_controls {
    margin-top: -.25rem;
}

.flow-stat {
    min-width: 0;
    border-radius: 1rem;
    border: 1px solid var(--flow-line);
    background: var(--flow-surface);
}

.flow-stat {
    position: relative;
    padding: 1rem 1.15rem;
    min-height: 6rem;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.flow-stat-icon, .flow-row-icon, .flow-avatar {
    display: grid;
    place-items: center;
    flex: none;
    width: 2.3rem;
    height: 2.3rem;
    color: var(--flow-accent);
    background: #254031;
    border-radius: .66rem;
    font-size: .99rem;
}

.flow-stat-icon {
    position: absolute;
    right: .95rem;
    top: .95rem;
}

.flow-stat-icon.flow-negative, .flow-row-icon.flow-negative {
    color: var(--flow-negative);
    background: #3b292c;
}

.flow-stat-icon.flow-neutral, .flow-row-icon.flow-neutral {
    color: #c3b4ff;
    background: #332b46;
}

.flow-stat-label {
    display: block;
    margin: 0 2.51rem .32rem 0;
    color: var(--flow-muted);
    font: 520 .79rem/1.26 var(--flow-font);
}

.flow-stat-value {
    margin: 0 2.38rem 0 0;
    color: var(--flow-text);
    font: 690 clamp(1.33rem, 2.65vw, 1.78rem)/1.12 var(--flow-font);
    letter-spacing: -.044em;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}

.flow-row {
    display: flex;
    align-items: center;
    gap: .75rem;
    min-height: 3.54rem;
    padding: .65rem 0;
    border-bottom: 1px solid var(--flow-line);
}

.flow-row:last-child {
    border-bottom: 0;
}

.flow-row-main {
    flex: 1 1 auto;
    min-width: 0;
}

.flow-row-title {
    color: var(--flow-text);
    font: 650 .89rem/1.25 var(--flow-font);
    overflow-wrap: anywhere;
}

.flow-row-meta {
    margin-top: .22rem;
    color: var(--flow-muted);
    font: 440 .75rem/1.24 var(--flow-font);
    overflow-wrap: anywhere;
}

.flow-row-amount {
    flex: 0 1 auto;
    text-align: right;
    color: var(--flow-text);
    font: 700 .92rem/1.2 var(--flow-font);
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}

.flow-positive { color: var(--flow-accent); }
.flow-negative { color: var(--flow-negative); }
.flow-muted { color: var(--flow-muted); }
.flow-neutral { color: #c3b4ff; }

.flow-chart-legend {
    display: flex;
    flex-wrap: wrap;
    gap: .65rem 1rem;
    margin-top: .3rem;
}

.flow-legend-item {
    display: inline-flex;
    align-items: center;
    gap: .38rem;
    color: var(--flow-muted);
    font-size: .75rem;
    font-weight: 550;
}

.flow-legend-dot {
    display: inline-block;
    flex: none;
    width: .48rem;
    height: .48rem;
    border-radius: 50%;
    background: currentColor;
}

.flow-budget-meter {
    overflow: hidden;
    height: .52rem;
    margin-top: .6rem;
    border-radius: 4rem;
    background: #303c33;
}

.flow-budget-meter-fill {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: var(--flow-accent);
}

.flow-budget-meter-fill.flow-negative {
    background: var(--flow-negative);
}

.flow-profile {
    display: flex;
    align-items: center;
    gap: .65rem;
    min-width: 0;
    padding: .75rem .4rem;
    border-top: 1px solid var(--flow-line);
    color: var(--flow-muted);
    font-size: .8rem;
    overflow-wrap: anywhere;
}

.flow-profile strong, .flow-profile small {
    display: block;
    line-height: 1.3;
}

.flow-profile strong {
    color: var(--flow-text);
    font-weight: 640;
}

.flow-profile small {
    margin-top: .16rem;
    color: var(--flow-muted);
}

@media (min-width: 850px) {
    [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] > :is(.st-key-flow_sidebar_bottom, :has(> .st-key-flow_sidebar_bottom)) {
        margin-top: auto;
        flex: 0 0 auto;
    }
}

.flow-avatar {
    width: 2rem;
    height: 2rem;
    border-radius: 50%;
    font-size: .83rem;
    font-weight: 670;
}

.flow-distribution-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: .6rem;
    min-height: 1.47rem;
    color: var(--flow-muted);
    font-size: .8rem;
}

.flow-distribution-row > span {
    display: flex;
    align-items: center;
    gap: .48rem;
}

.flow-distribution-row strong {
    color: var(--flow-text);
    font-variant-numeric: tabular-nums;
}

.flow-empty {
    display: grid;
    justify-items: center;
    gap: .48rem;
    padding: 1.7rem 1rem;
    color: var(--flow-muted);
    text-align: center;
    font: 455 .87rem/1.5 var(--flow-font);
}

.flow-empty .flow-icon {
    box-sizing: content-box;
    padding: .55rem;
    border-radius: .7rem;
    color: var(--flow-accent);
    background: #24402e;
    font-size: 1.25rem;
}

.st-key-flow_chart, .st-key-flow_spending, .st-key-flow_activity, .st-key-flow_categories,
.st-key-flow_budget_total, .st-key-flow_auth {
    border: 1px solid var(--flow-line) !important;
    border-radius: 1rem !important;
    padding: 1.15rem !important;
    background: var(--flow-surface);
}

[data-testid="stMainBlockContainer"]:has(.st-key-flow_auth) {
    padding-top: clamp(2.4rem, 11svh, 6.8rem);
}

.st-key-flow_auth {
    max-width: 34rem;
    margin-inline: auto;
    padding: clamp(1.25rem, 3.2vw, 2rem) !important;
}

.st-key-flow_auth .flow-brand {
    margin: 0 0 .45rem;
}

.st-key-flow_auth [data-testid="stForm"] {
    padding: .6rem 0 0;
    border: 0;
    background: transparent;
}

@media (min-width: 721px) {
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-flow_chart) {
        align-items: stretch;
    }

    [data-testid="stColumn"]:has(.st-key-flow_chart, .st-key-flow_spending) > [data-testid="stVerticalBlock"] {
        height: 100%;
    }

    [data-testid="stLayoutWrapper"]:has(> .st-key-flow_chart, > .st-key-flow_spending) {
        flex: 1 1 auto;
    }
}

.st-key-flow_chart [data-testid="stVegaLiteChart"],
.st-key-flow_spending [data-testid="stVegaLiteChart"],
.st-key-flow_categories [data-testid="stVegaLiteChart"],
.st-key-flow_chart [data-testid="stPlotlyChart"],
.st-key-flow_categories [data-testid="stPlotlyChart"] {
    overflow: hidden;
    border-radius: .5rem;
}

[data-testid="stBaseButton-primary"], button[kind="primary"], button[kind="primaryFormSubmit"] {
    background: var(--flow-accent);
    border-color: var(--flow-accent);
    color: var(--flow-ink);
    border-radius: .72rem;
    min-height: 2.7rem;
    font-family: var(--flow-font);
    font-weight: 670;
    box-shadow: inset 0 1px rgb(255 255 255 / 15%);
}

[data-testid="stBaseButton-primary"] p, button[kind="primary"] p, button[kind="primaryFormSubmit"] p {
    color: inherit;
    font-weight: inherit;
}

[data-testid="stBaseButton-primary"]:hover, button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
    background: #9af4ba;
    border-color: #9af4ba;
    color: var(--flow-ink);
}

[data-testid="stBaseButton-secondary"], button[kind="secondary"], button[kind="secondaryFormSubmit"] {
    border-color: #37433a;
    border-radius: .68rem;
    background: var(--flow-raised);
}

[data-testid="stBaseButton-secondary"]:hover, button[kind="secondary"]:hover, button[kind="secondaryFormSubmit"]:hover {
    border-color: #57705d;
    color: var(--flow-text);
    background: #29352d;
}

.st-key-flow_add {
    align-self: flex-end;
}

[data-testid="stElementContainer"]:has(.flow-empty),
[data-testid="stElementContainer"]:has(.flow-hero) {
    min-width: 0;
}

[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div,
[data-baseweb="textarea"] {
    border-radius: .66rem;
}

[data-testid="stForm"] {
    background: var(--flow-surface);
    border-color: var(--flow-line);
    border-radius: .95rem;
}

[data-testid="stDialog"] [role="dialog"] {
    border: 1px solid var(--flow-line);
    border-radius: 1.25rem;
    background: var(--flow-sidebar);
}

[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3 {
    letter-spacing: -.035em;
}

@media (max-width: 1000px) {
    .flow-stat { padding: .85rem; }
    .flow-stat-icon { top: .76rem; right: .76rem; width: 1.9rem; height: 1.9rem; }
    .flow-stat-label, .flow-stat-value { margin-right: 1.95rem; }
}

@media (max-width: 720px) {
    [data-testid="stMainBlockContainer"] { padding: 3.55rem 1rem 2.5rem; }
    [data-testid="stHeader"] { background: var(--flow-bg); }
    [data-testid="stHeader"]:has([data-testid="stExpandSidebarButton"])::after {
        content: 'Flow 💚';
        position: absolute;
        left: 3.3rem;
        top: 1.17rem;
        color: var(--flow-text);
        font: 720 1rem/1.2 var(--flow-font);
        letter-spacing: -.03em;
        pointer-events: none;
    }
    .flow-hero { min-height: 10.1rem; border-radius: 1rem; }
    .flow-hero-art { inset: -60% -34% -66% 18%; }
    .flow-page-title { font-size: 2.38rem; }
    .flow-page-subtitle { font-size: .84rem; }
    .st-key-flow_chart, .st-key-flow_spending, .st-key-flow_activity, .st-key-flow_categories,
    .st-key-flow_budget_total {
        padding: .9rem !important;
    }
    .st-key-flow_add { align-self: flex-start; }
    .st-key-flow_period_bar > [data-testid="stHorizontalBlock"] { gap: 0; }
}

@media (max-width: 600px) {
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .flow-stat) {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: .6rem;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .flow-stat) > [data-testid="stColumn"] {
        min-width: 0;
        width: auto;
    }
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .flow-stat) > [data-testid="stColumn"]:nth-child(3):last-child {
        grid-column: 1 / -1;
    }
    .flow-stat-icon { width: 1.5rem; height: 1.5rem; font-size: .75rem; right: .62rem; }
    .flow-stat { padding: .7rem; min-height: 4.85rem; }
    .flow-stat-label { margin-right: 1.52rem; }
    .flow-stat-value { margin-right: 0; }
}

@media (prefers-reduced-motion: reduce) {
    .st-key-flow_nav [role="radiogroup"] label { transition: none; }
}
"""
