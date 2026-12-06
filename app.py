from datetime import date, datetime
from decimal import Decimal
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo
import csv
import io
import logging
import os

import altair as alt
import streamlit as st

from storage import DemoStore, MAX_CENTS, StorageError, SupabaseStore, storage_config
from theme import apply_theme, icon


APP_DIR = Path(__file__).resolve().parent
st.set_page_config(
    page_title="Flow 💚 | Finanze personali",
    page_icon=str(APP_DIR / "static" / "flow-icon-192.png"),
    layout="wide",
)
apply_theme()
logger = logging.getLogger(__name__)

MONTHS = (
    "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
    "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre",
)
TYPES = {"expense": "Uscita", "income": "Entrata", "transfer": "Trasferimento"}
ICONS = {
    "wallet": "account_balance_wallet", "bank": "account_balance", "cash": "payments",
    "shopping": "shopping_bag", "home": "home", "chart": "monitoring",
    "coffee": "coffee", "grocery": "shopping_cart", "transport": "directions_car",
    "gift": "redeem", "salary": "paid", "tag": "sell",
}
ACCOUNT_ICONS = {"wallet": "Portafoglio", "bank": "Banca", "cash": "Contanti"}
CATEGORY_ICONS = {
    "tag": "Etichetta", "shopping": "Acquisti", "home": "Casa", "grocery": "Spesa",
    "transport": "Trasporti", "coffee": "Caffè", "gift": "Regalo", "chart": "Investimenti",
    "salary": "Stipendio", "cash": "Denaro",
}
COLORS = ("#6fe8b7", "#a3a1ff", "#ffba83", "#70bcea", "#ffc7da", "#e4d788")
TODAY = datetime.now(ZoneInfo("Europe/Rome")).date()


def money(cents):
    formatted = f"{Decimal(cents) / 100:,.2f}".translate(str.maketrans(",.", ".,"))
    return f"−{formatted[1:]} €" if cents < 0 else f"{formatted} €"


def to_cents(value):
    return int(Decimal(str(value)).quantize(Decimal("0.01")) * 100)


def month_offset(month, offset=0):
    year, index = divmod(month.year * 12 + month.month - 1 + offset, 12)
    return date(year, index + 1, 1)


def month_label(month):
    return f"{MONTHS[month.month - 1]} {month.year}"


def short_day(value):
    return f"{value.day} {MONTHS[value.month - 1][:3].lower()} {value.year}"


def icon_for(name, default="sell"):
    return icon(ICONS.get(name, default))


def safe_action(action, *args, **kwargs):
    try:
        return True, action(*args, **kwargs)
    except StorageError as error:
        st.error(str(error))
    except Exception as error:
        logger.warning("Operazione Flow fallita (%s)", type(error).__name__)
        st.error("Operazione non riuscita. Riprova tra poco.")
    return False, None


def show_notice(text):
    st.session_state.flow_notice = text
    st.rerun()


def brand():
    st.html(f'''
        <div class="flow-brand"><span class="flow-brand-mark">{icon("eco")}</span>
        <span class="flow-brand-name">Flow <span aria-hidden="true">💚</span></span></div>
    ''')


def sign_in(store):
    _, middle, _ = st.columns([1, 2, 1])
    with middle, st.container(key="flow_auth", border=True):
        brand()
        st.markdown("## Le tue finanze, in ordine.")
        st.caption("Accedi alla tua area personale per registrare i movimenti e gestire il budget.")
        login, register = st.tabs(["Accedi", "Crea account"])
        with login:
            with st.form("flow_signin"):
                email = st.text_input("Email", placeholder="nome@esempio.it")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Accedi", type="primary")
            if submitted:
                if not email.strip() or not password:
                    st.warning("Inserisci email e password.")
                else:
                    ok, signed_in = safe_action(store.sign_in, email.strip(), password)
                    if ok and signed_in:
                        st.rerun()
        with register:
            with st.form("flow_signup"):
                email = st.text_input("Email", placeholder="nome@esempio.it")
                password = st.text_input("Password", type="password", help="Usa almeno 8 caratteri.")
                confirmation = st.text_input("Conferma password", type="password")
                submitted = st.form_submit_button("Crea account", type="primary")
            if submitted:
                if "@" not in email or len(password) < 8:
                    st.warning("Inserisci un indirizzo email valido e una password di almeno 8 caratteri.")
                elif password != confirmation:
                    st.warning("Le due password devono coincidere.")
                else:
                    ok, signed_in = safe_action(store.sign_up, email.strip(), password)
                    if ok and signed_in:
                        st.rerun()
                    elif ok:
                        st.success("Controlla la tua posta per confermare l’account. Poi torna qui e accedi.")


