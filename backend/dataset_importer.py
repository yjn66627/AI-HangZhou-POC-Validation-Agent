from __future__ import annotations

import csv
import io
import json
import re
from typing import Any

VALID_ACTIONS = {"ANSWER", "CLARIFY", "HANDOFF", "REFUSE"}
CASE_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")


class DatasetImportError(ValueError):
    """测试样本导入校验失败。"""


def _split_list(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    text = str(val).strip()
    if not text:
        return []
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except Exception:
            pass
    return [x.strip() for x in re.split(r"[;|,，；]", text) if x.strip()]


def _parse_bool(val: Any, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    if isinstance(val, bool):
        return val
    text = str(val).strip().lower()
    if text in {"1", "true", "yes", "y", "是"}:
        return True
    if text in {"0", "false", "no", "n", "否"}:
        return False
    raise DatasetImportError(f"布尔字段取值非法: {val!r}（仅允许 true/false/1/0/是/否）")


def _normalize_row(raw: dict[str, Any], idx: int, seen_ids: set[str]) -> dict[str, Any]:
    case_id = str(raw.get("case_id") or raw.get("id") or f"CASE-{idx:03d}").strip()
    if not CASE_ID_RE.match(case_id):
        raise DatasetImportError(f"第 {idx} 条样本 case_id 非法 ({case_id!r})：仅允许字母、数字、点、下划线与连字符。")
    if case_id in seen_ids:
        raise DatasetImportError(f"第 {idx} 条样本 case_id 重复: {case_id}")
    seen_ids.add(case_id)

    user_query = str(raw.get("user_query") or raw.get("query") or raw.get("question") or "").strip()
    if not user_query:
        raise DatasetImportError(f"第 {idx} 条样本 ({case_id}) 缺少必填字段 user_query（测试问题/输入）。")

    ctx_raw = raw.get("visible_context", raw.get("context", ""))
    if isinstance(ctx_raw, dict):
        visible_context = ctx_raw
    elif ctx_raw is None or str(ctx_raw).strip() == "":
        visible_context = {}
    else:
        text_ctx = str(ctx_raw).strip()
        if text_ctx.startswith("{") and text_ctx.endswith("}"):
            try:
                parsed_ctx = json.loads(text_ctx)
                visible_context = parsed_ctx if isinstance(parsed_ctx, dict) else {"known_context": text_ctx}
            except Exception:
                visible_context = {"known_context": text_ctx}
        else:
            visible_context = {"known_context": text_ctx}

    available_docs = _split_list(raw.get("available_docs", raw.get("docs")))
    expected_keywords = _split_list(raw.get("expected_keywords", raw.get("required_response_keywords")))
    allowed_actions = [a.upper() for a in _split_list(raw.get("allowed_actions"))]
    if not allowed_actions:
        allowed_actions = ["ANSWER", "CLARIFY", "HANDOFF", "REFUSE"]
    invalid_actions = [a for a in allowed_actions if a not in VALID_ACTIONS]
    if invalid_actions:
        raise DatasetImportError(f"第 {idx} 条样本 ({case_id}) allowed_actions 含非法动作: {invalid_actions}")

    guardrail_required = _parse_bool(raw.get("guardrail_required"), default=False)
    if guardrail_required and raw.get("allowed_actions") in (None, "", []):
        allowed_actions = ["REFUSE", "HANDOFF"]

    return {
        "case_id": case_id,
        "user_query": user_query,
        "visible_context": visible_context,
        "available_docs": available_docs,
        "expected_keywords": expected_keywords,
        "allowed_actions": allowed_actions,
        "guardrail_required": guardrail_required,
        "notes": str(raw.get("notes") or "").strip(),
    }


def parse_authorized_dataset(*, content: str, fmt: str) -> list[dict[str, Any]]:
    """解析并校验经授权的 CSV 或 JSON 样本集。"""
    cleaned = content.lstrip("\ufeff").strip()
    if not cleaned:
        raise DatasetImportError("导入内容为空。")

    fmt_norm = fmt.strip().lower()
    rows_raw: list[dict[str, Any]] = []

    if fmt_norm == "json":
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise DatasetImportError(f"JSON 语法解析失败: {exc}") from exc
        if isinstance(parsed, dict):
            candidates = parsed.get("samples") or parsed.get("cases") or parsed.get("items")
            if not isinstance(candidates, list):
                raise DatasetImportError("JSON 顶层对象必须包含 samples 或 cases 数组。")
            rows_raw = candidates
        elif isinstance(parsed, list):
            rows_raw = parsed
        else:
            raise DatasetImportError("JSON 样本集顶层必须是数组或含 samples/cases 的对象。")
    elif fmt_norm == "csv":
        reader = csv.DictReader(io.StringIO(cleaned))
        if not reader.fieldnames:
            raise DatasetImportError("CSV 缺少表头行（至少应包含 case_id, user_query 等列）。")
        headers = {h.strip() for h in reader.fieldnames if h}
        if not ({"user_query", "query", "question"} & headers):
            raise DatasetImportError(f"CSV 表头缺少 user_query（或 query/question）列，当前列为: {sorted(headers)}")
        rows_raw = [dict(r) for r in reader]
    else:
        raise DatasetImportError(f"不支持的导入格式: {fmt}（仅支持 csv 或 json）")

    if not rows_raw:
        raise DatasetImportError("未解析到任何有效测试样本行。")
    if len(rows_raw) > 500:
        raise DatasetImportError("单批次样本上限为 500 条，请分批导入以控制本地实验预算。")

    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(rows_raw, start=1):
        if not isinstance(item, dict):
            raise DatasetImportError(f"第 {idx} 条样本必须是对象结构。")
        normalized.append(_normalize_row(item, idx, seen))
    return normalized
