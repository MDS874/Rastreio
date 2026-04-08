import re
from typing import Optional

import httpx

from .config import settings

# ── Mapeamento fixo de status ─────────────────────────────────────────────

STATUS_ORDER = ["Created", "Pending_Receive", "Pending", "Assigned", "Delivered"]

STATUS_LABELS: dict[str, str] = {
    "Created": "Criado",
    "Pending_Receive": "Chegou no primeiro centro logístico",
    "Pending": "Chegou no último centro logístico",
    "Assigned": "Em rota de entrega",
    "Delivered": "Recebido",
}

_BRACKET_RE = re.compile(r"^\[.*?\]\s*")


def _clean_message(msg: str) -> str:
    """Remove prefixos entre colchetes. Ex: '[SoC_SP_Santana] Texto' → 'Texto'"""
    return _BRACKET_RE.sub("", msg).strip()


def _process_response(raw: dict) -> dict:
    shopee: dict = raw.get("shopee_object") or {}

    # ── Tracking items (lista de eventos) ────────────────────────────────
    tracking_items = [
        {
            "timestamp": item.get("timestamp", 0),
            "message": _clean_message(item.get("message", "")),
        }
        for item in shopee.get("tracking_list", [])
        if _clean_message(item.get("message", ""))
    ]

    # ── Status steps (barra de progresso fixa) ────────────────────────────
    raw_status: dict[str, int] = {
        step.get("state_ls", ""): step.get("timestamp", 0)
        for step in shopee.get("status_list", [])
    }

    last_reached_key: str = ""
    status_steps = []
    for key in STATUS_ORDER:
        ts = raw_status.get(key, 0)
        reached = ts != 0
        if reached:
            last_reached_key = key
        status_steps.append(
            {
                "key": key,
                "label": STATUS_LABELS.get(key, key),
                "reached": reached,
                "is_current": False,  # filled below
                "timestamp": ts,
            }
        )

    for step in status_steps:
        step["is_current"] = step["key"] == last_reached_key

    return {
        "current_status_key": last_reached_key,
        "current_status_label": STATUS_LABELS.get(last_reached_key, "Em processamento"),
        "status_steps": status_steps,
        "tracking_items": tracking_items,
    }


async def fetch_and_process_tracking(tracking_code: str) -> Optional[dict]:
    """Busca o rastreio na API e retorna os dados processados e tipados."""
    if not settings.rapidapi_key:
        return None

    headers = {
        "x-rapidapi-key": settings.rapidapi_key,
        "x-rapidapi-host": settings.rapidapi_host,
    }
    params = {
        "tracking_code": tracking_code,
        "confidence_level": "high",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                settings.rapidapi_url, headers=headers, params=params
            )
            response.raise_for_status()
            return _process_response(response.json())
    except (httpx.HTTPStatusError, httpx.RequestError):
        return None