def sidebar(store, demo):
    with st.sidebar:
        brand()
        st.html('<div class="flow-eyebrow flow-menu-label">AREA PERSONALE</div>')
        page = st.radio(
            "Navigazione",
            ["Panoramica", "Movimenti", "Conti", "Budget", "Impostazioni"],
            key="flow_nav", label_visibility="collapsed",
        )
        with st.container(key="flow_sidebar_bottom"):
            if demo:
                st.html(f'''
                    <div class="flow-profile">
                        <span class="flow-avatar">{icon("science")}</span>
                        <span><strong>Modalità demo</strong><small>Dati di esempio</small></span>
                    </div>
                ''')
            else:
                email = store.email or ""
                st.html(f'''
                    <div class="flow-profile">
                        <span class="flow-avatar">{escape(email[:1].upper() or "F")}</span>
                        <span><strong>Il mio profilo</strong><small>{escape(email)}</small></span>
                    </div>
                ''')
                if st.button("Esci", icon=":material/logout:", key="flow_signout"):
                    ok, _ = safe_action(store.sign_out)
                    if ok:
                        st.session_state.pop("flow_store", None)
                        st.rerun()
    return page


def header(title, subtitle, store, data, add=True):
    with st.container(key="flow_header"):
        main, action = st.columns([3, 1], vertical_alignment="center")
        with main:
            st.html(f'''
                <h1 class="flow-page-title">{escape(title)}</h1>
                <p class="flow-page-subtitle">{escape(subtitle)}</p>
            ''')
        with action:
            if add and st.button("Nuovo movimento", icon=":material/add:", type="primary", key="flow_add"):
                transaction_dialog(store, data)


def period_selector(page, data):
    first = month_offset(TODAY)
    current_period = st.session_state.get("flow_period", first)
    saved_dates = [row["transaction_date"] for row in data["transactions"]]
    saved_dates.extend(data["budgets"])
    saved_dates.extend(row["month"] for row in data["category_budgets"])
    available = {month_offset(date.fromisoformat(value)) for value in saved_dates}
    available.update(month_offset(first, -index) for index in range(12))
    available.add(current_period)
    months = sorted(available, reverse=True)
    with st.container(key="flow_period_bar"):
        picker, _ = st.columns([1, 3])
        with picker:
            selected = st.selectbox(
                "Periodo", months, index=months.index(current_period), format_func=month_label,
                key=f"flow_period_{page}", label_visibility="collapsed",
            )
    st.session_state.flow_period = selected
    return selected


def amount_input(label, value=0, signed=False, **kwargs):
    return st.number_input(
        label, min_value=-MAX_CENTS / 100 if signed else 0.0, max_value=MAX_CENTS / 100,
        value=value / 100, step=0.01, format="%.2f", **kwargs,
    )


