# Relatórios diários da Sertaneja Chic

Os arquivos em `relatorios/` são enviados ao Telegram por `.github/workflows/telegram.yml`.

## Seção "inspiracao" (opcional) no JSON
"inspiracao":{"fonte":"ShortsIntel, amostra de DD/MM","hashtags":[{"tag":"#x","views":"29,7 mi","cresc":"+40%"}],"videos":[{"tema":"","criador":"@x","views":"","porque":"","ideia":"","link":""}],"sugeridas":"#a #b #c #d #e"}
Se existir, o workflow gera painel2.png (render2.py) e envia como segunda foto.

## Seção "pinterest" (opcional) no JSON
"followers":{"pinterest":{"now":N,"d1":N,"d7":N}} e "pinterest":{"periodo":"últimos 7 dias","pins":N,"impressoes":N,"saves":N,"cliques":N,"saida":N,"lista":[{"nome":"Garrafão","data":"29/11","impressoes":N,"saves":N,"cliques":N}],"nota":"texto curto opcional"}
Se existir, o painel ganha o cartão de seguidores do Pinterest e um bloco com os números do Pinterest (métricas do Metricool: PIEV e PIPO).

## Seção "vendas" (opcional) no JSON
"vendas":{"fonte":"...","periodo":"06/11 a 11/11/2026","pedidos":16,"itens":16,"reembolsos":0,"gmv":482.28,"comissao":43.87,"produtos":[{"nome":"Capa protetora de colchão","pedidos":12,"valor":435.16,"comissao":39.39}],"nota":"..."}
Opcional "vendas_destaque": frase curta com a leitura. Se existir, o workflow gera painel3.png (render3.py) e envia como terceira foto.
O bloco de vendas fica salvo em data/vendas.json: a tarefa diária copia esse arquivo para o JSON do dia. Quando a usuária enviar uma planilha nova do TikTok Shop, o arquivo é atualizado.
