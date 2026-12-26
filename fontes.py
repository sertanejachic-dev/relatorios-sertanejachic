#!/usr/bin/env python3
"""Fontes de dados SEM o Windsor (26/12/2026, pedido dela: "tem que achar um jeito gratuito ou com as
ferramentas que ja possuimos").

ler(conector, campos, dias) devolve linhas no MESMO formato da API REST do Windsor
(https://connectors.windsor.ai/<conector>?fields=...), para os scripts antigos seguirem iguais:
- instagram      -> API oficial da Meta (segredo INSTAGRAM_TOKEN, ja usado nos comentarios e no Facebook)
- youtube        -> API do YouTube (segredo YOUTUBE_API_KEY, ja usado nos inscritos)
- tiktok_organic -> arquivo data/metricool/tiktok.json, gravado pela rotina do Claude que le o Metricool
- threads        -> API do Threads (segredo THREADS_TOKEN), ou data/metricool/threads.json (rotina do Claude)
Se a fonte gratis falhar e ainda existir WINDSOR_API_KEY, usa o Windsor como reserva.
"""
import datetime, json, os, urllib.error, urllib.parse, urllib.request

FZ = datetime.timezone(datetime.timedelta(hours=-3))
IG_CONTA = "17841475618083089"
G = "https://graph.facebook.com/v21.0/"
TH = "https://graph.threads.net/v1.0/"


def _get(url, timeout=40):
    ult = None
    for espera in (0, 3, 8):
        if espera:
            import time; time.sleep(espera)
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                msg = json.load(e).get("error", {})
                msg = msg.get("message", "") if isinstance(msg, dict) else str(msg)
            except Exception:
                msg = ""
            ult = RuntimeError(f"HTTP {e.code}: {msg[:160]}")
            if e.code not in (429, 500, 502, 503, 504):
                raise ult
        except Exception as e:
            ult = e
    raise ult


def _data_local(ts):
    """'2026-12-25T21:29:56+0000' -> '2026-12-25' no fuso de Fortaleza/Sao Paulo."""
    s = str(ts or "").replace("Z", "+00:00").replace("+0000", "+00:00")
    try:
        t = datetime.datetime.fromisoformat(s)
        if t.tzinfo is None:
            t = t.replace(tzinfo=datetime.timezone.utc)
        return t.astimezone(FZ).date().isoformat()
    except Exception:
        return s[:10]


def _hoje():
    return datetime.datetime.now(FZ).date()


# ---------------- Instagram (Meta) ----------------
def _ig(path, **p):
    p["access_token"] = os.environ["INSTAGRAM_TOKEN"]
    return _get(G + path + "?" + urllib.parse.urlencode(p))


def _ig_insights(mid, metricas):
    out = {}
    try:
        for x in _ig(mid + "/insights", metric=",".join(metricas)).get("data", []):
            out[x["name"]] = (x.get("values") or [{}])[0].get("value")
        return out
    except Exception:
        pass
    for m in metricas:  # uma por vez se a lista inteira for recusada
        try:
            for x in _ig(mid + "/insights", metric=m).get("data", []):
                out[x["name"]] = (x.get("values") or [{}])[0].get("value")
        except Exception:
            pass
    return out


