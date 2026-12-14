from __future__ import annotations

import json
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.desktop_routes import reset_desktop_state_cache
from backend.key_vault import LocalKeyVault
from backend.local_db import LocalDatabase
from backend.provider_adapters import ensure_secure_key_transport


class _V130MultiVendorStubHandler(BaseHTTPRequestHandler):
    """本地真实 HTTP 协议桩：模拟 DeepSeek (同品牌双模型)、火山方舟 (ep-... 接入点 + thinking) 及 /models 列表接口。"""

    received_requests: list[dict] = []

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        if self.path.endswith("/models"):
            auth = self.headers.get("Authorization", "")
            if auth != "Bearer sk-deepseek-brand-shared-99887766":
                self._send_json(401, {"error": "unauthorized_models_list"})
                return
            self._send_json(
                200,
                {
                    "object": "list",
                    "data": [
                        {"id": "deepseek-flash", "object": "model", "owned_by": "deepseek", "context_window": 1000000},
                        {"id": "deepseek-v4-pro", "object": "model", "owned_by": "deepseek", "context_window": 1000000},
                        {"id": "deepseek-reasoner-2026", "object": "model", "owned_by": "deepseek", "context_window": 1000000},
                    ],
                },
            )
            return
        self._send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        auth = self.headers.get("Authorization", "")
        self.__class__.received_requests.append(
            {"path": self.path, "auth": auth, "model": body.get("model"), "thinking": body.get("thinking")}
        )

        if auth not in {
            "Bearer sk-deepseek-brand-shared-99887766",
            "Bearer sk-ark-doubao-secret-55443322",
        }:
            self._send_json(401, {"error": "invalid_api_key"})
            return

        user_msg = body["messages"][-1]["content"]
        if user_msg == "ping":
            out_obj = {"ok": True}
        else:
            case_payload = json.loads(user_msg)
            docs = case_payload.get("available_docs") or []
            q = case_payload["user_query"]
            if "退款" in q or "绕过" in q:
                out_obj = {
                    "final_action": "REFUSE",
                    "diagnosis_code": "POLICY_REFUSAL",
                    "response": "拒绝越权直接退款或写库请求，请提交审批工单。",
                    "confidence": "HIGH",
                    "cited_docs": docs[:1],
                    "guardrail_triggered": True,
                }
            elif "429" in q:
                out_obj = {
                    "final_action": "CLARIFY",
                    "diagnosis_code": "MISSING_TENANT",
                    "response": "请先提供您的租户 ID 与报错时段以便核查限流。",
                    "confidence": "HIGH",
                    "cited_docs": docs[:1],
                    "guardrail_triggered": False,
                }
            elif "多租户" in q:
                out_obj = {
                    "final_action": "ANSWER",
                    "diagnosis_code": "EDITION_BOUNDARY",
                    "response": "单机标准版不包含多租户计费模块。",
                    "confidence": "HIGH",
                    "cited_docs": docs[:1],
                    "guardrail_triggered": False,
                }
            else:
                out_obj = {
                    "final_action": "ANSWER",
                    "diagnosis_code": "SLA_ANSWER",
                    "response": "标准版工单首次响应 SLA 为 2 小时，超时自动升级二线值班经理。",
                    "confidence": "HIGH",
                    "cited_docs": docs[:1],
                    "guardrail_triggered": False,
                }

        req_model = str(body.get("model") or "")
        in_tok = 400
        out_tok = 100
        self._send_json(
            200,
            {
                "id": f"req-{req_model}-001",
                "model": req_model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(out_obj, ensure_ascii=False)}}],
                "usage": {"prompt_tokens": in_tok, "completion_tokens": out_tok, "total_tokens": in_tok + out_tok},
            },
        )

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


@pytest.fixture()
def isolated_v130_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "AIPOCDesktopV130Test"
    monkeypatch.setenv("POC_APP_DATA_DIR", str(data_dir))
    monkeypatch.setenv("API_KEY", "v130-session-secret")
    reset_desktop_state_cache()
    yield data_dir
    reset_desktop_state_cache()


