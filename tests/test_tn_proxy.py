from unittest.mock import MagicMock, patch

from src.inventario.tn_proxy import tn_get


def test_sin_proxy_va_directo(monkeypatch):
    monkeypatch.delenv("TN_PROXY_URL", raising=False)
    with patch("src.inventario.tn_proxy.requests.get") as g:
        tn_get("https://api.tiendanube.com/v1/1/products", headers={"A": "b"}, params={"page": 1})
    g.assert_called_once()
    assert g.call_args.args[0] == "https://api.tiendanube.com/v1/1/products"


def test_con_proxy_devuelve_status_headers_y_cuerpo_de_tiendanube(monkeypatch):
    monkeypatch.setenv("TN_PROXY_URL", "https://proxy.test/tn")
    monkeypatch.setenv("TN_PROXY_KEY", "clave")
    r = MagicMock(ok=True)
    r.json.return_value = {"status": 404, "headers": {"link": '<x>; rel="next"'}, "body": "[]"}
    with patch("src.inventario.tn_proxy.requests.post", return_value=r) as p:
        out = tn_get("https://api.tiendanube.com/v1/1/products", headers={"A": "b"}, params={"page": 2})
    enviado = p.call_args.kwargs
    assert enviado["headers"]["x-nusa-proxy-key"] == "clave"
    assert enviado["json"]["url"] == "https://api.tiendanube.com/v1/1/products?page=2"
    assert enviado["json"]["headers"] == {"A": "b"}
    assert out.status_code == 404
    assert out.headers["Link"] == '<x>; rel="next"'
    assert out.json() == []
