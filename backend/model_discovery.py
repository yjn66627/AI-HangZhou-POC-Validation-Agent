from __future__ import annotations

import hashlib
import html
import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urljoin, urlparse
from uuid import uuid4

import httpx

from .local_db import LocalDatabase
from .vendor_catalog import BUILTIN_BRANDS, DISCOVERABLE_VENDOR_KB

from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import ssl

SAFE_CRAWLER_UA = "AIPOC-Desktop/2.0.0"
# Reject accidental secret pastes into the discovery search box!
_SECRET_LIKE_RE = re.compile(
    r"(sk-[A-Za-z0-9_\-]{16,}|AIza[0-9A-Za-z_\-]{20,}|Bearer\s+[A-Za-z0-9._\-]{16,})",
    re.IGNORECASE,
)


def contains_secret_like_token(text: str) -> bool:
    return bool(_SECRET_LIKE_RE.search(text or ""))


def _is_safe_public_https_or_local_ollama(url: str) -> tuple[bool, bool]:
    """Returns (is_allowed_for_discovery_probe, is_localhost)."""
    try:
        parsed = urlparse(url)
    except Exception:
        return False, False
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, False
    if host in {"127.0.0.1", "localhost"}:
        return parsed.scheme in {"http", "https"}, True
    if parsed.scheme != "https":
        return False, False
    # Block private / link-local / metadata IP ranges against SSRF
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, False
    except ValueError:
        # Domain name: resolve once safely if DNS available, block private IPs
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
            for info in infos:
                addr = info[4][0]
                ip = ipaddress.ip_address(addr)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return False, False
        except OSError:
            return False, False
    return True, False


def _normalize_base_and_endpoints(raw_url: str, protocol: str = "openai_compatible") -> tuple[str, str, str]:
    u = raw_url.strip().rstrip("/")
    if not u:
        return "", "", ""
    if protocol == "gemini_rest":
        base = re.sub(r"/models/.*$", "", u)
        return base, base, f"{base}/models"
    if protocol == "anthropic_rest":
        base = u[:-9] if u.endswith("/messages") else u
        return base, f"{base}/messages", f"{base}/models"
    # OpenAI-compatible / Volcengine Ark
    if u.endswith("/chat/completions"):
        base = u[: -len("/chat/completions")]
    elif u.endswith("/models"):
        base = u[: -len("/models")]
    else:
        base = u
    return base, f"{base}/chat/completions", f"{base}/models"


