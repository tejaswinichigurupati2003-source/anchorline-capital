"""Validated configuration. Fails closed: live endpoints, unknown modes and
unsafe combinations raise. Secrets are read here only, never logged."""
import os
from dataclasses import dataclass
from decimal import Decimal

PAPER_URLS = {"https://paper-api.alpaca.markets"}  # explicit allowlist
MODES = {"replay", "shadow", "paper"}


class ConfigError(ValueError):
    pass


def _flag(env, name):
    v = (env.get(name) or "false").strip().lower()   # unset or empty (CI passes empty) = off
    if v not in ("true", "false"):
        raise ConfigError(f"{name} must be true/false")
    return v == "true"


@dataclass(frozen=True)
class Config:
    mode: str
    submit_orders: bool
    shorts: bool
    email_send: bool
    broker_url: str
    max_model_spend: Decimal | None


def load(env=None) -> Config:
    env = os.environ if env is None else env
    mode = env.get("TRADING_MODE", "replay")
    if mode not in MODES:
        raise ConfigError(f"unknown TRADING_MODE {mode!r}")
    url = env.get("ALPACA_BASE_URL", "https://paper-api.alpaca.markets").rstrip("/")
    if url not in PAPER_URLS:
        raise ConfigError("broker URL is not on the paper allowlist (live endpoints rejected)")
    submit = _flag(env, "ORDER_SUBMISSION_ENABLED")
    if submit and mode != "paper":
        raise ConfigError("order submission only allowed in paper mode")
    if mode == "paper" and not (env.get("ALPACA_API_KEY_ID") and env.get("ALPACA_API_SECRET_KEY")):
        raise ConfigError("paper mode needs Alpaca credentials; use replay/shadow without them")
    spend = env.get("MAX_MODEL_SPEND", "").strip()
    return Config(mode, submit, _flag(env, "SHORTS_ENABLED"), _flag(env, "EMAIL_SEND_ENABLED"),
                  url, Decimal(spend) if spend else None)


def load_dotenv(path=".env", env=None):
    """Fill missing variables from a git-ignored .env (KEY=VALUE lines). Real env wins."""
    env = os.environ if env is None else env
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except FileNotFoundError:
        return
    for ln in lines:
        ln = ln.split("#", 1)[0].strip()
        if "=" in ln:
            k, v = ln.split("=", 1)
            if v.strip() and k.strip() not in env:
                env[k.strip()] = v.strip().strip('"').strip("'")


def database_url(env=None):
    """Postgres URL (Neon). Accepts DATABASE_URL or the legacy Neon_Database_Url name."""
    env = os.environ if env is None else env
    return env.get("DATABASE_URL") or env.get("Neon_Database_Url")
