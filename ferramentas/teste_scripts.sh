#!/bin/bash
# Roda os scripts que saíram do Windsor numa cópia do repositório, SEM a chave do Windsor (como depois de 28/12),
# e guarda só o registro em data/teste_scripts.txt. Nada vai ao Telegram nem ao ar.
set +e
raiz=$(pwd); tmp=$(mktemp -d); cp -r . "$tmp/r"; cd "$tmp/r"; unset WINDSOR_API_KEY
log="$raiz/data/teste_scripts.txt"; : > "$log"
for s in abandono.py carrossel_dados.py ao_vivo.py; do
  echo "== $s" >> "$log"; timeout 600 python3 "$s" 2>&1 | grep -v -i "token\|access" | tail -n 12 >> "$log"
done
echo "== resumo dos arquivos" >> "$log"
python3 - >> "$log" 2>&1 <<'PY'
import json
a=json.load(open('data/abandono.json')); print('abandono IG', len(a['instagram']), 'TikTok', len(a['tiktok']), a['resumo'])
c=json.load(open('data/carrossel.json')); print('carrosseis', c['carrosseis']['posts'], 'views', c['carrosseis']['views'])
v=json.load(open('data/ao_vivo.json')); print('ao_vivo fontes', v['fontes'], 'erros', v['erros'], 'videos', len(v.get('videos',[])), 'seguidores', {k:x['now'] for k,x in v.get('followers',{}).items()})
PY
cat "$log"
