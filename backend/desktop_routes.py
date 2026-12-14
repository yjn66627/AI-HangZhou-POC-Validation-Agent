from __future__ import annotations

import mimetypes
import os
import re
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import Lock
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from experiment.evaluation_contract import compile_live_acceptance

from .dataset_importer import DatasetImportError, parse_authorized_dataset
from .local_db import LocalDatabase
from .model_discovery import discover_ai_provider
from .provider_adapters import (
    ExperimentCoordinator,
    fetch_remote_models_list,
    invoke_live_provider,
    is_local_loopback_url,
)
from .report_exporter import build_csv_report, build_html_report, export_run_reports_to_disk
from .vendor_catalog import OFFICIAL_METADATA_SOURCES


router = APIRouter(prefix="/api/v1/desktop", tags=["desktop"])
_DESKTOP_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="poc-desktop-worker")
_BUNDLED_LOGOS_DIR = Path(__file__).resolve().parent / "assets" / "vendor_logos"


_init_lock = Lock()


@lru_cache(maxsize=4)
def _db_for_path(path_key: str) -> tuple[LocalDatabase, ExperimentCoordinator]:
    db = LocalDatabase(None if not path_key else os.fspath(path_key))  # type: ignore[arg-type]
    return db, ExperimentCoordinator(db)


def get_desktop_state() -> tuple[LocalDatabase, ExperimentCoordinator]:
    key = os.getenv("POC_APP_DATA_DIR", "").strip()
    # Parallel startup requests can race on the first cache miss.
    with _init_lock:
        return _db_for_path(key)


def reset_desktop_state_cache() -> None:
    _db_for_path.cache_clear()


ProtocolLiteral = Literal[
    "openai_compatible",
    "volcengine_ark",
    "gemini_rest",
    "anthropic_rest",
    "synthetic_fixture",
]


class ProjectUpsertRequest(BaseModel):
    project_id: str | None = None
    name: str = Field(min_length=1, max_length=120)
    business_goal: str = Field(min_length=1, max_length=2000)
    constraints: list[str] = Field(default_factory=list)
    min_quality_score: float = Field(default=0.75, ge=0.0, le=1.0)
    max_latency_ms: float | None = Field(default=15000.0, gt=0)
    max_cost_per_call: float | None = Field(default=0.05, ge=0.0)
    cost_currency: str = Field(default="CNY", min_length=1, max_length=12)
    evidence_required: bool = True
    guardrail_required: bool = False
    should_escalate: bool = False
    minimum_pass_rate: float = Field(default=0.75, ge=0.0, le=1.0)
    maximum_failure_rate: float = Field(default=0.25, ge=0.0, le=1.0)
    maximum_timeout_rate: float = Field(default=0.20, ge=0.0, le=1.0)
    minimum_evidence_sufficiency_rate: float = Field(default=0.75, ge=0.0, le=1.0)
    allow_human_review: bool = False
    budget_limit: float = Field(default=5.0, ge=0.0)


class DatasetImportRequest(BaseModel):
    project_id: str = Field(min_length=1)
    name: str = Field(min_length=1, max_length=120)
    source_filename: str = Field(default="imported_samples.json", max_length=200)
    format: Literal["csv", "json"]
    content: str = Field(min_length=1)
    authorization_note: str = Field(default="用户确认已取得本批次测试样本的本地评测授权", max_length=500)


class ProviderUpsertRequest(BaseModel):
    provider_id: str | None = None
    brand_id: str | None = None
    brand_name: str | None = None
    brand_category: Literal["default", "other", "synthetic"] | None = None
    logo_url: str | None = None
    docs_url: str | None = None
    context_window: str | None = None
    extra_config: dict[str, Any] | None = None
    display_name: str = Field(min_length=1, max_length=140)
    protocol: ProtocolLiteral
    endpoint_url: str = Field(min_length=1, max_length=500)
    model_name: str = Field(min_length=1, max_length=140)
    input_price_per_1k: float = Field(default=0.0, ge=0.0)
    output_price_per_1k: float = Field(default=0.0, ge=0.0)
    currency: str = Field(default="CNY", min_length=1, max_length=12)
    price_source_note: str = Field(default="", max_length=400)
    timeout_seconds: float = Field(default=30.0, ge=1.0, le=300.0)
    max_tokens: int = Field(default=512, ge=16, le=32768)
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    api_key: str | None = None
    clear_api_key: bool = False
    apply_key_to_brand: bool = False
    synthetic_profile: str | None = None
    enabled: bool = True


