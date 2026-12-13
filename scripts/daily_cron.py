"""Orquestrador diário Multi-Loja (08h00) do Fala, Caixa!.

Lê todas as lojas ativas ou em trial válido do SQLite (`data/falacaixa.db`),
executa o pipeline 100% Read-Only (Margem + Estoque Baixo + Fiado +30 dias),
envia pelo bridge do perfil `falacaixa` (porta 3001) e grava histórico em `dispatch_logs`.

Confiabilidade L3 (zero falhas silenciosas):
- Pre-flight do bridge Hermes com retry antes de processar as lojas
  (causa raiz histórica: `Errno 61 Connection refused` quando o bridge está fora do ar).
- Qualquer falha de envio gera log de erro por loja + arquivo de alerta em
  `output/falhas_envio/` e faz o processo sair com código 1 (cron/monitoramento enxerga).
- Cada disparo registra consumo de mensageria em `usage_logs` (instrumentação G2).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path
import socket
import sys
import time
import urllib.parse

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from nex_alerts.config import AppConfig, _load_env_file
from nex_alerts.db.store_repository import StoreRepository
from nex_alerts.main import run_pipeline


def check_bridge_reachable(bridge_url: str, timeout_seconds: float = 3.0) -> bool:
    """Testa conexão TCP com o bridge (detecta processo fora do ar antes de disparar)."""
    parsed = urllib.parse.urlparse(bridge_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 3001
    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            return True
    except OSError:
        return False


def wait_for_bridge(
    bridge_url: str, attempts: int = 3, base_delay_seconds: float = 5.0
) -> bool:
    """Aguarda o bridge Hermes ficar de pé com backoff (3 tentativas: 0s, 5s, 10s)."""
    for attempt in range(attempts):
        if check_bridge_reachable(bridge_url):
            return True
        if attempt < attempts - 1:
            time.sleep(base_delay_seconds * (attempt + 1))
    return False


def write_failure_alert(repo_root: Path, failures: list[tuple[str, str]]) -> Path:
    """Grava alerta visível de falha de envio em `output/falhas_envio/` (zero falhas silenciosas)."""
    out_dir = repo_root / "output" / "falhas_envio"
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    path = out_dir / f"falha_envio_{now.strftime('%Y%m%d_%H%M%S')}.txt"
    lines = [
        "🚨 FALHA NO DISPARO DO RESUMO DIÁRIO (08h00) — Fala, Caixa!",
        f"Data/hora: {now.isoformat(timespec='seconds')}",
        "",
        f"Lojas com falha: {len(failures)}",
        "",
    ]
    for store_name, reason in failures:
        lines.append(f"• {store_name}: {reason}")
    lines += [
        "",
        "Ação recomendada: verificar se o bridge do Hermes (perfil 'falacaixa', porta 3001)",
        "está em execução e reprocessar com: python scripts/daily_cron.py",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def run_daily_for_all_stores(
    repo_root: Path = REPO_ROOT,
    hermes_bridge_url: str = "http://127.0.0.1:3001",
    whatsapp_provider: str = "hermes",
) -> int:
    env_path = repo_root / ".env"
    if env_path.exists():
        _load_env_file(env_path, override=False)

    base_cfg = AppConfig.from_env(env_file=env_path if env_path.exists() else None)
    db_path = repo_root / "data" / "falacaixa.db"
    repo = StoreRepository(db_path)
    repo.bootstrap_from_env_if_empty(env_path)

    eligible_stores = repo.list_eligible_stores_for_daily()
    if not eligible_stores:
        print("Nenhuma loja ativa ou em trial válido para disparo hoje.")
        return 0

    # Pre-flight: se o canal de envio é o bridge Hermes local, garante que ele está no ar
    # ANTES de gerar os resumos (evita o erro histórico 'Errno 61 Connection refused').
    if whatsapp_provider == "hermes" and not wait_for_bridge(hermes_bridge_url):
        reason = (
            f"Bridge Hermes fora do ar em {hermes_bridge_url} após novas tentativas "
            "(verifique o perfil 'falacaixa' na porta 3001)."
        )
        failures: list[tuple[str, str]] = []
        for store in eligible_stores:
            repo.add_dispatch_log(store.id, "error", reason)
            failures.append((store.store_name, reason))
            print(f"[ERRO] {store.store_name}: {reason}", file=sys.stderr)
        alert_path = write_failure_alert(repo_root, failures)
        print(f"[ALERTA] Falha registrada em: {alert_path}", file=sys.stderr)
        return 1

    failures = []
    for store in eligible_stores:
        cfg = repo.to_app_config(store, base_config=base_cfg)
        cfg = replace(
            cfg,
            data_source_mode=(
                "nex_web"
                if (cfg.nex_web_email or cfg.nex_web_token) and cfg.data_source_mode == "mock"
                else cfg.data_source_mode
            ),
            whatsapp_provider=whatsapp_provider,
            hermes_bridge_url=hermes_bridge_url,
            output_dir=repo_root / "output" / "alertas_enviados",
        )
        try:
            res = run_pipeline(config=cfg, print_to_stdout=False)
            status = "ok" if res.webhook_sent or whatsapp_provider == "none" else "error"
            summary = f"Enviado via {res.provider_used} para {cfg.whatsapp_phone}" if status == "ok" else (res.webhook_error or "Falha no envio")
            repo.add_dispatch_log(store.id, status, summary)
            if status == "ok":
                # Instrumentação G2: consumo de mensageria por loja (custo projetável p/ Meta API)
                repo.add_usage_log(
                    store.id,
                    "whatsapp_message",
                    units=res.messages_sent or 1,
                    unit_cost_brl=cfg.whatsapp_message_cost_brl,
                    detail=f"Resumo diário via {res.provider_used}",
                )
                print(f"[OK] {store.store_name}: {summary}")
            else:
                failures.append((store.store_name, summary))
                print(f"[ERRO] {store.store_name}: {summary}", file=sys.stderr)
        except Exception as exc:
            repo.add_dispatch_log(store.id, "error", str(exc))
            failures.append((store.store_name, str(exc)))
            print(f"[ERRO] {store.store_name}: {exc}", file=sys.stderr)

    if failures:
        alert_path = write_failure_alert(repo_root, failures)
        print(f"[ALERTA] Falha de envio registrada em: {alert_path}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run_daily_for_all_stores())