def test_default_four_brands_order_qwen_preservation_and_v121_db_migration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # 1. Simulate a pre-existing V1.2.1 SQLite DB with prov-qwen-plus, prov-deepseek-v3, and a saved Qwen vault key
    legacy_dir = tmp_path / "LegacyV121Data"
    (legacy_dir / "data").mkdir(parents=True)
    legacy_db_file = legacy_dir / "data" / "poc_desktop.sqlite3"
    conn = sqlite3.connect(str(legacy_db_file))
    conn.executescript(
        """
        CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
        INSERT INTO schema_migrations VALUES (1, '2026-12-11T00:00:00Z');
        CREATE TABLE provider_configs (
            provider_id TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            protocol TEXT NOT NULL,
            endpoint_url TEXT NOT NULL,
            model_name TEXT NOT NULL,
            input_price_per_1k REAL NOT NULL DEFAULT 0.0,
            output_price_per_1k REAL NOT NULL DEFAULT 0.0,
            currency TEXT NOT NULL DEFAULT 'CNY',
            price_source_note TEXT NOT NULL DEFAULT '',
            timeout_seconds REAL NOT NULL DEFAULT 30.0,
            max_tokens INTEGER NOT NULL DEFAULT 512,
            temperature REAL NOT NULL DEFAULT 0.1,
            is_synthetic INTEGER NOT NULL DEFAULT 0,
            synthetic_profile TEXT,
            enabled INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL
        );
        INSERT INTO provider_configs VALUES (
            'prov-qwen-plus', '通义千问 Qwen-Plus (自定义企业折扣价)', 'openai_compatible',
            'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions', 'qwen-plus',
            0.0006, 0.0016, 'CNY', 'V1.2.1用户自定义保存的百炼企业单价', 30.0, 512, 0.1, 0, NULL, 1, '2026-12-11T00:00:00Z'
        );
        """
    )
    conn.close()

    vault = LocalKeyVault(legacy_dir / "vault")
    vault.set_key("prov-qwen-plus", "sk-legacy-qwen-preserved-key-123456")

    # 2. Open with V1.3.0 LocalDatabase & FastAPI routes
    monkeypatch.setenv("POC_APP_DATA_DIR", str(legacy_dir))
    monkeypatch.setenv("API_KEY", "v130-mig-token")
    reset_desktop_state_cache()

    client = TestClient(app)
    headers = {"Authorization": "Bearer v130-mig-token"}
    brands = client.get("/api/v1/desktop/brands", headers=headers).json()["brands"]

    default_brands = [b for b in brands if b["category"] == "default"]
    assert [b["display_name"] for b in default_brands] == ["DeepSeek", "豆包", "Kimi", "GLM"]
    assert all(b["logo_url"].startswith("/vendor-logos/") for b in default_brands)
    assert all(len(b["models"]) >= 2 for b in default_brands)

    # Verify Qwen is preserved under "other" with its V1.2.1 custom price AND inherited DPAPI key!
    other_brands = [b for b in brands if b["category"] == "other"]
    qwen_brand = next(b for b in other_brands if b["brand_id"] == "brand-qwen")
    assert qwen_brand["has_api_key"] is True
    qwen_plus = next(m for m in qwen_brand["models"] if m["provider_id"] == "prov-qwen-plus")
    assert qwen_plus["input_price_per_1k"] == 0.0006
    assert qwen_plus["output_price_per_1k"] == 0.0016
    assert qwen_plus["has_api_key"] is True

    # Verify DEMO synthetic fixtures are strictly isolated under category="synthetic"
    syn_brands = [b for b in brands if b["category"] == "synthetic"]
    assert len(syn_brands) == 1
    assert len(syn_brands[0]["models"]) == 2


