# Links rastreáveis da Sertaneja Chic

Base: https://sertaneja-tiktok.sertanejachic.workers.dev/?o=ORIGEM
A página mostra os botões TikTok Shop e Shopee; cada clique é contado por origem e destino
(Worker Cloudflare, rota /go/ORIGEM/DESTINO). O relatório de cliques chega ao Telegram todo dia (cliques.yml).

| Onde usar | Link |
|---|---|
| Bio do Instagram | .../?o=ig-bio |
| Comentário fixado e respostas no Instagram | .../?o=ig-comentario |
| Descrição e comentário no YouTube | .../?o=yt-descricao e .../?o=yt-comentario |
| Pins do Pinterest | .../?o=pin |
| Bio e comentários do TikTok | .../?o=tt-bio e .../?o=tt-comentario |
| Shopee Vídeo | .../?o=shopee-video |
| WhatsApp (futuro) | .../?o=whatsapp |

Regras: origem só com letras minúsculas, números, - e _ (até 40). Cliques de robôs e pré-visualizações não são contados.
Limite: o clique mostra a origem e o destino, não a venda. Vendas continuam vindo dos relatórios do TikTok Shop e da Shopee.
Para o app e o relatório: use uma origem por lugar, sem repetir.
