# Formato fixo do relatório diário (decisão de 07/12/2026)

Todos os dias o Telegram recebe **somente imagens, sem texto embaixo**, sempre nesta ordem:

1. **Painel geral** (`render_geral.py`): resumo (destaque, atenção, ação) > seguidores das 5 redes (TikTok, Instagram, YouTube, Pinterest, Threads) > todos os vídeos desde o início (views por rede, `data/videos_hist.json`) > YouTube por dia > Pinterest e Threads > cliques por origem e vendas > abandono nos 3 primeiros segundos > insights de influencers > próximos posts > nota de leitura.
2. **Inspiração do nicho** (`render2.py`), quando houver.
3. **Vendas e campeões** (`render3.py`), quando houver.
4. **Nosso público** (`render_publico.py`).
5. **Carrosséis do Instagram** (`render_carrossel.py`).

Regras
- O painel geral substitui o antigo "painel executivo" e o antigo "painel de views" (eram duplicados).
- Nada é removido: toda seção nova entra no painel geral, nunca em painel avulso.
- `hist_videos.py` mantém `data/videos_hist.json` (nunca apaga; atualiza views por data + nome e acrescenta vídeos novos).
- Rede sem dado aparece como "sem dado" ou "–", nunca some do painel.
- Sem legenda nas imagens do Telegram (a legenda foi removida de todos os envios).
- O relatório diário só vai ao Telegram pelo `telegram.yml` (disparado ao salvar `relatorios/*.json`); o `diario.yml` só gera e salva.
- Histórico: o Windsor (plano de teste) só entrega 30 dias, por isso o início do histórico é 07/11/2026.

## Facebook (08/12/2026)
Cartão "Facebook" dentro do Painel geral, entre Pinterest/Threads e "Cliques por origem". Mostra seguidores, posts, alcance, reações, comentários e cliques no link (fb-post + fb-comentario do Worker). Sem dado = zeros com nota. Nada foi removido.

## Formato 9:16 (08/12/2026)
Toda imagem do relatório sai em 1080x1920 (9:16), nunca maior. `paginar.py` corta painéis altos nos espaços entre cartões (páginas `_p1`, `_p2`...) e completa os baixos com o fundo. O Telegram recebe todas as páginas, em ordem, só imagens. Cartão de vendas soma TikTok Shop + Shopee (GMV, pedidos, comissão) e mostra cada loja separada.

## YouTube por vídeo (08/12/2026)
Todo vídeo dos últimos 7 dias precisa ter o campo "youtube" (views) no JSON do relatório. Fonte: Windsor, connector youtube, campos video_title, published_at, video_view_count (sem force_refresh). Casar com o vídeo pela DATA de publicação (published_at, fuso Fortaleza) e pelo assunto do título. Se houver dois uploads do mesmo vídeo no mesmo dia, usar o de mais views. Só deixar sem número se o vídeo realmente não foi ao YouTube. Em 08/12 o relatório das 06:40 saiu sem esses números por falha de casamento.
