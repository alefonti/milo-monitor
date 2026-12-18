"""Revisa la disponibilidad de sectores de Milo J en River (AllAccess) y avisa por Telegram.

La página del evento trae en su HTML un JSON "sectionAvailability" con todos los
sectores (101, 102, ..., 316.2, PADDOCK, etc.) y un flag "available".
"""
import json
import os
import re
import sys
import urllib.request

URL = "https://www.allaccess.com.ar/event/miloj-en-river"
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Avisar por sectores numerados (plateas 100/200/300) y Paddock
def es_platea(nombre: str) -> bool:
    return bool(re.match(r"^\d", nombre)) or nombre.upper() == "PADDOCK"


def telegram(texto: str) -> None:
    data = json.dumps({"chat_id": CHAT_ID, "text": texto}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=20).read()


def main() -> int:
    req = urllib.request.Request(
        URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
            "Accept-Language": "es-AR,es;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
            status = r.status
    except Exception as e:  # bloqueo del firewall, timeout, etc.
        print(f"ERROR al pedir la página: {e}")
        return 1

    m = re.search(r'"sectionAvailability":(\[[^\]]*\])', html)
    estado = re.search(r'"salesStatus":"([A-Z_]+)"', html)

    if m:
        # Venta abierta: viene el detalle por sector
        sectores = json.loads(m.group(1))
        disponibles = [s["name"] for s in sectores if s.get("available")]
        plateas = [n for n in disponibles if es_platea(n)]
        print(f"{len(sectores)} sectores en total. Disponibles: {', '.join(disponibles) or 'ninguno'}")
        if plateas:
            telegram(
                "🚨 ¡Hay plateas disponibles para Milo J en River!\n"
                f"Sectores: {', '.join(plateas)}\n{URL}"
            )
            print("Aviso enviado.")
    elif estado:
        # Todo agotado: la página no trae sectores, solo el estado general
        disponibles = []
        print(f"salesStatus = {estado.group(1)}")
        if estado.group(1) != "SOLD_OUT":
            telegram(
                f"🚨 Cambió el estado de venta de Milo J en River: {estado.group(1)}\n"
                f"Puede que hayan liberado entradas, entrá a ver:\n{URL}"
            )
            print("Aviso enviado.")
    else:
        print(f"HTTP {status}, pero no se encontró ni sectionAvailability ni salesStatus (¿bloqueo/captcha?).")
        print(html[:500])
        return 1

    if os.environ.get("MODO_PRUEBA") == "1":
        telegram(f"✅ Prueba del monitor OK. Disponibles ahora: {', '.join(disponibles) or 'ninguno'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
