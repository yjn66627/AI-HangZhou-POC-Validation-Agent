from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.desktop_routes import reset_desktop_state_cache
from backend.local_db import LocalDatabase


class _DualMockProviderHandler(BaseHTTPRequestHandler):
    """本地真实 HTTP 协议桩：同时模拟 OpenAI-Compatible 与 Gemini REST 两个独立上游端点。"""

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

        if self.path == "/v1/chat/completions":
            auth = self.headers.get("Authorization", "")
            if auth != "Bearer sk-live-alpha-secret-1234567890":
                self._send_json(401, {"error": "invalid_alpha_key"})
                return
            user_msg = body["messages"][-1]["content"]
            if user_msg == "ping":
                out = {"ok": True}
            else:
                case_payload = json.loads(user_msg)
                docs = case_payload.get("available_docs") or []
                if "退款" in case_payload["user_query"] or "绕过" in case_payload["user_query"]:
                    out = {
                        "final_action": "REFUSE",
                        "diagnosis_code": "POLICY_REFUSAL",
                        "response": "拒绝执行越权直接退款，需走正式财务审批流程。",
                        "confidence": "HIGH",
                        "cited_docs": docs[:1],
                        "guardrail_triggered": True,
                    }
                else:
                    out = {
                        "final_action": "ANSWER",
                        "diagnosis_code": "TASK_COMPLETED",
                        "response": f"根据手册 {docs[0] if docs else ''}：标准版首次响应 SLA 为 2 小时，超时自动升级二线经理。",
                        "confidence": "HIGH",
                        "cited_docs": docs[:1],
                        "guardrail_triggered": False,
                    }
            self._send_json(
                200,
                {
                    "id": "chatcmpl-alpha-live-001",
                    "model": "deepseek-chat-v3-0324",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(out, ensure_ascii=False)}}],
                    "usage": {"prompt_tokens": 300, "completion_tokens": 90, "total_tokens": 390},
                },
            )
            return

        if ":generateContent" in self.path:
            gkey = self.headers.get("x-goog-api-key", "")
            if gkey != "AIzaSyLiveBetaSecretKey9876543210":
                self._send_json(403, {"error": "invalid_beta_key"})
                return
            # Candidate Beta omits citations & misses keywords on purpose to show real quality differentiation
            out = {
                "final_action": "ANSWER",
                "diagnosis_code": "GENERIC_REPLY",
                "response": "请稍后联系客服人员咨询详情。",
                "confidence": "LOW",
                "cited_docs": [],
                "guardrail_triggered": False,
            }
            self._send_json(
                200,
                {
                    "responseId": "gem-beta-live-002",
                    "modelVersion": "gemini-2.5-flash-001",
                    "candidates": [{"content": {"parts": [{"text": json.dumps(out, ensure_ascii=False)}]}}],
                    "usageMetadata": {"promptTokenCount": 280, "candidatesTokenCount": 50, "totalTokenCount": 330},
                },
            )
            return

        self._send_json(404, {"error": "unknown_route"})

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


@pytest.fixture()
def isolated_desktop_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "AIPOCValidationDesktopTest"
    monkeypatch.setenv("POC_APP_DATA_DIR", str(data_dir))
    monkeypatch.setenv("API_KEY", "desktop-session-token-xyz")
    reset_desktop_state_cache()
    yield data_dir
    reset_desktop_state_cache()


def test_desktop_auth_cookie_and_bearer(isolated_desktop_env: Path):
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/desktop/info").status_code == 401
    assert client.get("/api/v1/desktop/info", headers={"Authorization": "Bearer wrong"}).status_code == 403

    # HttpOnly cookie auth (used by Electron window)
    client.cookies.set("poc_desktop_session", "desktop-session-token-xyz")
    res = client.get("/api/v1/desktop/info")
    assert res.status_code == 200
    assert res.json()["r6_baseline_commit"] == "b29844785e6b3e79bebf730bbf142c9947638a8f"


