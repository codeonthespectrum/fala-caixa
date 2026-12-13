"""Testes da FAL-8: L3 (disparo 08h00), Anti-Alarm-Fatigue (Top-N) e COGS/Fair Use (G2)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
import http.server
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import MagicMock, patch
import urllib.error

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from nex_alerts.config import AppConfig
from nex_alerts.db.store_repository import (
    COGS_CEILING_BRL_PER_STORE,
    FAIR_USE_MONTHLY_QUERY_LIMIT,
    StoreRepository,
)
from nex_alerts.domain.models import (
    DailyDigestReport,
    FiadoAlertItem,
    FiadoTier,
    LowStockAlertItem,
    MarginAlertItem,
)
from nex_alerts.notification.dispatcher import NotificationDispatcher
from nex_alerts.notification.formatter import format_daily_digest

import daily_cron


def _margin_item(idx: int, current: str, suggested: str) -> MarginAlertItem:
    return MarginAlertItem(
        product_id=f"P{idx:03d}",
        product_name=f"Produto Margem {idx:02d}",
        cost_price=Decimal(current) / 2,
        current_sale_price=Decimal(current),
        current_margin_ratio=Decimal("0.1000"),
        current_margin_pct=10,
        suggested_sale_price=Decimal(suggested),
        entry_date=datetime(2026, 12, 12, 8, 0, 0),
    )


def _low_stock_item(idx: int, current: str) -> LowStockAlertItem:
    return LowStockAlertItem(
        product_id=f"S{idx:03d}",
        product_name=f"Produto Estoque {idx:02d}",
        current_stock=Decimal(current),
        min_stock=Decimal("5"),
    )


def _fiado_item(idx: int, amount: str) -> FiadoAlertItem:
    return FiadoAlertItem(
        customer_id=f"C{idx:03d}",
        customer_name=f"Cliente {idx:02d}",
        total_overdue_amount=Decimal(amount),
        days_overdue=45,
        days_since_last_purchase=40,
        tier=FiadoTier.NIVEL_1_SUMIDO,
    )


def _big_report() -> DailyDigestReport:
    return DailyDigestReport(
        generated_at=datetime(2026, 12, 13, 8, 0, 0),
        store_name="Conveniencia Central",
        pix_key="84999999999",
        whatsapp_phone="5584999998888",
        margin_alerts=[_margin_item(i, "10.00", f"{10 + i}.00") for i in range(1, 9)],
        low_stock_alerts=[_low_stock_item(i, str(i % 3)) for i in range(1, 8)],
        fiado_alerts=[_fiado_item(i, f"{100 * i}.00") for i in range(1, 7)],
    )


class TestDigestTopN(unittest.TestCase):
    """Anti-Alarm-Fatigue: resumo enxuto com Top-N por bloco."""

    def test_top_n_trims_each_block_to_five(self) -> None:
        text = format_daily_digest(_big_report(), top_n=5)
        self.assertIn("🚨 Margem — Top 5 maior impacto em R$:", text)
        self.assertIn("📉 Estoque — Top 5 risco de ruptura:", text)
        self.assertIn("⚠️ Fiado — Top 5 maiores valores em aberto:", text)
        self.assertIn("...e mais 3 itens", text)  # 8 margem - 5
        self.assertIn("...e mais 2 itens", text)  # 7 estoque - 5
        self.assertIn("...e mais 1 item (R$ 100,00 ainda em aberto)", text)
        self.assertIn("*resumo completo*", text)

    def test_top_n_sorts_by_financial_impact(self) -> None:
        report = _big_report()
        text = format_daily_digest(report, top_n=8)
        # Maior delta de margem (R$ 8/un): Produto Margem 08 deve aparecer antes do 01
        self.assertLess(text.index("Produto Margem 08"), text.index("Produto Margem 01"))
        # Maior fiado (R$ 600): Cliente 06 antes do Cliente 01
        self.assertLess(text.index("Cliente 06"), text.index("Cliente 01"))

    def test_no_top_n_keeps_full_list_and_no_hint(self) -> None:
        text = format_daily_digest(_big_report(), top_n=None)
        self.assertIn("🚨 Reajuste de Margem Necessário (Entradas Recentes):", text)
        self.assertNotIn("*resumo completo*", text)
        self.assertNotIn("...e mais", text)
        for i in range(1, 9):
            self.assertIn(f"Produto Margem {i:02d}", text)

    def test_small_lists_render_full_headers_without_trim(self) -> None:
        report = DailyDigestReport(
            generated_at=datetime(2026, 12, 13, 8, 0, 0),
            store_name="Loja",
            pix_key="84999999999",
            margin_alerts=[_margin_item(1, "10.00", "12.00")],
            fiado_alerts=[_fiado_item(1, "50.00")],
        )
        text = format_daily_digest(report, top_n=5)
        self.assertIn("🚨 Reajuste de Margem Necessário (Entradas Recentes):", text)
        self.assertNotIn("*resumo completo*", text)


class TestDispatcherRetryAndCounting(unittest.TestCase):
    """L3: retry em falha transitória de conexão + contagem de mensagens (G2)."""

    def _make_dispatcher(self, opener: object, tmp: Path) -> NotificationDispatcher:
        cfg = AppConfig(
            store_name="Conveniencia Central",
            whatsapp_phone="5584999998888",
            whatsapp_provider="hermes",
            hermes_bridge_url="http://127.0.0.1:3001",
            output_dir=tmp,
        )
        return NotificationDispatcher(config=cfg, print_to_stdout=False, opener=opener)

    def test_retry_recovers_from_transient_connection_refused(self) -> None:
        ok_resp = MagicMock()
        ok_resp.status = 200
        ok_resp.__enter__ = lambda s: s
        ok_resp.__exit__ = lambda *a: False

        calls = {"n": 0}

        def flaky_opener(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.URLError("<urlopen error [Errno 61] Connection refused>")
            return ok_resp

        with tempfile.TemporaryDirectory() as td:
            dispatcher = self._make_dispatcher(flaky_opener, Path(td))
            with patch("nex_alerts.notification.dispatcher.time.sleep"):
                res = dispatcher.dispatch(_big_report())
        self.assertTrue(res.webhook_sent)
        self.assertEqual(res.messages_sent, 1 + len(_big_report().fiado_alerts))
        self.assertGreaterEqual(calls["n"], 2)

    def test_persistent_connection_failure_surfaces_error(self) -> None:
        def dead_opener(req, timeout=None):
            raise urllib.error.URLError("<urlopen error [Errno 61] Connection refused>")

        with tempfile.TemporaryDirectory() as td:
            dispatcher = self._make_dispatcher(dead_opener, Path(td))
            with patch("nex_alerts.notification.dispatcher.time.sleep"):
                res = dispatcher.dispatch(_big_report())
            self.assertFalse(res.webhook_sent)
            self.assertIn("Connection refused", res.webhook_error or "")
            self.assertEqual(res.messages_sent, 0)
            # Mesmo com falha, o arquivo local continua salvo (rastro auditável)
            self.assertTrue(res.saved_file_path.exists())

    def test_hermes_bearer_token_header_when_configured(self) -> None:
        """Bridge do perfil falacaixa exige Authorization: Bearer (bridge_auth.js)."""
        captured: list = []
        ok_resp = MagicMock()
        ok_resp.status = 200
        ok_resp.__enter__ = lambda s: s
        ok_resp.__exit__ = lambda *a: False

        def capturing_opener(req, timeout=None):
            captured.append(req)
            return ok_resp

        with tempfile.TemporaryDirectory() as td:
            cfg = AppConfig(
                store_name="Conveniencia Central",
                whatsapp_phone="5584999998888",
                whatsapp_provider="hermes",
                hermes_bridge_url="http://127.0.0.1:3001",
                hermes_bridge_token="tok-secreto",
                output_dir=Path(td),
            )
            dispatcher = NotificationDispatcher(
                config=cfg, print_to_stdout=False, opener=capturing_opener
            )
            res = dispatcher.dispatch(_big_report())

        self.assertTrue(res.webhook_sent)
        self.assertTrue(captured)
        for req in captured:
            self.assertEqual(req.headers.get("Authorization"), "Bearer tok-secreto")

    def test_hermes_sem_token_nao_envia_authorization(self) -> None:
        captured: list = []
        ok_resp = MagicMock()
        ok_resp.status = 200
        ok_resp.__enter__ = lambda s: s
        ok_resp.__exit__ = lambda *a: False

        def capturing_opener(req, timeout=None):
            captured.append(req)
            return ok_resp

        with tempfile.TemporaryDirectory() as td:
            dispatcher = self._make_dispatcher(capturing_opener, Path(td))
            res = dispatcher.dispatch(_big_report())

        self.assertTrue(res.webhook_sent)
        self.assertTrue(captured)
        for req in captured:
            self.assertNotIn("Authorization", req.headers)


class _FakeBridgeHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *args: object) -> None:
        pass


class TestDailyCronReliability(unittest.TestCase):
    """L3: pre-flight do bridge, alerta de falha e exit code (zero falhas silenciosas)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo_root = Path(self._tmp.name)
        (self.repo_root / "data").mkdir(parents=True, exist_ok=True)
        self.db_path = self.repo_root / "data" / "falacaixa.db"
        repo = StoreRepository(self.db_path)
        self.store = repo.create_store(
            store_name="Conveniencia Central",
            data_source_mode="mock",
            status="active",
            whatsapp_notify_phone="5584999998888",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_bridge_down_marks_error_and_alerts(self) -> None:
        # Porta fechada -> simula o Errno 61 histórico
        with patch("time.sleep"):
            code = daily_cron.run_daily_for_all_stores(
                repo_root=self.repo_root,
                hermes_bridge_url="http://127.0.0.1:59999",
            )
        self.assertEqual(code, 1)

        repo = StoreRepository(self.db_path)
        logs = repo.list_dispatch_logs(limit=10)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["status"], "error")
        self.assertIn("Bridge Hermes fora do ar", logs[0]["summary"])

        failure_files = list((self.repo_root / "output" / "falhas_envio").glob("*.txt"))
        self.assertEqual(len(failure_files), 1)
        self.assertIn("FALHA NO DISPARO", failure_files[0].read_text(encoding="utf-8"))

    def test_success_sends_and_records_usage(self) -> None:
        server = http.server.HTTPServer(("127.0.0.1", 0), _FakeBridgeHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            code = daily_cron.run_daily_for_all_stores(
                repo_root=self.repo_root,
                hermes_bridge_url=f"http://127.0.0.1:{port}",
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        self.assertEqual(code, 0)
        repo = StoreRepository(self.db_path)
        logs = repo.list_dispatch_logs(limit=10)
        self.assertEqual(logs[0]["status"], "ok")

        summary = repo.monthly_usage_summary(self.store.id)
        by_cat = summary["by_category"]
        assert isinstance(by_cat, dict)
        self.assertIn("whatsapp_message", by_cat)
        self.assertGreaterEqual(by_cat["whatsapp_message"]["units"], Decimal("1"))


class TestUsageLogsG2(unittest.TestCase):
    """G2: instrumentação de custo por store_id e Fair Use."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = StoreRepository(Path(self._tmp.name) / "falacaixa.db")
        self.store = self.repo.create_store(
            store_name="Conveniencia Central", status="active"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_monthly_summary_aggregates_costs(self) -> None:
        ref = date(2026, 12, 13)
        self.repo.add_usage_log(
            self.store.id,
            "whatsapp_message",
            units=4,
            unit_cost_brl=Decimal("0.35"),
            logged_at=datetime(2026, 12, 13, 8, 0, 0),
        )
        self.repo.add_usage_log(
            self.store.id,
            "llm_tokens",
            units=12000,
            unit_cost_brl=Decimal("0.0004"),
            logged_at=datetime(2026, 12, 13, 9, 0, 0),
        )
        # Registro de outro mês NÃO entra no consolidado
        self.repo.add_usage_log(
            self.store.id,
            "whatsapp_message",
            units=10,
            unit_cost_brl=Decimal("0.35"),
            logged_at=datetime(2026, 11, 30, 8, 0, 0),
        )

        summary = self.repo.monthly_usage_summary(self.store.id, ref)
        self.assertEqual(summary["month"], "2026-12")
        by_cat = summary["by_category"]
        assert isinstance(by_cat, dict)
        self.assertEqual(by_cat["whatsapp_message"]["units"], Decimal("4"))
        self.assertEqual(by_cat["whatsapp_message"]["cost_brl"], Decimal("1.400000"))
        self.assertEqual(by_cat["llm_tokens"]["cost_brl"], Decimal("4.800000"))
        self.assertEqual(summary["total_cost_brl"], Decimal("6.200000"))

    def test_fair_use_counter_and_cogs_report(self) -> None:
        ref = date(2026, 12, 13)
        for i in range(FAIR_USE_MONTHLY_QUERY_LIMIT + 1):
            self.repo.add_usage_log(
                self.store.id,
                "chat_query",
                logged_at=datetime(2026, 12, 10, 8, 0, 0) + timedelta(minutes=i),
            )
        count = self.repo.count_chat_queries_this_month(self.store.id, ref)
        self.assertEqual(count, FAIR_USE_MONTHLY_QUERY_LIMIT + 1)

        report = self.repo.monthly_cogs_report(ref)
        self.assertEqual(len(report), 1)
        row = report[0]
        self.assertEqual(row["store_name"], "Conveniencia Central")
        self.assertFalse(row["within_fair_use"])
        self.assertTrue(row["within_cogs_ceiling"])
        self.assertLessEqual(row["total_cost_brl"], COGS_CEILING_BRL_PER_STORE)

    def test_cogs_ceiling_flags_over_budget_store(self) -> None:
        self.repo.add_usage_log(
            self.store.id,
            "llm_tokens",
            units=100000,
            unit_cost_brl=Decimal("0.001"),
            logged_at=datetime(2026, 12, 13, 8, 0, 0),
        )
        row = self.repo.monthly_cogs_report(date(2026, 12, 13))[0]
        self.assertFalse(row["within_cogs_ceiling"])


if __name__ == "__main__":
    unittest.main()
