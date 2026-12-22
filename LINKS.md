# Links rastreáveis da Sertaneja Chic

Regra: todas as redes sociais levam a venda para a vitrine do TikTok Shop. Não existe página de escolha.
A Shopee fica só para vídeos postados no Shopee Vídeo.

Base: https://sertaneja-tiktok.sertanejachic.workers.dev

| Onde usar | Link | Vai para |
|---|---|---|
| Bio do Instagram | /?o=ig-bio | TikTok Shop |
| Comentários e respostas no Instagram | /?o=ig-comentario | TikTok Shop |
| Descrição no YouTube | /?o=yt-descricao | TikTok Shop |
| Comentários e respostas no YouTube | /?o=yt-comentario | TikTok Shop |
| Pins do Pinterest | /?o=pin | TikTok Shop |
| Bio do TikTok | /?o=tt-bio | TikTok Shop |
| Comentários e respostas no TikTok | /?o=tt-comentario | TikTok Shop |
| Threads (posts e respostas) | /?o=threads | TikTok Shop |
| WhatsApp (futuro) | /?o=whatsapp | TikTok Shop |
| Shopee Vídeo (só aqui) | /go/shopee-video/shopee | Shopee |

Cada clique é contado por dia, origem e destino (rota /go/ORIGEM/DESTINO). O relatório de cliques vai ao Telegram todo dia (cliques.yml).
Origem: letras minúsculas, números, - e _ (até 40). Robôs e pré-visualizações não são contados.
Limite: o clique mostra origem e destino, não a venda. Vendas vêm dos relatórios do TikTok Shop e da Shopee.

## Links curtos (recomendado)
Com domínio próprio apontado para o Worker (ex.: SEUDOMINIO.com.br), ou direto no workers.dev:

| Lugar | Link curto | Origem contada | Vai para |
|---|---|---|---|
| Bio do Instagram | /ig | ig-bio | TikTok Shop |
| Comentários no Instagram | /igc | ig-comentario | TikTok Shop |
| Descrição no YouTube | /yt | yt-descricao | TikTok Shop |
| Comentários no YouTube | /ytc | yt-comentario | TikTok Shop |
| Pins do Pinterest | /pin | pin | TikTok Shop |
| Bio do TikTok | /tt | tt-bio | TikTok Shop |
| Comentários no TikTok | /ttc | tt-comentario | TikTok Shop |
| Threads (posts e respostas) | /th | threads | TikTok Shop |
| Posts da Página do Facebook | /fb | fb-post | TikTok Shop |
| Comentários no Facebook | /fbc | fb-comentario | TikTok Shop |
| WhatsApp (futuro) | /zap | whatsapp | TikTok Shop |
| Shopee Vídeo (só aqui) | /shopee | shopee-video | Shopee |

Domínio próprio: Cloudflare, Workers, sertaneja-tiktok, Settings, Domains & Routes, Add, Custom domain.
O domínio precisa estar na Cloudflare (DNS). Os links longos (?o=) continuam funcionando.

## Links por produto (desde 16/12/2026)
Formato: `/p/PRODUTO/REDE` (ex.: `/p/fatiador/ig`). Leva direto ao link de afiliado do produto.
A lista de produtos fica num repositório **privado** à parte; aqui não há nenhum link de produto.
No relatório, o clique soma na origem da rede (yt → YouTube comentários, ig → Instagram comentários,
fb → Facebook posts, th → Threads, pin → Pinterest, tt → TikTok comentários, zap → WhatsApp, sv → Shopee Vídeo),
sem separar por produto. Produto sem cadastro cai na vitrine do TikTok Shop.

## Vídeos agendados levam à Shopee (desde 22/12/2026, pedido dela)
Todo vídeo agendado no YouTube, Instagram, Facebook, Threads e Pinterest leva ao link da Shopee do produto: `/p/PRODUTO-shopee/REDE`
(yt, ig, fb, th, pin; o clique conta pela rede). `/p/PRODUTO/REDE` leva ao TikTok Shop e não vai mais nessas redes.
Exceção: vídeos no próprio TikTok usam o carrinho do TikTok, sem link curto. Produto sem versão Shopee: pedir o link a ela antes.
(O Facebook já seguia essa regra desde 21/12.) Os links da bio não mudam.

Vitrines por rede (formato simples desde 22/12/2026): /go/REDE/LOJA, com REDE = ig, yt, fb, th, pin ou tt e LOJA = shopee ou tiktok.
Cada clique conta pela rede e pela loja. Os links antigos (/go/ig-comentario/shopee, bio /ig etc.) continuam funcionando.

## Anúncios pagos (desde 19/12/2026)
Final `fba` (anúncio no Facebook) ou `iga` (anúncio no Instagram), ex.: `/p/copo/fba`.
O clique leva ao produto como os outros, mas fica **fora** da soma por origem do relatório diário,
para não misturar cliques pagos com a taxa de cliques orgânica. Ele aparece só no banco privado
(cliques por produto, origem `anuncio-fb` ou `anuncio-ig`).
