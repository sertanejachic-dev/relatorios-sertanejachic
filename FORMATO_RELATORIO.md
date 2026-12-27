# Formato fixo do relatório diário (decisão de 07/12/2026)

Todos os dias o Telegram recebe **somente imagens, sem texto embaixo**, sempre nesta ordem:

0. **Relatório executivo** (`render_executivo.py`), sempre a 1ª imagem, uma página só.
1. **Painel geral** (`render_geral.py`): resumo (destaque, atenção, ação) > seguidores das 6 redes > Views (números de cada rede e todos os vídeos desde o início, barras somando as 6 redes, `data/videos_hist.json`) > YouTube por dia > Facebook > cliques por origem (vendas e Awin ficam na página de Vendas desde 14/12/2026) > abandono nos 3 primeiros segundos > insights de influencers > próximos posts > nota de leitura.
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

## Relatório executivo (12/12/2026)
Pedido dela: relatórios com formato fixo e executivo, ajustados juntos ao longo do tempo. A 1ª imagem do Telegram passa a ser o resumo executivo (`render_executivo.py`, uma página 1080x1920), sempre com os mesmos blocos e na mesma ordem:
1. Cabeçalho com data e hora dos dados.
2. Seis números: seguidores (todas as redes, com variação na semana), views dos vídeos da semana, cliques 7 dias, pedidos, vendas (GMV) e comissão (TikTok Shop + Shopee).
3. Tabela "Redes": TikTok, Instagram, YouTube, Pinterest, Threads e Facebook, com seguidores, semana, views/alcance e cliques.
4. Top 3 vídeos da semana.
5. Leitura do dia: destaque, atenção e ação.
6. Próximos posts.
Bloco sem dado mostra "–". O painel geral e os demais painéis continuam depois dele, sem nada removido. O mesmo resumo é gravado em `data/executivo.json` (pelo envio ao Telegram e pelo botão Atualizar) e aparece na aba "Executivo", a primeira dos apps Android e Windows.

## Awin (14/12/2026)
Aprovado por ela em 14/12/2026. Fonte: `data/awin.json` (`awin_dados.py`, a cada 2 horas, segredo AWIN_API_TOKEN).
- Relatório executivo: nenhum bloco novo. Os totais continuam sendo TikTok Shop + Shopee; a linha de baixo dos cartões "Cliques 7 dias", "Pedidos", "Vendas (GMV)" e "Comissão" ganha "· Awin N" (cliques 7 dias; vendas, valor e comissão 30 dias).
- Painel geral: cartão "Awin · lojas parceiras" logo depois de Cliques por origem / Vendas: cliques hoje, 7 e 30 dias, vendas e comissão 30 dias (pendente e confirmada), cliques e vendas por loja e vendas vindas da página Arno (clickref pagina-arno). Sem token ou sem dado = "Awin sem dado hoje".
- Linha "Loja Arno (Awin)" na tabela Redes do executivo (14/12/2026, pedido dela): cliques nos links de afiliado da Arno em 7 dias. Vai em `data/executivo.json` (redes), então os apps mostram sem atualizar o app. O botão Atualizar e a rotina de 2 em 2 horas (atualizar.yml) também releem a Awin.
- Cliques nos links curtos da página (Bitly e TinyURL) não entram: o plano grátis do Bitly não libera os números pela API (erro UPGRADE_REQUIRED em 14/12/2026) e o TinyURL não foi lido.