def instagram(campos, dias=30):
    campos = set(campos)
    if "followers_count" in campos and not campos & {"media_id", "media_views", "media_caption", "comment_id"}:
        n = _ig(IG_CONTA, fields="followers_count").get("followers_count")
        return [{"date": _hoje().isoformat(), "followers_count": n}] if n is not None else []
    limite = (_hoje() - datetime.timedelta(days=dias)).isoformat()
    posts, url = [], None
    pag = _ig(IG_CONTA + "/media", limit=50,
              fields="id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count")
    while True:
        for m in pag.get("data", []):
            posts.append(m)
        prox = pag.get("paging", {}).get("next")
        if not prox or not posts or _data_local(posts[-1].get("timestamp")) < limite or len(posts) > 400:
            break
        pag = _get(prox)
    precisa_ins = bool(campos & {"media_views", "media_reach", "media_saved", "media_shares",
                                 "media_reel_skip_rate", "media_reel_avg_watch_time"})
    linhas = []
    for m in posts:
        dia = _data_local(m.get("timestamp"))
        if dia < limite:
            continue
        reel = m.get("media_product_type") == "REELS"
        ins = {}
        if precisa_ins:
            mets = ["views", "reach", "saved", "shares"]
            if reel:
                mets += ["ig_reels_avg_watch_time", "reels_skip_rate"]
            ins = _ig_insights(m["id"], mets)
        skip = ins.get("reels_skip_rate")
        if skip is not None:
            skip = float(skip)
            if skip > 1:  # a Meta da em %, o Windsor dava em fracao (0,45); os scripts multiplicam por 100
                skip = skip / 100
        linhas.append({
            "date": dia, "media_id": m["id"], "media_caption": m.get("caption") or "",
            "media_type": "REELS" if reel else m.get("media_type"), "media_product_type": m.get("media_product_type"),
            "media_permalink": m.get("permalink"), "media_like_count": m.get("like_count"),
            "media_comments_count": m.get("comments_count"), "media_views": ins.get("views"),
            "media_reach": ins.get("reach"), "media_saved": ins.get("saved"), "media_shares": ins.get("shares"),
            "media_reel_avg_watch_time": ins.get("ig_reels_avg_watch_time"), "media_reel_skip_rate": skip,
        })
    return linhas


# ---------------- YouTube (API do Google) ----------------
def youtube(campos, dias=30):
    yk = os.environ["YOUTUBE_API_KEY"]
    api = "https://www.googleapis.com/youtube/v3/"
    c = _get(api + "channels?" + urllib.parse.urlencode({"part": "contentDetails", "forHandle": "SertanejaChic", "key": yk}))
    up = c["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    limite = (_hoje() - datetime.timedelta(days=dias)).isoformat()
    ids, tok = [], None
    while True:
        p = {"part": "contentDetails", "playlistId": up, "maxResults": 50, "key": yk}
        if tok:
            p["pageToken"] = tok
        pl = _get(api + "playlistItems?" + urllib.parse.urlencode(p))
        itens = pl.get("items", [])
        ids += [x["contentDetails"]["videoId"] for x in itens if _data_local(x["contentDetails"].get("videoPublishedAt")) >= limite]
        tok = pl.get("nextPageToken")
        if not tok or not itens or _data_local(itens[-1]["contentDetails"].get("videoPublishedAt")) < limite:
            break
    linhas = []
    for i in range(0, len(ids), 50):
        v = _get(api + "videos?" + urllib.parse.urlencode({"part": "snippet,statistics", "id": ",".join(ids[i:i + 50]), "key": yk}))
        for x in v.get("items", []):
            st, sn = x.get("statistics", {}), x.get("snippet", {})
            linhas.append({"date": _data_local(sn.get("publishedAt")), "video_id": x["id"], "video_title": sn.get("title"),
                           "published_at": sn.get("publishedAt"), "video_view_count": int(st.get("viewCount", 0)),
                           "video_like_count": int(st.get("likeCount", 0)), "video_comment_count": int(st.get("commentCount", 0))})
    return linhas


# ---------------- TikTok (Metricool, pela rotina do Claude) ----------------
# A rotina do Claude das 6h40 chama o Metricool (getAnalyticsDataByMetrics, brandId 8393597) e grava a resposta
# como veio em data/metricool/tiktok.json e data/metricool/threads.json: {"gerado_em": ISO, "resposta": {...}}.
# Metricas pedidas (nao mudar a ordem nao importa: o leitor usa o nome de cada coluna):
TIKTOK_METRICAS = ["TKEV07", "TKPO02", "TKPO03", "TKPO05", "TKPO07", "TKPO08", "TKPO09", "TKPO10", "TKPO15", "TKPO13"]
THREADS_METRICAS = ["THEV01", "THEV11", "THEV07", "THEV08", "THEV09", "THEV10",
                    "THPO02", "THPO03", "THPO04", "THPO06", "THPO07", "THPO08", "THPO09", "THPO10", "THPO11", "THPO13"]


def _metricool(caminho, max_horas=40):
    d = json.load(open(caminho, encoding="utf-8"))
    ger = datetime.datetime.fromisoformat(str(d["gerado_em"]).replace("Z", "+00:00"))
    if ger.tzinfo is None:
        ger = ger.replace(tzinfo=FZ)
    if datetime.datetime.now(datetime.timezone.utc) - ger > datetime.timedelta(hours=max_horas):
        raise RuntimeError(f"{caminho} velho ({d['gerado_em']})")
    r = d["resposta"]
    tabelas, pos = [], 0
    for h in r.get("headers", []):
        cols, n = h["columns"], h.get("rowCount", 0)
        tabelas.append([dict(zip(cols, linha)) for linha in r.get("rows", [])[pos:pos + n]])
        pos += n
    return tabelas


def _num(x, inteiro=True):
    try:
        v = float(x)
        return int(round(v)) if inteiro else v
    except Exception:
        return None


def _mc_ts(s):
    """'20261225212956' (fuso da marca, Fortaleza) -> '2026-12-25T21:29:56-03:00'."""
    s = str(s or "")
    if len(s) >= 14:
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}:{s[12:14]}-03:00"
    if len(s) >= 8:
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}T12:00:00-03:00"
    return s


