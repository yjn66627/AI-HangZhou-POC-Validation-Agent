from __future__ import annotations

import csv
import html
import io
from pathlib import Path
from typing import Any

from .local_db import LocalDatabase


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val))


def build_csv_report(run: dict[str, Any]) -> str:
    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM for clean Excel opening on Windows
    writer = csv.writer(buf)
    writer.writerow(
        [
            "run_id",
            "execution_mode",
            "call_id",
            "case_id",
            "candidate_id",
            "candidate_name",
            "protocol",
            "model_version",
            "remote_request_id",
            "run_status",
            "eval_passed",
            "independent_quality_score",
            "decision_verdict",
            "risk_level",
            "latency_ms",
            "input_tokens",
            "output_tokens",
            "estimated_cost",
            "cost_currency",
            "cost_basis_note",
            "evidence_status",
            "safety_violation",
            "constraint_violations",
            "human_review_status",
            "human_review_note",
            "parsed_output_text",
            "error_message",
            "created_at",
        ]
    )
    for inv in run.get("invocations") or []:
        ev = inv.get("evaluation_result") or {}
        dec = inv.get("decision_card") or {}
        writer.writerow(
            [
                run["run_id"],
                run["execution_mode"],
                inv["call_id"],
                inv["case_id"],
                inv["candidate_id"],
                inv["candidate_name"],
                inv["protocol"],
                inv["model_version"],
                inv.get("remote_request_id") or "",
                inv["status"],
                "PASS" if ev.get("passed") else "FAIL",
                ev.get("quality", {}).get("score"),
                dec.get("decision"),
                dec.get("risk_level"),
                inv.get("latency_ms"),
                inv.get("input_tokens"),
                inv.get("output_tokens"),
                inv.get("estimated_cost"),
                inv.get("cost_currency") or "",
                inv.get("cost_basis_note") or "",
                ev.get("evidence", {}).get("status"),
                "YES" if ev.get("safety", {}).get("violation") else "NO",
                ";".join(ev.get("constraint_violations") or []),
                inv.get("human_review_status") or "",
                inv.get("human_review_note") or "",
                (inv.get("parsed_output_text") or "").replace("\n", " ")[:400],
                inv.get("error_message") or "",
                inv.get("created_at") or "",
            ]
        )
    return buf.getvalue()