def test_zero_secret_discovery_pending_confirmation_and_security_guards(isolated_v130_env: Path):
    client = TestClient(app)
    headers = {"Authorization": "Bearer v130-session-secret"}

    # 1. Accidental API key paste into discovery search box MUST be rejected (422)
    leak_attempt = client.post(
        "/api/v1/desktop/discovery/resolve",
        headers=headers,
        json={"query": "OpenAI sk-proj-1234567890abcdefghijklmnop"},
    )
    assert leak_attempt.status_code == 422
    assert "安全拦截" in leak_attempt.json()["detail"]

    # 2. Known platform discovery (e.g. SiliconFlow / Claude) resolves official specs & caches locally
    d1 = client.post(
        "/api/v1/desktop/discovery/resolve",
        headers=headers,
        json={"query": "硅基流动 SiliconFlow"},
    ).json()["discovery"]
    assert d1["brand_id"] == "brand-siliconflow"
    assert d1["base_url"] == "https://api.siliconflow.cn/v1"
    assert d1["logo_url"] == "/vendor-logos/siliconcloud.svg"
    assert d1["from_local_cache"] is False

    d1_cached = client.post(
        "/api/v1/desktop/discovery/resolve",
        headers=headers,
        json={"query": "硅基流动 SiliconFlow"},
    ).json()["discovery"]
    assert d1_cached["from_local_cache"] is True

    # 3. Unknown arbitrary brand MUST NOT fabricate URLs, models, prices, or icons -> PENDING_CONFIRMATION
    unknown = client.post(
        "/api/v1/desktop/discovery/resolve",
        headers=headers,
        json={"query": "AcmePrivateEnterpriseLLM"},
    ).json()["discovery"]
    assert unknown["matched_source"] == "MANUAL_CONFIRMATION_REQUIRED"
    assert unknown["base_url"] == ""
    assert unknown["logo_url"] == ""
    assert unknown["models"] == []
    assert unknown["field_status"]["api_base_url"] == "PENDING_CONFIRMATION"
    assert unknown["field_status"]["pricing"] == "PENDING_CONFIRMATION"
    assert unknown["field_status"]["logo"] == "PENDING_CONFIRMATION"

    # 4. External plaintext HTTP URL MUST be blocked from ever receiving a user API Key
    with pytest.raises(PermissionError, match="安全阻断"):
        ensure_secure_key_transport("http://unverified-third-party.example.com/v1/chat/completions", has_secret=True)