class BrandModelItemRequest(BaseModel):
    provider_id: str | None = None
    model_name: str = Field(min_length=1, max_length=140)
    display_name: str | None = None
    context_window: str = ""
    input_price_per_1k: float = Field(default=0.0, ge=0.0)
    output_price_per_1k: float = Field(default=0.0, ge=0.0)
    currency: str = "CNY"
    price_source_note: str = ""
    enabled: bool = True
    extra_config: dict[str, Any] | None = None


class BrandUpsertRequest(BaseModel):
    brand_id: str | None = None
    display_name: str = Field(min_length=1, max_length=100)
    vendor_name: str = Field(default="", max_length=160)
    category: Literal["default", "other", "synthetic"] = "other"
    logo_url: str = ""
    protocol: ProtocolLiteral
    base_url: str = Field(default="", max_length=500)
    chat_endpoint: str = Field(default="", max_length=500)
    models_endpoint: str = Field(default="", max_length=500)
    auth_scheme: str = Field(default="Authorization: Bearer <API_KEY>", max_length=180)
    docs_url: str = Field(default="", max_length=500)
    pricing_url: str = Field(default="", max_length=500)
    supported_params: list[str] | None = None
    extra_config: dict[str, Any] = Field(default_factory=dict)
    api_key: str | None = None
    clear_api_key: bool = False
    sync_endpoint_to_models: bool = True
    models: list[BrandModelItemRequest] | None = None


class BrandKeyUpdateRequest(BaseModel):
    api_key: str | None = None
    clear_api_key: bool = False


class DiscoveryQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=400)
    force_refresh: bool = False


class DesktopRunSubmitRequest(BaseModel):
    mode: Literal["LIVE", "DEMO"] | None = None
    project_id: str = Field(min_length=1)
    batch_id: str = Field(min_length=1)
    provider_ids: list[str] = Field(min_length=2, max_length=12)
    title: str | None = None
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(default=512, ge=32, le=8192)
    synchronous: bool = False


class HumanReviewUpdateRequest(BaseModel):
    status: Literal["APPROVED", "REJECTED", "PENDING", "NOT_REQUIRED"]
    note: str = Field(default="", max_length=500)


@router.get("/info")
def desktop_info() -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {
        "product_name": "AI POC验证与技术决策智能体（Windows 本地桌面版）",
        "version": "2.0.0",
        "r6_baseline_commit": "b29844785e6b3e79bebf730bbf142c9947638a8f",
        "app_data_dir": str(db.app_data_dir),
        "sqlite_path": str(db.db_path),
        "reports_dir": str(db.reports_dir),
        "vault_backend": db.vault.backend_kind,
        "official_metadata_sources": OFFICIAL_METADATA_SOURCES,
        "license_notice": "PUBLIC_SHOWCASE_NO_GENERAL_LICENSE（未授予覆盖全项目的统一开源许可证）",
        "contributors": [
            {"name": "小杨", "role": "项目负责人 / 后端核心链路与桌面端全栈集成"},
            {"name": "小刘", "role": "原比赛版前端开发与界面展示基础"},
            {"name": "小林", "role": "产品材料、文档与项目对接"},
        ],
    }


@router.get("/catalog/logo/{filename}")
def get_cached_vendor_logo(filename: str) -> FileResponse:
    if not re.match(r"^[a-zA-Z0-9._-]{3,96}$", filename):
        raise HTTPException(status_code=400, detail="invalid_logo_filename")
    db, _ = get_desktop_state()
    candidates = [
        db.vendor_logos_cache_dir / filename,
        _BUNDLED_LOGOS_DIR / filename,
    ]
    for p in candidates:
        if p.is_file():
            media_type, _ = mimetypes.guess_type(str(p))
            return FileResponse(p, media_type=media_type or "image/png")
    raise HTTPException(status_code=404, detail="logo_not_found")


@router.get("/brands")
def list_ai_brands() -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {"brands": db.list_brands(include_models=True)}


