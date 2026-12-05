"""Session-local demo storage and Supabase storage for Flow."""

from base64 import urlsafe_b64decode
from datetime import date, datetime, timezone
import json
import os
from uuid import uuid4

MAX_CENTS = 99_999_999_999
DEFAULT_CATEGORIES = (
    ("Personali", "expense", "shopping"),
    ("Spese fisse", "expense", "home"),
    ("Alimentari", "expense", "grocery"),
    ("Trasporti", "expense", "transport"),
    ("Investimenti", "expense", "chart"),
    ("Stipendio", "income", "salary"),
    ("Extra", "income", "gift"),
)


class StorageError(Exception):
    """An operation failed with a message suitable for the user."""


class _MissingTableError(StorageError):
    """A requested Supabase table is unavailable."""


def storage_config():
    """Read settings from environment variables or Streamlit secrets."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY") or os.getenv("SUPABASE_PUBLISHABLE_KEY")
    if url is not None or key is not None:
        return _config_pair(url, key)

    import streamlit as st
    from streamlit.errors import StreamlitSecretNotFoundError

    try:
        settings = st.secrets.get("supabase", {})
    except StreamlitSecretNotFoundError:
        return None
    if not settings:
        return None
    return _config_pair(settings.get("url"), settings.get("key"))


def _config_pair(url, key):
    if not isinstance(url, str) or not isinstance(key, str) or not url.strip() or not key.strip():
        raise StorageError("Completa la configurazione di Supabase con l’URL e la chiave pubblica.")
    url, key = url.strip(), key.strip()
    if key.startswith("sb_secret_") or _is_legacy_service_key(key):
        raise StorageError("Usa una chiave pubblica Supabase publishable o anon.")
    return url, key


def _is_legacy_service_key(key):
    parts = key.split(".")
    if len(parts) != 3:
        return False
    payload = parts[1]
    try:
        claims = json.loads(urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except ValueError:
        return False
    return isinstance(claims, dict) and claims.get("role") == "service_role"


def _iso_date(value):
    try:
        return date.fromisoformat(str(value)).isoformat()
    except ValueError as error:
        raise StorageError("Scegli una data valida.") from error


def _month_start(value):
    month = str(value)
    if len(month) == 7:
        month += "-01"
    return _iso_date(month)[:7] + "-01"


def _amount(value, minimum=0):
    if type(value) is not int or not minimum <= value <= MAX_CENTS:
        raise StorageError("Inserisci un importo valido.")
    return value


def _name(value):
    name = value.strip()
    if not 1 <= len(name) <= 50:
        raise StorageError("Inserisci un nome da 1 a 50 caratteri.")
    return name


def _icon(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 24:
        raise StorageError("Scegli un’icona valida.")
    return value


def _balance_preferences(hidden=False, account_ids=None):
    if not isinstance(hidden, bool):
        raise StorageError("Scegli se mostrare il saldo.")
    if account_ids is not None:
        if not isinstance(account_ids, list) or not all(isinstance(value, str) for value in account_ids):
            raise StorageError("Scegli i conti da includere nel saldo.")
        account_ids = list(dict.fromkeys(account_ids))
    return {"hidden": hidden, "account_ids": account_ids}


class Store:
    def accounts(self):
        return self._list("accounts", "name")

    def categories(self):
        return self._list("categories", "name")

    def transactions(self):
        return self._list("transactions", "transaction_date", descending=True)

    def budgets(self):
        return self._list("budgets", "month", descending=True)

    def category_budgets(self):
        return self._list("category_budgets", "month", descending=True)

    def save_account(self, name, initial_cents=0, icon="wallet", id=None):
        return self._save(
            "accounts",
            {"name": _name(name), "initial_cents": _amount(initial_cents, -MAX_CENTS), "icon": _icon(icon)},
            id,
        )

    def save_category(self, name, kind, icon="tag", id=None):
        if kind not in {"income", "expense"}:
            raise StorageError("Scegli se la categoria è per le entrate o per le uscite.")
        return self._save("categories", {"name": _name(name), "kind": kind, "icon": _icon(icon)}, id)

    def save_transaction(
        self,
        kind,
        amount_cents,
        transaction_date,
        account_id,
        category_id=None,
        description="",
        destination_account_id=None,
        excluded=False,
        id=None,
    ):
        if kind not in {"income", "expense", "transfer"}:
            raise StorageError("Scegli un tipo di movimento valido.")
        if not account_id:
            raise StorageError("Scegli un conto.")
        if kind == "transfer":
            if not destination_account_id or destination_account_id == account_id:
                raise StorageError("Scegli due conti diversi per il trasferimento.")
            category_id = None
        else:
            destination_account_id = None

        description = description.strip()
        if len(description) > 160:
            raise StorageError("La descrizione può contenere fino a 160 caratteri.")

        return self._save(
            "transactions",
            {
                "kind": kind,
                "amount_cents": _amount(amount_cents, 1),
                "transaction_date": _iso_date(transaction_date),
                "account_id": account_id,
                "category_id": category_id,
                "description": description,
                "destination_account_id": destination_account_id,
                "excluded": excluded,
            },
            id,
        )

    def save_budget(self, month, amount_cents):
        return self._save(
            "budgets",
            {"month": _month_start(month), "amount_cents": _amount(amount_cents)},
            conflict=("month",),
        )

    def save_category_budget(self, month, category_id, amount_cents):
        month = _month_start(month)
        amount_cents = _amount(amount_cents)
        if amount_cents == 0:
            return self._clear_category_budget(month, category_id)
        return self._save(
            "category_budgets",
            {"month": month, "category_id": category_id, "amount_cents": amount_cents},
            conflict=("month", "category_id"),
        )

    def delete_transaction(self, id):
        self._delete("transactions", id)

    def delete_account(self, id):
        self._delete("accounts", id)

    def delete_category(self, id):
        self._delete("categories", id)


class DemoStore(Store):
    """Store example data for one browser session."""

    def __init__(self, today=None):
        self.email = None
        self._data = {name: {} for name in ("accounts", "categories", "transactions", "budgets", "category_budgets")}
        self._balance_preferences = _balance_preferences()
        self._seed(today or date.today())

    def balance_preferences(self):
        return _balance_preferences(**self._balance_preferences)

    def save_balance_preferences(self, hidden, account_ids):
        self._balance_preferences = _balance_preferences(hidden, account_ids)
        return self.balance_preferences()

    def ensure_defaults(self):
        # The demo is seeded once so deleted sample rows stay deleted.
        pass

    def _list(self, table, column, descending=False):
        rows = self._data[table].values()
        return [dict(row) for row in sorted(rows, key=lambda row: row[column], reverse=descending)]

    def _save(self, table, row, row_id=None, conflict=()):
        records = self._data[table]
        if row_id is not None and row_id not in records:
            raise StorageError("Questo elemento non è più disponibile.")
        if conflict:
            row_id = next(
                (
                    existing["id"] for existing in records.values()
                    if all(existing[field] == row[field] for field in conflict)
                ),
                None,
            )
        if table in {"accounts", "categories"}:
            if any(
                other["id"] != row_id
                and other["name"].lower() == row["name"].lower()
                and other.get("kind") == row.get("kind")
                for other in records.values()
            ):
                raise StorageError("Esiste già un elemento con questo nome.")
        if table == "categories" and row_id and records[row_id]["kind"] != row["kind"]:
            self._assert_unused("categories", row_id)
        if table == "transactions":
            self._assert_valid_transaction(row)
        if table in {"budgets", "category_budgets"}:
            self._assert_valid_budget(table, row)

        saved = {"id": row_id or str(uuid4()), **row}
        if table == "transactions":
            saved["created_at"] = (
                records[row_id]["created_at"] if row_id else datetime.now(timezone.utc).isoformat()
            )
        records[saved["id"]] = saved
        return dict(saved)

    def _assert_valid_transaction(self, row):
        accounts = self._data["accounts"]
        if row["account_id"] not in accounts:
            raise StorageError("Il conto selezionato non è più disponibile.")
        if row["destination_account_id"] and row["destination_account_id"] not in accounts:
            raise StorageError("Il conto di destinazione non è più disponibile.")
        if row["category_id"]:
            category = self._data["categories"].get(row["category_id"])
            if not category or category["kind"] != row["kind"]:
                raise StorageError("Scegli una categoria compatibile con il movimento.")

    def _assert_valid_budget(self, table, row):
        month = row["month"]
        allocations = self._data["category_budgets"].values()
        if table == "budgets":
            allocated = sum(other["amount_cents"] for other in allocations if other["month"] == month)
            if 0 < row["amount_cents"] < allocated:
                raise StorageError("Il budget totale è inferiore alle assegnazioni di categoria.")
            return

        category_id = row["category_id"]
        category = self._data["categories"].get(category_id)
        if not category or category["kind"] != "expense":
            raise StorageError("Scegli una categoria di uscita per il budget.")
        total = next(
            (other["amount_cents"] for other in self._data["budgets"].values() if other["month"] == month),
            0,
        )
        allocated = row["amount_cents"] + sum(
            other["amount_cents"]
            for other in allocations
            if other["month"] == month and other["category_id"] != category_id
        )
        if total and allocated > total:
            raise StorageError("L’assegnazione supera il budget mensile disponibile.")

    def _assert_unused(self, table, row_id):
        transactions = self._data["transactions"].values()
        if table == "accounts" and any(
            row_id in (row["account_id"], row["destination_account_id"]) for row in transactions
        ):
            raise StorageError("Questo conto è collegato a uno o più movimenti.")
        if table == "categories" and (
            any(row["category_id"] == row_id for row in transactions)
            or any(row["category_id"] == row_id for row in self._data["category_budgets"].values())
        ):
            raise StorageError("Questa categoria è collegata a movimenti o budget.")

    def _delete(self, table, row_id):
        self._assert_unused(table, row_id)
        if self._data[table].pop(row_id, None) is None:
            raise StorageError("Questo elemento non è più disponibile.")

    def _clear_category_budget(self, month, category_id):
        allocations = self._data["category_budgets"]
        row_id = next(
            (row["id"] for row in allocations.values() if row["month"] == month and row["category_id"] == category_id),
            None,
        )
        allocations.pop(row_id, None)

    def _seed(self, today):
        main = self.save_account("Conto principale", 156_000, "bank")["id"]
        savings = self.save_account("Risparmi", 110_000, "wallet")["id"]
        cash = self.save_account("Contanti", 8_000, "cash")["id"]
        categories = {
            name: self.save_category(name, kind, icon)["id"]
            for name, kind, icon in DEFAULT_CATEGORIES
        }

        def add(kind, amount, day, category, description, account=main):
            self.save_transaction(kind, amount, day, account, categories[category], description)

        month_index = today.year * 12 + today.month - 1
        for offset, (salary, extra, shopping, food, commute) in enumerate(
            (
                (218_000, 22_000, 21_200, 28_450, 13_850),
                (224_000, 0, 17_850, 23_420, 10_690),
                (224_000, 18_500, 33_200, 28_000, 13_350),
                (224_000, 10_500, 26_900, 24_610, 11_650),
                (228_000, 28_000, 29_950, 30_550, 13_270),
            ),
            start=1,
        ):
            year, month = divmod(month_index - offset, 12)
            add("income", salary, date(year, month + 1, 1), "Stipendio", "Stipendio")
            if extra:
                add("income", extra, date(year, month + 1, 15), "Extra", "Progetto freelance")
            add("expense", 89_000, date(year, month + 1, 2), "Spese fisse", "Affitto")
            add("expense", food, date(year, month + 1, 8), "Alimentari", "Spesa alimentare")
            add("expense", commute, date(year, month + 1, 13), "Trasporti", "Trasporti e carburante")
            add("expense", shopping, date(year, month + 1, 20), "Personali", "Acquisti personali")
            self.save_transaction(
                "transfer", 26_000, date(year, month + 1, 24), main,
                description="Accantonamento", destination_account_id=savings,
            )
        for kind, amount, day, category, description, account in (
            ("income", 228_000, 1, "Stipendio", "Stipendio", main),
            ("expense", 89_000, 1, "Spese fisse", "Affitto", main),
            ("expense", 5_840, 2, "Alimentari", "Spesa al supermercato", main),
            ("expense", 3_900, 3, "Trasporti", "Abbonamento metro", main),
            ("income", 18_500, 3, "Extra", "Progetto freelance", main),
            ("expense", 1_850, 4, "Personali", "Pranzo fuori", main),
            ("expense", 380, 4, "Personali", "Caffè e cornetto", cash),
        ):
            add(kind, amount, today.replace(day=min(today.day, day)), category, description, account)
        self.save_transaction(
            "transfer", 15_000, today.replace(day=min(today.day, 3)), main,
            description="Accantonamento", destination_account_id=savings,
        )
        self.save_budget(today, 150_000)
        for name, amount in (("Spese fisse", 95_000), ("Alimentari", 24_000), ("Personali", 15_000), ("Trasporti", 10_000)):
            self.save_category_budget(today, categories[name], amount)


class SupabaseStore(Store):
    """Keep the Supabase client and its authenticated session within one user session."""

    def __init__(self, url, key):
        from supabase import ClientOptions, create_client

        url, key = _config_pair(url, key)
        try:
            # Refresh on demand while Streamlit uses this session.
            self._client = create_client(
                url, key, ClientOptions(auto_refresh_token=False, persist_session=False)
            )
        except Exception as error:
            raise StorageError("Controlla l’URL e la chiave pubblica di Supabase.") from error
        self._user_id = None
        self.email = None
        self._initialized = False
        self._balance_preferences_available = True
        self._session_balance_preferences = _balance_preferences()

    def sign_in(self, email, password):
        try:
            response = self._client.auth.sign_in_with_password({"email": email.strip(), "password": password})
        except Exception as error:
            code = getattr(error, "code", None)
            if code == "email_not_confirmed":
                raise StorageError("Conferma l’indirizzo email dal link ricevuto prima di accedere.") from error
            if code in {"invalid_credentials", "invalid_grant"}:
                raise StorageError("Email o password non valide.") from error
            if code in {"over_request_rate_limit", "over_email_send_rate_limit"}:
                raise StorageError("Troppi tentativi. Riprova tra qualche minuto.") from error
            raise StorageError("Accesso non riuscito. Riprova tra poco.") from error
        return self._set_identity(response.session)

    def sign_up(self, email, password, redirect_url=None):
        credentials = {"email": email.strip(), "password": password}
        if redirect_url:
            credentials["options"] = {"email_redirect_to": redirect_url}
        try:
            response = self._client.auth.sign_up(credentials)
        except Exception as error:
            code = getattr(error, "code", None)
            if code in {"weak_password", "validation_failed"}:
                raise StorageError("Controlla l’email e scegli una password più sicura.") from error
            if code in {"over_request_rate_limit", "over_email_send_rate_limit"}:
                raise StorageError("Troppi tentativi. Riprova tra qualche minuto.") from error
            if code == "user_already_exists":
                raise StorageError("L’account esiste già. Accedi con email e password.") from error
            raise StorageError("Registrazione non riuscita. Riprova tra poco.") from error
        return self._set_identity(response.session)

    def refresh(self):
        try:
            session = self._client.auth.get_session()
        except Exception as error:
            self._set_identity(None)
            raise StorageError("La sessione non è più attiva. Accedi di nuovo.") from error
        if not self._set_identity(session):
            raise StorageError("La sessione non è più attiva. Accedi di nuovo.")

    def _set_identity(self, session):
        user = session.user if session else None
        user_id = str(user.id) if user else None
        if user_id != self._user_id:
            self._initialized = False
            self._balance_preferences_available = True
            self._session_balance_preferences = _balance_preferences()
        self._user_id = user_id
        self.email = user.email if user else None
        return user is not None

    def sign_out(self):
        try:
            self._client.auth.sign_out({"scope": "local"})
        except Exception as error:
            raise StorageError("Il server non ha confermato la disconnessione.") from error
        finally:
            self._set_identity(None)

    def ensure_defaults(self):
        if not self._initialized:
            self.refresh()
            self._execute(self._client.rpc("flow_initialize"))
            self._initialized = True

    def balance_preferences(self):
        query = self._table("balance_preferences").select("hidden,account_ids")
        rows = self._balance_preference_rows(query.eq("user_id", self._user_id))
        if rows is None:
            return _balance_preferences(**self._session_balance_preferences)
        return _balance_preferences(**rows[0]) if rows else _balance_preferences()

    def save_balance_preferences(self, hidden, account_ids):
        preferences = _balance_preferences(hidden, account_ids)
        table = self._table("balance_preferences")
        payload = {"user_id": self._user_id, **preferences}
        query = table.upsert(payload, on_conflict="user_id").select("hidden,account_ids")
        rows = self._balance_preference_rows(query)
        if rows is None:
            self._session_balance_preferences = preferences
            return _balance_preferences(**preferences)
        if not rows:
            raise StorageError("Il salvataggio delle preferenze del saldo non è riuscito.")
        return _balance_preferences(**rows[0])

    def _balance_preference_rows(self, query):
        if not self._balance_preferences_available:
            return None
        try:
            return self._execute(query)
        except _MissingTableError:
            # Keep these preferences usable while an older project awaits its schema update.
            self._balance_preferences_available = False
            return None

    def _table(self, table):
        self.refresh()
        return self._client.table(f"flow_{table}")

    @staticmethod
    def _execute(query):
        try:
            return query.execute().data
        except Exception as error:
            code = getattr(error, "code", None)
            message = getattr(error, "message", "")
            if code == "23505":
                raise StorageError("Esiste già un elemento con questo nome.") from error
            if code == "23503":
                raise StorageError("L’elemento è collegato a movimenti o budget, oppure il conto o la categoria non sono disponibili.") from error
            if code == "23514":
                budget_messages = {
                    "flow_budget_below_allocations": "Il budget totale è inferiore alle assegnazioni di categoria.",
                    "flow_allocation_above_budget": "L’assegnazione supera il budget mensile disponibile.",
                }
                raise StorageError(budget_messages.get(message, "I dati inseriti non sono validi.")) from error
            if code in {"42P01", "PGRST205"}:
                raise _MissingTableError("Lo schema di Flow non è ancora installato su Supabase.") from error
            if code == "PGRST202":
                raise StorageError("Lo schema di Flow non è ancora installato su Supabase.") from error
            if code in {"PGRST301", "PGRST303", "42501"}:
                raise StorageError("Verifica l’accesso e la configurazione di Supabase.") from error
            raise StorageError("Il salvataggio o il caricamento su Supabase non è riuscito. Riprova.") from error

    def _list(self, table, column, descending=False):
        rows = []
        # An empty final page also works with a project-specific response row cap.
        while True:
            start = len(rows)
            query = self._table(table).select("*").order(column, desc=descending).order("id").range(start, start + 499)
            page = self._execute(query)
            if not page:
                return rows
            rows.extend(page)

    def _save(self, table, row, row_id=None, conflict=()):
        query = self._table(table)
        if row_id:
            query = query.update(row).eq("id", row_id)
        elif conflict:
            row = {**row, "user_id": self._user_id}
            query = query.upsert(row, on_conflict=",".join(("user_id", *conflict)))
        else:
            query = query.insert(row)
        data = self._execute(query)
        if not data:
            raise StorageError("Questo elemento non è più disponibile.")
        return data[0]

    def _delete(self, table, row_id):
        if not self._execute(self._table(table).delete().eq("id", row_id)):
            raise StorageError("Questo elemento non è più disponibile.")

    def _clear_category_budget(self, month, category_id):
        query = self._table("category_budgets").delete().eq("month", month).eq("category_id", category_id)
        self._execute(query)