@st.dialog("Movimento", width="medium")
def transaction_dialog(store, data, row=None, duplicate=False):
    row = row or {}
    accounts = data["accounts"]
    if not accounts:
        st.info("Aggiungi un conto dalla sezione Conti per registrare un movimento.")
        return
    title = "Duplica movimento" if duplicate else "Modifica movimento" if row else "Nuovo movimento"
    st.subheader(title)
    kind = st.segmented_control(
        "Tipo di movimento", list(TYPES), format_func=TYPES.get, selection_mode="single",
        default=row.get("kind", "expense"), key="flow_edit_kind", label_visibility="collapsed",
    )
    if kind is None:
        st.caption("Seleziona un tipo di movimento.")
        return
    if kind == "transfer" and len(accounts) < 2:
        st.info("Per un trasferimento servono due conti. Puoi aggiungerne uno nella sezione Conti.")
        return
    source_ids = list(accounts)
    saved_source = row.get("account_id")
    source = st.selectbox(
        "Conto di partenza" if kind == "transfer" else "Conto",
        source_ids, format_func=lambda value: accounts[value]["name"],
        index=source_ids.index(saved_source) if saved_source in source_ids else 0,
    )
    with st.form("flow_transaction"):
        amount, when = st.columns(2)
        with amount:
            euros = amount_input("Importo in EUR", row.get("amount_cents", 0))
        with when:
            day = date.fromisoformat(row["transaction_date"]) if row.get("transaction_date") and not duplicate else TODAY
            transaction_date = st.date_input("Data", day, min_value=date(1900, 1, 1), max_value=max(TODAY, day), format="DD/MM/YYYY")
        destination = category = None
        if kind == "transfer":
            destination_ids = [value for value in source_ids if value != source]
            saved_destination = row.get("destination_account_id")
            destination = st.selectbox(
                "Conto di destinazione", destination_ids,
                index=destination_ids.index(saved_destination) if saved_destination in destination_ids else 0,
                format_func=lambda value: accounts[value]["name"],
            )
        else:
            categories = data["categories"]
            options = [None] + [category_id for category_id, entry in categories.items() if entry["kind"] == kind]
            saved_category = row.get("category_id")
            category = st.selectbox(
                "Categoria", options, index=options.index(saved_category) if saved_category in options else 0,
                format_func=lambda value: categories[value]["name"] if value else "Senza categoria",
            )
        description = st.text_input("Descrizione", value=row.get("description", ""), max_chars=160, placeholder="Ad es. spesa al supermercato")
        excluded = st.checkbox("Escludi da panoramica e budget", value=row.get("excluded", False)) if kind != "transfer" else False
        submitted = st.form_submit_button("Salva movimento", type="primary", icon=":material/check:")
    if submitted:
        if to_cents(euros) <= 0:
            st.warning("Inserisci un importo maggiore di zero.")
            return
        ok, _ = safe_action(
            store.save_transaction, kind=kind, amount_cents=to_cents(euros),
            transaction_date=transaction_date, account_id=source, category_id=category,
            description=description.strip(), destination_account_id=destination,
            excluded=excluded, id=row.get("id") if not duplicate else None,
        )
        if ok:
            show_notice("Movimento salvato")


def section(title, subtitle=""):
    note = f'<p class="flow-section-subtitle">{escape(subtitle)}</p>' if subtitle else ""
    st.html(f'<div class="flow-section-head"><h2 class="flow-section-title">{escape(title)}</h2>{note}</div>')


def metrics(data, month):
    first = month.isoformat()
    end = month_offset(month, 1).isoformat()
    entries = [
        row for row in data["transactions"] if first <= row["transaction_date"] < end
        and not row["excluded"] and row["kind"] != "transfer"
    ]
    income = sum(row["amount_cents"] for row in entries if row["kind"] == "income")
    expense = sum(row["amount_cents"] for row in entries if row["kind"] == "expense")
    return income, expense, entries


def balances(data):
    totals = {key: account["initial_cents"] for key, account in data["accounts"].items()}
    for row in data["transactions"]:
        source = row["account_id"]
        amount = row["amount_cents"]
        if source in totals:
            totals[source] += amount if row["kind"] == "income" else -amount
        destination = row.get("destination_account_id")
        if row["kind"] == "transfer" and destination in totals:
            totals[destination] += amount
    return totals


@st.dialog("Conti inclusi nel saldo")
def balance_accounts_dialog(store, accounts, preferences):
    saved_ids = preferences["account_ids"]
    all_accounts = st.checkbox("Includi tutti i conti", value=saved_ids is None)
    if all_accounts:
        chosen = None
        st.caption("I nuovi conti entreranno nel saldo automaticamente.")
    else:
        selected = set(accounts if saved_ids is None else saved_ids)
        chosen = st.multiselect(
            "Conti da includere", list(accounts),
            default=[key for key in accounts if key in selected],
            format_func=lambda key: accounts[key]["name"],
            placeholder="Scegli i conti",
        )
    if st.button("Salva selezione", type="primary"):
        ok, _ = safe_action(store.save_balance_preferences, preferences["hidden"], chosen)
        if ok:
            show_notice("Conti inclusi aggiornati")


