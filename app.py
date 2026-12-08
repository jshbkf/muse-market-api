#!/usr/bin/env python3
"""Tiny market endpoint: spot gold + USD/CNY. Stdlib only.

Endpoints: / (HTML), /api/market (JSON), /health (ok).
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OZ_GRAMS = 31.1034768
_cache = {"ts": 0.0, "data": None}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "muse-market-api/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def market():
    now = time.time()
    if _cache["data"] and now - _cache["ts"] < 300:
        return _cache["data"]
    gold = fetch_json("https://api.gold-api.com/price/XAU")
    fx = fetch_json("https://open.er-api.com/v6/latest/USD")
    usd_oz = float(gold["price"])
    usdcny = float(fx["rates"]["CNY"])
    data = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "gold_usd_oz": round(usd_oz, 2),
        "usd_cny": round(usdcny, 4),
        "gold_cny_g_est": round(usd_oz * usdcny / OZ_GRAMS, 2),
        "note": "CNY/g is a spot conversion estimate, not the SGE Au9999 quote",
    }
    _cache.update(ts=now, data=data)
    return data


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/health", "/healthz"):
            body, ctype = b"ok", "text/plain; charset=utf-8"
        elif self.path == "/api/market":
            try:
                body = json.dumps(market()).encode()
            except Exception as e:
                body = json.dumps({"error": str(e)}).encode()
            ctype = "application/json; charset=utf-8"
        else:
            try:
                m = market()
                rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in m.items())
            except Exception as e:
                rows = f"<tr><td>error</td><td>{e}</td></tr>"
            body = (
                "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
                "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
                "<title>muse-market-api</title><style>body{font-family:system-ui,sans-serif;"
                "margin:2rem;line-height:1.6}table{border-collapse:collapse}"
                "td{border:1px solid #ccc;padding:.3rem .6rem}</style></head><body>"
                "<h1>muse-market-api</h1><p>现货金价与美元汇率，5 分钟缓存。"
                "JSON: <a href=\"/api/market\">/api/market</a></p>"
                f"<table>{rows}</table></body></html>"
            ).encode()
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
