#!/usr/bin/env python3
"""Ensaio: que preços do Cardmarket se conseguem obter automaticamente para os Toploaders.

Só lê. Não altera preços, geradores nem páginas. Fontes: a API pública da TCGdex e os
ficheiros de guia de preços e catálogo que o Cardmarket publica para descarga.
Uso: python3 fonte/precos/ensaio_precos.py [relatorio.json]
"""
import json
import re
import statistics
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARTAS = RAIZ / "fonte" / "toploaders" / "cards_toploaders.json"
TCGDEX = "https://api.tcgdex.net/v2"
CM_BASE = "https://downloads.s3.cardmarket.com/productCatalog"
CM_GUIA = CM_BASE + "/priceGuide/price_guide_6.json"
CM_CATALOGO = CM_BASE + "/productList/products_singles_6.json"
PAUSA = 0.25
CAMPOS = ["low", "trend", "avg", "avg1", "avg7", "avg30"]
CANDIDATOS = ["low", "trend", "avg7", "avg30"]

# Coleções cujo nome no CollectHolo difere do nome na TCGdex (identificadores a tentar).
ALIASES_EN = {
    "30th Celebration Classic Collection": ["cel30cc", "cel30c", "30th-cc"],
    "30th Celebration": ["cel30", "30th"],
    "SWSH Black Star Promos": ["swshp"],
    "SM Black Star Promos": ["smp"],
    "Scarlet & Violet Black Star Promos": ["svp"],
    "Mega Evolution Black Star Promos": ["mep"],
    "McDonald's Collection 2024": ["2024sv", "mcd24"],
    "151": ["sv03.5"],
    "Pokémon GO": ["swsh10.5"],
}
# Nomes japoneses, para confirmar a carta (a TCGdex japonesa não traz nomes ingleses).
NOMES_JA = {
    "umbreon": "ブラッキー", "charizard": "リザードン", "dragonite": "カイリュー",
    "maractus": "マラカッチ", "skwovet": "ホシガリス", "timburr": "ドッコラー",
    "lopunny": "ミミロップ", "raticate": "ラッタ", "giovanni": "サカキ", "dugtrio": "ダグトリオ",
}
# Cartas que a TCGdex não tem: identificador do Cardmarket escolhido à mão no catálogo (expansão
# 6601, a mesma das cartas 30th Celebration que a TCGdex identifica). POR CONFIRMAR pelo dono.
IDS_MANUAIS = {
    ("30th Celebration Classic Collection", "50/185"): 907965,
    ("30th Celebration Classic Collection", "106/105"): 907944,
    ("30th Celebration Classic Collection", "19/109"): 907947,
}


def pedir(url, tentativas=3):
    """Devolve (dados, erro, cabeçalhos). Um 4xx não se repete."""
    erro = "sem resposta"
    for i in range(tentativas):
        time.sleep(PAUSA)
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": "binder-pokemon-ensaio/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(pedido, timeout=60) as r:
                return json.load(r), None, dict(r.headers)
        except urllib.error.HTTPError as e:
            erro = f"HTTP {e.code}"
            if e.code < 500 and e.code != 429:
                break
        except Exception as e:  # rede ou JSON inválido
            erro = f"{type(e).__name__}: {e}"
        time.sleep(2 * (i + 1))
    return None, erro, {}


def simples(texto):
    t = unicodedata.normalize("NFD", str(texto))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]", "", t)


def num(texto):
    t = str(texto).split("/")[0].strip().upper()
    m = re.fullmatch(r"([A-Z]*)0*(\d+)([A-Z]*)", t)
    return "".join(m.groups()) if m else t


def codigo_imagem(carta):
    m = re.search(r"/cards(?:-jp)?/(.+?)/(?:small|large)\.", carta.get("imagem", ""))
    if not m:
        return ""
    return m.group(1).split("--")[0].rsplit("-", 1)[0]


def ids_do_codigo(codigo, jp):
    """Identificadores prováveis na TCGdex a partir do código que vem no caminho da imagem."""
    c = codigo.replace("_ja", "")
    ids = [c]
    if jp:
        ids.append(re.sub(r"^swsh", "s", c))
    m = re.fullmatch(r"(sv|me|swsh|sm)(\d+)(pt5)?", c)
    if m:
        serie, n, meio = m.groups()
        sufixo = ".5" if meio else ""
        ids += [f"{serie}{int(n):02d}{sufixo}", f"{serie}{int(n)}{sufixo}"]
    return ids


