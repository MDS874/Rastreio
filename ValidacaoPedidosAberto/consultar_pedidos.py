import csv
import re
import time
from pathlib import Path

import requests

# ── Configuração ──────────────────────────────────────────────────────────────

API_URL = "https://correios-rastreamento-de-encomendas.p.rapidapi.com/track"
HEADERS = {
    "x-rapidapi-key": "3618b5d1d7msh360d01812e4e69bp1b416djsnc48bdb439ea0",
    "x-rapidapi-host": "correios-rastreamento-de-encomendas.p.rapidapi.com",
    "Content-Type": "application/json",
}

STATUS_ORDER = ["Created", "Pending_Receive", "Pending", "Assigned", "Delivered"]
STATUS_LABELS = {
    "Created": "Criado",
    "Pending_Receive": "Chegou no primeiro centro logístico",
    "Pending": "Chegou no último centro logístico",
    "Assigned": "Em rota de entrega",
    "Delivered": "Recebido / Entregue",
}

CSV_PATH = Path(__file__).parent / "pedidos.csv"

_BRACKET_RE = re.compile(r"^\[.*?\]\s*")


def _clean_message(msg: str) -> str:
    return _BRACKET_RE.sub("", msg).strip()


def get_last_status(shopee: dict) -> tuple[str, str]:
    """Retorna (status_key, status_label) do último status alcançado."""
    raw_status: dict[str, int] = {
        step.get("state_ls", ""): step.get("timestamp", 0)
        for step in shopee.get("status_list", [])
    }
    last_key = ""
    for key in STATUS_ORDER:
        if raw_status.get(key, 0) != 0:
            last_key = key
    label = STATUS_LABELS.get(last_key, last_key or "Sem status")
    return last_key, label


def get_last_tracking_message(shopee: dict) -> str:
    """Retorna a mensagem mais recente da tracking_list."""
    items = shopee.get("tracking_list", [])
    if not items:
        return "Sem eventos"
    # ordena pelo timestamp e pega o mais recente
    sorted_items = sorted(items, key=lambda x: x.get("timestamp", 0), reverse=True)
    return _clean_message(sorted_items[0].get("message", "")) or "Sem mensagem"


def consultar_rastreio(tracking_code: str) -> dict | None:
    params = {"tracking_code": tracking_code, "confidence_level": "high"}
    try:
        response = requests.get(API_URL, headers=HEADERS, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"  Erro ao consultar {tracking_code}: {e}")
        return None


def main():
    resultados = []
    entregues = []

    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        pedidos = [row for row in reader if row.get("PedidoAmazon", "").strip()]

    total = len(pedidos)
    print(f"Consultando {total} pedidos...\n")

    for i, pedido in enumerate(pedidos, start=1):
        amazon_id = pedido["PedidoAmazon"].strip()
        shoppe_code = pedido["PedidoShoppe"].strip()

        print(f"[{i}/{total}] Amazon: {amazon_id} | Rastreio: {shoppe_code}")

        raw = consultar_rastreio(shoppe_code)
        if raw is None:
            resultado = {
                "PedidoAmazon": amazon_id,
                "PedidoShoppe": shoppe_code,
                "UltimoStatus": "ERRO - falha na consulta",
                "UltimaMensagem": "",
                "Entregue": False,
            }
        else:
            shopee = raw.get("shopee_object") or {}
            status_key, status_label = get_last_status(shopee)
            ultima_mensagem = get_last_tracking_message(shopee)
            entregue = status_key == "Delivered"

            resultado = {
                "PedidoAmazon": amazon_id,
                "PedidoShoppe": shoppe_code,
                "UltimoStatus": status_label,
                "UltimaMensagem": ultima_mensagem,
                "Entregue": entregue,
            }
            print(f"  Status : {status_label}")
            print(f"  Mensagem: {ultima_mensagem}")

        resultados.append(resultado)
        if resultado["Entregue"]:
            entregues.append(resultado)

        # pequena pausa para não sobrecarregar a API
        if i < total:
            time.sleep(0.5)

    # ── Exibir resumo ─────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"RESUMO: {len(entregues)}/{total} pedidos entregues")
    print("=" * 60)

    # ── Salvar resultados completos ───────────────────────────────────────────
    output_all = Path(__file__).parent / "resultado_rastreio.csv"
    with open(output_all, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f, fieldnames=["PedidoAmazon", "PedidoShoppe", "UltimoStatus", "UltimaMensagem", "Entregue"]
        )
        writer.writeheader()
        writer.writerows(resultados)
    print(f"\nResultado completo salvo em: {output_all}")

    # ── Salvar lista de entregues ─────────────────────────────────────────────
    output_entregues = Path(__file__).parent / "pedidos_entregues.csv"
    with open(output_entregues, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f, fieldnames=["PedidoAmazon", "PedidoShoppe", "UltimoStatus", "UltimaMensagem", "Entregue"]
        )
        writer.writeheader()
        writer.writerows(entregues)
    print(f"Pedidos entregues salvos em : {output_entregues}")

    if entregues:
        print("\nPedidos Entregues:")
        for p in entregues:
            print(f"  {p['PedidoAmazon']} | {p['PedidoShoppe']}")


if __name__ == "__main__":
    main()
