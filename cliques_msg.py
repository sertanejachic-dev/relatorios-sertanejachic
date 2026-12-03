import json, sys
d = json.load(open(sys.argv[1]))
R = {"tiktok": "TikTok Shop", "shopee": "Shopee"}
def bloco(titulo, m):
    if not m: return f"{titulo}: sem dados"
    return titulo + "\n" + "\n".join(f"• {k}: {v}" for k, v in sorted(m.items(), key=lambda x: -x[1])[:8])
hoje = max(d["por_dia"]) if d["por_dia"] else None
print(f"🔗 Cliques nos links ({d['dias']} dias): {d['total_cliques']}")
if hoje: print(f"Último dia com cliques ({hoje}): {d['por_dia'][hoje]}")
print()
print(bloco("Por origem", d["por_origem"]))
print()
print(bloco("Por destino", {R.get(k, k): v for k, v in d["por_destino"].items()}))
print("\nCliques não são vendas: confira as vendas no painel de afiliados.")
