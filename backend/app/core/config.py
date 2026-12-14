"""Configurações centralizadas do MIS.

Carrega variáveis de ambiente do arquivo .env na raiz do projeto.
Nenhum segredo deve ser exposto em logs ou no frontend.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Raiz do projeto (dois níveis acima de backend/app/core)
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_name: str = "MIS"
    env: str = "development"
    debug: bool = False
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    admin_token: str = "change-me"

    # Banco
    database_url: str = f"sqlite+aiosqlite:///{PROJECT_ROOT / 'data' / 'mis.db'}"

    # Frontend / CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Chains
    enabled_chains: str = "solana,base,bsc,eth,avax,arbitrum,polygon_pos"

    # Frequências de coleta (segundos)
    discovery_interval_sec: int = 45  # 7 chains ≈ 8 GT calls/ciclo; 45s fica < 28 rpm
    snapshot_interval_sec: int = 30
    liquidity_interval_sec: int = 60
    score_interval_sec: int = 60
    holders_interval_sec: int = 300
    strategy_interval_sec: int = 60
    paper_interval_sec: int = 15
    security_interval_sec: int = 600
    wallet_monitor_interval_sec: int = 20  # polling Helius p/ wallets monitoradas

    # Provedores
    dexscreener_base_url: str = "https://api.dexscreener.com"
    dexscreener_rpm: int = 280
    geckoterminal_base_url: str = "https://api.geckoterminal.com/api/v2"
    geckoterminal_rpm: int = 24  # GT rejeita acima de ~28; margem evita 429

    # RPCs
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    base_rpc_url: str = "https://mainnet.base.org"

    # APIs opcionais
    birdeye_api_key: str = ""
    goplus_enabled: bool = True
    rugcheck_enabled: bool = True
    helius_api_key: str = ""
    bitquery_api_key: str = ""
    bubblemaps_api_key: str = ""
    dextools_api_key: str = ""

    # Alertas externos
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_webhook_url: str = ""
    custom_webhook_url: str = ""

    # Paper trading — hipóteses experimentais
    paper_starting_balance_usd: float = 1000.0
    paper_position_size_usd: float = 25.0
    paper_max_open_positions: int = 5
    paper_stop_loss_pct: float = 15.0
    paper_take_profit_1_pct: float = 25.0
    paper_take_profit_2_pct: float = 50.0
    paper_take_profit_3_pct: float = 100.0
    paper_trailing_stop_pct: float = 15.0
    paper_max_hold_hours: float = 72.0
    paper_max_daily_loss_usd: float = 200.0
    paper_fee_pct: float = 0.3
    paper_base_slippage_pct: float = 0.5

    # Retenção
    snapshot_retention_days: int = 30
    trade_retention_days: int = 14

    # Manutenção / poda — só ficam dados de tokens que passam no filtro
    rejected_retention_hours: int = 24
    api_usage_retention_days: int = 3
    system_logs_retention_days: int = 7
    maintenance_interval_sec: int = 3600
    vacuum_interval_hours: int = 24

    @field_validator("admin_token")
    @classmethod
    def _warn_default_admin_token(cls, v: str) -> str:
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def enabled_chain_list(self) -> list[str]:
        return [c.strip().lower() for c in self.enabled_chains.split(",") if c.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
