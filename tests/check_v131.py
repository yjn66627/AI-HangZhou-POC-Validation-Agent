"""Run with python -m tests.check_v131 or as a script. No inference requests."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch, Mock
import httpx
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import desktop_routes as routes
from backend.local_db import LocalDatabase
from backend.model_discovery import discover_ai_provider
from backend.provider_adapters import ExperimentCoordinator


def check(db):
    def resolve(q):
        return discover_ai_provider(q, db, force_refresh=True)

    for q in ("OpenAI", "通义千问"):
        ref = resolve(q)
        assert ref["source_label"] == "内置参考目录" and not ref["verified_at"]
        assert not any(m["price_verified"] for m in ref["models"])
    unknown = resolve("ZyxProbe9837")
    assert not any(unknown[k] for k in ("supported_params","protocol","models","base_url","auth_scheme"))
    assert set(unknown["field_status"].values()) == {"PENDING_CONFIRMATION"}
    print("PASS reference directory + unknown fields pending")
    result = resolve("OpenRouter")
    assert result["source_label"] == "本次联网核实", result["network_result"]
    assert result["logo_url"] and result["base_url"] and result["docs_url"]
    assert all(m["display_name"] and m["model_name"] and m["input_price_per_1k"] is None for m in result["models"])
    print(result["verified_at"], result["sources"], result["network_result"])
    print("PASS live", result["display_name"], result["models"][0]["display_name"], result["models"][0]["model_name"])
    with patch.object(httpx.Client, "get", side_effect=httpx.ConnectError("offline")):
        old = resolve("OpenRouter")
        assert old["matched_source"] == "LOCAL_CACHE" and old["verified_at"] == result["verified_at"]
        assert old["models"] == result["models"] and "失败" in old["network_result"]
        assert resolve("OpenRouter missing")["source_label"] == "待确认"
        print("PASS injected offline, warm + cold cache", old["source_label"], old["network_result"])

    providers = db.list_providers()
    syn = [p["provider_id"] for p in providers if p["is_synthetic"]]
    live = [p["provider_id"] for p in providers if p["brand_id"] == "brand-deepseek"][:2]
    batch = db.list_batches()[0]
    def run(ids,mode):
        req = routes.DesktopRunSubmitRequest(project_id=batch["project_id"], batch_id=batch["batch_id"],
                                              provider_ids=ids, mode=mode, synchronous=True)
        return routes.start_comparison_run(req)
    coord = ExperimentCoordinator(db)
    with patch.object(routes, "get_desktop_state", return_value=(db,coord)), patch("backend.provider_adapters.invoke_live_provider") as external:
        for ids,mode in [([syn[0],live[0]],"DEMO"),([live[0],syn[0]],"LIVE"),(live,"LIVE"),(syn,"LIVE")]:
            try:
                run(ids,mode)
                raise AssertionError("unexpected acceptance")
            except HTTPException as exc:
                assert exc.status_code == 422
                print("PASS", mode, exc.status_code, exc.detail)
        assert not db.list_experiment_runs()
        demo = run(syn,"DEMO")["run"]
        assert demo["status"] == "COMPLETED" and demo["completed_calls"] == 8
        print("PASS DEMO 8/8")
        with patch.object(db,"get_batch",return_value=dict(db.get_batch(batch["batch_id"]),is_synthetic=False)), patch.object(db,"get_provider",side_effect=lambda pid: dict(next(p for p in providers if p["provider_id"]==pid),has_api_key=True)), patch.object(coord,"execute_comparison_run",return_value={}) as queue:
            run(live,"LIVE")
            assert queue.call_args.kwargs["provider_ids"] == live
            print("PASS same brand dual versions accepted (mock dispatch)", live)
        external.assert_not_called()
        print("PASS external inference calls = 0")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        check(LocalDatabase(Path(root)))
