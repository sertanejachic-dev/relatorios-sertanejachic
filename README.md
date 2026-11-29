# Relatórios diários da Sertaneja Chic

Os arquivos em `relatorios/` são enviados ao Telegram por `.github/workflows/telegram.yml`.

## Seção "inspiracao" (opcional) no JSON
"inspiracao":{"fonte":"ShortsIntel, amostra de DD/MM","hashtags":[{"tag":"#x","views":"29,7 mi","cresc":"+40%"}],"videos":[{"tema":"","criador":"@x","views":"","porque":"","ideia":"","link":""}],"sugeridas":"#a #b #c #d #e"}
Se existir, o workflow gera painel2.png (render2.py) e envia como segunda foto.

## Seção "pinterest" (opcional) no JSON
"followers":{"pinterest":{"now":N,"d1":N,"d7":N}} e "pinterest":{"periodo":"últimos 7 dias","pins":N,"impressoes":N,"saves":N,"cliques":N,"saida":N,"lista":[{"nome":"Garrafão","data":"29/11","impressoes":N,"saves":N,"cliques":N}],"nota":"texto curto opcional"}
Se existir, o painel ganha o cartão de seguidores do Pinterest e um bloco com os números do Pinterest (métricas do Metricool: PIEV e PIPO).