def _probe_public_site_and_models(
    target_url: str,
    db: LocalDatabase,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """
    Zero-secret public probing:
    - NEVER sends Authorization, x-api-key, cookies, or user samples.
    - Attempts unauthenticated GET /models (works for localhost Ollama/vLLM or open catalogs like OpenRouter).
    - Attempts fetching public site title & official favicon, caching valid icon locally.
    """
    allowed, is_local = _is_safe_public_https_or_local_ollama(target_url)
    out: dict[str, Any] = {
        "site_title": None,
        "cached_logo_url": None,
        "public_models": [],
        "probed_urls": [],
        "network_reachable": False,
    }
    if not allowed:
        return out

    parsed = urlparse(target_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    base_url, _, models_url = _normalize_base_and_endpoints(target_url)

    headers = {"User-Agent": SAFE_CRAWLER_UA, "Accept": "application/json, text/html;q=0.8"}
    with httpx.Client(timeout=timeout_seconds, follow_redirects=False, headers=headers) as client:
        # 1. Try unauthenticated GET models_url (zero credentials sent!)
        if models_url:
            try:
                out["probed_urls"].append(models_url)
                r_mod = client.get(models_url)
                if r_mod.status_code == 200 and "json" in (r_mod.headers.get("content-type") or "").lower():
                    out["network_reachable"] = True
                    body = r_mod.json()
                    items = body.get("data") if isinstance(body, dict) else None
                    if isinstance(items, list):
                        for m in items[:25]:
                            if isinstance(m, dict) and m.get("id"):
                                mid = str(m["id"]).strip()
                                ctx = m.get("context_length") or m.get("context_window")
                                out["public_models"].append(
                                    {
                                        "model_name": mid,
                                        "display_name": str(m.get("name") or mid),
                                        "context_window": f"{ctx} Tokens" if ctx else "待确认",
                                        "input_price_per_1k": None,
                                        "output_price_per_1k": None,
                                        "currency": "CNY",
                                        "price_source_note": "待确认（公开模型列表未包含认证计费单价，请核对官方文档手动填写）",
                                        "price_verified": False,
                                    }
                                )
                elif r_mod.status_code in {401, 403}:
                    # 401/403 proves the OpenAI-compatible /models endpoint exists and requires Bearer auth!
                    out["network_reachable"] = True
                    out["models_requires_auth"] = True
            except Exception:
                pass

        # 2. Fetch public origin HTML for official brand title & official favicon (skip on localhost)
        if not is_local:
            root_domain = parsed.hostname or ""
            # Also try parent domain if api.* subdomain returns JSON 404 on "/"
            candidate_pages = [origin]
            if root_domain.startswith("api.") and root_domain.count(".") >= 2:
                candidate_pages.append(f"https://{root_domain[4:]}")
            for page_url in candidate_pages:
                allowed_page, _ = _is_safe_public_https_or_local_ollama(page_url)
                if not allowed_page:
                    continue
                try:
                    out["probed_urls"].append(page_url)
                    r_html = client.get(page_url)
                    if r_html.status_code < 400 and "html" in (r_html.headers.get("content-type") or "").lower():
                        out["network_reachable"] = True
                        text = r_html.text[:60000]
                        t_match = re.search(r"<title[^>]*>(.*?)</title>", text, flags=re.I | re.S)
                        if t_match and not out["site_title"]:
                            raw_t = html.unescape(re.sub(r"\s+", " ", t_match.group(1))).strip()
                            if raw_t:
                                out["site_title"] = raw_t[:80]
                        for href in re.findall(r"""href=["']([^"']+)["']""", text, re.I):
                            target = urljoin(page_url, href)
                            if urlparse(target).hostname == urlparse(page_url).hostname and urlparse(target).path.startswith("/docs"):
                                out["docs_url"] = target
                                break
                        # Look for official SVG/PNG icon link
                        icon_matches = re.findall(
                            r'<link[^>]+rel=["\'](?:shortcut\s+icon|icon|apple-touch-icon)["\'][^>]*>',
                            text,
                            flags=re.I,
                        )
                        icon_href: str | None = None
                        for tag in icon_matches:
                            href_m = re.search(r'href=["\']([^"\']+)["\']', tag, flags=re.I)
                            if href_m:
                                candidate_href = href_m.group(1).strip()
                                if candidate_href and not candidate_href.startswith("data:"):
                                    icon_href = urljoin(str(r_html.url), candidate_href)
                                    if any(ext in icon_href.lower() for ext in (".svg", ".png")):
                                        break
                        if not icon_href:
                            icon_href = urljoin(page_url, "/favicon.ico")
                        if icon_href and not out["cached_logo_url"]:
                            ok_icon, _ = _is_safe_public_https_or_local_ollama(icon_href)
                            if ok_icon:
                                r_ico = client.get(icon_href)
                                ctype = (r_ico.headers.get("content-type") or "").lower()
                                if r_ico.status_code == 200 and len(r_ico.content) <= 512_000 and (
                                    "image" in ctype or icon_href.lower().endswith((".svg", ".png", ".ico"))
                                ):
                                    ext = ".svg" if ("svg" in ctype or icon_href.lower().endswith(".svg")) else (
                                        ".png" if ("png" in ctype or icon_href.lower().endswith(".png")) else ".ico"
                                    )
                                    digest = hashlib.sha256(r_ico.content).hexdigest()[:16]
                                    fname = f"cached_{digest}{ext}"
                                    saved_path = db.vendor_logos_cache_dir / fname
                                    saved_path.write_bytes(r_ico.content)
                                    out["cached_logo_url"] = f"/api/v1/desktop/catalog/logo/{fname}"
                                    out["logo_source_url"] = icon_href
                        if out["site_title"] and out["cached_logo_url"]:
                            break
                except Exception:
                    continue
    return out


def discover_ai_provider(
    query: str,
    db: LocalDatabase,
    *,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    动态识别用户输入的 AI 品牌、模型名称或官方 API 地址：
    - 严禁携带任何用户 API Key、业务样本或私有信息。
    - 优先匹配已核实的权威官方规范库并辅以安全公开页面/无鉴权 /models 探测。
    - 凡无法可靠核实的字段一律标记 status="PENDING_CONFIRMATION"（待确认），绝不编造模型名、API 地址、价格或图标。
    """
    clean_q = (query or "").strip()
    if not clean_q:
        raise ValueError("请输入 AI 品牌名称、模型 ID 或官方 API 地址。")
    if contains_secret_like_token(clean_q):
        raise ValueError("安全拦截：检测到输入中包含疑似 API Key 密钥片段。联网识别绝不接收或传输密钥，请仅输入品牌名、模型名或 API 地址。")

    q_lower = clean_q.lower()
    if "://" in clean_q:
        parsed_input = urlparse(clean_q)
        if parsed_input.username or parsed_input.password or parsed_input.query or parsed_input.fragment:
            raise ValueError("请输入不含凭据或查询参数的公开地址。")
    cache_key = hashlib.sha256(("131:" + clean_q).encode()).hexdigest()[:32]
    cached = db.get_discovery_cache(cache_key)
    if cached and not force_refresh:
        return history(cached, "未联网 · 读取本机记录")
    if q_lower in ("openrouter", "openrouter.ai") or urlparse(q_lower).hostname == "openrouter.ai" or q_lower.startswith("openrouter "):
        try:
            result = fetch_openrouter(clean_q, db)
        except (httpx.HTTPError, ValueError, OSError, KeyError, TypeError) as exc:
            reason = f"联网失败或官方响应无法验证（{type(exc).__name__}）"
            if cached:
                return history(cached, reason)
            return pending(clean_q, reason)
        db.save_discovery_cache(cache_key, clean_q, result)
        return result

    # 1. Check built-in default brands & discoverable verified vendor KB
    matched_kb: dict[str, Any] | None = None
    all_kb_entries: list[dict[str, Any]] = []
    for b in BUILTIN_BRANDS:
        if b["category"] == "synthetic":
            continue
        all_kb_entries.append(
            {
                "match_keywords": [
                    b["display_name"].lower(),
                    b["brand_id"].replace("brand-", ""),
                    urlparse(b["base_url"]).hostname or "",
                    *[m["model_name"].lower() for m in b["models"]],
                ],
                "brand_id": b["brand_id"],
                "display_name": b["display_name"],
                "vendor_name": b["vendor_name"],
                "logo_url": b["logo_url"],
                "protocol": b["protocol"],
                "base_url": b["base_url"],
                "chat_endpoint": b["chat_endpoint"],
                "models_endpoint": b["models_endpoint"],
                "auth_scheme": b["auth_scheme"],
                "docs_url": b["docs_url"],
                "pricing_url": b["pricing_url"],
                "supported_params": b["supported_params"],
                "models": [
                    {
                        "model_name": m["model_name"],
                        "display_name": m["display_name"],
                        "context_window": m.get("context_window") or "已核实",
                        "input_price_per_1k": m["input_price_per_1k"],
                        "output_price_per_1k": m["output_price_per_1k"],
                        "currency": m["currency"],
                        "price_source_note": m["price_source_note"],
                        "price_verified": True,
                    }
                    for m in b["models"]
                ],
            }
        )
    all_kb_entries.extend(DISCOVERABLE_VENDOR_KB)

    aliases = {"通义千问":"qwen", "豆包":"doubao", "智谱":"glm"}
    q_lower = aliases.get(q_lower, q_lower)
    for entry in all_kb_entries:
        kws = [k.lower() for k in entry.get("match_keywords", []) if k]
        if any((q_lower == kw or q_lower.startswith(kw + " ") or q_lower.startswith(kw + "-") or urlparse(q_lower).hostname == kw) for kw in kws if len(kw) >= 2):
            matched_kb = entry
            break


    if matched_kb:
        models_list = [dict(m, price_verified=False, price_source_note="内置参考目录，单价待确认") for m in matched_kb["models"]]

        result = {
            "query": clean_q,
            "from_local_cache": False,
            "matched_source": "OFFICIAL_VERIFIED_CATALOG",
            "brand_id": matched_kb["brand_id"],
            "display_name": matched_kb["display_name"],
            "vendor_name": matched_kb["vendor_name"],
            "logo_url": matched_kb["logo_url"],
            "protocol": matched_kb["protocol"],
            "base_url": matched_kb["base_url"],
            "chat_endpoint": matched_kb["chat_endpoint"],
            "models_endpoint": matched_kb["models_endpoint"],
            "auth_scheme": matched_kb["auth_scheme"],
            "docs_url": matched_kb["docs_url"],
            "pricing_url": matched_kb.get("pricing_url") or "",
            "supported_params": [],
            "models": models_list,
            "field_status": pending(clean_q, "")["field_status"],
            "security_notice": "本次自动识别仅使用公开元数据，未携带任何本机 API Key 或业务样本。",
        }
        result.update(source_label="内置参考目录", sources=["backend/vendor_catalog.py", result["docs_url"]],
                      network_result="未联网 · 目录参考值", verified_at=None, supported_params=[])
        db.save_discovery_cache(cache_key, clean_q, result)
        return result

    if clean_q.startswith(("https://", "http://")):
        try:
            probe = _probe_public_site_and_models(clean_q, db)
        except (ValueError, httpx.HTTPError, OSError):
            probe = {}
        if not probe.get("public_models") and cached:
            return history(cached, "公开列表不可用")
        result = pending(clean_q, "获得公开列表 · 来源归属待确认" if probe.get("public_models") else "未获得公开列表")
        result.update(base_url=clean_q, display_name=probe.get("site_title") or urlparse(clean_q).hostname,
                      sources=probe.get("probed_urls", []), models=probe.get("public_models", []),
                      logo_url=probe.get("cached_logo_url") or "", docs_url=probe.get("docs_url") or "")
        for model in result["models"]:
            model["currency"] = ""
        if result["models"]:
            db.save_discovery_cache(cache_key, clean_q, result)
        return result
    return pending(clean_q, "未匹配可信来源 · 未联网")


def history(record, message):
    return dict(record, source_label="历史本地缓存", from_local_cache=True,
                matched_source="LOCAL_CACHE", network_result=message,
                field_status=dict.fromkeys(record["field_status"], "PENDING_CONFIRMATION"))


def pending(query, message):
    return dict(query=query, from_local_cache=False, matched_source="MANUAL_CONFIRMATION_REQUIRED",
                source_label="待确认", network_result=message, verified_at=None, sources=[],
                brand_id="", display_name=query, vendor_name="", logo_url="", protocol="",
                base_url="", chat_endpoint="", models_endpoint="", auth_scheme="", docs_url="",
                pricing_url="", supported_params=[], models=[], security_notice="请按官方资料手动补充。",
                field_status=dict.fromkeys(("brand_and_vendor","logo","api_base_url","protocol_and_auth",
                                            "docs_url","models","pricing"), "PENDING_CONFIRMATION"))


def fetch_openrouter(query, db):
    # Only fixed first-party public URLs; search terms are filtered locally.
    urls = ["https://openrouter.ai/docs/quickstart", "https://openrouter.ai/api/v1/models",
            "https://openrouter.ai/favicon.ico"]
    with httpx.Client(timeout=9, headers={"User-Agent": SAFE_CRAWLER_UA},
                      verify=ssl.create_default_context()) as client:
        with ThreadPoolExecutor(max_workers=3) as pool:
            docs, listing, icon = list(pool.map(client.get, urls))
    page = docs.raise_for_status().text
    title = re.search(r"<title>(OpenRouter)\b", page, re.I)
    base = re.search(r"https://openrouter[.]ai/api/v1", page)
    if not title or not base:
        raise ValueError("official documentation not confirmed")
    rows = listing.raise_for_status().json()
    if not isinstance(rows, dict) or not isinstance(rows.get("data"), list):
        raise ValueError("no list")
    term = query.lower().partition(" ")[2].strip()
    models = []
    for m in rows["data"]:
        if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not isinstance(m.get("name"), str):
            continue
        if not m["id"].strip() or not m["name"].strip() or term not in (m["id"]+" "+m["name"]).lower():
            continue
        ctx = m.get("context_length")
        models.append(dict(model_name=m["id"], display_name=m["name"],
                           context_window=f"{ctx} Tokens" if isinstance(ctx,int) and ctx>0 else "待确认",
                           input_price_per_1k=None, output_price_per_1k=None, currency="",
                           price_source_note="单价待确认", price_verified=False))
    if not models:
        raise ValueError("no matching models")
    result = pending(query, f"官方文档与模型列表 HTTP 200 · 匹配 {len(models)} 项，展示前 30 项")
    result.update(source_label="本次联网核实", matched_source="LIVE_PUBLIC_PROBE",
                  verified_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  sources=urls[:2], brand_id="brand-openrouter", display_name=title[1],
                  vendor_name=title[1], base_url=base[0], models_endpoint=urls[1], docs_url=urls[0],
                  models=models[:30], security_notice="可输入 OpenRouter 加空格和模型关键词筛选。")
    for key in ("brand_and_vendor", "api_base_url", "docs_url", "models"):
        result["field_status"][key] = "VERIFIED"
    if icon.status_code == 200 and icon.content.startswith(bytes([0,0,1,0])) and len(icon.content)<262144:
        db.vendor_logos_cache_dir.mkdir(parents=True, exist_ok=True)
        (db.vendor_logos_cache_dir / "openrouter.ico").write_bytes(icon.content)
        result["logo_url"] = "/api/v1/desktop/catalog/logo/openrouter.ico"
        result["field_status"]["logo"] = "VERIFIED"
        result["sources"].append(urls[2])
    return result