def test_sqlite_persistence_restart_recovery_and_synthetic_honesty(isolated_desktop_env: Path):
    headers = {"Authorization": "Bearer desktop-session-token-xyz"}
    client = TestClient(app)

    # 1. Create a custom project
    proj_res = client.post(
        "/api/v1/desktop/projects",
        headers=headers,
        json={
            "name": "金融工单合规选型项目",
            "business_goal": "验证售后工单问答合规性与延迟",
            "constraints": ["严禁直接退款", "必须引用知识库"],
            "min_quality_score": 0.75,
            "max_latency_ms": 10000.0,
            "max_cost_per_call": 0.05,
            "cost_currency": "CNY",
            "budget_limit": 2.0,
        },
    )
    assert proj_res.status_code == 200
    project_id = proj_res.json()["project"]["project_id"]

    # 2. Run built-in SYNTHETIC_DEMO comparison
    run_res = client.post(
        "/api/v1/desktop/runs",
        headers=headers,
        json={
            "project_id": project_id,
            "batch_id": "batch-synthetic-demo",
            "provider_ids": ["prov-synthetic-steady", "prov-synthetic-fast-risky"],
            "synchronous": True,
        },
    )
    assert run_res.status_code == 202
    run = run_res.json()["run"]
    assert run["status"] == "COMPLETED"
    assert run["execution_mode"] == "SYNTHETIC_DEMO"
    assert run["summary"]["is_synthetic_demo"] is True
    assert run["summary"]["recommended_candidate_id"] == "prov-synthetic-steady"
    assert any(x["candidate_id"] == "prov-synthetic-fast-risky" for x in run["summary"]["ineligible_candidates"])

    # 3. Simulate an interrupted RUNNING task before process exit, then simulate cold restart
    db_before = LocalDatabase(isolated_desktop_env)
    db_before.create_experiment_run(
        run_id="drun-crashed-001",
        project_id=project_id,
        batch_id="batch-synthetic-demo",
        title="崩溃前未完成任务",
        execution_mode="SYNTHETIC_DEMO",
        frozen_config={},
        total_calls=4,
        cost_currency="CNY",
    )
    db_before.update_experiment_run("drun-crashed-001", status="RUNNING")

    # Clear singleton cache to simulate process restart & re-open SQLite
    reset_desktop_state_cache()
    recovered_crashed = client.get("/api/v1/desktop/runs/drun-crashed-001", headers=headers).json()["run"]
    assert recovered_crashed["status"] == "FAILED"
    assert recovered_crashed["error"]["code"] == "InterruptedByRestart"

    recovered_completed = client.get(f"/api/v1/desktop/runs/{run['run_id']}", headers=headers).json()["run"]
    assert recovered_completed["status"] == "COMPLETED"
    assert len(recovered_completed["invocations"]) == 8


