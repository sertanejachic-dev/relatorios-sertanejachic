"""Cliques, vendas e comissões da Awin (programa Arno e outros) -> data/awin.json.

Usa a API oficial da Awin com o token que a dona da conta cria em
Awin > Ferramentas > API e guarda no GitHub como segredo AWIN_API_TOKEN.
Sem token, só registra que falta o token e sai sem erro.
"""
import json
import os
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

PUB = "1297829"
API = "https://api.awin.com"
TOKEN = os.environ.get("AWIN_API_TOKEN", "").strip()
SAIDA = "data/awin.json"
BR = timezone(timedelta(hours=-3))


def get(caminho, **q):
    url = API + caminho + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + TOKEN, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def num(x):
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def relatorio(inicio, fim):
    linhas = get(f"/publishers/{PUB}/reports/advertiser", startDate=inicio, endDate=fim,
                 region="BR", timezone="America/Sao_Paulo")
    out = []
    for l in linhas or []:
        out.append({
            "anunciante": l.get("advertiserName"), "id": l.get("advertiserId"),
            "cliques": int(num(l.get("clicks"))), "vendas": int(num(l.get("totalNo"))),
            "valor_vendido": round(num(l.get("totalValue")), 2), "comissao": round(num(l.get("totalComm")), 2),
            "comissao_pendente": round(num(l.get("pendingComm")), 2),
            "comissao_confirmada": round(num(l.get("confirmedComm")), 2),
        })
    return out


def transacoes(inicio, fim):
    dados = get(f"/publishers/{PUB}/transactions/", startDate=inicio + "T00:00:00", endDate=fim + "T23:59:59",
                timezone="America/Sao_Paulo", dateType="transaction")
    out = []
    for t in dados or []:
        refs = t.get("clickRefs") or {}
        out.append({
            "data": (t.get("transactionDate") or "")[:16], "anunciante": t.get("advertiserId"),
            "status": t.get("commissionStatus"),
            "venda": round(num((t.get("saleAmount") or {}).get("amount")), 2),
            "comissao": round(num((t.get("commissionAmount") or {}).get("amount")), 2),
            "origem": refs.get("clickRef") or "sem-origem",
        })
    return out


def main():
    agora = datetime.now(BR)
    base = {"atualizado": agora.isoformat(timespec="minutes")}
    if not TOKEN:
        base["status"] = "falta o token da API da Awin (segredo AWIN_API_TOKEN)"
        json.dump(base, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(base["status"])
        return
    hoje = agora.date()
    d = lambda x: x.isoformat()
    base["status"] = "ok"
    base["hoje"] = relatorio(d(hoje), d(hoje))
    base["ontem"] = relatorio(d(hoje - timedelta(days=1)), d(hoje - timedelta(days=1)))
    base["ultimos_7_dias"] = relatorio(d(hoje - timedelta(days=6)), d(hoje))
    base["ultimos_30_dias"] = relatorio(d(hoje - timedelta(days=29)), d(hoje))
    tr = transacoes(d(hoje - timedelta(days=29)), d(hoje))
    por_origem = defaultdict(lambda: {"vendas": 0, "valor_vendido": 0.0, "comissao": 0.0})
    for t in tr:
        o = por_origem[t["origem"]]
        o["vendas"] += 1
        o["valor_vendido"] = round(o["valor_vendido"] + t["venda"], 2)
        o["comissao"] = round(o["comissao"] + t["comissao"], 2)
    base["vendas_30_dias_por_origem"] = por_origem
    base["transacoes_30_dias"] = tr[-100:]
    json.dump(base, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    t7 = base["ultimos_7_dias"]
    print("7 dias:", sum(x["cliques"] for x in t7), "cliques,", sum(x["vendas"] for x in t7), "vendas")


if __name__ == "__main__":
    main()