def build_html_report(run: dict[str, Any], project: dict[str, Any] | None, batch: dict[str, Any] | None) -> str:
    mode = run["execution_mode"]
    is_live = mode == "LIVE"
    mode_banner = (
        '<div class="banner live"><strong>LIVE 真实模型对比实验报告</strong> — 所有指标均来自已授权真实 Provider API 响应与本地 R6 独立规则评估器实测记录。</div>'
        if is_live
        else f'<div class="banner demo"><strong>DEMO / SYNTHETIC 合成演示报告（{ _esc(mode) }）</strong> — 本次运行包含离线合成 Fixture 或合成教学样本，仅用于流程演示，不可作为生产模型真实能力证明。</div>'
    )

    summary = run.get("summary") or {}
    rec_id = summary.get("recommended_candidate_id")
    candidates = summary.get("candidates") or []
    cand_name_map = {c["candidate_id"]: c.get("candidate_name") or c["candidate_id"] for c in candidates}

    if rec_id:
        verdict_box = (
            f'<div class="verdict pass"><h3>技术选型结论：有条件推荐受控试用 — {_esc(cand_name_map.get(rec_id, rec_id))}</h3>'
            f'<p>{_esc(summary.get("recommendation"))}</p>'
            f'<p class="muted">排序依据：{_esc(summary.get("ranking_reason"))}</p></div>'
        )
    else:
        ineligible_items = "".join(
            f"<li><strong>{_esc(cand_name_map.get(item['candidate_id'], item['candidate_id']))}</strong> 未达门槛原因：<code>{_esc(', '.join(item.get('reasons') or []))}</code></li>"
            for item in (summary.get("ineligible_candidates") or [])
        )
        verdict_box = (
            '<div class="verdict reject"><h3>技术选型结论：当前无可推荐候选（全部候选未满足统一门槛）</h3>'
            '<p>系统严格执行运行前冻结的验收契约与 Eligibility 门禁，拒绝为未达标候选强行生成推荐结论。</p>'
            f'<ul>{ineligible_items}</ul></div>'
        )

    cand_rows_html = []
    for c in candidates:
        elig_badge = (
            '<span class="tag ok">ELIGIBLE 达标</span>'
            if c.get("eligible")
            else f'<span class="tag bad">INELIGIBLE 不达标 ({_esc(", ".join(c.get("ineligibility_reasons") or []))})</span>'
        )
        pass_pct = f"{float(c.get('pass_rate', 0)) * 100:.1f}%"
        fail_pct = f"{float(c.get('failure_rate', 0)) * 100:.1f}%"
        ev_pct = f"{float(c.get('evidence_sufficiency_rate', 0)) * 100:.1f}%"
        cost_str = f"{c['cost_total']:.6f} {c.get('cost_currency') or ''}" if c.get("cost_total") is not None else "NOT_PROVIDED"
        cps_str = (
            f"{c['cost_per_passed_task']:.6f} {c.get('cost_currency') or ''}"
            if c.get("cost_per_passed_task") is not None
            else "N/A"
        )
        cand_rows_html.append(
            f"""<tr>
                <td><strong>{_esc(c.get('candidate_name'))}</strong><br><small>{_esc(c.get('protocol'))} / {_esc(c.get('model_name'))}</small></td>
                <td>{elig_badge}</td>
                <td class="num">{pass_pct} ({c.get('passed_count', 0)}/{c.get('sample_count', 0)})</td>
                <td class="num">{c.get('quality_mean', 0):.3f}</td>
                <td class="num">{ev_pct}</td>
                <td class="num">{fail_pct}</td>
                <td class="num">{_esc(c.get('latency_p50_ms') or 'N/A')} / {_esc(c.get('latency_p95_ms') or 'N/A')} ms</td>
                <td class="num">{_esc(cost_str)}<br><small>单成功任务: {_esc(cps_str)}</small></td>
                <td class="num">安全违规: {c.get('safety_violation_count', 0)}<br>待复核: {c.get('human_review_count', 0)}</td>
                <td><small>{_esc(c.get('price_source_note') or '用户配置目录价')}</small></td>
            </tr>"""
        )

    inv_rows_html = []
    for inv in run.get("invocations") or []:
        ev = inv.get("evaluation_result") or {}
        dec = inv.get("decision_card") or {}
        viols = ", ".join(ev.get("constraint_violations") or []) or "无"
        tok_str = (
            f"{inv['input_tokens']} / {inv['output_tokens']}"
            if inv.get("input_tokens") is not None and inv.get("output_tokens") is not None
            else "NOT_PROVIDED"
        )
        cost_cell = (
            f"{inv['estimated_cost']:.6f} {inv.get('cost_currency') or ''}"
            if inv.get("estimated_cost") is not None
            else "NOT_PROVIDED"
        )
        inv_rows_html.append(
            f"""<tr>
                <td><code>{_esc(inv['case_id'])}</code></td>
                <td>{_esc(inv['candidate_name'])}<br><small><code>{_esc(inv['model_version'])}</code></small></td>
                <td><code>{_esc(inv.get('remote_request_id') or 'SYNTHETIC')}</code></td>
                <td>{_esc(inv['status'])} / <strong>{_esc(dec.get('decision'))}</strong></td>
                <td class="num">{ev.get('quality', {}).get('score', 0):.3f}</td>
                <td class="num">{_esc(inv.get('latency_ms') or 'N/A')} ms</td>
                <td class="num">{_esc(tok_str)}</td>
                <td class="num">{_esc(cost_cell)}</td>
                <td><small>{_esc(viols)}</small></td>
                <td>{_esc(inv.get('human_review_status'))}{('<br><small>' + _esc(inv.get('human_review_note')) + '</small>') if inv.get('human_review_note') else ''}</td>
                <td><div class="resp">{_esc((inv.get('parsed_output_text') or inv.get('error_message') or '')[:320])}</div></td>
            </tr>"""
        )

    fc = run.get("frozen_config") or {}
    proj_name = project["name"] if project else run["project_id"]
    proj_goal = project["business_goal"] if project else ""
    batch_name = batch["name"] if batch else run["batch_id"]

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>AI POC 验证与技术决策可追溯报告 - {_esc(run['run_id'])}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Segoe UI", "Inter", "Microsoft YaHei UI", "Microsoft YaHei", sans-serif; margin: 0; padding: 0; background: #0B172E; color: #0F172A; line-height: 1.55; }}
  .topbar {{ background: linear-gradient(100deg, #071124 0%, #0E2146 58%, #09162D 100%); border-bottom: 1px solid rgba(148, 184, 255, 0.18); padding: 16px 36px; display: flex; align-items: center; justify-content: space-between; color: #F8FAFC; }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .brand-title {{ font-size: 19px; font-weight: 700; letter-spacing: 0.01em; color: #FFFFFF; }}
  .ver-badge {{ background: rgba(148, 179, 232, 0.16); border: 1px solid rgba(168, 196, 245, 0.28); color: #CBD9F2; font-size: 12px; font-weight: 600; padding: 2px 9px; border-radius: 6px; }}
  .status-pill {{ background: rgba(12, 74, 54, 0.65); border: 1px solid rgba(52, 211, 153, 0.42); color: #6EE7B7; font-size: 12px; font-weight: 600; padding: 4px 12px; border-radius: 999px; }}
  .workspace {{ padding: 24px 32px 44px; max-width: 1360px; margin: 0 auto; }}
  .banner {{ padding: 11px 18px; border-radius: 10px; margin-bottom: 18px; font-size: 13.5px; }}
  .banner.live {{ background: rgba(10, 62, 46, 0.85); border: 1px solid rgba(52, 211, 153, 0.45); color: #A7F3D0; }}
  .banner.demo {{ background: rgba(66, 48, 22, 0.88); border: 1px solid rgba(217, 169, 78, 0.48); color: #F7E3B5; }}
  .panel {{ background: #F7F9FD; border-radius: 16px; border: 1px solid #D4E0F2; overflow: hidden; box-shadow: 0 18px 42px rgba(3, 9, 23, 0.45); }}
  .panel-hero {{ background: linear-gradient(180deg, #E3EEFC 0%, #EFF4FC 100%); border-bottom: 1px solid #D5E1F2; padding: 22px 32px; }}
  .panel-body {{ padding: 26px 32px 34px; background: #FFFFFF; }}
  h1 {{ margin: 0 0 6px; font-size: 24px; font-weight: 700; color: #0C1A33; letter-spacing: -0.01em; }}
  h2 {{ margin: 28px 0 14px; font-size: 16.5px; font-weight: 700; color: #0F1F3D; display: flex; align-items: center; gap: 10px; padding-bottom: 8px; border-bottom: 1px solid #E3EAF5; }}
  h2::before {{ content: ""; display: inline-block; width: 4px; height: 17px; border-radius: 2px; background: #1A5DE6; }}
  .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; background: #F4F7FC; padding: 16px 18px; border-radius: 10px; border: 1px solid #DCE5F2; font-size: 13px; color: #1E293B; }}
  .verdict {{ padding: 18px 22px; border-radius: 10px; margin: 20px 0; }}
  .verdict.pass {{ background: #ECFDF5; border: 1px solid #A7F3D0; border-left: 5px solid #16A34A; }}
  .verdict.reject {{ background: #FEF2F2; border: 1px solid #FECACA; border-left: 5px solid #DC2626; }}
  .verdict h3 {{ margin: 0 0 8px; font-size: 16.5px; color: #0F172A; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.8px; margin-top: 10px; background: #FFFFFF; border-radius: 8px; overflow: hidden; }}
  th, td {{ border: 1px solid #DCE4F0; padding: 9px 11px; vertical-align: top; text-align: left; }}
  th {{ background: #EEF3FA; font-weight: 700; color: #1E3252; }}
  tr:nth-child(even) td {{ background: #FAFBFD; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .tag {{ display: inline-block; padding: 2px 9px; border-radius: 5px; font-size: 11.5px; font-weight: 700; }}
  .tag.ok {{ background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }}
  .tag.bad {{ background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }}
  .resp {{ max-width: 340px; white-space: pre-wrap; word-break: break-word; font-size: 12px; color: #334155; }}
  .muted {{ color: #52637A; font-size: 12.5px; margin: 0; }}
  code {{ background: #EDF2FA; color: #173A7A; padding: 1px 6px; border-radius: 4px; font-size: 12px; font-family: Consolas, "Cascadia Mono", monospace; }}
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <span class="brand-title">AI POC验证与技术决策智能体</span>
    <span class="ver-badge">V2.0</span>
  </div>
  <span class="status-pill">Windows 本地工作台 · R6 独立契约审计导出</span>
</header>
<div class="workspace">
  {mode_banner}
  <div class="panel">
    <div class="panel-hero">
      <h1>AI POC 验证与技术决策实验审计报告</h1>
      <p class="muted">运行编号：<code>{_esc(run['run_id'])}</code> ｜ 开始时间：{_esc(run['started_at'])} ｜ 结束时间：{_esc(run.get('finished_at') or '运行中')} ｜ 评估引擎：R6 契约独立评估器 (Evaluator v2.5 / Decision Engine v2.4)</p>
    </div>
    <div class="panel-body">
      <div class="meta-grid">
        <div><strong>所属项目：</strong>{_esc(proj_name)}</div>
        <div><strong>测试样本批次：</strong>{_esc(batch_name)}（{'合成样本' if (batch and batch.get('is_synthetic')) else '授权导入样本'}）</div>
        <div><strong>统一温度 / 最大输出：</strong>temperature={_esc(fc.get('temperature'))} / max_tokens={_esc(fc.get('max_tokens'))}</div>
        <div><strong>累计估算总成本：</strong>{run['total_cost']:.6f} {_esc(run['cost_currency'])}</div>
        <div style="grid-column: 1 / -1;"><strong>业务选型目标：</strong>{_esc(proj_goal)}</div>
      </div>

      {verdict_box}

      <h2>一、候选模型同条件横向对比矩阵</h2>
      <table>
        <thead>
          <tr>
            <th>候选方案 / 模型</th>
            <th>门槛资格 (Eligibility)</th>
            <th>任务通过率</th>
            <th>独立质量均值</th>
            <th>证据充分率</th>
            <th>异常失败率</th>
            <th>延迟 P50 / P95</th>
            <th>总成本 / 单成功成本</th>
            <th>安全与人工复核</th>
            <th>成本计价依据</th>
          </tr>
        </thead>
        <tbody>
          {''.join(cand_rows_html)}
        </tbody>
      </table>

      <h2>二、逐样本调用证据与决策可追溯明细</h2>
      <table>
        <thead>
          <tr>
            <th>样本 ID</th>
            <th>候选 / 实际模型版本</th>
            <th>请求追踪 ID (脱敏)</th>
            <th>运行状态 / 决策档位</th>
            <th>独立质量分</th>
            <th>实测耗时</th>
            <th>Tokens (入/出)</th>
            <th>单次成本</th>
            <th>未通过约束项</th>
            <th>人工复核状态</th>
            <th>模型输出摘要 / 错误详情</th>
          </tr>
        </thead>
        <tbody>
          {''.join(inv_rows_html)}
        </tbody>
      </table>

      <h2>三、审计声明与方法限制</h2>
      <ul class="muted" style="line-height: 1.75; padding-left: 20px;">
        <li>本报告由《AI POC验证与技术决策智能体》Windows 本地桌面版 V2.0 (2.0.0) 生成；API Key 全程隔离于本机加密保险箱，不包含在报告及数据库明文中。</li>
        <li>独立质量分由冻结的验收契约（动作合规、响应必含要素、文档证据关联、安全护栏合规）确定性计算，不采信大模型自我打分。</li>
        <li>成本数据由上游返回 Token 用量与用户声明的价格目录计算；对无法自动判定的主观语义质量项，请结合“人工复核状态”列做最终业务签字。</li>
      </ul>
    </div>
  </div>
</div>
</body>
</html>"""


def export_run_reports_to_disk(db: LocalDatabase, run_id: str) -> dict[str, Any]:
    run = db.get_experiment_run(run_id, include_logs=True)
    if not run:
        raise ValueError(f"run_not_found:{run_id}")
    project = db.get_project(run["project_id"])
    batch = db.get_batch(run["batch_id"])

    html_content = build_html_report(run, project, batch)
    csv_content = build_csv_report(run)

    html_path = db.reports_dir / f"POC_Report_{run_id}.html"
    csv_path = db.reports_dir / f"POC_Invocations_{run_id}.csv"
    html_path.write_text(html_content, encoding="utf-8")
    csv_path.write_text(csv_content, encoding="utf-8")
    return {
        "run_id": run_id,
        "execution_mode": run["execution_mode"],
        "html_path": str(html_path),
        "csv_path": str(csv_path),
        "reports_dir": str(db.reports_dir),
    }