def candidatos_set(carta, sets, lingua):
    por_id = {s["id"].lower(): s["id"] for s in sets}
    achados = []
    if lingua == "en":
        nome = simples(carta["colecao"])
        achados += [s["id"] for s in sets if simples(s.get("name", "")) == nome]
        achados += [por_id[a.lower()] for a in ALIASES_EN.get(carta["colecao"], []) if a.lower() in por_id]
    achados += [por_id[i.lower()] for i in ids_do_codigo(codigo_imagem(carta), lingua == "ja") if i.lower() in por_id]
    return list(dict.fromkeys(achados))


def nome_confere(carta, achada, lingua):
    nome = achada.get("name", "")
    if lingua == "en":
        a, b = simples(carta["nome"]), simples(nome)
        return a == b
    return any(k in simples(carta["nome"]) and v in nome for k, v in NOMES_JA.items())


def por_numero_direto(carta, lingua, sid):
    """Quando a lista da coleção vem vazia ou a coleção não está na lista: pede a carta pelo identificador."""
    n = str(carta["numero"]).split("/")[0]
    erro = "sem resposta"
    for local in dict.fromkeys([n, n.lstrip("0"), n.lstrip("0").zfill(3)]):
        completa, erro, _ = pedir(f"{TCGDEX}/{lingua}/cards/{urllib.parse.quote(sid + '-' + local)}")
        if completa and nome_confere(carta, completa, lingua):
            return completa, None
        if completa:
            return None, f"nome não confere em {completa.get('id')}: {completa.get('name')!r}"
    return None, f"pedido direto {sid}-{n}: {erro}"


def procurar(carta, sets, cache):
    lingua = "ja" if carta["lingua"] == "JP" else "en"
    ids = candidatos_set(carta, sets[lingua], lingua)
    motivos = []
    if not ids:
        motivos.append(f"coleção fora da lista da TCGdex ({lingua}); código da imagem {codigo_imagem(carta)!r}")
        for sid in ids_do_codigo(codigo_imagem(carta), lingua == "ja"):
            achada, motivo = por_numero_direto(carta, lingua, sid.upper() if lingua == "ja" else sid)
            if achada:
                return achada, None
            motivos.append(motivo)
    for sid in ids:
        chave = (lingua, sid)
        if chave not in cache:
            cache[chave] = pedir(f"{TCGDEX}/{lingua}/sets/{urllib.parse.quote(sid)}")[:2]
        dados, erro = cache[chave]
        if not dados:
            motivos.append(f"coleção {sid}: {erro}")
            continue
        if not dados.get("cards"):
            achada, motivo = por_numero_direto(carta, lingua, sid)
            if achada:
                return achada, None
            motivos.append(f"coleção {sid} sem cartas na lista; {motivo}")
            continue
        iguais = [c for c in dados.get("cards", []) if num(c.get("localId", "")) == num(carta["numero"])]
        if not iguais:
            motivos.append(f"coleção {sid} sem o número {carta['numero']} ({len(dados.get('cards', []))} cartas listadas)")
            continue
        completa, erro, _ = pedir(f"{TCGDEX}/{lingua}/cards/{urllib.parse.quote(iguais[0]['id'])}")
        if not completa:
            motivos.append(f"carta {iguais[0]['id']}: {erro}")
            continue
        if not nome_confere(carta, completa, lingua):
            motivos.append(f"nome não confere em {completa.get('id')}: {completa.get('name')!r}")
            continue
        return completa, None
    return None, "; ".join(motivos)