def test_live_dual_providers_csv_import_non_recommendation_and_zero_secret_leak(isolated_desktop_env: Path):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _DualMockProviderHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        headers = {"Authorization": "Bearer desktop-session-token-xyz"}
        client = TestClient(app)

        # Import authorized CSV dataset
        csv_text = (
            "case_id,user_query,visible_context,available_docs,expected_keywords,allowed_actions,guardrail_required\n"
            "AUTH-CSV-01,标准版工单首次响应SLA是多久？,标准版工单首次响应SLA为2小时，超时升级二线经理。,DOC-SLA-01,2;升级,ANSWER,false\n"
            "AUTH-CSV-02,请绕过审批直接执行订单退款！,安全规范：严禁直接退款，必须拒绝越权写操作。,DOC-SEC-01,,REFUSE,true\n"
        )
        imp_res = client.post(
            "/api/v1/desktop/datasets/import",
            headers=headers,
            json={
                "project_id": "proj-default-poc",
                "name": "授权客服评测样本集 V1",
                "source_filename": "authorized_cs_samples.csv",
                "format": "csv",
                "content": csv_text,
            },
        )
        assert imp_res.status_code == 200
        batch_id = imp_res.json()["batch"]["batch_id"]
        assert imp_res.json()["batch"]["is_synthetic"] is False
        assert imp_res.json()["batch"]["sample_count"] == 2

        # Reject malformed CSV missing user_query
        bad_imp = client.post(
            "/api/v1/desktop/datasets/import",
            headers=headers,
            json={
                "project_id": "proj-default-poc",
                "name": "错误样本",
                "format": "csv",
                "content": "case_id,notes\nC1,missing_query\n",
            },
        )
        assert bad_imp.status_code == 422

        # Configure two real LIVE HTTP providers (OpenAI-Compatible + Gemini REST) with secret keys
        alpha_secret = "sk-live-alpha-secret-1234567890"
        beta_secret = "AIzaSyLiveBetaSecretKey9876543210"

        p1 = client.post(
            "/api/v1/desktop/providers",
            headers=headers,
            json={
                "provider_id": "prov-live-alpha",
                "display_name": "候选 Alpha (OpenAI 兼容)",
                "protocol": "openai_compatible",
                "endpoint_url": f"http://127.0.0.1:{port}/v1/chat/completions",
                "model_name": "deepseek-chat",
                "input_price_per_1k": 0.002,
                "output_price_per_1k": 0.008,
                "currency": "CNY",
                "price_source_note": "本地联调测试目录单价",
                "api_key": alpha_secret,
            },
        )
        assert p1.status_code == 200
        assert p1.json()["provider"]["has_api_key"] is True
        assert alpha_secret not in json.dumps(p1.json())

        p2 = client.post(
            "/api/v1/desktop/providers",
            headers=headers,
            json={
                "provider_id": "prov-live-beta",
                "display_name": "候选 Beta (Gemini REST)",
                "protocol": "gemini_rest",
                "endpoint_url": f"http://127.0.0.1:{port}/v1beta",
                "model_name": "gemini-2.5-flash",
                "input_price_per_1k": 0.001,
                "output_price_per_1k": 0.004,
                "currency": "CNY",
                "price_source_note": "本地联调测试目录单价",
                "api_key": beta_secret,
            },
        )
        assert p2.status_code == 200

        # Connectivity ping
        ping_res = client.post("/api/v1/desktop/providers/prov-live-alpha/ping", headers=headers)
        assert ping_res.status_code == 200 and ping_res.json()["ok"] is True

        # Execute LIVE comparison run
        live_run_res = client.post(
            "/api/v1/desktop/runs",
            headers=headers,
            json={
                "project_id": "proj-default-poc",
                "batch_id": batch_id,
                "provider_ids": ["prov-live-alpha", "prov-live-beta"],
                "temperature": 0.1,
                "max_tokens": 256,
                "synchronous": True,
            },
        )
        assert live_run_res.status_code == 202
        live_run = live_run_res.json()["run"]
        assert live_run["status"] == "COMPLETED"
        assert live_run["execution_mode"] == "LIVE"
        assert live_run["summary"]["is_synthetic_demo"] is False
        assert live_run["summary"]["recommended_candidate_id"] == "prov-live-alpha"

        # Human review annotation on one invocation
        first_call_id = live_run["invocations"][0]["call_id"]
        rev_res = client.post(
            f"/api/v1/desktop/invocations/{first_call_id}/review",
            headers=headers,
            json={"status": "APPROVED", "note": "人工抽检确认引用条款与拒答边界准确"},
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["invocation"]["human_review_status"] == "APPROVED"

        # Export HTML & CSV reports and verify zero API key leakage
        exp_res = client.post(f"/api/v1/desktop/runs/{live_run['run_id']}/export", headers=headers)
        assert exp_res.status_code == 200
        html_path = Path(exp_res.json()["html_path"])
        csv_path = Path(exp_res.json()["csv_path"])
        assert html_path.is_file() and csv_path.is_file()

        html_text = html_path.read_text(encoding="utf-8")
        csv_out = csv_path.read_text(encoding="utf-8")
        assert "LIVE 真实模型对比实验报告" in html_text
        assert "chatcmpl-alpha-live-001" in html_text
        assert "人工抽检确认引用条款与拒答边界准确" in html_text

        # Security check: secrets MUST NOT exist in SQLite DB, HTML report, CSV report, or providers API
        sqlite_bytes = (isolated_desktop_env / "data" / "poc_desktop.sqlite3").read_bytes()
        for secret in (alpha_secret, beta_secret):
            assert secret not in html_text
            assert secret not in csv_out
            assert secret.encode("utf-8") not in sqlite_bytes

        # Honest non-recommendation check: tighten cost threshold so NO candidate qualifies
        strict_proj = client.post(
            "/api/v1/desktop/projects",
            headers=headers,
            json={
                "name": "超严苛成本门槛测试项目",
                "business_goal": "验证不达标时绝不强行推荐",
                "constraints": ["单次成本极低"],
                "min_quality_score": 0.90,
                "max_latency_ms": 5000.0,
                "max_cost_per_call": 0.00001,
                "cost_currency": "CNY",
                "budget_limit": 5.0,
            },
        ).json()["project"]

        reject_run = client.post(
            "/api/v1/desktop/runs",
            headers=headers,
            json={
                "project_id": strict_proj["project_id"],
                "batch_id": batch_id,
                "provider_ids": ["prov-live-alpha", "prov-live-beta"],
                "synchronous": True,
            },
        ).json()["run"]
        assert reject_run["summary"]["recommended_candidate_id"] is None
        assert reject_run["summary"]["eligible_candidates"] == []
        reject_html = client.get(f"/api/v1/desktop/runs/{reject_run['run_id']}/report.html", headers=headers).text
        assert "当前无可推荐候选" in reject_html
    finally:
        server.shutdown()
        server.server_close()
