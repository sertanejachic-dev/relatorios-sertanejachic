# Fontes sem o Windsor (26/12/2026)

Pedido dela (26/12/2026): "tem que achar um jeito gratuito ou com as ferramentas que já possuímos".
O teste grátis do Windsor acaba por volta de 28/12/2026. Tudo passa pelo `fontes.py`, que devolve as linhas
no mesmo formato do Windsor, então os scripts e o formato do relatório não mudam.

| Dado | Fonte nova (grátis) | Segredo / arquivo |
|---|---|---|
| Instagram: seguidores, views, alcance, salvos, envios, abandono nos 3 s, tempo assistido, carrosséis | API oficial da Meta | `INSTAGRAM_TOKEN` (já existia) |
| Instagram: responder comentários no próprio comentário | API oficial da Meta | `INSTAGRAM_TOKEN` |
| YouTube: inscritos e views por vídeo | API do YouTube | `YOUTUBE_API_KEY` (já existia) |
| TikTok: seguidores, views por vídeo, tempo médio assistido | Metricool, lido pela rotina do Claude das 6h40 | `data/metricool/tiktok.json` |
| Threads: seguidores, views e posts | API do Threads se houver `THREADS_TOKEN`; senão Metricool pela rotina | `data/metricool/threads.json` |

Conferido em 26/12/2026 (`data/compara_fontes.json`): Instagram e YouTube direto dão os mesmos números do Windsor.

## O que a rotina das 6h40 grava (Metricool)
Chamar `getAnalyticsDataByMetrics` (brandId 8393597, últimos 30 dias, fuso America/Fortaleza) e gravar a resposta
COMO VEIO, sem mexer, dentro de `{"gerado_em": "<agora ISO com fuso>", "resposta": <resposta>}`:
- `data/metricool/tiktok.json`: `fontes.TIKTOK_METRICAS`
- `data/metricool/threads.json`: `fontes.THREADS_METRICAS`
Arquivo com mais de 40 h é ignorado (o painel fica com o último número bom).

## Ainda dependem do Windsor (param quando o teste acabar)
- Respostas automáticas do TikTok (`tiktok_comentarios.py`): o TikTok não tem API grátis aberta para responder comentários.
- Respostas e posts de texto do Threads (`threads_respostas.py`, `threads_postar.py`): voltam a funcionar de graça
  com o segredo `THREADS_TOKEN` (API oficial do Threads).