def _mc_dia(s):
    s = str(s or "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}"


def tiktok_organic(campos, dias=30):
    tabelas = _metricool("data/metricool/tiktok.json")
    campos = set(campos)
    ev = next((t for t in tabelas if t and "evdate" in t[0]), [])
    po = next((t for t in tabelas if t and "TKPO02" in t[0]), [])
    if "total_followers_count" in campos and "video_id" not in campos:
        return sorted([{"date": _mc_dia(x["evdate"]), "total_followers_count": _num(x.get("TKEV07"))}
                       for x in ev if _num(x.get("TKEV07"))], key=lambda x: x["date"])
    limite = (_hoje() - datetime.timedelta(days=dias)).isoformat()
    linhas = []
    for x in po:
        ts = _mc_ts(x.get("TKPO02"))
        if ts[:10] < limite:
            continue
        url = str(x.get("TKPO03") or "").split("?")[0]
        cheio = _num(x.get("TKPO13"), False)
        linhas.append({"date": ts[:10], "video_id": url.rstrip("/").split("/")[-1] or url, "video_caption": x.get("TKPO05") or "",
                       "video_views_count": _num(x.get("TKPO07")), "video_likes": _num(x.get("TKPO08")),
                       "video_comments": _num(x.get("TKPO09")), "video_shares": _num(x.get("TKPO10")),
                       "video_average_time_watched": _num(x.get("TKPO15"), False),
                       "video_full_watched_rate": round(cheio * 100, 2) if cheio is not None else None})
    return linhas


# ---------------- Threads (API do Threads ou Metricool) ----------------
def _th(path, **p):
    p["access_token"] = os.environ["THREADS_TOKEN"]
    return _get(TH + path + "?" + urllib.parse.urlencode(p))


def threads(campos, dias=30):
    campos = set(campos)
    perfil = bool(campos & {"profile_followers_count", "profile_views", "profile_likes"})
    if os.environ.get("THREADS_TOKEN"):
        if perfil:
            hoje = _hoje()
            ini = int(datetime.datetime.combine(hoje - datetime.timedelta(days=dias), datetime.time(), FZ).timestamp())
            fim = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
            por_dia = {}
            r = _th("me/threads_insights", metric="views", since=ini, until=fim)
            for m in r.get("data", []):
                for v in m.get("values", []):
                    por_dia.setdefault(_data_local(v.get("end_time")), {})["profile_views"] = v.get("value")
            tot = _th("me/threads_insights", metric="likes,replies,reposts,quotes,followers_count", since=fim - 86400, until=fim)
            hoje_l = por_dia.setdefault(hoje.isoformat(), {})
            for m in tot.get("data", []):
                val = (m.get("total_value") or {}).get("value")
                hoje_l["profile_" + m["name"]] = val
            return [dict(date=k, **v) for k, v in sorted(por_dia.items())]
        limite = (_hoje() - datetime.timedelta(days=dias)).isoformat()
        linhas, pag = [], _th("me/threads", fields="id,text,media_type,timestamp,permalink", limit=50)
        while True:
            for p in pag.get("data", []):
                if _data_local(p.get("timestamp")) < limite:
                    pag = {}; break
                ins = {}
                try:
                    for x in _th(p["id"] + "/insights", metric="views,likes,replies,reposts,quotes,shares").get("data", []):
                        ins[x["name"]] = (x.get("values") or [{}])[0].get("value")
                except Exception:
                    pass
                linhas.append({"post_id": p["id"], "post_timestamp": p.get("timestamp"), "post_media_type": p.get("media_type"),
                               "post_text": p.get("text") or "", "post_permalink": p.get("permalink"),
                               "post_views": ins.get("views"), "post_likes": ins.get("likes"), "post_replies": ins.get("replies"),
                               "post_reposts": ins.get("reposts"), "post_shares": ins.get("shares")})
            prox = (pag.get("paging") or {}).get("next")
            if not prox:
                break
            pag = _get(prox)
        return linhas
    tabelas = _metricool("data/metricool/threads.json")
    ev = next((t for t in tabelas if t and "evdate" in t[0]), [])
    po = next((t for t in tabelas if t and "THPO02" in t[0]), [])
    if perfil:
        return sorted([{"date": _mc_dia(x["evdate"]), "profile_views": _num(x.get("THEV11")), "profile_likes": _num(x.get("THEV07")),
                        "profile_replies": _num(x.get("THEV08")), "profile_reposts": _num(x.get("THEV09")),
                        "profile_quotes": _num(x.get("THEV10")), "profile_followers_count": _num(x.get("THEV01"))} for x in ev],
                      key=lambda x: x["date"])
    return [{"post_id": x.get("THPO04") or x.get("THPO06"), "post_timestamp": _mc_ts(x.get("THPO02")), "post_media_type": x.get("THPO07"),
             "post_text": x.get("THPO03") or "", "post_views": _num(x.get("THPO08")), "post_likes": _num(x.get("THPO09")),
             "post_replies": _num(x.get("THPO10")), "post_reposts": _num(x.get("THPO11")), "post_shares": _num(x.get("THPO13")),
             "post_permalink": x.get("THPO06")} for x in po]


# ---------------- Threads: ler respostas, responder e publicar (API oficial, THREADS_TOKEN) ----------------
def _th_post(path, **p):
    p["access_token"] = os.environ["THREADS_TOKEN"]
    req = urllib.request.Request(TH + path, data=urllib.parse.urlencode(p).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("error", {}).get("message", "")
        except Exception:
            m = ""
        raise PermissionError(f"Threads {e.code}: {m[:200]}")


def threads_respostas(dias=30):
    """Comentarios (respostas de outras pessoas) nos nossos posts, no formato que o Windsor dava."""
    limite = (_hoje() - datetime.timedelta(days=dias)).isoformat()
    eu = _th("me", fields="id,username")
    posts, pag = [], _th("me/threads", fields="id,text,timestamp", limit=50)
    while True:
        novos = [p for p in pag.get("data", []) if _data_local(p.get("timestamp")) >= limite]
        posts += novos
        prox = (pag.get("paging") or {}).get("next")
        if not prox or len(novos) < len(pag.get("data", [])):
            break
        pag = _get(prox)
    linhas, textos = [], {}
    for p in posts:
        textos[p["id"]] = p.get("text") or ""
        try:
            conv = _th(p["id"] + "/conversation", fields="id,text,username,timestamp,replied_to,root_post", limit=100)
        except Exception as e:
            print("fontes: conversa do post nao lida:", str(e)[:120]); continue
        for r in conv.get("data", []):
            linhas.append({"reply_id": r["id"], "reply_username": r.get("username"), "reply_text": r.get("text") or "",
                           "reply_to_id": (r.get("replied_to") or {}).get("id"),
                           "reply_root_post_id": (r.get("root_post") or {}).get("id") or p["id"],
                           "reply_timestamp": r.get("timestamp")})
    return linhas, textos, eu


def threads_publicar(texto, responder_a=None):
    """Cria e publica um post de texto (ou uma resposta). Erro claro da Meta vira PermissionError;
    queda de rede no meio NAO deve ser repetida por quem chama (nunca publicar duas vezes)."""
    p = {"media_type": "TEXT", "text": texto}
    if responder_a:
        p["reply_to_id"] = responder_a
    cont = _th_post("me/threads", **p)
    import time; time.sleep(3)
    return _th_post("me/threads_publish", creation_id=cont["id"])


DIRETO = {"instagram": instagram, "youtube": youtube, "tiktok_organic": tiktok_organic, "threads": threads}


def windsor_rest(conector, campos, dias=30):
    q = urllib.parse.urlencode({"api_key": os.environ["WINDSOR_API_KEY"], "date_preset": f"last_{dias}d", "fields": ",".join(campos)})
    with urllib.request.urlopen(f"https://connectors.windsor.ai/{conector}?" + q, timeout=90) as r:
        return json.load(r).get("data", [])


def ler(conector, campos, dias=30):
    """Fonte gratis primeiro; Windsor so de reserva (enquanto existir a chave)."""
    erro = None
    try:
        linhas = DIRETO[conector](list(campos), dias)
        if linhas:
            print(f"fontes: {conector} pela fonte gratis ({len(linhas)} linhas)")
            return linhas
        erro = "vazio"
    except Exception as e:
        erro = f"{type(e).__name__}: {str(e)[:160]}"
    print(f"fontes: {conector} fonte gratis falhou ({erro})")
    if os.environ.get("WINDSOR_API_KEY"):
        try:
            linhas = windsor_rest(conector, campos, dias)
            print(f"fontes: {conector} pelo Windsor (reserva, {len(linhas)} linhas)")
            return linhas
        except Exception as e:
            print(f"fontes: {conector} Windsor tambem falhou ({type(e).__name__})")
    raise RuntimeError(f"{conector} sem dados ({erro})")


def ig_responder(comment_id, texto):
    """Resposta publica no proprio comentario do Instagram (API da Meta).
    So deixa cair para o Windsor quando a Meta RECUSA (erro claro); se a rede cair no meio, nao repete,
    para nunca responder duas vezes o mesmo comentario."""
    corpo = urllib.parse.urlencode({"message": texto, "access_token": os.environ["INSTAGRAM_TOKEN"]}).encode()
    req = urllib.request.Request(G + comment_id + "/replies", data=corpo, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e).get("error", {}).get("message", "")
        except Exception:
            m = ""
        raise PermissionError(f"Meta {e.code}: {m[:200]}")


if __name__ == "__main__":  # teste rapido: python3 fontes.py instagram
    import sys
    con = sys.argv[1] if len(sys.argv) > 1 else "instagram"
    cps = {"instagram": ["date", "media_id", "media_caption", "media_views", "media_reel_skip_rate"],
           "youtube": ["video_title", "published_at", "video_view_count"],
           "tiktok_organic": ["date", "video_id", "video_caption", "video_views_count"],
           "threads": ["post_id", "post_text", "post_views"]}[con]
    for x in ler(con, cps, 10)[:5]:
        print({k: (str(v)[:40] if isinstance(v, str) else v) for k, v in x.items()})