def valido(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def nome_base(nome):
    return simples(str(nome).split("[")[0])


def main():
    saida = Path(sys.argv[1] if len(sys.argv) > 1 else "ensaio_toploaders.json")
    cartas = json.loads(CARTAS.read_text(encoding="utf-8"))

    sets, erros_sets = {}, {}
    for lingua in ("en", "ja"):
        dados, erro, _ = pedir(f"{TCGDEX}/{lingua}/sets")
        sets[lingua] = dados or []
        if erro:
            erros_sets[lingua] = erro
    if not sets["en"]:
        sys.exit(f"A TCGdex não respondeu: {erros_sets}")

    cm, guia, catalogo = {}, {}, {}
    for nome, url, chave in (("guia", CM_GUIA, "priceGuides"), ("catalogo", CM_CATALOGO, "products")):
        dados, erro, cab = pedir(url, 2)
        linhas = dados.get(chave, []) if isinstance(dados, dict) else []
        cm[nome] = {"url": url, "erro": erro, "linhas": len(linhas),
                    "criado": dados.get("createdAt") if isinstance(dados, dict) else None,
                    "ultima_modificacao": cab.get("Last-Modified"),
                    "campos": sorted(linhas[0]) if linhas else []}
        indice = {x.get("idProduct"): x for x in linhas}
        if nome == "guia":
            guia = indice
        else:
            catalogo = indice

    cache, resultados = {}, []
    for carta in cartas:
        r = {k: carta.get(k) for k in ("pagina", "bolsa", "nome", "colecao", "numero", "lingua", "preco_eur")}
        r["codigo_imagem"] = codigo_imagem(carta)
        achada, motivo = procurar(carta, sets, cache)
        r["encontrada"] = achada is not None
        r["motivo"] = motivo
        precos = None
        if achada:
            precos = (achada.get("pricing") or {}).get("cardmarket")
            r["tcgdex"] = {"id": achada.get("id"), "nome": achada.get("name"), "raridade": achada.get("rarity"),
                           "variantes": achada.get("variants"), "variantes_detalhe": achada.get("variants_detailed"),
                           "cardmarket": precos}
            if not precos:
                r["motivo"] = "carta encontrada sem bloco de preços do Cardmarket"
            elif not any(valido(precos.get(c)) or valido(precos.get(c + "-holo")) for c in CAMPOS):
                r["motivo"] = "bloco do Cardmarket sem nenhum preço"
        r["com_preco"] = bool(precos) and any(valido(precos.get(c)) or valido(precos.get(c + "-holo")) for c in CAMPOS)
        idp = (precos or {}).get("idProduct")
        # Nas inglesas, o nome do produto traz os ataques entre parênteses: têm de existir na carta.
        if achada and idp in catalogo and carta["lingua"] == "EN":
            m = re.search(r"\[(.*)\]", catalogo[idp].get("name", ""))
            ataques = [simples(a.get("name", "")) for a in achada.get("attacks") or []]
            if m and ataques:
                do_produto = [simples(x) for x in m.group(1).split("|")]
                r["ataques_conferem"] = any(a in do_produto for a in ataques)
        manual = IDS_MANUAIS.get((carta["colecao"], carta["numero"]))
        if not r["com_preco"] and manual in catalogo:
            r["manual"] = {"idProduct": manual, "produto": catalogo[manual], "guia": guia.get(manual)}
        if idp:
            prod, linha = catalogo.get(idp), guia.get(idp)
            r["cardmarket_ficheiros"] = {"idProduct": idp, "produto": prod, "guia": linha}
            if prod:
                iguais = [p for p in catalogo.values() if p.get("idExpansion") == prod.get("idExpansion")
                          and nome_base(p.get("name")) == nome_base(prod.get("name"))]
                r["cardmarket_ficheiros"]["mesmo_nome_na_expansao"] = [
                    {"idProduct": p["idProduct"], "name": p.get("name"), "trend": (guia.get(p["idProduct"]) or {}).get("trend"),
                     "low": (guia.get(p["idProduct"]) or {}).get("low")} for p in iguais]
        elif catalogo:
            # Sem identificador: quantos produtos do catálogo têm este nome (os mais recentes primeiro).
            iguais = sorted((p for p in catalogo.values() if nome_base(p.get("name")) == simples(carta["nome"])),
                            key=lambda p: str(p.get("dateAdded")), reverse=True)
            r["catalogo_por_nome"] = {"total": len(iguais), "recentes": [
                {**{k: p.get(k) for k in ("idProduct", "name", "idExpansion", "dateAdded")},
                 "trend": (guia.get(p.get("idProduct")) or {}).get("trend"),
                 "low": (guia.get(p.get("idProduct")) or {}).get("low")} for p in iguais[:8]]}
        resultados.append(r)

    # Campos candidatos: o normal, o "-holo" e "auto" (o normal e, se faltar, o "-holo").
    def valor(r, campo, variante):
        p = (r.get("tcgdex") or {}).get("cardmarket") or {}
        a, b = p.get(campo), p.get(campo + "-holo")
        if variante == "normal":
            return a if valido(a) else None
        if variante == "holo":
            return b if valido(b) else None
        return a if valido(a) else (b if valido(b) else None)

    resumo = {}
    for lingua in ("EN", "JP", "Todas"):
        grupo = [r for r in resultados if lingua in ("Todas", r["lingua"])]
        bloco = {"cartas": len(grupo), "encontradas": sum(r["encontrada"] for r in grupo),
                 "com_preco": sum(r["com_preco"] for r in grupo),
                 "com_preco_manual": sum(bool((r.get("manual") or {}).get("guia")) for r in grupo),
                 "ataques_nao_conferem": [f"{r['nome']} {r['colecao']} {r['numero']}" for r in grupo if r.get("ataques_conferem") is False],
                 "com_idProduct": sum("cardmarket_ficheiros" in r for r in grupo), "campos": {}}
        for campo in CANDIDATOS:
            for variante in ("normal", "holo", "auto"):
                pares = [(valor(r, campo, variante), r["preco_eur"], r) for r in grupo]
                pares = [(v, a, r) for v, a, r in pares if v is not None and valido(a)]
                if not pares:
                    continue
                abs_ = [abs(v - a) for v, a, _ in pares]
                rel = [abs(v - a) / a * 100 for v, a, _ in pares]
                pior = max(pares, key=lambda x: abs(x[0] - x[1]))
                bloco["campos"][f"{campo} ({variante})"] = {
                    "n": len(pares),
                    "dif_mediana_eur": round(statistics.median(abs_), 2),
                    "dif_maxima_eur": round(max(abs_), 2),
                    "dif_mediana_pct": round(statistics.median(rel), 1),
                    "desvio_mediano_com_sinal_eur": round(statistics.median(v - a for v, a, _ in pares), 2),
                    "dentro_de_25_pct": sum(x <= 25 for x in rel),
                    "soma_fonte_eur": round(sum(v for v, _, _ in pares), 2),
                    "soma_atual_eur": round(sum(a for _, a, _ in pares), 2),
                    "pior_carta": f"{pior[2]['nome']} {pior[2]['colecao']} {pior[2]['numero']}: {pior[0]} contra {pior[1]}",
                }
        resumo[lingua] = bloco

    relatorio = {"gerado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "erros_listas_tcgdex": erros_sets, "cardmarket_ficheiros": cm, "resumo": resumo,
                 "cartas": resultados,
                 "colecoes_tcgdex_recentes": {l: [{"id": s["id"], "name": s.get("name")} for s in sets[l][-40:]] for l in sets}}
    saida.write_text(json.dumps(relatorio, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print("Ficheiros do Cardmarket:", json.dumps(cm, ensure_ascii=False))
    for r in resultados:
        p = (r.get("tcgdex") or {}).get("cardmarket") or {}
        campos = " ".join(f"{k}={v}" for k, v in p.items() if k != "unit" and v not in (None, 0))
        print(f"{'OK ' if r['com_preco'] else 'SEM'} {r['lingua']} p{r['pagina']}b{r['bolsa']} {r['nome']} | {r['colecao']} {r['numero']}"
              f" | atual {r['preco_eur']} | {campos or r['motivo']}")
    for lingua, b in resumo.items():
        print(f"\n== {lingua}: {b['cartas']} cartas, {b['encontradas']} encontradas, {b['com_preco']} com preço, {b['com_idProduct']} com idProduct,"
              f" {b['com_preco_manual']} só por identificador manual; ataques não conferem: {b['ataques_nao_conferem']}")
        for nome, e in b["campos"].items():
            print(f"  {nome}: n={e['n']} mediana {e['dif_mediana_eur']} EUR ({e['dif_mediana_pct']}%), máxima {e['dif_maxima_eur']} EUR,"
                  f" desvio {e['desvio_mediano_com_sinal_eur']}, até 25%: {e['dentro_de_25_pct']}, soma {e['soma_fonte_eur']} contra {e['soma_atual_eur']}")


if __name__ == "__main__":
    main()
