"""Relatório de COGS variável por loja (G2) — Fala, Caixa!.

Lê `usage_logs` do SQLite (`data/falacaixa.db`) e imprime, por loja, o custo
estimado de IA + mensageria no mês corrente, comparado ao teto de R$ 26/loja/mês
e ao Fair Use de 300 consultas/mês.

Uso:
    python scripts/cogs_report.py [--db data/falacaixa.db] [--json]
"""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from nex_alerts.db.store_repository import (
    COGS_CEILING_BRL_PER_STORE,
    FAIR_USE_MONTHLY_QUERY_LIMIT,
    StoreRepository,
)
from nex_alerts.notification.formatter import format_brl


def _serialize(obj: object) -> object:
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Tipo não serializável: {type(obj)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Relatório de COGS por loja (G2)")
    parser.add_argument(
        "--db",
        type=Path,
        default=REPO_ROOT / "data" / "falacaixa.db",
        help="Caminho do banco SQLite multi-loja",
    )
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args(argv)

    repo = StoreRepository(args.db)
    report = repo.monthly_cogs_report()

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=_serialize))
        return 0

    print(f"📊 COGS por loja — mês {report[0]['month'] if report else '—'}")
    print(f"Teto G2: {format_brl(COGS_CEILING_BRL_PER_STORE)}/loja/mês | Fair Use: {FAIR_USE_MONTHLY_QUERY_LIMIT} consultas/mês\n")
    if not report:
        print("Nenhuma loja cadastrada.")
        return 0

    anomalies = 0
    for row in report:
        cost = row["total_cost_brl"]
        assert isinstance(cost, Decimal)
        status_cost = "✅" if row["within_cogs_ceiling"] else "🚨"
        status_fair = "✅" if row["within_fair_use"] else "⚠️"
        print(f"{status_cost} {row['store_name']} (id={row['store_id']})")
        print(f"   Custo variável no mês: {format_brl(cost)}")
        print(f"   {status_fair} Consultas de chat (Fair Use): {row['chat_queries']}/{FAIR_USE_MONTHLY_QUERY_LIMIT}")
        by_category = row["by_category"]
        assert isinstance(by_category, dict)
        for cat, vals in sorted(by_category.items()):
            print(f"   - {cat}: {vals['units']} un. | {format_brl(vals['cost_brl'])}")
        print()
        if not row["within_cogs_ceiling"] or not row["within_fair_use"]:
            anomalies += 1

    print(f"Resumo: {len(report) - anomalies}/{len(report)} lojas dentro do teto e do Fair Use.")
    return 1 if anomalies else 0


if __name__ == "__main__":
    raise SystemExit(main())