def overview_hero(store, data, preferences, income, expense):
    saved_ids = preferences["account_ids"]
    accounts = data["accounts"]
    selected_ids = list(accounts) if saved_ids is None else [key for key in saved_ids if key in accounts]
    included_count = len(selected_ids)
    if preferences["hidden"]:
        amount_label = '<span class="flow-hidden-amount" aria-label="Saldo nascosto" role="img">••••••</span>'
    else:
        totals = balances(data)
        amount_label = money(sum(totals[key] for key in selected_ids))
    account_label = "1 conto incluso" if included_count == 1 else f"{included_count} conti inclusi"
    st.html(f'''
        <div class="flow-hero">
            <span class="flow-hero-art" aria-hidden="true"></span>
            <div class="flow-hero-label">{icon("account_balance_wallet")} Saldo complessivo</div>
            <div class="flow-hero-value">{amount_label}</div>
            <div class="flow-hero-meta">{account_label}</div>
        </div>
    ''')
    with st.container(horizontal=True, horizontal_alignment="right", key="flow_balance_controls"):
        hidden = preferences["hidden"]
        if st.button(
            "Mostra saldo" if hidden else "Nascondi saldo",
            icon=":material/visibility:" if hidden else ":material/visibility_off:",
            key="flow_toggle_balance",
        ):
            ok, _ = safe_action(store.save_balance_preferences, not hidden, saved_ids)
            if ok:
                st.rerun()
        if st.button("Conti inclusi", icon=":material/tune:", key="flow_balance_accounts"):
            balance_accounts_dialog(store, accounts, preferences)
    for column, label, value, tone, name in zip(
        st.columns(3), ["Entrate", "Uscite", "Flusso netto"], [income, expense, income - expense],
        ["positive", "negative", "neutral"], ["arrow_downward", "arrow_upward", "swap_horiz"],
    ):
        with column:
            st.html(f'''
                <div class="flow-stat">
                    <div class="flow-stat-icon flow-{tone}">{icon(name)}</div>
                    <div><div class="flow-stat-label">{label}</div><div class="flow-stat-value">{money(value)}</div></div>
                </div>
            ''')


def cash_chart(data, month):
    months = [month_offset(month, offset) for offset in range(-5, 1)]
    values = []
    order = []
    for period in months:
        label = f"{MONTHS[period.month - 1][:3]} {period:%y}"
        order.append(label)
        income, expense, _ = metrics(data, period)
        for kind, cents in (("Entrate", income), ("Uscite", expense)):
            values.append({"mese": label, "tipo": kind, "importo": cents / 100})
    chart = (
        alt.Chart(alt.Data(values=values)).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("mese:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, labelPadding=12, ticks=False, labelLimit=60)),
            xOffset=alt.XOffset("tipo:N", sort=["Entrate", "Uscite"]),
            y=alt.Y("importo:Q", title=None, axis=alt.Axis(format="~s", tickCount=4)),
            color=alt.Color("tipo:N", scale=alt.Scale(domain=["Entrate", "Uscite"], range=["#64e6b2", "#a4a0ed"]), legend=None),
            tooltip=[alt.Tooltip("mese:N", title="Mese"), alt.Tooltip("tipo:N", title="Tipo"), alt.Tooltip("importo:Q", title="Importo in EUR", format=",.2f")],
        )
        .properties(height=204)
        .configure(background="transparent")
        .configure_view(stroke=None)
        .configure_axis(gridColor="#2b2d35", domain=False, tickColor="#2b2d35", labelColor="#a3a9b8", labelFontSize=11)
    )
    st.altair_chart(chart, theme=None, width="stretch")
    st.html('''
        <div class="flow-chart-legend">
        <span class="flow-legend-item"><i class="flow-legend-dot" style="background:#64e6b2"></i>Entrate</span>
        <span class="flow-legend-item"><i class="flow-legend-dot" style="background:#a4a0ed"></i>Uscite</span>
        </div>
    ''')


def expenses_by_category(entries):
    totals = {}
    for entry in entries:
        if entry["kind"] == "expense":
            category = entry.get("category_id")
            totals[category] = totals.get(category, 0) + entry["amount_cents"]
    return sorted(totals.items(), key=lambda item: item[1], reverse=True)


def spending_chart(data, entries, expense):
    groups = expenses_by_category(entries)
    if not groups:
        st.html(f'<div class="flow-empty">{icon("donut_large")} Nessuna uscita nel periodo.</div>')
        return
    parts = [(data["categories"].get(key, {}).get("name", "Senza categoria"), amount) for key, amount in groups[:5]]
    if len(groups) > 5:
        parts.append(("Altre categorie", sum(amount for _, amount in groups[5:])))
    values = [{"categoria": label, "euro": amount / 100, "ordine": idx} for idx, (label, amount) in enumerate(parts)]
    chart = (
        alt.Chart(alt.Data(values=values)).mark_arc(innerRadius=47, outerRadius=66, cornerRadius=4)
        .encode(
            theta=alt.Theta("euro:Q", stack=True),
            order=alt.Order("ordine:Q"),
            color=alt.Color("categoria:N", scale=alt.Scale(domain=[label for label, _ in parts], range=list(COLORS)), legend=None),
            tooltip=[alt.Tooltip("categoria:N", title="Categoria"), alt.Tooltip("euro:Q", title="Importo in EUR", format=",.2f")],
        )
        .properties(height=151)
        .configure(background="transparent")
        .configure_view(stroke=None)
    )
    st.altair_chart(chart, theme=None, width="stretch")
    items = "".join(
        f'<div class="flow-distribution-row"><span><i class="flow-legend-dot" style="background:{color}"></i>{escape(label)}</span><strong>{round(amount / expense * 100)}%</strong></div>'
        for (label, amount), color in zip(parts, COLORS)
    )
    st.html(f'<div class="flow-distribution">{items}</div>')