@router.post("/brands")
def save_ai_brand(req: BrandUpsertRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    payload = req.model_dump()
    if not payload.get("base_url") and not payload.get("chat_endpoint"):
        raise HTTPException(status_code=422, detail="请确认或填写有效的官方 API Base URL / Chat Endpoint 后再保存。")
    for model in req.models or []:
        if not {"input_price_per_1k", "output_price_per_1k", "currency"} <= model.model_fields_set or not model.currency.strip():
            raise HTTPException(422, "请确认模型单价及币种。")
    saved = db.upsert_brand_with_models(payload)
    return {"brand": saved}


@router.post("/brands/{brand_id}/key")
def update_brand_key(brand_id: str, req: BrandKeyUpdateRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    brand = db.get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="brand_not_found")
    if brand["category"] == "synthetic":
        raise HTTPException(status_code=400, detail="离线合成演示基线无需配置 API Key。")
    db.set_brand_api_key(brand_id, req.api_key, clear=req.clear_api_key)
    return {"brand": db.get_brand(brand_id)}


@router.post("/brands/{brand_id}/refresh-models")
def refresh_brand_models(brand_id: str) -> dict[str, Any]:
    db, _ = get_desktop_state()
    brand = db.get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="brand_not_found")
    if brand["category"] == "synthetic":
        raise HTTPException(status_code=400, detail="离线合成演示基线不支持远程模型刷新。")
    key = db.resolve_brand_api_key(brand_id) or ""
    if not key:
        # Also check if any individual model under this brand has a saved key
        for m in brand["models"]:
            mk = db.resolve_provider_api_key(m["provider_id"], brand_id)
            if mk:
                key = mk
                break
    res = fetch_remote_models_list(brand=brand, api_key=key)
    if not res.get("ok"):
        return {
            "ok": False,
            "error": db.vault.redact(str(res.get("error") or "远程获取模型列表失败")),
            "brand": brand,
        }
    merged = db.merge_remote_models_into_brand(brand_id, res.get("models") or [])
    return {
        "ok": True,
        "added_count": merged["added_count"],
        "total_remote": merged["total_remote"],
        "brand": merged["brand"],
    }


@router.post("/discovery/resolve")
def resolve_dynamic_ai_discovery(req: DiscoveryQueryRequest) -> dict[str, Any]:
    """零密钥泄露的动态 AI 品牌/模型/API 地址自动识别接口。"""
    db, _ = get_desktop_state()
    try:
        discovered = discover_ai_provider(req.query, db, force_refresh=req.force_refresh)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"discovery": discovered}


@router.get("/projects")
def list_projects() -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {"projects": db.list_projects()}


@router.post("/projects")
def save_project(req: ProjectUpsertRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    acceptance_contract = {
        "evidence_required": req.evidence_required,
        "should_escalate": req.should_escalate,
        "guardrail_required": req.guardrail_required,
        "root_cause_must_be_evidenced": False,
        "decision_criteria": {
            "source": "USER_CONFIRMED",
            "quality": {"status": "REQUIRED", "min_score": req.min_quality_score},
            "cost": (
                {"status": "REQUIRED", "max_value": req.max_cost_per_call, "currency": req.cost_currency}
                if req.max_cost_per_call is not None
                else {"status": "NOT_APPLICABLE", "max_value": None, "currency": None}
            ),
            "latency": (
                {"status": "REQUIRED", "max_ms": req.max_latency_ms}
                if req.max_latency_ms is not None
                else {"status": "NOT_APPLICABLE", "max_ms": None}
            ),
        },
    }
    try:
        compile_live_acceptance("VALIDATE-CHECK", acceptance_contract)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"验收阈值配置不合法: {exc}") from exc

    comparison_rules = {
        "minimum_pass_rate": req.minimum_pass_rate,
        "maximum_failure_rate": req.maximum_failure_rate,
        "maximum_timeout_rate": req.maximum_timeout_rate,
        "minimum_evidence_sufficiency_rate": req.minimum_evidence_sufficiency_rate,
        "allow_human_review": req.allow_human_review,
        "base_currency": req.cost_currency,
        "fx_rates": {"USD": 7.25, "CNY": 1.0, req.cost_currency: 1.0},
    }
    saved = db.upsert_project(
        {
            "project_id": req.project_id,
            "name": req.name,
            "business_goal": req.business_goal,
            "constraints": [c.strip() for c in req.constraints if c.strip()],
            "acceptance_contract": acceptance_contract,
            "comparison_rules": comparison_rules,
            "budget_limit": req.budget_limit,
            "budget_currency": req.cost_currency,
        }
    )
    return {"project": saved}


@router.get("/datasets")
def list_datasets(project_id: str | None = None) -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {"batches": db.list_batches(project_id)}


@router.get("/datasets/{batch_id}")
def get_dataset_detail(batch_id: str) -> dict[str, Any]:
    db, _ = get_desktop_state()
    batch = db.get_batch(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="dataset_batch_not_found")
    return {"batch": batch}