## Paleta única, Views com 6 redes e página de vendas (14/12/2026)
Pedidos dela em 14/12/2026:
- **Paleta única** em todos os relatórios e apps, sempre com legenda: TikTok preto `#111111`, Instagram rosa `#E1306C`, YouTube vermelho `#E52D27`, Facebook azul `#1877F2`, Threads amarelo `#F2B400`, Pinterest verde `#2E9E44`. As cores ficam em `paleta.py` (relatórios) e em `CORES_REDE` (`app/src/app.js` e `docs/app.js`). Títulos usam o vinho `#43122A`, para não confundir com o rosa do Instagram.
- **Ordem do Telegram**: executivo > painel geral > **Vendas** (página própria, `render_vendas.py`, no formato da aba Vendas dos apps: total das 2 lojas, TikTok Shop e Shopee com pedidos, GMV, comissão, reembolsos e produtos, e o cartão da Awin) > inspiração do nicho > nosso público > carrosséis do Instagram.
- **Painel geral**: a seção Views tem os números de cada uma das 6 redes (o antigo cartão "Pinterest e Threads" do Nosso público entrou aqui) e uma barra por vídeo somando TikTok, Instagram, YouTube, Facebook, Threads e Pinterest, cada parte na cor da rede (`data/videos_hist.json`, gravado por `hist_videos.py`). Facebook não informa views por vídeo (falta a permissão de insights da Meta): aparece "–". Cliques por origem: cada barra na cor da rede de onde veio o clique. Vendas e Awin saíram do painel geral e foram para a página de Vendas.
- **Executivo**: Top 3 soma as 6 redes, em barras empilhadas com legenda; a tabela de redes tem o quadradinho da cor de cada rede.
- **Apps (1.8.0)**: a aba Executivo mostra a mesma imagem do Telegram (publicada no branch `imagens` pelo envio ao Telegram e pelo botão Atualizar; toque para ampliar). A aba Views segue o formato do painel geral, com as mesmas cores e legenda.
- **Ficam como estão** (pedido dela): as páginas "Inspiração do nicho" (`render2.py`) e "Carrosséis do Instagram" (`render_carrossel.py`). Não mudar layout, cores nem conteúdo delas.

## Painel geral dividido (14/12/2026, pedido dela com riscos na imagem)
Ordem das páginas no Telegram: Executivo > Views (painel geral, só a parte de cima: resumo, seguidores das 6 redes, Views com barras somando as 6 redes, YouTube por dia, Facebook) > Cliques por plataforma (render_cliques.py) > Vendas (render_vendas.py, TikTok Shop + Shopee + Awin só aqui) > Abandono e retenção (render_abandono.py, todos os vídeos com dado: Instagram abandono nos 3 s, TikTok tempo médio) > Inspiração do nicho (render2.py sem mudança + cartão "Insights de outros influencers" grudado embaixo por inspiracao_insights.py) > Nosso público > Carrosséis do Instagram (sem mudança).
"Próximos posts" saiu do painel: a aba Agenda dos apps já mostra.
Nos apps: aba Retenção mostra todos os vídeos (Instagram em rosa, TikTok em preto), as outras abas já seguem a mesma divisão.
paginar.py: cartão maior que a página é cortado numa faixa clara entre linhas, nunca no meio de um texto.

## PADRÃO APROVADO EM 14/12/2026 (manter fixo)
Ela aprovou as 10 páginas e o app 1.8.0 e pediu: "aplique as modificações e faça manter neste formato atual". Este é o formato fixo dos relatórios do Telegram e dos apps (Windows e Android) daqui em diante: ordem das páginas, paleta única por rede, legenda, divisão do painel geral e conteúdo de cada página como descrito nas duas seções acima. Mudanças só com ela, combinadas antes.

## Taxa de cliques por views e fim dos carrosséis (26/12/2026, pedido dela)
- **Aba nova "Taxa de cliques" nos apps (Windows 1.9.0 e Android)**: quadro com todas as redes (TikTok, Instagram, YouTube, Facebook, Threads, Pinterest e o total), duas colunas: Semana = cliques ÷ views dos últimos 7 dias fechados; Mês = cliques ÷ views dos últimos 30 dias fechados (o contador de cliques começou em 02/12/2026). Cada célula mostra a taxa em % e "cliques / views".
- Fonte: `data/ctr.json`, gravado por `ctr_dados.py` (atualizar.yml a cada 2 horas e telegram.yml). Views da conta inteira por dia em `data/views_redes.json`: Instagram pela API da Meta, YouTube pela API do Google (diferença do total do canal de um dia para o outro), Threads pela API do Threads, TikTok, Facebook e Pinterest pelo Metricool (`data/metricool/views.json`, gravado pela rotina das 6h40 com TKEV12, IGEV05, FBEV49, PIEV01 e THEV11). Cliques por dia e por origem em `data/cliques_dia.json` (Worker). Cada rede conta só os dias que já têm views; testes fora; vitrine só no total.
- **Carrosséis do Instagram saíram do relatório do Telegram**: `render_carrossel.py` não é mais gerado nem enviado, e `carrossel_dados.py` não roda mais sozinho (só manual). A página "Carrosséis do Instagram" deixa de fazer parte da ordem fixa.