def movement_label(row, data):
    if row["description"]:
        return row["description"]
    return data["categories"].get(row.get("category_id"), {}).get("name") or TYPES[row["kind"]]


def movement_row(row, data):
    kind = row["kind"]
    category = data["categories"].get(row.get("category_id"), {})
    account = data["accounts"].get(row["account_id"], {}).get("name", "Conto")
    if kind == "transfer":
        destination = data["accounts"].get(row["destination_account_id"], {}).get("name", "Conto")
        account = f"{account} → {destination}"
    tone, prefix = {"income": ("positive", "+"), "expense": ("negative", "−"), "transfer": ("neutral", "")}[kind]
    cat_icon = icon_for(category.get("icon"), "swap_horiz" if kind == "transfer" else "receipt_long")
    category_name = category.get("name")
    details = [account]
    if category_name:
        details.append(category_name)
    details.append(short_day(date.fromisoformat(row["transaction_date"])))
    if row["excluded"]:
        details.append("Escluso dai riepiloghi")
    return f'''
        <div class="flow-row">
            <div class="flow-row-icon flow-{tone}">{cat_icon}</div>
            <div class="flow-row-main">
                <div class="flow-row-title">{escape(movement_label(row, data))}</div>
                <div class="flow-row-meta">{escape(" · ".join(details))}</div>
            </div>
            <div class="flow-row-amount flow-{tone}">{prefix}{money(row["amount_cents"])}</div>
        </div>
    '''


def movement_list(rows, data):
    if rows:
        st.html(f'<div class="flow-movements">{"".join(movement_row(row, data) for row in rows)}</div>')
    else:
        st.html(f'<div class="flow-empty">{icon("receipt_long")} Nessun movimento nel periodo.</div>')


def overview(store, data):
    header("Panoramica", "Controlla il saldo, le spese e le entrate dei tuoi conti.", store, data)
    month = period_selector("overview", data)
    income, expense, entries = metrics(data, month)
    ok, preferences = safe_action(store.balance_preferences)
    if not ok:
        st.stop()
    overview_hero(store, data, preferences, income, expense)
    trend, spending = st.columns([1.62, 1], gap="medium")
    with trend, st.container(key="flow_chart", border=True):
        section("Flusso di cassa", "Entrate e uscite negli ultimi 6 mesi del periodo")
        cash_chart(data, month)
    with spending, st.container(key="flow_spending", border=True):
        section("Uscite per categoria", month_label(month))
        spending_chart(data, entries, expense)
    with st.container(key="flow_activity", border=True):
        section("Movimenti recenti", month_label(month))
        start, end = month.isoformat(), month_offset(month, 1).isoformat()
        recent = [row for row in data["transactions"] if start <= row["transaction_date"] < end]
        movement_list(recent[:5], data)


@st.dialog("Elimina movimento")
def delete_dialog(store, row, data):
    st.write(f'Eliminare “{movement_label(row, data)}” ({money(row["amount_cents"])})?')
    if st.button("Elimina definitivamente", type="primary", icon=":material/delete:"):
        ok, _ = safe_action(store.delete_transaction, row["id"])
        if ok:
            show_notice("Movimento eliminato")


