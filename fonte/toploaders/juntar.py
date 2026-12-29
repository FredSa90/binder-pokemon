"""Cria e atualiza cards_toploaders.json.

A posição das cartas vem de disposicao.json (página e bolsa). Os dados do CollectHolo vêm dos
ficheiros dados_collectholo_*.json desta pasta, juntos por página e bolsa.
Uso: python3 fonte/toploaders/juntar.py ; depois python3 fonte/publicar.py
"""
import json
import re
from pathlib import Path

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "cards_toploaders.json"


def ler(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def carta_nova(pagina, bolsa, d):
    return {"secao": "Toploaders", "grupo": "Página %d" % pagina, "nome": d["nome"], "colecao": "",
            "colecao_codigo": "", "numero": "", "preco_eur": None, "dex": None, "starter_base": False,
            "starter_familia": False, "imagem": "", "ligacao": "", "raridade": "", "pagina": pagina,
            "bolsa": bolsa, "lingua": d.get("lingua", ""), "ref": d.get("ref", ""), "nota": ""}


def base():
    """Uma entrada por bolsa ocupada. O que já foi preenchido mantém-se enquanto a carta da bolsa for a mesma."""
    antigas = {(c["pagina"], c["bolsa"]): c for c in ler(SAIDA)} if SAIDA.exists() else {}
    cartas = {}
    for pagina, bolsas in enumerate(ler(PASTA / "disposicao.json")["paginas"], 1):
        assert len(bolsas) == 9, "a página %d não tem 9 bolsas" % pagina
        for bolsa, d in enumerate(bolsas, 1):
            if d is None:
                continue
            nova = carta_nova(pagina, bolsa, d)
            antiga = antigas.get((pagina, bolsa))
            if antiga and antiga.get("ref") == nova["ref"] and antiga.get("lingua") == nova["lingua"]:
                nova = antiga
            cartas[(pagina, bolsa)] = nova
    return cartas


def main():
    cartas = base()
    lidos, por_encontrar = {}, []
    for ficheiro in sorted(PASTA.glob("dados_collectholo_*.json")):
        for d in ler(ficheiro):
            pos = (int(d["pagina"]), int(d["bolsa"]))
            onde = "%s, página %d, bolsa %d" % (ficheiro.name, *pos)
            c = cartas.get(pos)
            if c is None:
                print("AVISO bolsa vazia na disposição, ignorado:", onde)
                continue
            if pos in lidos:
                print("AVISO bolsa repetida (também em %s), vale o último:" % lidos[pos], onde)
            lidos[pos] = ficheiro.name
            c["nota"] = str(d.get("nota") or "")
            if d.get("encontrado") is not True:
                por_encontrar.append("%s (%s): %s" % (onde, c["nome"], c["nota"]))
                continue
            for campo in ("nome", "colecao", "numero", "raridade"):
                if d.get(campo) not in (None, ""):
                    c[campo] = str(d[campo]).strip()
            preco = d.get("preco")
            if isinstance(preco, (int, float)) and not isinstance(preco, bool) and preco >= 0:
                c["preco_eur"] = preco
            elif preco is not None:
                print("AVISO preço inválido, ignorado:", onde, repr(preco))
            for campo, destino, padrao in (("imagem", "imagem", r"https://images\.collectholo\.com/"),
                                           ("ligacao", "ligacao", r"https://(www\.)?(collectholo|cardmarket)\.com/")):
                valor = str(d.get(campo) or "").strip()
                if re.match(padrao, valor):
                    c[destino] = valor
                elif valor:
                    print("AVISO endereço recusado em", campo, "->", onde, valor)

    lista = [cartas[k] for k in sorted(cartas)]
    SAIDA.write_text("[\n" + ",\n".join(json.dumps(c, ensure_ascii=False) for c in lista) + "\n]\n", encoding="utf-8")
    print("cartas:", len(lista), "| lidas dos ficheiros:", len(lidos),
          "| com foto:", sum(1 for c in lista if c["imagem"]),
          "| com preço:", sum(1 for c in lista if c["preco_eur"] is not None))
    for linha in por_encontrar:
        print("POR ENCONTRAR", linha)


if __name__ == "__main__":
    main()
