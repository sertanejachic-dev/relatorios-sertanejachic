# Trecho novo de FONTES para a rotina das 6h40 (sem Windsor) — 26/12/2026

Substituir o item 1 de FONTES do prompt da rotina "Relatório diário Sertaneja Chic (dados atualizados)" por:

1) TikTok: Metricool (getAnalyticsDataByMetrics, brandId 8393597, fuso America/Fortaleza, últimos 30 dias).
   - Seguidores: TKEV07 (último valor > 0 = 'now'); vídeos: TKPO02 (data e hora), TKPO05 (legenda), TKPO07 (views).
   - ANTES do JSON do relatório, grave no repositório, COMO VEIO, sem mexer:
     data/metricool/tiktok.json = {"gerado_em": "<agora ISO com -03:00>", "resposta": <resposta de getAnalyticsDataByMetrics com
     metrics ["TKEV07","TKPO02","TKPO03","TKPO05","TKPO07","TKPO08","TKPO09","TKPO10","TKPO15","TKPO13"]>}
     data/metricool/threads.json = {"gerado_em": "...", "resposta": <resposta com metrics
     ["THEV01","THEV11","THEV07","THEV08","THEV09","THEV10","THPO02","THPO03","THPO04","THPO06","THPO07","THPO08","THPO09","THPO10","THPO11","THPO13"]>}
   - YouTube: o workflow do GitHub lê sozinho pela API do Google (inscritos e views por vídeo); no JSON use o último dado
     do repositório (data/ao_vivo.json) ou Metricool (network youtube).
   - Público: TikTok pelo Metricool (TKDG gênero, TKDC país); YouTube e idade do TikTok ficam como estão no data/audiencia.json.
   - Não usar mais as ferramentas do Windsor (o teste acabou por volta de 28/12/2026).
E tirar a frase final "Se o Windsor não existir na sessão, diga 'WINDSOR INDISPONÍVEL'...".

## Acréscimo de 26/12/2026 (aba "Taxa de cliques" dos apps)
Na mesma leitura do Metricool, grave também, COMO VEIO:
data/metricool/views.json = {"gerado_em": "<agora ISO com -03:00>", "resposta": <resposta de getAnalyticsDataByMetrics, brandId 8393597,
últimos 30 dias, metrics ["TKEV12","IGEV05","FBEV49","PIEV01","THEV11"]>}
O ctr_dados.py usa isso para as views por dia do TikTok, Facebook e Pinterest (e reserva de Instagram e Threads).
