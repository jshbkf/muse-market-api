const OZ_GRAMS = 31.1034768;
let cache = { ts: 0, data: null };

async function market() {
  const now = Date.now();
  if (cache.data && now - cache.ts < 300000) return cache.data;
  const gold = await (await fetch("https://api.gold-api.com/price/XAU")).json();
  const fx = await (await fetch("https://open.er-api.com/v6/latest/USD")).json();
  const usdOz = Number(gold.price);
  const usdCny = Number(fx.rates.CNY);
  const data = {
    ts: new Date().toISOString(),
    gold_usd_oz: Math.round(usdOz * 100) / 100,
    usd_cny: Math.round(usdCny * 10000) / 10000,
    gold_cny_g_est: Math.round((usdOz * usdCny / OZ_GRAMS) * 100) / 100,
    note: "CNY/g is a spot conversion estimate, not the SGE Au9999 quote",
  };
  cache = { ts: now, data };
  return data;
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return new Response("ok", { headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    if (url.pathname === "/api/market") {
      try {
        return Response.json(await market());
      } catch (e) {
        return Response.json({ error: String(e) }, { status: 502 });
      }
    }
    let rows;
    try {
      const m = await market();
      rows = Object.entries(m).map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("");
    } catch (e) {
      rows = `<tr><td>error</td><td>${e}</td></tr>`;
    }
    const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>muse-market-api</title><style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.6}table{border-collapse:collapse}td{border:1px solid #ccc;padding:.3rem .6rem}</style></head><body><h1>muse-market-api</h1><p>现货金价与美元汇率，5 分钟缓存。JSON: <a href="/api/market">/api/market</a></p><table>${rows}</table></body></html>`;
    return new Response(html, { headers: { "content-type": "text/html; charset=utf-8" } });
  },
};