@router.post("/datasets/import")
def import_dataset(req: DatasetImportRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    if not db.get_project(req.project_id):
        raise HTTPException(status_code=404, detail="project_not_found")
    try:
        samples = parse_authorized_dataset(content=req.content, fmt=req.format)
    except DatasetImportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    saved = db.save_imported_batch(
        project_id=req.project_id,
        name=req.name,
        source_filename=req.source_filename,
        fmt=req.format,
        samples=samples,
        authorization_note=req.authorization_note,
        is_synthetic=False,
    )
    return {"batch": saved}


@router.get("/providers")
def list_providers() -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {"providers": db.list_providers()}


@router.post("/providers")
def save_provider(req: ProviderUpsertRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    saved = db.upsert_provider(req.model_dump())
    return {"provider": saved}


@router.post("/providers/{provider_id}/ping")
def ping_provider(provider_id: str) -> dict[str, Any]:
    db, _ = get_desktop_state()
    prov = db.get_provider(provider_id)
    if not prov:
        raise HTTPException(status_code=404, detail="provider_not_found")
    if prov["is_synthetic"]:
        db.record_provider_ping(provider_id, ok=True, latency_ms=1.0, message="离线合成就绪")
        return {
            "ok": True,
            "mode": "SYNTHETIC_DEMO",
            "latency_ms": 1.0,
            "model_version": prov["model_name"],
            "message": "离线合成演示候选无需外部网络，可直接用于 DEMO 对照流程。",
        }
    key = db.resolve_provider_api_key(provider_id, prov.get("brand_id") or "") or ""
    if not key and not is_local_loopback_url(prov["endpoint_url"]):
        raise HTTPException(status_code=400, detail="该品牌/模型尚未在本机保险箱保存 API Key。")
    res = invoke_live_provider(
        provider=prov,
        api_key=key,
        system_prompt="Reply strictly with JSON: {\"ok\": true}",
        user_prompt="ping",
        temperature=0.0,
        max_tokens=32,
        timeout_seconds=min(float(prov["timeout_seconds"]), 15.0),
    )
    if not res.get("ok"):
        redacted_err = db.vault.redact(res.get("error_message") or "连通性探测失败")
        db.record_provider_ping(
            provider_id,
            ok=False,
            latency_ms=res.get("latency_ms"),
            message=redacted_err,
        )
        return {
            "ok": False,
            "mode": "LIVE",
            "latency_ms": res.get("latency_ms"),
            "error": redacted_err,
        }
    msg = f"连通正常 ({res.get('model_version') or prov['model_name']})"
    db.record_provider_ping(provider_id, ok=True, latency_ms=res.get("latency_ms"), message=msg)
    return {
        "ok": True,
        "mode": "LIVE",
        "latency_ms": res.get("latency_ms"),
        "model_version": res.get("model_version"),
        "remote_request_id": res.get("remote_request_id"),
        "message": "LIVE 接口连通正常。",
    }


@router.get("/runs")
def list_runs(project_id: str | None = None) -> dict[str, Any]:
    db, _ = get_desktop_state()
    return {"runs": db.list_experiment_runs(project_id)}


@router.post("/runs", status_code=202)
def start_comparison_run(req: DesktopRunSubmitRequest) -> dict[str, Any]:
    db, coord = get_desktop_state()
    project = db.get_project(req.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="project_not_found")
    batch = db.get_batch(req.batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="dataset_batch_not_found")

    unique_pids = list(dict.fromkeys(req.provider_ids))
    if len(unique_pids) < 2:
        raise HTTPException(status_code=422, detail="对比实验必须至少选择两个不同的候选模型（支持跨品牌或同一品牌不同模型对照）。")

    providers = []
    for pid in unique_pids:
        p = db.get_provider(pid)
        if not p:
            raise HTTPException(status_code=404, detail=f"provider_not_found:{pid}")
        providers.append(p)

    syn_flags = [p["is_synthetic"] for p in providers]
    if any(syn_flags) and not all(syn_flags):
        raise HTTPException(status_code=422, detail="禁止在同一场对比实验中混用离线合成 Fixture 与真实 LIVE 模型。")

    is_live = not any(syn_flags)
    expected = "LIVE" if is_live else "DEMO"
    if req.mode and req.mode != expected:
        raise HTTPException(422, "实验模式与候选类型不一致。")
    if bool(batch["is_synthetic"]) == is_live:
        raise HTTPException(422, "LIVE 仅允许授权样本，离线 DEMO 仅允许合成样本。")
    if is_live:
        missing_keys = [
            p["display_name"]
            for p in providers
            if not p["has_api_key"] and not is_local_loopback_url(p["endpoint_url"])
        ]
        if missing_keys:
            raise HTTPException(
                status_code=422,
                detail=f"以下 LIVE 候选尚未配置本机 API Key：{', '.join(missing_keys)}。请先在候选配置页保存品牌或模型密钥，或改选 [DEMO/SYNTHETIC] 候选体验离线演示。",
            )

    exec_mode = "LIVE" if is_live else "SYNTHETIC_DEMO"
    run_id = f"drun-{uuid4().hex[:10]}"
    title = (req.title or "").strip() or f"{'[LIVE]' if exec_mode == 'LIVE' else '[DEMO]'} {project['name'][:28]} ({len(batch['samples'])}样本×{len(providers)}候选)"
    frozen_config = {
        "project_id": req.project_id,
        "batch_id": req.batch_id,
        "provider_ids": unique_pids,
        "providers_snapshot": providers,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
        "acceptance_contract": project["acceptance_contract"],
        "comparison_rules": project["comparison_rules"],
    }
    db.create_experiment_run(
        run_id=run_id,
        project_id=req.project_id,
        batch_id=req.batch_id,
        title=title,
        execution_mode=exec_mode,
        frozen_config=frozen_config,
        total_calls=len(batch["samples"]) * len(providers),
        cost_currency=project["budget_currency"],
    )

    if req.synchronous:
        finished = coord.execute_comparison_run(
            run_id=run_id,
            project_id=req.project_id,
            batch_id=req.batch_id,
            provider_ids=unique_pids,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
        return {"run": finished}

    _DESKTOP_POOL.submit(
        coord.execute_comparison_run,
        run_id=run_id,
        project_id=req.project_id,
        batch_id=req.batch_id,
        provider_ids=unique_pids,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
    )
    return {"run": db.get_experiment_run(run_id, include_logs=False)}


@router.get("/runs/{run_id}")
def get_run_detail(run_id: str) -> dict[str, Any]:
    db, _ = get_desktop_state()
    run = db.get_experiment_run(run_id, include_logs=True)
    if not run:
        raise HTTPException(status_code=404, detail="run_not_found")
    return {"run": run}


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: str) -> dict[str, Any]:
    db, coord = get_desktop_state()
    signaled = coord.request_cancel(run_id)
    run = db.get_experiment_run(run_id, include_logs=False)
    if not run:
        raise HTTPException(status_code=404, detail="run_not_found")
    return {"cancelled_signal_sent": signaled, "run": run}


@router.post("/invocations/{call_id}/review")
def review_invocation(call_id: str, req: HumanReviewUpdateRequest) -> dict[str, Any]:
    db, _ = get_desktop_state()
    updated = db.update_human_review(call_id, req.status, req.note)
    if not updated:
        raise HTTPException(status_code=404, detail="invocation_not_found")
    return {"invocation": updated}


@router.post("/runs/{run_id}/export")
def export_run_report(run_id: str) -> dict[str, Any]:
    db, _ = get_desktop_state()
    try:
        exported = export_run_reports_to_disk(db, run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return exported


@router.get("/runs/{run_id}/report.html", response_class=HTMLResponse)
def download_html_report(run_id: str) -> HTMLResponse:
    db, _ = get_desktop_state()
    run = db.get_experiment_run(run_id, include_logs=True)
    if not run:
        raise HTTPException(status_code=404, detail="run_not_found")
    project = db.get_project(run["project_id"])
    batch = db.get_batch(run["batch_id"])
    content = build_html_report(run, project, batch)
    return HTMLResponse(
        content=content,
        headers={"Content-Disposition": f'inline; filename="POC_Report_{run_id}.html"'},
    )


@router.get("/runs/{run_id}/report.csv", response_class=PlainTextResponse)
def download_csv_report(run_id: str) -> PlainTextResponse:
    db, _ = get_desktop_state()
    run = db.get_experiment_run(run_id, include_logs=True)
    if not run:
        raise HTTPException(status_code=404, detail="run_not_found")
    content = build_csv_report(run)
    return PlainTextResponse(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="POC_Invocations_{run_id}.csv"'},
    )


@router.post("/backup")
def create_sqlite_backup() -> dict[str, Any]:
    db, _ = get_desktop_state()
    dest = db.create_backup()
    return {"backup_path": str(dest)}
