"""Converte o JSON de /vendas do Worker em texto para o Telegram.
Uso: python3 vendas_msg.py vendas.json   (imprime o texto; não grava nada)
Não imprime nada no log do Actions: quem chama redireciona a saída para um arquivo."""
import json, sys

def brl(v, moeda):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("R$ " if moeda in ("BRL", "") else moeda + " ") + s

def bloco(titulo, d):
    m = d.get("moeda", "BRL")
    out = [f"{titulo}: {d['pedidos']} pedido(s), {d['unidades']} unidade(s)",
           f"Comissão estimada {brl(d['comissao_estimada'], m)} | já liquidada {brl(d['comissao_real'], m)}"]
    if d.get("por_status"):
        out.append("Status: " + ", ".join(f"{k} {v}" for k, v in d["por_status"].items()))
    for p in d.get("produtos", [])[:5]:
        origem = ", ".join(f"{k} {v}" for k, v in p["origens"].items())
        out.append(f"- {p['nome'][:45]}: {p['unidades']} un, est. {brl(p['comissao_estimada'], m)} ({origem})")
    return "\n".join(out)

d = json.load(open(sys.argv[1], encoding="utf-8"))
print("Vendas TikTok Shop (links de afiliada)\n")
print(bloco("Últimos 7 dias", d["ultimos_7_dias"]))
print()
print(bloco(f"Últimos {d['dias']} dias", d["periodo"]))
print("\nOrigem SHOP = vitrine; VIDEO = vídeo; LIVE = live. Comissão estimada pode mudar até a liquidação.")