def csv_text(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")) else value


def movement_csv(rows, data):
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Data", "Tipo", "Importo EUR", "Conto", "Destinazione", "Categoria", "Descrizione", "Escluso"])
    for row in rows:
        kind = row["kind"]
        amount = Decimal(row["amount_cents"]) / 100
        if kind == "expense":
            amount = -amount
        writer.writerow([
            row["transaction_date"], TYPES[kind], f"{amount:.2f}".replace(".", ","),
            csv_text(data["accounts"].get(row["account_id"], {}).get("name", "")),
            csv_text(data["accounts"].get(row["destination_account_id"], {}).get("name", "")),
            csv_text(data["categories"].get(row["category_id"], {}).get("name", "")),
            csv_text(row["description"]), "Sì" if row["excluded"] else "No",
        ])
    return output.getvalue().encode("utf-8-sig")


def movements(store, data):
    header("Movimenti", "Cerca, modifica o esporta le operazioni registrate.", store, data)
    month = period_selector("movements", data)
    query, kind_column, account_column = st.columns([1.5, 1, 1])
    with query:
        search = st.text_input("Cerca", placeholder="Descrizione, conto o categoria").strip().casefold()
    with kind_column:
        kind = st.selectbox("Tipo", [None, *TYPES], format_func=lambda value: TYPES.get(value, "Tutti i tipi"))
    with account_column:
        account = st.selectbox(
            "Conto", [None, *data["accounts"]],
            format_func=lambda value: data["accounts"][value]["name"] if value else "Tutti i conti",
        )
    start, end = month.isoformat(), month_offset(month, 1).isoformat()
    rows = []
    for row in data["transactions"]:
        if not start <= row["transaction_date"] < end:
            continue
        if kind and row["kind"] != kind:
            continue
        if account and account not in (row["account_id"], row["destination_account_id"]):
            continue
        candidate = " ".join([
            row["description"],
            data["categories"].get(row["category_id"], {}).get("name", ""),
            data["accounts"].get(row["account_id"], {}).get("name", ""),
            data["accounts"].get(row["destination_account_id"], {}).get("name", ""),
        ]).casefold()
        if search in candidate:
            rows.append(row)
    with st.container(key="flow_activity", border=True):
        labels, export = st.columns([2, 1], vertical_alignment="center")
        with labels:
            section("Elenco movimenti", f"{len(rows)} risultat" + ("o" if len(rows) == 1 else "i"))
        with export:
            if rows:
                st.download_button(
                    "Esporta CSV", movement_csv(rows, data), file_name=f"flow-{month:%Y-%m}.csv",
                    mime="text/csv", icon=":material/download:",
                )
        if not rows:
            movement_list(rows, data)
        for row in rows:
            entry, menu = st.columns([8, 1], vertical_alignment="center")
            with entry:
                st.html(movement_row(row, data))
            with menu, st.popover("Azioni", icon=":material/more_horiz:", help=f'Azioni per {movement_label(row, data)}'):
                if st.button("Modifica", key=f'edit_{row["id"]}', icon=":material/edit:"):
                    transaction_dialog(store, data, row)
                if st.button("Duplica", key=f'duplicate_{row["id"]}', icon=":material/content_copy:"):
                    transaction_dialog(store, data, row, duplicate=True)
                if st.button("Elimina", key=f'delete_{row["id"]}', icon=":material/delete:"):
                    delete_dialog(store, row, data)


@st.dialog("Conto")
def account_dialog(store, account=None):
    account = account or {}
    options = list(ACCOUNT_ICONS)
    selected = account.get("icon")
    with st.form("flow_account"):
        name = st.text_input("Nome del conto", value=account.get("name", ""), max_chars=50, placeholder="Ad es. Conto principale")
        initial = amount_input("Saldo iniziale in EUR", account.get("initial_cents", 0), signed=True)
        account_icon = st.selectbox(
            "Icona", options, format_func=ACCOUNT_ICONS.get,
            index=options.index(selected) if selected in options else 0,
        )
        saved = st.form_submit_button("Salva conto", type="primary")
    if saved:
        if not name.strip():
            st.warning("Inserisci il nome del conto.")
            return
        ok, _ = safe_action(store.save_account, name.strip(), to_cents(initial), account_icon, id=account.get("id"))
        if ok:
            show_notice("Conto salvato")


@st.dialog("Elimina conto")
def remove_account_dialog(store, account):
    st.write(f'Eliminare il conto “{account["name"]}”? I conti con movimenti associati sono protetti.')
    if st.button("Elimina conto", type="primary"):
        ok, _ = safe_action(store.delete_account, account["id"])
        if ok:
            show_notice("Conto eliminato")


def accounts_page(store, data):
    header("Conti", "Gestisci i conti manuali e controlla quanto hai a disposizione.", store, data, add=False)
    if st.button("Nuovo conto", icon=":material/add:", type="primary"):
        account_dialog(store)
    total = balances(data)
    if not total:
        st.info("Aggiungi il tuo primo conto per iniziare.")
    for account in data["accounts"].values():
        with st.container(border=True):
            info, actions = st.columns([4, 1], vertical_alignment="center")
            with info:
                st.html(f'''
                    <div class="flow-row">
                        <span class="flow-row-icon flow-positive">{icon_for(account["icon"], "account_balance_wallet")}</span>
                        <div class="flow-row-main">
                            <div class="flow-row-title">{escape(account["name"])}</div>
                            <div class="flow-row-meta">Saldo iniziale {money(account["initial_cents"])}</div>
                        </div>
                        <strong class="flow-row-amount">{money(total[account["id"]])}</strong>
                    </div>
                ''')
            with actions, st.popover("Gestisci"):
                if st.button("Modifica conto", key=f'edit_account_{account["id"]}'):
                    account_dialog(store, account)
                if st.button("Elimina conto", key=f'delete_account_{account["id"]}'):
                    remove_account_dialog(store, account)


@st.dialog("Imposta budget")
def budget_dialog(store, month, value=0, category=None):
    label = category["name"] if category else "Budget totale"
    st.write(f"{label} · {month_label(month)}")
    with st.form("flow_budget"):
        amount = amount_input("Limite in EUR", value, help="Imposta 0 per rimuovere il limite.")
        submitted = st.form_submit_button("Salva budget", type="primary")
    if submitted:
        if category:
            ok, _ = safe_action(store.save_category_budget, month, category["id"], to_cents(amount))
        else:
            ok, _ = safe_action(store.save_budget, month, to_cents(amount))
        if ok:
            show_notice("Budget salvato")


def budget_meter(spent, limit):
    clamped = min(100, 100 * spent / limit) if limit else 0
    tone = "is-over" if limit and spent > limit else ""
    return f'''
        <div class="flow-budget-meter" role="progressbar" aria-label="Budget usato" aria-valuenow="{clamped:.0f}"
            aria-valuemin="0" aria-valuemax="100">
            <div class="flow-budget-meter-fill {tone}" style="width:{clamped:.2f}%"></div>
        </div>
    '''


def budget_page(store, data):
    header("Budget", "Imposta un limite mensile e segui le spese per categoria.", store, data, add=False)
    month = period_selector("budget", data)
    _, expense, entries = metrics(data, month)
    budget = data["budgets"].get(month.isoformat(), 0)
    allocated = {
        row["category_id"]: row["amount_cents"] for row in data["category_budgets"]
        if row["month"] == month.isoformat()
    }
    remaining = budget - expense
    tone = "negative" if remaining < 0 and budget else "positive"
    with st.container(key="flow_budget_total", border=True):
        info, actions = st.columns([3, 1], vertical_alignment="center")
        with info:
            section("Budget totale", month_label(month))
        with actions:
            if st.button("Imposta limite", icon=":material/edit:"):
                budget_dialog(store, month, budget)
        value, right = st.columns(2)
        with value:
            st.html(f'<div class="flow-stat-label">Disponibile</div><div class="flow-stat-value flow-{tone}">{money(remaining) if budget else "—"}</div>')
        with right:
            st.html(f'<div class="flow-stat-label">Speso</div><div class="flow-stat-value">{money(expense)}</div>')
        st.html(budget_meter(expense, budget))
        if budget:
            st.caption(f"Limite {money(budget)} · Da assegnare alle categorie {money(budget - sum(allocated.values()))}")
        else:
            st.caption("Nessun limite mensile impostato.")
    with st.container(key="flow_categories", border=True):
        section("Budget per categoria")
        totals = dict(expenses_by_category(entries))
        categories = [category for category in data["categories"].values() if category["kind"] == "expense"]
        if not categories:
            st.info("Crea una categoria di uscita nella sezione Impostazioni.")
        for category in categories:
            category_id = category["id"]
            limit = allocated.get(category_id, 0)
            spent = totals.get(category_id, 0)
            label, actions = st.columns([3, 1], vertical_alignment="center")
            name = escape(category["name"])
            with label:
                st.html(f'''
                    <div class="flow-row">
                        <span class="flow-row-icon flow-neutral">{icon_for(category["icon"])}</span>
                        <div class="flow-row-main">
                            <div class="flow-row-title">{name}</div>
                            <div class="flow-row-meta">{money(spent)} spesi · {"Limite " + money(limit) if limit else "Nessun limite"}</div>
                            {budget_meter(spent, limit)}
                        </div>
                    </div>
                ''')
            with actions:
                if st.button("Imposta", key=f'budget_{category_id}'):
                    budget_dialog(store, month, limit, category)


@st.dialog("Categoria")
def category_dialog(store, category=None):
    category = category or {}
    options = list(CATEGORY_ICONS)
    selected = category.get("icon")
    with st.form("flow_category"):
        name = st.text_input("Nome della categoria", value=category.get("name", ""), max_chars=50, placeholder="Ad es. Tempo libero")
        kinds = ["expense", "income"]
        kind = st.selectbox(
            "Tipo", kinds, index=kinds.index(category.get("kind", "expense")),
            format_func=TYPES.get, disabled=bool(category),
        )
        category_icon = st.selectbox(
            "Icona", options, format_func=CATEGORY_ICONS.get,
            index=options.index(selected) if selected in options else 0,
        )
        saved = st.form_submit_button("Salva categoria", type="primary")
    if saved:
        if not name.strip():
            st.warning("Inserisci il nome della categoria.")
            return
        ok, _ = safe_action(store.save_category, name.strip(), kind, category_icon, id=category.get("id"))
        if ok:
            show_notice("Categoria salvata")


@st.dialog("Elimina categoria")
def remove_category_dialog(store, category):
    st.write(f'Eliminare la categoria “{category["name"]}”? Le categorie con movimenti o budget associati sono protette.')
    if st.button("Elimina categoria", type="primary"):
        ok, _ = safe_action(store.delete_category, category["id"])
        if ok:
            show_notice("Categoria eliminata")


def settings(store, data, demo):
    header("Impostazioni", "Gestisci le categorie e il tuo profilo.", store, data, add=False)
    with st.container(key="flow_categories", border=True):
        label, action = st.columns([2, 1], vertical_alignment="center")
        with label:
            section("Categorie")
        with action:
            if st.button("Nuova categoria", icon=":material/add:", type="primary"):
                category_dialog(store)
        expense_tab, income_tab = st.tabs(["Uscite", "Entrate"])
        for tab, kind in [(expense_tab, "expense"), (income_tab, "income")]:
            with tab:
                categories = [cat for cat in data["categories"].values() if cat["kind"] == kind]
                if not categories:
                    st.caption("Nessuna categoria configurata.")
                for category in categories:
                    name, menu = st.columns([4, 1], vertical_alignment="center")
                    with name:
                        st.html(f'''
                            <div class="flow-row"><div class="flow-row-icon flow-neutral">{icon_for(category["icon"])}</div>
                            <div class="flow-row-title">{escape(category["name"])}</div></div>
                        ''')
                    with menu, st.popover("Gestisci"):
                        if st.button("Modifica categoria", key=f'edit_cat_{category["id"]}'):
                            category_dialog(store, category)
                        if st.button("Elimina categoria", key=f'delete_cat_{category["id"]}'):
                            remove_category_dialog(store, category)
    with st.container(border=True):
        section("Profilo")
        if demo:
            st.write("Stai usando la demo con dati fittizi. Le modifiche valgono per la sessione corrente.")
        else:
            st.write(store.email)
        st.caption("Valuta · EUR")


def load_data(store):
    rows = store.transactions()
    rows.sort(key=lambda row: (row["transaction_date"], row.get("created_at", ""), row["id"]), reverse=True)
    return {
        "accounts": {entry["id"]: entry for entry in store.accounts()},
        "categories": {entry["id"]: entry for entry in store.categories()},
        "transactions": rows,
        "budgets": {entry["month"]: entry["amount_cents"] for entry in store.budgets()},
        "category_budgets": store.category_budgets(),
    }


def main():
    st.html(APP_DIR / "web_metadata.html", unsafe_allow_javascript=True)
    ok, config = safe_action(storage_config)
    if not ok:
        st.stop()
    demo = config is None
    if "flow_store" not in st.session_state:
        if demo and os.getenv("FLOW_REQUIRE_SUPABASE", "").strip().lower() in {"1", "true"}:
            st.error("Configura Supabase per attivare l’accesso a Flow.")
            st.stop()
        ok, store = safe_action(DemoStore, TODAY) if demo else safe_action(SupabaseStore, *config)
        if not ok:
            st.stop()
        st.session_state.flow_store = store
    store = st.session_state.flow_store
    if not demo:
        if not store.email:
            sign_in(store)
            return
        ok, _ = safe_action(store.ensure_defaults)
        if not ok:
            if not store.email:
                st.rerun()
            st.stop()
    page = sidebar(store, demo)
    if "flow_notice" in st.session_state:
        st.toast(st.session_state.pop("flow_notice"), icon=":material/check:")
    ok, data = safe_action(load_data, store)
    if not ok:
        if not demo and not store.email:
            st.rerun()
        st.stop()
    if page == "Panoramica":
        overview(store, data)
    elif page == "Movimenti":
        movements(store, data)
    elif page == "Conti":
        accounts_page(store, data)
    elif page == "Budget":
        budget_page(store, data)
    else:
        settings(store, data, demo)


if __name__ == "__main__":
    main()
