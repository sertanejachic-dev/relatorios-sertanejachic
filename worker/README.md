# Worker de vendas do TikTok Shop

Código em `worker.js` (Cloudflare Worker). Lê os pedidos e comissões da conta de criadora
pela API oficial `POST /affiliate_creator/202410/orders/search` (escopo `creator.affiliate_collaboration.read`).

## Instalar
1. Cloudflare > Workers & Pages > `sertaneja-tiktok` > **Edit code**: cole o conteúdo de `worker.js` e **Deploy**.
2. Settings > Bindings: KV namespace, variável `TOKENS` (já feito).
3. Settings > Variables and secrets > **Add** (tipo **Secret**): `APP_KEY`, `APP_SECRET`, `SYNC_KEY`
   (`SYNC_KEY` = uma senha longa inventada por você, 32+ caracteres).
4. Settings > Triggers > **Cron Triggers**: `0 9 * * *` (mantém o token renovado).
5. Settings > Observability: desligue **Persist logs** (por precaução).

## Autorizar (uma vez)
Abra no navegador `https://sertaneja-tiktok.sertanejachic.workers.dev/auth?k=SUA_SYNC_KEY`
e aprove com a conta de criadora. A página final deve dizer "Autorizado com sucesso".

## GitHub
Secrets do repositório: `WORKER_URL` (`https://sertaneja-tiktok.sertanejachic.workers.dev`) e `WORKER_SYNC_KEY` (= `SYNC_KEY`).
O workflow `vendas.yml` roda todo dia e manda o resumo ao Telegram. Nada de vendas é gravado no repositório.

## Rotas
- `/auth?k=` inicia a autorização · `/callback` recebe o código
- `/status` (Bearer) estado do token, sem mostrar valores
- `/vendas?dias=30` (Bearer) totais por período e por produto. Com `&debug=1` mostra o formato dos valores da primeira venda.
