"""Salida a la API de Tiendanube por IP fija.

Desde dic-2026 Tiendanube Partners exige que las llamadas a la API salgan de IPs
registradas ("IPs permitidas" de cada app). GitHub Actions no tiene IP fija, así que
si TN_PROXY_URL está seteada la llamada pasa por el intermediario de n8n (VPS
Hostinger, 187.127.55.34), que la reenvía tal cual y devuelve status, headers útiles
(Link, x-rate-limit-*, x-total-count) y cuerpo. Sin TN_PROXY_URL va directo.

    TN_PROXY_URL = https://n8n.agencynusa.com/webhook/tn-proxy
    TN_PROXY_KEY = clave del header x-nusa-proxy-key (secret del repo)
"""
from __future__ import annotations

import os
from urllib.parse import urlencode

import requests
from requests.structures import CaseInsensitiveDict


def tn_get(url: str, headers: dict | None = None, params: dict | None = None,
           timeout: float = 60, session: requests.Session | None = None) -> requests.Response:
    """GET a la API de Tiendanube. Devuelve un requests.Response como si fuera directo."""
    proxy = os.environ.get("TN_PROXY_URL", "").strip()
    http = session or requests
    # Sin clave cargada el intermediario rechaza todo (401): mejor ir directo que romper.
    if not proxy or not os.environ.get("TN_PROXY_KEY", "").strip():
        return http.get(url, headers=headers, params=params, timeout=timeout)

    full = f"{url}{'&' if '?' in url else '?'}{urlencode(params)}" if params else url
    hdrs = dict(session.headers) if session is not None else {}
    hdrs.update(headers or {})
    r = requests.post(
        proxy,
        json={"url": full, "method": "GET", "headers": hdrs, "body": None},
        headers={"x-nusa-proxy-key": os.environ.get("TN_PROXY_KEY", "")},
        timeout=timeout,
    )
    if not r.ok:  # falla del intermediario mismo: se devuelve tal cual (5xx → reintento)
        return r
    env = r.json()
    out = requests.Response()
    out.status_code = int(env.get("status") or 502)
    out.headers = CaseInsensitiveDict(env.get("headers") or {})
    out._content = (env.get("body") or "").encode("utf-8")
    out.encoding = "utf-8"
    out.url = full
    out.reason = ""
    return out