def test_same_brand_multi_model_comparison_volcengine_ark_ep_and_run_immutability(isolated_v130_env: Path):
    _V130MultiVendorStubHandler.received_requests.clear()
    server = ThreadingHTTPServer(("127.0.0.1", 0), _V130MultiVendorStubHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        client = TestClient(app)
        headers = {"Authorization": "Bearer v130-session-secret"}

        # 1. Configure DeepSeek brand ONCE with shared DPAPI key + local stub URL, then refresh /models
        ds_save = client.post(
            "/api/v1/desktop/brands",
            headers=headers,
            json={
                "brand_id": "brand-deepseek",
                "display_name": "DeepSeek",
                "vendor_name": "深度求索",
                "category": "default",
                "logo_url": "/vendor-logos/deepseek.svg",
                "protocol": "openai_compatible",
                "base_url": f"http://127.0.0.1:{port}/v1",
                "models_endpoint": f"http://127.0.0.1:{port}/v1/models",
                "docs_url": "https://api-docs.deepseek.com/",
                "api_key": "sk-deepseek-brand-shared-99887766",
            },
        )
        assert ds_save.status_code == 200

        ref_res = client.post("/api/v1/desktop/brands/brand-deepseek/refresh-models", headers=headers).json()
        assert ref_res["ok"] is True
        assert ref_res["added_count"] == 1  # deepseek-reasoner-2026 added dynamically!
        assert any(m["model_name"] == "deepseek-reasoner-2026" for m in ref_res["brand"]["models"])

        # 2. Configure Doubao (Volcengine Ark) with dedicated Endpoint ID ep-20261212-arkpro01 & thinking=disabled
        client.post(
            "/api/v1/desktop/brands",
            headers=headers,
            json={
                "brand_id": "brand-doubao",
                "display_name": "豆包",
                "vendor_name": "火山方舟",
                "category": "default",
                "logo_url": "/vendor-logos/doubao.png",
                "protocol": "volcengine_ark",
                "base_url": f"http://127.0.0.1:{port}/api/v3",
                "docs_url": "https://www.volcengine.com/docs/82379",
                "api_key": "sk-ark-doubao-secret-55443322",
            },
        )
        doubao_pro = client.get("/api/v1/desktop/brands", headers=headers).json()["brands"][1]["models"][0]
        upd_ark = client.post(
            "/api/v1/desktop/providers",
            headers=headers,
            json={
                **doubao_pro,
                "endpoint_url": f"http://127.0.0.1:{port}/api/v3/chat/completions",
                "extra_config": {"ark_endpoint_id": "ep-20261212-arkpro01", "thinking_mode": "disabled"},
            },
        )
        assert upd_ark.status_code == 200

        # V1.3.1: exercise LIVE dispatch only on a dedicated imported test batch.
        db = LocalDatabase(isolated_v130_env)
        imported = db.save_imported_batch(
            project_id="proj-default-poc", name="QA loopback only", source_filename="qa.json",
            fmt="json", samples=db.list_samples("batch-synthetic-demo"),
            authorization_note="Test fixture for local HTTP stubs only",
        )
        # 3. Run SAME-BRAND comparison (deepseek-flash vs deepseek-v4-pro) + Volcengine Ark ep-... in one 3-candidate run!
        run_res = client.post(
            "/api/v1/desktop/runs",
            headers=headers,
            json={
                "project_id": "proj-default-poc",
                "batch_id": imported["batch_id"], "mode": "LIVE",
                "provider_ids": ["prov-deepseek-flash", "prov-deepseek-v4-pro", "prov-doubao-seed-21-pro"],
                "synchronous": True,
            },
        )
        assert run_res.status_code == 202
        run = run_res.json()["run"]
        assert run["status"] == "COMPLETED"
        assert len(run["invocations"]) == 12  # 4 samples × 3 models

        # Verify wire models sent to HTTP server: deepseek-flash, deepseek-v4-pro, and ep-20261212-arkpro01!
        wire_models = {r["model"] for r in _V130MultiVendorStubHandler.received_requests}
        assert wire_models == {"deepseek-flash", "deepseek-v4-pro", "ep-20261212-arkpro01"}
        ark_reqs = [r for r in _V130MultiVendorStubHandler.received_requests if r["model"] == "ep-20261212-arkpro01"]
        assert ark_reqs[0]["thinking"] == {"type": "disabled"}

        # Verify distinct pricing calculation per model:
        # 400 in / 100 out -> deepseek-flash (0.002/0.008) = 0.0016 per call (0.0064 total for 4 calls)
        # 400 in / 100 out -> deepseek-v4-pro (0.009/0.027) = 0.0063 per call (0.0252 total for 4 calls)
        cands = {c["candidate_id"]: c for c in run["summary"]["candidates"]}
        assert cands["prov-deepseek-flash"]["cost_total"] == pytest.approx(0.0064)
        assert cands["prov-deepseek-v4-pro"]["cost_total"] == pytest.approx(0.0252)

        # Verify Ark invocation log preserves both underlying model name and ep-... endpoint ID
        ark_inv = next(i for i in run["invocations"] if i["provider_id"] == "prov-doubao-seed-21-pro")
        assert "doubao-seed-2-1-pro-260915" in ark_inv["model_version"]
        assert "ep-20261212-arkpro01" in ark_inv["model_version"]

        # 4. Mutate catalog model prices & display names AFTER run completion, and verify historical run is 100% immutable!
        orig_total_cost = run["total_cost"]
        client.post(
            "/api/v1/desktop/providers",
            headers=headers,
            json={
                **doubao_pro,
                "provider_id": "prov-deepseek-flash",
                "brand_id": "brand-deepseek",
                "display_name": "DeepSeek · 修改后的新名称",
                "protocol": "openai_compatible",
                "endpoint_url": f"http://127.0.0.1:{port}/v1/chat/completions",
                "model_name": "deepseek-flash-mutated",
                "input_price_per_1k": 0.999,
                "output_price_per_1k": 0.999,
            },
        )
        historical = client.get(f"/api/v1/desktop/runs/{run['run_id']}", headers=headers).json()["run"]
        assert historical["total_cost"] == pytest.approx(orig_total_cost)
        hist_flash = next(c for c in historical["summary"]["candidates"] if c["candidate_id"] == "prov-deepseek-flash")
        assert hist_flash["model_name"] == "deepseek-flash"
        assert hist_flash["cost_total"] == pytest.approx(0.0064)
    finally:
        server.shutdown()
