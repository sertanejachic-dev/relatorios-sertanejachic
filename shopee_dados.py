"""Lê as comissões de afiliado da Shopee (API oficial) e atualiza data/vendas_shopee.json.
Segredos: SHOPEE_APP_ID e SHOPEE_SECRET (GitHub). Nunca imprime valores de vendas.
Grava data/shopee_status.json (só ok/erro e contagens) para diagnóstico."""
import os, json, time, hashlib, datetime, urllib.request, urllib.error
URL = "https://open-api.affiliate.shopee.com.br/graphql"
APP, SEC = os.environ.get("SHOPEE_APP_ID", "").strip(), os.environ.get("SHOPEE_SECRET", "").strip()
HOJE = datetime.datetime.utcnow() - datetime.timedelta(hours=3)

def status(ok, msg, **kw):
    d = {"ok": ok, "mensagem": msg, "lido_em": HOJE.strftime("%d/%m/%Y %H:%M")}
    d.update(kw)
    json.dump(d, open("data/shopee_status.json", "w"), ensure_ascii=False, indent=1)
    print("OK" if ok else "ERRO", msg)

def chamar(query):
    payload = json.dumps({"query": query}, separators=(",", ":"))
    ts = str(int(time.time()))
    sig = hashlib.sha256((APP + ts + payload + SEC).encode()).hexdigest()
    req = urllib.request.Request(URL, payload.encode(), {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={APP}, Timestamp={ts}, Signature={sig}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"http": e.code, "corpo": e.read().decode()[:300]}

if not APP or not SEC:
    status(False, "Faltam os segredos SHOPEE_APP_ID e SHOPEE_SECRET no GitHub."); raise SystemExit
fim = int(time.time()); ini = fim - 35 * 86400
nodes, scroll = [], ""
for _ in range(20):
    sc = f', scrollId: "{scroll}"' if scroll else ""
    q = ("{ conversionReport(purchaseTimeStart: %d, purchaseTimeEnd: %d, limit: 100%s) "
         "{ nodes { purchaseTime conversionStatus totalCommission utmContent "
         "orders { items { itemName actualAmount itemTotalCommission qty } } } "
         "pageInfo { hasNextPage scrollId } } }") % (ini, fim, sc)
    r = chamar(q)
    if "errors" in r or "http" in r or "data" not in r or not r["data"]:
        erro = (r.get("errors") or [{}])[0].get("message") if "errors" in r else str(r)[:200]
        status(False, f"A Shopee recusou a leitura: {erro}"); raise SystemExit
    cr = r["data"]["conversionReport"]
    nodes += cr.get("nodes") or []
    if not cr["pageInfo"]["hasNextPage"]: break
    scroll = cr["pageInfo"]["scrollId"]

ped = gmv = com = cc = cp = 0.0; conc = pend = canc = 0
prod, canais = {}, {}
for n in nodes:
    st = (n.get("conversionStatus") or "").upper()
    c = float(n.get("totalCommission") or 0)
    if st == "CANCELLED": canc += 1; continue
    ped += 1; com += c
    if st == "COMPLETED": conc += 1; cc += c
    else: pend += 1; cp += c
    canal = n.get("utmContent") or "Sem etiqueta"
    canais[canal] = canais.get(canal, 0) + 1
    for o in n.get("orders") or []:
        for i in o.get("items") or []:
            v = float(i.get("actualAmount") or 0); gmv += v
            p = prod.setdefault(i.get("itemName", "?")[:60], {"pedidos": 0, "valor": 0.0, "comissao": 0.0})
            p["pedidos"] += 1; p["valor"] += v; p["comissao"] += float(i.get("itemTotalCommission") or 0)
lista = sorted(({"nome": k, **{a: round(b, 2) for a, b in v.items()}} for k, v in prod.items()), key=lambda x: -x["comissao"])[:5]
d = {"fonte": f"API de afiliados da Shopee, lida em {HOJE.strftime('%d/%m/%Y %H:%M')}",
     "periodo": f"{datetime.datetime.utcfromtimestamp(ini-10800).strftime('%d/%m')} a {HOJE.strftime('%d/%m/%Y')}",
     "pedidos": int(ped), "gmv": round(gmv, 2), "comissao": round(com, 2),
     "comissao_concluida": round(cc, 2), "comissao_pendente": round(cp, 2),
     "concluidos": conc, "pendentes": pend, "reembolsos": canc, "canais": canais, "produtos": lista}
if lista: d["destaque"] = f"{lista[0]['nome']} (R$ {lista[0]['valor']:.2f}) rendeu R$ {lista[0]['comissao']:.2f} de comissão".replace(".", ",")
json.dump(d, open("data/vendas_shopee.json", "w"), ensure_ascii=False, indent=1)
status(True, "Leitura feita.", pedidos=int(ped))
