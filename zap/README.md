# Zap Chic (WhatsApp, código aberto, NÃO oficial)

Fase 1: postar no Status do WhatsApp. Próximas fases: responder mensagens por palavra-chave (estilo ManyChat) e avisos em grupos.

## Aviso importante
Usa o protocolo do WhatsApp Web (biblioteca Baileys). Isso não é permitido pelas regras do WhatsApp e o número pode ser banido.
Use um número reserva, com limite de 5 Status por dia (padrão) e pausas aleatórias entre envios.

## Como funciona
1. O programa fica ligado 24 horas num servidor (não pode rodar no GitHub Actions nem no Worker).
2. Você abre o painel (endereço do servidor + `?k=SUA_SENHA`) e lê o QR com o celular (WhatsApp, Aparelhos conectados).
3. Pelo painel, você posta Status de texto, imagem ou vídeo (link público do arquivo).
4. Opcional: variável `AGENDA_URL` apontando para um JSON com posts agendados:
   `[{"id":"v20","quando":"2026-12-06T17:30:00-03:00","tipo":"video","url":"https://...mp4","legenda":"texto"}]`

## Variáveis
- `PANEL_KEY` (obrigatória): senha do painel
- `MAX_STATUS_DIA` (padrão 5), `DATA_DIR` (padrão ./data; no servidor use um disco permanente), `PORT`, `AGENDA_URL`

## Rodar
`npm install && PANEL_KEY=sua-senha npm start`, ou com Docker (`Dockerfile` incluído; monte um volume em `/data`).
O Status só é visto por quem está na lista de contatos sincronizada (aparece no painel).
