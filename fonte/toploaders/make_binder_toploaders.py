"""Gera binder_toploaders.html a partir de cards_toploaders.json.

O binder espelha o binder físico: cada carta tem página e bolsa fixas e as bolsas sem carta ficam vazias.
"""
import collections
import json
import os
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
cartas = json.loads((PASTA / "cards_toploaders.json").read_text(encoding="utf-8"))

# Data em que os preços foram lidos no CollectHolo (rodapé).
DATA_PRECOS = "29/12/2026"
# O identificador vem da posição, para não mudar quando os dados do CollectHolo forem preenchidos.
linhas = [{
    "id": "tl-%d-%d" % (c["pagina"], c["bolsa"]), "s": c["secao"], "g": c["grupo"], "n": c["nome"],
    "c": c["colecao"], "cc": c["colecao_codigo"], "num": c["numero"], "p": c["preco_eur"],
    "r": c["raridade"], "img": c["imagem"], "url": c["ligacao"],
    "pg": c["pagina"], "bo": c["bolsa"], "lg": c["lingua"], "ref": c["ref"],
} for c in cartas]
assert len({x["id"] for x in linhas}) == len(linhas), "posições repetidas"
assert all(x["pg"] >= 1 and 1 <= x["bo"] <= 9 for x in linhas), "posição inválida"
disposicao = json.loads((PASTA / "disposicao.json").read_text(encoding="utf-8"))
PAGINAS = max([len(disposicao["paginas"])] + [x["pg"] for x in linhas])
if any(x["p"] is not None for x in linhas):
    PRECOS = ("Preços Cardmarket, via CollectHolo, em " + DATA_PRECOS + ". Cartas em inglês e em japonês. "
              "Nas opções de \"Escolher cartas\", os preços de 104 Pokémon de Kanto acrescentados ao catálogo foram lidos a 02/01/2027.")
else:
    PRECOS = "Preços ainda por ler no CollectHolo."

prefixos = collections.defaultdict(collections.Counter)
for c in cartas:
    achado = re.search(r"/product/(cards/[^/]+?)-\d+/small\.webp$", c["imagem"])
    if achado and c["colecao_codigo"]:
        prefixos[c["colecao_codigo"].lower()][achado.group(1)] += 1
imagens = {codigo: contagem.most_common(1)[0][0] for codigo, contagem in prefixos.items()}


# Coleções japonesas do CollectHolo (parte do endereço e código), tiradas dos dados dos dois binders.
sets_jp = {}
for ficheiro in (PASTA.parent / "pokedex" / "cards.json", PASTA.parent / "pokedex30" / "cards30.json"):
    for c in json.loads(ficheiro.read_text(encoding="utf-8")):
        achado = re.search(r"collectholo\.com/jp/([^/]+)/", c["pagina"])
        if achado:
            sets_jp.setdefault(achado.group(1), c["colecao_codigo"])
        # Foto provável das cartas japonesas, a partir das que os dados já têm.
        foto = re.search(r"/product/(cards-jp/[^/]+?)-\d+(?:--[^/]*)?/small\.webp$", c["imagem"])
        if foto:
            imagens.setdefault(c["colecao_codigo"].lower(), foto.group(1))


# Catálogo de "Escolher cartas": o dos Toploaders (pode ainda não existir) mais todas as espécies de Kanto
# (dex 1 a 151) do Bulk 2.0, lidas diretamente de lá. Só cartas inglesas. CATALOGO_TOPLOADERS indica outro
# ficheiro em vez do dos Toploaders (ensaios).
def ler_catalogo(ficheiro):
    if not ficheiro.is_file():
        print("aviso: sem catálogo em", ficheiro, file=sys.stderr)
        return []
    try:
        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
        assert isinstance(dados, list)
    except (ValueError, AssertionError):
        print("aviso: catálogo ilegível, ignorado:", ficheiro, file=sys.stderr)
        return []
    return [c for c in dados if isinstance(c, dict) and all(c.get(k) for k in ("id", "especie", "nome"))
            and (c.get("lingua") or "en") == "en"]


opcoes = ler_catalogo(Path(os.environ.get("CATALOGO_TOPLOADERS") or PASTA / "catalogo_toploaders.json"))
do_bulk = ler_catalogo(PASTA.parent / "bulk2" / "cards_bulk2.json")
KANTO = {c["especie"] for c in do_bulk if 1 <= (c.get("dex") or 0) <= 151}
opcoes += [c for c in do_bulk if any(e in KANTO for e in [c["especie"], *(c.get("outras_especies") or [])])]
catalogo = {}
for c in opcoes:
    imagem = str(c.get("imagem") or "")
    ligacao = str(c.get("pagina") or "")
    preco = c.get("preco_eur")
    especie, outras = c["especie"], c.get("outras_especies") or []
    # Carta com vários Pokémon cuja espécie principal não é de Kanto (Celebi & Venusaur): entra pela de Kanto,
    # para a lista de "Atribuir Pokémon" não ganhar espécies com o catálogo incompleto.
    if especie not in KANTO and any(e in KANTO for e in outras):
        principal = next(e for e in outras if e in KANTO)
        especie, outras = principal, [especie] + [e for e in outras if e != principal]
    catalogo.setdefault(c["id"], {
        "id": c["id"], "e": especie, "o": outras, "n": c["nome"],
        "c": c.get("colecao") or "", "cc": c.get("colecao_codigo") or "", "num": str(c.get("numero") or ""),
        "dt": c.get("data_lancamento") or "", "r": c.get("raridade") or "",
        "p": preco if isinstance(preco, (int, float)) and preco >= 0 else None,
        "img": imagem if imagem.startswith("https://images.collectholo.com/") else "",
        "url": ligacao if ligacao.startswith("https://") else "",
    })


def compacto(valor):
    return json.dumps(valor, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


MODELO = r"""<!DOCTYPE html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#0f1115">
<meta name="apple-mobile-web-app-title" content="Binders">
<title>Binder Toploaders</title>
<style>
:root { --fundo:#101216; --painel:#191c23; --bolsa:#1e222b; --linha:#343a47; --texto:#eef0f4;
  --suave:#9aa3b2; --ouro:#f2c14e; --verde:#3ecf8e; --foco:#6cb6ff; }
* { box-sizing:border-box; }
body { margin:0; background:var(--fundo); color:var(--texto);
  font:14px/1.4 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
.hidden { display:none !important; }
button, input, select { font:inherit; color:inherit; }
button, select, input, .botao { background:var(--bolsa); border:1px solid var(--linha);
  border-radius:8px; padding:6px 10px; }
button, select, .botao { cursor:pointer; }
button:hover, .botao:hover { border-color:var(--suave); }
:focus-visible { outline:3px solid var(--foco); outline-offset:2px; }
header { position:sticky; top:0; z-index:10; background:var(--painel);
  border-bottom:1px solid var(--linha); padding:10px 14px; }
.fila { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.fila + .fila, #filtros { margin-top:8px; }
h1 { font-size:18px; margin:0 10px 0 0; }
[aria-pressed="true"] { background:var(--ouro); border-color:var(--ouro); color:#17130a; font-weight:600; }
#resumo { display:flex; flex-wrap:wrap; gap:4px 18px; margin-top:8px; }
#resumo b { color:var(--ouro); }
#barra { height:4px; background:var(--linha); border-radius:2px; margin-top:8px; overflow:hidden; }
#barra div { height:100%; width:0; background:var(--verde); }
#procura { min-width:230px; }
#fNumero { width:130px; }
#fColecao { max-width:100%; }
.marcar { display:flex; gap:6px; align-items:center; }
.geracoes button { font-size:12px; padding:4px 8px; }
#aviso { color:var(--ouro); }
main { padding:14px; }
.grelha { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:12px; }
.bolsa { background:var(--bolsa); border:1px solid var(--linha); border-radius:12px; padding:7px;
  box-shadow:inset 0 0 0 3px rgba(255,255,255,.04), 0 2px 6px rgba(0,0,0,.35);
  display:flex; flex-direction:column; gap:5px; min-width:0; }
.bolsa.tenho { border:2px solid var(--verde); padding:6px; }
.arte { position:relative; display:block; width:100%; aspect-ratio:63/88; padding:0; border:0;
  border-radius:8px; overflow:hidden; background:#262b36; }
.arte img, .arte .semImagem { position:absolute; inset:0; width:100%; height:100%; object-fit:contain; }
.semImagem { display:flex; align-items:center; justify-content:center; text-align:center;
  padding:8px; color:var(--suave); background:#262b36; }
.bolsa.falta .arte img, .bolsa.falta .arte .semImagem {
  filter:grayscale(1); opacity:.55; }
.vazia .arte { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:6px;
  border:2px dashed var(--linha); background:transparent; text-align:center; color:var(--suave); padding:8px; }
.vazia .arte strong { font-size:22px; }
.titulo { font-weight:600; overflow-wrap:anywhere; }
.titulo span { color:var(--suave); font-weight:400; margin-right:5px; }
.sub { color:var(--suave); font-size:12px; overflow-wrap:anywhere; }
.info { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:4px; }
.preco { font-weight:700; color:var(--ouro); white-space:nowrap; }
.raridade { font-size:11px; font-weight:700; border-radius:5px; padding:1px 6px; background:#3a4152; }
.r-SIR { background:#7a5a12; } .r-CSR { background:#6b2d6e; } .r-CHR { background:#1f5a78; }
.etiqueta { font-size:11px; border:1px solid var(--linha); border-radius:20px; padding:1px 7px; color:var(--suave); }
.estado { width:100%; margin-top:auto; font-weight:700; }
.estado[aria-pressed="true"] { background:var(--verde); border-color:var(--verde); color:#06210f; }
#semResultados { text-align:center; color:var(--suave); padding:40px 10px; }
footer { color:var(--suave); font-size:12px; text-align:center; padding:20px; }
dialog { background:var(--painel); color:var(--texto); border:1px solid var(--linha); border-radius:14px;
  padding:0; width:min(960px, 94vw); max-height:90vh; }
dialog::backdrop { background:rgba(0,0,0,.72); }
.caixa { padding:16px; }
.topo { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:12px; }
.topo h2 { margin:0; font-size:18px; flex:1; }
.topo .estado { width:auto; margin:0; }
.opcoes { display:grid; grid-template-columns:repeat(auto-fill, minmax(170px, 1fr)); gap:12px; }
.opcao { border:1px solid var(--linha); border-radius:12px; padding:8px; background:var(--bolsa);
  display:flex; flex-direction:column; gap:5px; }
.opcao.corresponde { border-color:var(--foco); box-shadow:0 0 0 2px var(--foco); }
.opcao.escolhida { background:#2d2a1c; }
.opcao a { color:var(--foco); }
.dado, #dResumo { overflow-wrap:anywhere; white-space:normal; }
#dResumo { margin:-6px 0 12px; color:var(--suave); }
.opcao button { margin-top:auto; }
.opcao .colecao { align-self:flex-start; border-color:var(--verde); color:var(--verde); }
.opcao button:disabled { background:var(--ouro); border-color:var(--ouro); color:#17130a; font-weight:700; cursor:default; }
@media (max-width:640px) {
  header { padding:6px 8px; }
  h1 { display:none; }
  #procura, #fColecao { width:100%; min-width:0; }
  main { padding:8px; }
  .opcoes { grid-template-columns:repeat(auto-fill, minmax(135px, 1fr)); gap:8px; }
  .caixa { padding:10px; }
  .grelha { grid-template-columns:repeat(auto-fill, minmax(105px, 1fr)); gap:6px; }
}
/* Cabeçalho compacto */
header { padding:6px 12px; }
.paginas { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-left:auto; margin-right:auto; }
header .fila button, header .paginas button, #paginaIr { padding:4px 10px; }
#paginaTexto { font-weight:600; }
#paginaIr { width:64px; }
.curto { display:none; }
#resumo { position:relative; display:flex; flex-wrap:wrap; gap:4px 6px; margin-top:5px; align-items:center; font-size:13px; }
.chip { background:var(--bolsa); border:1px solid var(--linha); border-radius:20px; padding:1px 10px; white-space:nowrap; }
#ajuda { border-radius:50%; width:22px; height:22px; padding:0; font-weight:700; }
#ajudaTexto { position:absolute; top:100%; left:0; z-index:20; max-width:340px; margin-top:4px; padding:8px 12px;
  background:var(--painel); border:1px solid var(--ouro); border-radius:10px; box-shadow:0 6px 18px rgba(0,0,0,.5); }
#barra { margin-top:5px; height:3px; }
.cm { color:var(--foco); font-size:12px; }
/* Modo Binder: um livro de argolas com folhas de 4 por 4 */
.numero, #lombada, #folhaDir { display:none; }
body.modo-binder main { padding:8px 8px 2px; }
body.modo-binder footer { padding:6px; font-size:11px; }
body.modo-binder #livro { display:flex; justify-content:center; align-items:stretch; touch-action:pan-y pinch-zoom; }
body.modo-binder .folha { display:block; position:relative; padding:8px 10px 22px; border:1px solid #4a5163;
  background:linear-gradient(160deg, #303646, #252a36 60%, #2b3040); box-shadow:0 10px 26px rgba(0,0,0,.55); border-radius:6px 12px 12px 6px; }
body.modo-binder.dupla #folha { border-radius:12px 6px 6px 12px; }
body.modo-binder.dupla #folhaDir { border-radius:6px 12px 12px 6px; }
body.modo-binder.dupla #folhaDir.semFolha { visibility:hidden; }
body.modo-binder .numero { display:block; position:absolute; bottom:4px; right:12px; font-size:11px; color:var(--suave); }
body.modo-binder.dupla #folha .numero { right:auto; left:12px; }
body.modo-binder #lombada { display:flex; flex-direction:column; justify-content:space-around; align-items:center;
  width:24px; flex:none; position:relative; z-index:3; order:-1; }
body.modo-binder.dupla #lombada { order:0; width:32px; background:linear-gradient(90deg, #0b0c0f, #2a2f3b 50%, #0b0c0f); }
body.modo-binder.dupla #folhaDir { display:block; order:1; }
#lombada span { flex:none; width:34px; height:13px; border-radius:10px; border:3px solid #c3cad8; border-bottom-color:#6d7588;
  box-shadow:0 2px 3px rgba(0,0,0,.6); pointer-events:none; }
body.modo-binder.dupla #lombada span { width:46px; }
body.modo-binder .grelha { grid-template-columns:repeat(var(--cols), var(--col)); grid-auto-rows:var(--alt); gap:5px; }
body.modo-binder .bolsa, body.modo-binder .bolsa.tenho { position:relative; padding:3px; gap:2px; overflow:hidden; border-radius:10px;
  background:linear-gradient(135deg, rgba(255,255,255,.17), rgba(255,255,255,.05) 38%, rgba(255,255,255,.03) 62%, rgba(255,255,255,.11));
  border:1px solid rgba(255,255,255,.22); box-shadow:inset 0 1px 0 rgba(255,255,255,.18), 0 2px 5px rgba(0,0,0,.35); }
body.modo-binder .bolsa.tenho { border:2px solid var(--verde); padding:2px; }
body.modo-binder .branca { border:1px solid rgba(255,255,255,.1); border-radius:10px; background:rgba(255,255,255,.03); }
body.modo-binder .bolsa .arte { border-radius:7px; }
body.modo-binder .bolsa .arte:focus-visible { outline-offset:-3px; }
body.modo-binder .bolsa .info { display:contents; }
body.modo-binder .bolsa .sub, body.modo-binder .bolsa .cm { display:none; }
body.modo-binder .bolsa .titulo { font-size:11px; line-height:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; flex:none; }
body.modo-binder .bolsa .titulo span { margin-right:3px; }
body.modo-binder .bolsa .preco { font-size:11px; line-height:14px; }
body.modo-binder .bolsa .estado { padding:0 6px; font-size:10px; line-height:17px; flex:none; }
body.modo-binder .bolsa .raridade, body.modo-binder .bolsa .etiqueta { position:absolute; z-index:2; pointer-events:none; font-size:9px;
  line-height:14px; box-shadow:0 1px 3px rgba(0,0,0,.6); }
body.modo-binder .bolsa .raridade { top:6px; left:6px; padding:0 4px; }
body.modo-binder .bolsa .etiqueta { top:6px; right:6px; padding:0 5px; background:rgba(12,14,18,.86); color:var(--texto); }
body.modo-binder .bolsa .etiqueta.filtro { top:24px; }
body.modo-binder .vazia .arte { gap:2px; overflow:hidden; padding:4px; font-size:11px; }
body.modo-binder .vazia .arte strong { font-size:17px; }
/* Ecrãs largos: a legenda assenta sobre o fundo da carta */
body.modo-binder:not(.sob) .bolsa .arte { position:absolute; inset:3px; width:auto; aspect-ratio:auto; }
body.modo-binder:not(.sob) .bolsa.tenho .arte { inset:2px; }
body.modo-binder:not(.sob) .bolsa.tenho::after, body.modo-binder:not(.sob) .bolsa.falta::after { content:""; position:absolute;
  z-index:1; left:3px; right:3px; bottom:3px; height:39px; background:rgba(12,14,18,.87); border-radius:0 0 7px 7px; pointer-events:none; }
body.modo-binder:not(.sob) .bolsa .titulo { position:absolute; z-index:2; left:7px; right:7px; bottom:24px; pointer-events:none; }
body.modo-binder:not(.sob) .bolsa .preco { position:absolute; z-index:2; left:7px; bottom:6px; }
body.modo-binder:not(.sob) .bolsa .estado { position:absolute; z-index:2; right:5px; bottom:5px; width:auto; }
body.modo-binder:not(.sob) .livre:not(.tenho):not(.falta) .estado { left:9px; right:9px; bottom:10px; white-space:normal; }
/* Telemóvel: a legenda fica por baixo da carta */
body.modo-binder.sob .bolsa .titulo { font-size:10px; }
body.modo-binder.sob .bolsa .preco { text-align:center; flex:none; }
body.modo-binder.sob .bolsa .estado { width:100%; margin-top:auto; }
body.modo-binder.sob .bolsa .raridade { font-size:8px; top:4px; }
body.modo-binder.sob .bolsa .etiqueta:not(.filtro) { top:4px; }
body.modo-binder.sob .bolsa .raridade { left:4px; }
body.modo-binder.sob .bolsa .etiqueta { right:4px; font-size:0; }
body.modo-binder.sob .bolsa .etiqueta::after { content:attr(data-curto); font-size:8px; }
@keyframes virarDireita { from { transform:perspective(1800px) rotateY(-22deg); opacity:.35; } }
@keyframes virarEsquerda { from { transform:perspective(1800px) rotateY(22deg); opacity:.35; } }
body.modo-binder .virar { animation:virarDireita .28s ease-out; transform-origin:left center; }
body.modo-binder .virar.tras { animation-name:virarEsquerda; transform-origin:right center; }
@media (prefers-reduced-motion:reduce) { body.modo-binder .virar { animation:none; } }
@media (max-width:699px) {
  h1 { display:none; }
  .longo { display:none; }
  .curto { display:inline; }
  .paginas { gap:4px; order:3; width:100%; justify-content:center; }
  header .fila button, header .paginas button { padding:4px 8px; }
  #paginaIr { width:52px; }
  #resumo { font-size:11px; gap:3px; }
  .chip { padding:0 7px; }
  body.modo-binder main { padding:4px 4px 2px; }
  body.modo-binder .folha { padding:4px 4px 18px; }
  body.modo-binder #lombada { width:12px; }
  body.modo-binder #lombada span { width:16px; height:8px; border-width:2px; }
  body.modo-binder .grelha { gap:3px; }
  body.modo-binder .bolsa, body.modo-binder .bolsa.tenho { padding:2px; }
}
/* Bolsas livres e separadores de geração */
.livre .arte.porEncher, .sep .arte { display:flex; flex-direction:column; align-items:center; justify-content:center;
  gap:8px; text-align:center; padding:6px; color:var(--suave); background:transparent; }
.livre .arte.porEncher { border:2px dashed var(--ouro); }
.sep .arte { border:1px solid var(--linha); }
.medalha { display:flex; align-items:center; justify-content:center; width:46px; height:46px; border-radius:50%;
  background:var(--ouro); color:#17130a; font-size:22px; font-weight:800; flex:none; }
.sep strong { color:var(--ouro); font-size:12px; }
.topo input { flex:1 1 100%; }
#dNota { margin:0 0 10px; color:var(--suave); }
#notaFiltros { color:var(--suave); font-size:12px; }
body.modo-binder.sob .livre .estado { white-space:normal; }
@media (max-width:699px) {
  body.modo-binder .livre .estado { font-size:10px; padding:2px; }
  body.modo-binder .medalha { width:30px; height:30px; font-size:15px; }
  body.modo-binder .sep strong { font-size:10px; }
}
/* Mudar de página: setas, separadores, cantos e barra inferior */
.seta, #geracoesLivro, #cantoAnterior, #barraPaginas { display:none; }
body.modo-binder .seta { display:block; align-self:center; flex:none; order:-2; width:34px; height:96px; margin:0 3px; padding:0;
  font-size:26px; border-radius:17px; opacity:0; transition:opacity .15s; }
body.modo-binder #setaSeguinte { order:3; }
body.modo-binder #livro:hover .seta, body.modo-binder .seta:focus-visible { opacity:1; }
body.modo-binder .seta:disabled { visibility:hidden; }
@media (hover:none) { body.modo-binder .seta { opacity:1; } }
body.modo-binder #geracoesLivro { display:flex; flex-direction:column; justify-content:flex-start; gap:4px; flex:none; order:2; padding-top:14px; }
#geracoesLivro button { width:30px; flex:0 1 44px; padding:0; font-size:11px; font-weight:700; border-left:0; border-radius:0 9px 9px 0;
  background:#3a4152; }
#geracoesLivro button[aria-current="true"] { background:var(--ouro); border-color:var(--ouro); color:#17130a; width:36px; }
#geracoesLivro button:disabled { opacity:.35; cursor:default; }
body.modo-binder button.numero { display:block; min-width:34px; padding:0 8px; line-height:15px; font-size:11px; bottom:2px; right:4px;
  border-radius:8px 3px 8px 3px; color:var(--texto); }
body.modo-binder.dupla #folha button.numero { right:auto; left:4px; border-radius:3px 8px 3px 8px; }
body.modo-binder:not(.dupla) #cantoAnterior { display:block; position:absolute; bottom:2px; left:4px; min-width:34px; padding:0 8px;
  line-height:15px; font-size:11px; border-radius:3px 8px 3px 8px; }
body.modo-binder button.numero:disabled, #cantoAnterior:disabled { opacity:.4; cursor:default; }
body.modo-binder #barraPaginas { display:flex; align-items:center; justify-content:center; gap:8px; margin:6px auto 0; max-width:1000px; }
#barraPaginas button { padding:3px 10px; flex:none; }
#deslizador { flex:1; min-width:120px; padding:0; accent-color:var(--ouro); }
#deslizadorTexto { flex:none; min-width:150px; font-size:12px; color:var(--suave); }
button:disabled { cursor:default; }
/* Cartas adicionadas pelo utilizador */
.opcao .minha { align-self:flex-start; border-color:var(--ouro); color:var(--ouro); }
.gerir { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.opcao .gerir button { margin:0; padding:3px 9px; font-size:12px; }
#dForm { display:grid; grid-template-columns:minmax(0,1fr) 180px; gap:10px 14px; align-content:start; }
#cEsquerda { display:flex; flex-direction:column; gap:10px; min-width:0; }
.colar { display:flex; flex-wrap:wrap; gap:8px; align-items:flex-end; }
.colar label { flex:1 1 240px; display:flex; flex-direction:column; gap:3px; font-size:13px; font-weight:600; min-width:0; }
.colar input { width:100%; }
.colar button { background:var(--ouro); border-color:var(--ouro); color:#17130a; font-weight:700; }
.colar p { flex:1 1 100%; margin:0; color:var(--ouro); }
.colar p:empty { display:none; }
#dColar { margin-bottom:12px; }
#cDetalhes summary { cursor:pointer; color:var(--foco); margin-bottom:8px; }
#cCampos { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:10px 14px; }
#dForm label { display:flex; flex-direction:column; gap:3px; font-size:13px; min-width:0; }
#dForm .longo2 { grid-column:span 2; }
#dForm input { width:100%; }
#dForm small { color:var(--suave); }
#dForm .erro { color:#ff8a80; font-size:12px; min-height:0; }
#cPreviaCaixa { grid-column:2; grid-row:1; }
#cPreviaCaixa .arte { position:relative; aspect-ratio:63/88; }
#cAcoes { grid-column:1 / -1; display:flex; gap:8px; }
#cGuardar { background:var(--ouro); border-color:var(--ouro); color:#17130a; font-weight:700; }
@media (max-width:699px) {
  body.modo-binder #livro { position:relative; }
  body.modo-binder .seta { position:absolute; z-index:5; top:45%; left:0; margin:0; width:14px; height:52px; font-size:16px; border-radius:7px; }
  body.modo-binder #setaSeguinte { left:auto; right:0; top:65%; }
  #geracoesLivro button { width:18px; font-size:8px; }
  #geracoesLivro button[aria-current="true"] { width:18px; }
  body.modo-binder #barraPaginas { flex-wrap:wrap; gap:4px; }
  #barraPaginas button { font-size:12px; padding:3px 7px; }
  #deslizador { order:5; flex:1 1 60%; }
  #deslizadorTexto { order:6; min-width:0; }
  #dForm { grid-template-columns:1fr; }
  #cCampos { grid-template-columns:1fr; }
  #dForm .longo2, #cPreviaCaixa { grid-column:1; grid-row:auto; }
  #cPreviaCaixa { width:120px; }
}
/* Capa, contracapa e verso */
.capa, .painel { display:none; }
body.modo-binder .capa, body.modo-binder .painel { display:flex; flex-direction:column; flex:none; width:var(--fw); height:var(--fh);
  overflow:auto; border:1px solid #4a5163; box-shadow:0 10px 26px rgba(0,0,0,.55); }
body.modo-binder .capa { order:1; align-items:center; justify-content:center; gap:14px; text-align:center; padding:24px;
  border-radius:6px 16px 16px 6px; border-color:#6b5a2e; background:linear-gradient(150deg, #2d3346, #1b1f2c 55%, #242a3a); }
body.modo-binder .capa:hover { border-color:var(--ouro); }
.moldura { position:absolute; inset:14px; border:2px solid rgba(242,193,78,.5); border-radius:4px 10px 10px 4px; pointer-events:none; }
body.modo-binder .capa { position:relative; }
.capa strong { font-size:clamp(22px, 3vw, 38px); letter-spacing:.04em; color:var(--ouro); }
.capa .subtitulo { color:var(--suave); }
.capa .progresso { font-size:26px; font-weight:700; margin-top:20px; }
.capa .abrir { margin-top:28px; border:1px solid var(--ouro); border-radius:20px; padding:5px 22px; }
body.modo-binder .painel { padding:22px; gap:10px; background:linear-gradient(160deg, #262b39, #20242f); }
body.modo-binder #contracapa { border-radius:12px 6px 6px 12px; }
body.modo-binder #verso { order:1; border-radius:6px 12px 12px 6px; }
.painel h2 { margin:6px 0 0; font-size:15px; color:var(--ouro); }
.painel ul { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:7px; }
.painel li { display:flex; align-items:center; gap:10px; }
.painel dl { display:grid; grid-template-columns:auto auto; justify-content:start; gap:5px 18px; margin:0; }
.painel dd { margin:0; font-weight:700; }
.amostra { width:20px; height:28px; border-radius:4px; flex:none; border:1px solid var(--linha); background:#8fa3d9; }
.amostra.a-tenho { border:2px solid var(--verde); }
.amostra.a-falta { filter:grayscale(1); opacity:.45; }
.amostra.a-livre { background:transparent; border:2px dashed var(--ouro); }
.amostra.a-sem { background:transparent; border:2px dashed #6b7385; }
.amostra.a-minha { background:#2d2a1c; border:2px solid var(--ouro); }
body.modo-binder.dupla #lombada.fechada { visibility:hidden; }
body.modo-binder .folha.semFolha { visibility:hidden; }
body.modo-binder .folha { flex:none; }
/* Gráfico do valor por semana */
#topo { display:flex; flex-wrap:wrap; gap:4px 10px; align-items:stretch; }
#topoEsq { flex:1 1 990px; min-width:0; }
#grafico { flex:0 1 400px; max-width:640px; min-width:0; background:var(--bolsa); border:1px solid var(--linha); border-radius:10px;
  padding:3px 8px; position:relative; }
#grafico.fechado { flex:0 0 auto; align-self:flex-start; }
.gTopo { display:flex; gap:8px; align-items:center; justify-content:space-between; }
.gTopo h2 { margin:0; font-size:10px; letter-spacing:-.15px; font-weight:600; }
#graficoBotao { flex:none; font-size:10px; padding:0 6px; }
.gCorpo { display:flex; align-items:center; gap:8px; }
#graficoSvg { flex:1; min-width:0; height:62px; display:block; overflow:visible; }
#graficoSvg text { font:10px system-ui, sans-serif; fill:var(--suave); }
#graficoSvg text.ultimo { fill:var(--ouro); font-weight:700; }
#graficoSvg polyline { fill:none; stroke:var(--ouro); stroke-width:2; }
#graficoSvg .marca { fill:var(--ouro); }
#graficoSvg .alvo { fill:transparent; cursor:pointer; }
#graficoSvg g:focus-visible .marca { stroke:var(--foco); stroke-width:3; }
#graficoVariacao { flex:none; width:96px; font-size:11px; font-weight:700; line-height:1.3; }
#graficoVariacao.sobe { color:var(--verde); }
#graficoVariacao.desce { color:#ff8a80; }
#graficoDica { position:absolute; z-index:15; top:18px; transform:translateX(-50%); white-space:nowrap; font-size:11px;
  background:var(--painel); border:1px solid var(--ouro); border-radius:6px; padding:1px 7px; pointer-events:none; }
@media (max-width:699px) { #topoEsq, #grafico { flex:1 1 100%; } .gTopo h2 { font-size:10px; } #graficoVariacao { width:80px; font-size:10px; } }
/* Binder do 30.º aniversario: uma carta por bolsa */
#geracoesLivro button { writing-mode:vertical-rl; flex:0 1 96px; letter-spacing:.03em; }
.rapidos { display:flex; flex-wrap:wrap; gap:4px; }
.rapidos button { font-size:12px; border-radius:20px; }
header .fila .rapidos button { padding:3px 9px; }
.ficha { display:grid; grid-template-columns:minmax(0, 340px) minmax(0, 1fr); gap:18px; align-items:start; }
.ficha .arte { max-width:calc(70vh * 63 / 88); justify-self:center; }
.ficha .dados { display:flex; flex-direction:column; gap:8px; min-width:0; }
.ficha .dado { font-size:15px; }
.ficha a { color:var(--foco); }
.ficha .minha { align-self:flex-start; border-color:var(--ouro); color:var(--ouro); }
.gerir button { padding:3px 9px; font-size:12px; }
#graficoUm { font-size:12px; color:var(--suave); padding:6px 0; }
#graficoUm b { display:block; font-size:20px; color:var(--ouro); }
body.modo-binder.sob .bolsa .titulo { white-space:normal; line-height:12px; height:24px; font-size:9px; overflow:hidden; overflow-wrap:anywhere; }
@media (max-width:699px) {
  .ficha { grid-template-columns:1fr; }
  .ficha .arte { max-width:min(100%, 260px); }
  .rapidos button { font-size:11px; }
}
/* Sincronizacao */
#sinc { display:flex; flex-wrap:wrap; gap:6px 10px; align-items:center; margin-top:8px; }
#sinc h2 { font-size:13px; margin:0; }
#sinc p { margin:0; }
.sincLinha { display:flex; align-items:center; gap:6px; font-size:12px; }
#sincPonto { width:9px; height:9px; border-radius:50%; background:var(--suave); flex:none; }
#sincPonto.bom { background:var(--verde); } #sincPonto.ativo { background:var(--foco); }
#sincPonto.aviso { background:var(--ouro); } #sincPonto.mau { background:#ff8a80; }
#sincDetalhes { flex:1 1 100%; font-size:12px; }
#sincDetalhes summary { cursor:pointer; color:var(--foco); }
#sincDetalhes label { display:flex; flex-direction:column; gap:3px; margin:6px 0; max-width:380px; }
.sincBotoes { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:4px; }
.sincAjuda { color:var(--suave); max-width:380px; }
/* Painel lateral so com estatisticas; os comandos estao no Menu */
.cimo { display:flex; flex-wrap:wrap; gap:6px 10px; align-items:center; }
.cimo h1 { font-size:18px; margin:0; }
.menuFila { display:flex; flex-wrap:wrap; gap:6px 8px; align-items:center; }
#bMenu { font-weight:600; position:relative; }
#menuBadge { display:inline-block; min-width:17px; margin-left:6px; padding:0 4px; border-radius:9px; background:var(--ouro); color:#17130a; font-size:11px; line-height:17px; }
#menuResumo { margin:0; font-size:11px; color:var(--suave); flex:1 1 100%; }
#menuLimpar { border:0; background:none; padding:0 4px; color:var(--foco); text-decoration:underline; }
.rot { font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--suave); white-space:nowrap; }
.val { font-family:"Bahnschrift", "DIN Alternate", "Roboto Condensed", "Arial Narrow", ui-monospace, monospace;
  font-size:15px; font-variant-numeric:tabular-nums; text-align:right; white-space:nowrap; }
.val b { font-weight:600; }
.val.chave, .val.chave b:first-child { color:var(--ouro); }
.linha { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.subtitulo2 { margin:8px 0 0; font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
.sincMini { display:flex; align-items:center; gap:6px; margin:0; font-size:11px; color:var(--suave); min-width:0; }
.sincMini .ponto { width:8px; height:8px; border-radius:50%; background:var(--suave); flex:none; }
.sincMini .ponto.bom { background:var(--verde); } .sincMini .ponto.ativo { background:var(--foco); }
.sincMini .ponto.aviso { background:var(--ouro); } .sincMini .ponto.mau { background:#ff8a80; }
#menu, #voo { position:fixed; z-index:40; background:var(--painel); border:1px solid var(--linha); border-radius:10px;
  box-shadow:0 12px 34px rgba(0,0,0,.65); overflow:auto; max-height:calc(100vh - 16px); }
#menu { width:214px; padding:4px; display:flex; flex-direction:column; }
#menu button { width:100%; text-align:left; border:0; background:none; border-radius:6px; padding:5px 10px; font-size:13px; }
#menu button:hover, #menu button[aria-expanded="true"] { background:var(--bolsa); }
#menu button[data-voo]::after { content:"›"; float:right; color:var(--suave); }
#voo { width:min(380px, calc(100vw - 16px)); padding:10px 12px 12px; }
.vooTopo { display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px; }
.vooTopo h2 { margin:0; font-size:14px; }
.vooTopo button { padding:2px 10px; font-size:12px; }
.escolhas { display:flex; flex-direction:column; gap:4px; }
.escolhas button { text-align:left; padding:6px 10px 6px 30px; position:relative; }
.escolhas button[aria-pressed="true"] { background:var(--bolsa); color:var(--texto); border-color:var(--ouro); }
.escolhas button[aria-pressed="true"]::before { content:"✓"; position:absolute; left:10px; color:var(--ouro); }
#voo #filtros { margin:0; }
#voo #filtros input[type=search], #voo #filtros input[type=text], #voo #filtros select { width:100%; min-width:0; }
#voo #copias, #voo #sinc { margin:0; }
#voo #sinc h2 { display:none; }
#voo footer { padding:0; text-align:left; font-size:13px; }
#voo .ajudaTexto { font-size:13px; }
#aviso { position:fixed; z-index:50; left:50%; bottom:10px; transform:translateX(-50%); background:var(--painel);
  border:1px solid var(--ouro); border-radius:8px; padding:4px 12px; font-size:12px; max-width:92vw; }
#aviso:empty { display:none; }
#barraPaginas .marcar { flex:none; font-size:12px; }
#barraPaginas #paginaIr { width:56px; padding:2px 6px; }
#bMostrar { position:fixed; z-index:30; top:calc(env(safe-area-inset-top) + 6px); right:calc(env(safe-area-inset-right) + 6px);
  font-size:12px; padding:5px 12px; background:var(--painel); border-color:var(--ouro); box-shadow:0 4px 12px rgba(0,0,0,.5); }
#bPainel { font-size:12px; padding:3px 10px; }
body { padding-bottom:env(safe-area-inset-bottom); }
/* Cabecalho no topo */
body.cabecalho-topo header { display:flex; flex-wrap:wrap; gap:5px 10px; align-items:center; padding-top:calc(6px + env(safe-area-inset-top));
  padding-left:calc(12px + env(safe-area-inset-left)); padding-right:calc(12px + env(safe-area-inset-right)); }
body.cabecalho-topo main { padding-left:max(4px, env(safe-area-inset-left)); padding-right:max(4px, env(safe-area-inset-right)); }
body.cabecalho-topo #resumo { display:flex; flex-wrap:wrap; gap:4px; flex:1 1 320px; margin:0; align-items:center; }
body.cabecalho-topo .grupo { display:contents; }
body.cabecalho-topo .linha { background:var(--bolsa); border:1px solid var(--linha); border-radius:20px; padding:0 8px; gap:6px; }
body.cabecalho-topo .rot { font-size:10px; letter-spacing:.03em; }
body.cabecalho-topo .val { font-size:13px; }
body.cabecalho-topo .subtitulo2 { margin:0 0 0 4px; font-size:10px; color:var(--suave); }
body.cabecalho-topo #barra { flex:1 1 100%; margin:0; }
body.cabecalho-topo #grafico { flex:0 1 400px; }
body.cabecalho-topo #grafico.fechado { flex:0 0 auto; }
body.sem-cabecalho header { display:none; }
body.sem-cabecalho main { padding-top:calc(env(safe-area-inset-top) + 42px); }
/* Painel lateral: nunca tem barra de deslocamento */
body.lateral { --painel-largura:240px; }
body.lateral.painel-oculto { --painel-largura:44px; }
body.lateral main { margin-left:var(--painel-largura); }
body.lateral header { position:fixed; top:0; bottom:0; left:0; width:var(--painel-largura); overflow:hidden; display:flex; flex-direction:column;
  gap:8px; border-bottom:0; border-right:1px solid var(--linha); padding:10px 10px calc(8px + env(safe-area-inset-bottom)) calc(10px + env(safe-area-inset-left)); }
body.lateral header > * { flex:none; }
body.lateral nav.troca { margin-left:0 !important; display:grid !important; grid-template-columns:1fr 1fr; width:100%; }
body.lateral nav.troca a { padding:3px 4px !important; font-size:11.5px; text-align:center; white-space:nowrap; }
body.lateral #bMenu { flex:1 1 100%; }
body.lateral #resumo { display:block; margin:0; }
body.lateral .linha { height:22px; border-bottom:1px solid rgba(255,255,255,.08); }
body.lateral #barra { margin:0; height:3px; }
body.lateral #grafico { flex:0 1 auto; min-height:0; max-width:none; padding:5px 8px; overflow:hidden; }
body.lateral .gTopo h2 { font-size:10px; line-height:13px; }
body.lateral .gCorpo { flex-direction:column; align-items:stretch; gap:2px; }
body.lateral #graficoSvg { flex:none; width:100%; height:110px; }
body.lateral #graficoVariacao { width:auto; display:flex; flex-wrap:wrap; gap:0 6px; font-size:10px; }
body.lateral #graficoUm:not(.hidden) { min-height:80px; display:flex; flex-direction:column; justify-content:center; text-align:center; }
body.lateral .sincMini { margin-top:auto; }
@media (max-height:820px) { body.lateral header { gap:6px; } body.lateral #graficoSvg { height:80px; } body.lateral #graficoUm:not(.hidden) { min-height:64px; } }
body.lateral.painel-oculto header { padding:8px 4px; align-items:center; }
body.lateral.painel-oculto header > :not(#bPainel) { display:none !important; }
body.lateral.painel-oculto header > #bPainel { writing-mode:vertical-rl; padding:10px 5px; }
/* Ao lado do painel, o livro usa margens mais justas para as bolsas ficarem maiores */
body.lateral.modo-binder main { padding:8px 4px 2px; }
body.lateral.modo-binder .folha { padding:6px 6px 18px; }
body.lateral.modo-binder .grelha { gap:4px; }
body.lateral.modo-binder.dupla #lombada { width:22px; }
body.lateral.modo-binder.dupla #lombada span { width:32px; }
body.lateral.modo-binder .seta { width:16px; margin:0; font-size:18px; border-radius:8px; }
body.lateral #geracoesLivro button, body.lateral #geracoesLivro button[aria-current="true"] { width:24px; }
.r-FR { background:#1f6b4f; } .r-RGB { background:#8a2f3f; } .r-Promo { background:#3d4f8a; }
/* Capas ilustradas */
body.modo-binder .capa { overflow:hidden; padding:0; cursor:pointer; isolation:isolate; }
.capa .moldura { z-index:2100; }
body.modo-binder .capa, body.modo-binder .capa:hover { border-color:#d9b24c; background:linear-gradient(155deg, #fffdf6, #f3dc9a 34%, #fff8e4 55%, #d6ac45 100%); }
/* Capa com todas as cartas ao molhe */
#pilha { position:absolute; inset:0; z-index:0; container-type:inline-size; }
.monte { position:absolute; width:calc(26cqw * var(--f)); aspect-ratio:63/88; border-radius:5px; overflow:hidden; background:#cbbf9c;
  border:1px solid rgba(255,255,255,.35); box-shadow:0 3px 9px rgba(40,28,4,.45); transform:translate(-50%,-50%) rotate(var(--r)); }
.monte img { display:block; width:100%; height:100%; object-fit:cover; }
.monte.falta img { filter:grayscale(1) brightness(.62); }
.capa .moldura { inset:12px; border:2px solid #e8c465; box-shadow:0 0 0 4px rgba(255,255,255,.55), inset 0 0 0 5px rgba(232,196,101,.55); }
.val.tipo b:first-child { color:var(--ouro); }
.so-leitor { position:absolute; width:1px; height:1px; margin:-1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
/* Modo de leitura */
span.estado { display:block; box-sizing:border-box; text-align:center; border:1px solid var(--linha); border-radius:6px; padding:3px 8px; cursor:default; }
span.estado[data-tenho="true"] { background:var(--verde); border-color:var(--verde); color:#06210f; }
.selo { border:1px solid var(--ouro); color:var(--ouro); border-radius:10px; padding:0 7px; font-size:10px; font-weight:700; white-space:nowrap; flex:none; }
.sincMini { flex-wrap:wrap; }
#sincConfirmar p { margin:6px 0; }
body:not(.leitura) #dEtiqueta { display:none !important; }
body.leitura :is(#dEstado, #dTrocar, #dRetirar, #dAdicionar, #dForm, #dColar, #novaCarta, #importar, #repor, #reporConfirmar, .gerir) { display:none !important; }
/* Toploaders: cartas sem foto e bolsas vazias */
.arte .semImagem.texto, .monte .semImagem { flex-direction:column; gap:4px; overflow:hidden; overflow-wrap:anywhere; }
.semImagem.texto strong { color:var(--texto); }
.semImagem.texto small { font-size:11px; line-height:1.25; }
body.modo-binder .arte .semImagem.texto { justify-content:flex-start; padding:20px 4px 40px; font-size:11px; line-height:1.2; }
body.modo-binder .arte .semImagem.texto small { font-size:9px; }
body.modo-binder.sob .arte .semImagem.texto { padding:14px 2px 2px; font-size:9px; }
body.modo-binder.sob .arte .semImagem.texto small { font-size:8px; }
.monte .semImagem { position:absolute; inset:0; justify-content:center; padding:2px; font-size:2.6cqw; line-height:1.15; color:#3a2f12; background:#e9ddba; }
.monte.falta .semImagem { filter:grayscale(1) brightness(.62); }
body.modo-binder .branca { border:1px solid rgba(255,255,255,.16); box-shadow:inset 0 2px 8px rgba(0,0,0,.35); }
body.modo-binder #geracoesLivro { display:none; }
.amostra.a-vazia { background:rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.3); }
/* Bolsas vazias com "+" (só para o dono), lugar da carta e ordem das páginas */
body.modo-binder .branca { position:relative; }
.mais { position:absolute; inset:0; width:100%; background:transparent; border:0; border-radius:10px; color:var(--suave);
  font-size:28px; font-weight:300; opacity:.4; }
.mais:hover, .mais:focus-visible { opacity:1; color:var(--ouro); }
.lugar { display:flex; flex-wrap:wrap; gap:8px 14px; }
#dForm .lugar label { flex:1 1 130px; }
.lugar .erro { flex:1 1 100%; margin:0; }
.listaPaginas { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:6px; }
.listaPaginas li { display:flex; align-items:center; gap:6px; border-bottom:1px solid var(--linha); padding-bottom:6px; }
.listaPaginas .nomePagina { flex:1; min-width:0; }
.listaPaginas small { display:block; color:var(--suave); overflow-wrap:anywhere; }
.listaPaginas button { flex:none; min-height:36px; min-width:36px; }
.vooNota { margin:0 0 8px; font-size:12px; color:var(--suave); }
body.leitura :is(#mAcrescentar, #mRemover, #mOrdenar, .mais) { display:none !important; }
/* Cabeçalho de uma folha: o nome do Pokémon e, para o dono, "Escolher cartas" (como no Bulk) */
.cabPagina { display:none; }
body.modo-binder:not(.leitura) .cabPagina.reservado { display:flex; align-items:center; justify-content:space-between; gap:8px; height:24px; margin-bottom:4px; }
.cabPagina h2 { margin:0; font-size:14px; color:var(--ouro); overflow:hidden; white-space:nowrap; text-overflow:ellipsis; min-width:0; }
.cabPagina button { flex:none; font-size:11px; line-height:14px; padding:2px 9px; margin-left:auto; }
#dEscolha .barraEscolha { display:flex; flex-wrap:wrap; gap:8px 12px; align-items:center; margin-bottom:8px; }
#dEscolha input[type=search] { flex:1 1 200px; min-width:0; }
#dNotaEscolha { margin:0 0 10px; color:var(--suave); }
#dCheia { display:flex; flex-wrap:wrap; gap:8px; align-items:center; border:1px solid var(--ouro); border-radius:10px; padding:8px 12px; margin-bottom:10px; }
#dOpcoes .arte { cursor:pointer; }
#dOpcoes .arte img { width:100%; height:100%; object-fit:contain; }
/* Mover cartas: arrastar com o rato, ou "Mover" na ficha e tocar na bolsa de destino */
body.modo-binder:not(.leitura) #livro .bolsa .arte { cursor:grab; }
body.modo-binder #livro img { -webkit-user-drag:none; user-select:none; }
body.arrastar, body.arrastar * { cursor:grabbing !important; user-select:none; }
#livro .origem { opacity:.45; outline:2px dashed var(--ouro); outline-offset:-2px; }
#livro .destino { outline:3px solid var(--foco); outline-offset:-3px; }
body.modo-binder #livro .branca.destino { background:rgba(108,182,255,.18); }
#fantasma { position:fixed; z-index:60; pointer-events:none; aspect-ratio:63/88; border-radius:8px; overflow:hidden; opacity:.92;
  background:#262b36; box-shadow:0 12px 30px rgba(0,0,0,.6); transform:translate(-50%,-50%) rotate(3deg); }
#fantasma img, #fantasma .semImagem { position:absolute; inset:0; width:100%; height:100%; object-fit:contain; }
#barraMover { display:flex; flex-wrap:wrap; justify-content:center; align-items:center; gap:4px 12px; width:max-content; max-width:100%;
  margin:0 auto 6px; padding:4px 12px; background:var(--painel); border:1px solid var(--ouro); border-radius:10px; font-size:13px; }
#barraMover button { padding:2px 12px; }
body.movendo #livro .bolsa, body.movendo #livro .branca { cursor:pointer; }
body.modo-binder.movendo #livro .branca { border:1px dashed var(--ouro); }
@media (max-width:699px) {
  #barraMover { position:fixed; z-index:45; left:8px; right:8px; bottom:calc(8px + env(safe-area-inset-bottom)); width:auto; margin:0; }
  body.movendo { padding-bottom:calc(70px + env(safe-area-inset-bottom)); }
}
</style>
</head>
<body>
<header id="cabecalho">
  <div class="cimo">
    <h1>Binders</h1>
    <nav class="troca" aria-label="Escolher binder" style="display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px"><a href="pokedex.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Pokédex</a><a href="30-aniversario.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">30.º Aniversário</a><a href="toploaders.html" aria-current="page" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #f2c14e;color:#111;background:#f2c14e">Toploaders</a><a href="bulk-2.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Bulk 2.0</a></nav>
    <script>try{localStorage.setItem("binder-ultimo","toploaders.html")}catch(e){}</script>
  </div>
  <div class="menuFila">
    <button type="button" id="bMenu" aria-expanded="false" aria-controls="menu">Menu<span id="menuBadge" class="hidden"></span></button>
    <button type="button" id="bPainel">Ocultar painel</button>
    <p id="menuResumo" class="hidden"><span id="menuResumoTexto"></span> <button type="button" id="menuLimpar">Limpar</button></p>
  </div>
  <div id="resumo" aria-live="polite">
    <div class="grupo">
      <div class="linha"><span class="rot">Cartas</span><span class="val chave"><b id="rTenho">0</b><span id="rDe" class="hidden"> de <span id="rTotal">0</span></span></span></div>
      <div class="linha"><span class="rot">Valor</span><span class="val chave"><b id="rValor"></b></span></div>
    </div>
  </div>
  <section id="grafico" aria-label="Evolução do valor">
    <div class="gTopo">
      <h2 id="graficoTitulo">Valor das cartas que tenho, por semana (Cardmarket)</h2>
      <button type="button" id="graficoBotao" aria-expanded="true" aria-controls="graficoCorpo">Ocultar</button>
    </div>
    <div class="gCorpo" id="graficoCorpo">
      <svg id="graficoSvg" role="group" aria-labelledby="gTitulo gDesc"></svg>
      <div id="graficoUm" class="hidden"></div>
      <div id="graficoVariacao"></div>
    </div>
    <div id="graficoDica" class="hidden"></div>
  </section>
  <p class="sincMini"><span class="ponto" id="sincPontoMini" aria-hidden="true"></span><span id="sincTextoMini">A sincronizar</span><span class="selo hidden" id="seloLeitura">Modo de leitura</span></p>
</header>
<nav id="menu" class="hidden" aria-label="Menu">
  <button type="button" data-voo="vista" aria-expanded="false">Vista</button>
  <button type="button" id="abrirFiltros" data-voo="filtros" aria-expanded="false">Filtros</button>
  <button type="button" id="novaCarta">Adicionar carta</button>
  <button type="button" id="mAcrescentar">Acrescentar página</button>
  <button type="button" id="mRemover" data-voo="remover" aria-expanded="false">Remover página</button>
  <button type="button" id="mOrdenar" data-voo="ordenar" aria-expanded="false">Ordenar páginas</button>
  <button type="button" data-voo="copias" aria-expanded="false">Cópias</button>
  <button type="button" id="menuSinc" data-voo="sinc" aria-expanded="false">Sincronização</button>
  <button type="button" data-voo="precos" aria-expanded="false">Sobre os preços</button>
</nav>
<div id="voo" class="hidden" role="dialog" aria-labelledby="vooTitulo">
  <div class="vooTopo"><h2 id="vooTitulo"></h2><button type="button" id="vooFechar">Fechar</button></div>
  <div data-parte="vista" class="hidden">
    <div class="escolhas" role="group" aria-label="Vista">
      <button type="button" id="modoBinder" aria-pressed="true">Binder</button>
      <button type="button" id="modoGrelha" aria-pressed="false">Grelha</button>
    </div>
  </div>
  <div data-parte="filtros" class="hidden">
  <div id="filtros">
    <div class="fila">
      <input type="search" id="procura" placeholder="Nome ou número da carta" aria-label="Procurar por nome ou número da carta">
      <select id="fEstado" aria-label="Estado">
        <option value="">Todas</option><option value="tenho">Tenho</option><option value="falta">Faltam</option>
      </select>
      <button type="button" id="limpar">Limpar filtros</button>
    </div>
  </div>
  </div>
  <div data-parte="remover" class="hidden">
    <p class="vooNota">Só é possível remover páginas vazias.</p>
    <ul class="listaPaginas" id="listaRemover"></ul>
  </div>
  <div data-parte="ordenar" class="hidden">
    <ul class="listaPaginas" id="listaOrdenar"></ul>
  </div>
  <div data-parte="copias" class="hidden">
    <div class="fila" id="copias">
      <button type="button" id="exportar">Exportar cópia</button>
      <button type="button" id="importar">Importar cópia</button>
      <input type="file" id="ficheiro" class="hidden" accept=".json,application/json">
    </div>
  </div>
  <div data-parte="sinc" class="hidden">
    <div id="sinc" role="group" aria-labelledby="sincTitulo">
      <h2 id="sincTitulo">Sincronização</h2>
      <p class="sincLinha"><span id="sincPonto" aria-hidden="true"></span><span id="sincTexto" role="status">A sincronizar</span></p>
      <p id="sincExplica" class="sincAjuda hidden">Para editar, cole a chave de acesso do dono.</p>
      <button type="button" id="sincAgora">Sincronizar agora</button>
      <details id="sincDetalhes" open>
        <summary>Chave de acesso (colar aqui)</summary>
        <label>Chave de acesso do GitHub<input type="password" id="sincChave" maxlength="255" autocomplete="off" spellcheck="false"></label>
        <div class="sincBotoes"><button type="button" id="sincGuardar">Guardar chave</button><button type="button" id="sincRemover">Remover chave</button></div>
        <div id="sincConfirmar" class="hidden"><p>Remover a chave? Este aparelho volta ao modo de leitura.</p>
        <div class="sincBotoes"><button type="button" id="sincSim">Confirmar</button><button type="button" id="sincNao">Cancelar</button></div></div>
        <p id="sincGuardada"></p>
        <p class="sincAjuda">A chave fica guardada só neste browser. Crie uma chave limitada ao repositório binder-pokemon, com permissão de conteúdos para leitura e escrita.</p>
      </details>
    </div>
  </div>
  <div data-parte="precos" class="hidden">
    <footer>__PRECOS__</footer>
    <p class="ajudaTexto">O número de cartas e o valor contam as cartas marcadas como Tenho.</p>
  </div>
</div>
<span id="aviso" role="status"></span>
<button type="button" id="bMostrar" class="hidden">Mostrar cabeçalho</button>
<main>
  <div id="barraMover" class="hidden" role="status"><span id="barraMoverTexto"></span> <button type="button" id="cancelarMover">Cancelar</button></div>
  <div id="livro">
    <button type="button" class="seta" id="setaAnterior" aria-label="Página anterior" title="Página anterior">‹</button>
    <section class="painel hidden" id="contracapa" aria-label="Contracapa">
      <h2>Legenda</h2>
      <ul>
        <li><span class="amostra a-tenho"></span>Tenho</li>
        <li><span class="amostra a-falta"></span>Falta</li>
        <li><span class="amostra a-minha"></span>Adicionada por mim</li>
        <li><span class="amostra a-vazia"></span>Bolsa vazia</li>
      </ul>
      <h2>Totais</h2>
      <dl>
        <dt>Cartas</dt><dd id="kTenho"></dd>
        <dt>Valor</dt><dd id="kValor"></dd>
      </dl>
    </section>
    <section class="folha" id="folha">
      <div class="cabPagina"></div>
      <div class="grelha" id="grelhaPokedex"></div>
      <button type="button" id="cantoAnterior" aria-label="Página anterior" title="Página anterior">‹</button>
      <button type="button" class="numero"></button>
    </section>
    <div id="lombada" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <section class="folha" id="folhaDir">
      <div class="cabPagina"></div>
      <div class="grelha" id="grelhaDireita"></div>
      <button type="button" class="numero"></button>
    </section>
    <div class="capa hidden" id="capa" role="region" aria-label="Capa do Binder Toploaders">
      <h2 class="so-leitor">Binder Toploaders</h2>
      <div id="pilha" aria-hidden="true"></div>
      <span class="moldura" aria-hidden="true"></span>
    </div>
    <section class="painel hidden" id="verso" aria-label="Verso da contracapa"></section>
    <nav id="geracoesLivro" aria-label="Separadores por secção"></nav>
    <button type="button" class="seta" id="setaSeguinte" aria-label="Página seguinte" title="Página seguinte">›</button>
  </div>
  <div id="barraPaginas">
    <button type="button" id="bPrimeira">Primeira</button>
    <button type="button" id="bAnterior">Anterior</button>
    <input type="range" id="deslizador" min="1" max="19" step="1" value="1" aria-label="Escolher a página">
    <span id="deslizadorTexto" aria-live="polite"></span>
    <label class="marcar">Ir para <input type="number" id="paginaIr" min="1" aria-label="Ir para a página"></label>
    <button type="button" id="bSeguinte">Seguinte</button>
    <button type="button" id="bUltima">Última</button>
  </div>
  <p id="semResultados" class="hidden">Nenhuma carta corresponde aos filtros.</p>
</main>
<dialog id="dialogo" aria-labelledby="dTitulo">
  <div class="caixa">
    <div class="topo">
      <h2 id="dTitulo"></h2>
      <button type="button" class="estado" id="dEstado"></button>
      <span class="estado" id="dEtiqueta"></span>
      <button type="button" id="dFechar">Fechar</button>
    </div>
    <div id="dFicha"></div>
    <div id="dEscolha" class="hidden">
      <div class="barraEscolha">
        <input type="search" id="dProcura" placeholder="Procurar por nome, coleção ou número" aria-label="Procurar nas cartas">
        <label class="marcar"><input type="checkbox" id="dSo"> Só as da página</label>
        <button type="button" id="dMudar">Mudar Pokémon</button>
      </div>
      <p id="dNotaEscolha" role="status"></p>
      <div id="dCheia" class="hidden" role="alert"></div>
      <div class="opcoes" id="dOpcoes"></div>
    </div>
    <form id="dForm" class="hidden" novalidate autocomplete="off">
      <div id="cEsquerda">
      <div class="colar">
        <label>Cole aqui a ligação do Cardmarket ou do CollectHolo<input type="url" id="cLigacao" maxlength="1000"></label>
        <button type="button" id="cPreencher">Preencher</button>
        <p id="cAviso" role="status"></p>
        <button type="button" id="cIr" class="hidden"></button>
      </div>
      <div class="lugar">
        <label>Página<select id="cPagina"></select></label>
        <label>Bolsa<select id="cBolsa"></select></label>
        <p class="erro" id="eLugar" role="alert"></p>
      </div>
      <details id="cDetalhes" open>
      <summary>Ver e corrigir os dados</summary>
      <div id="cCampos">
      <label class="longo2">Nome da carta (obrigatório)<input type="text" id="cNome" maxlength="120"><span class="erro" id="eNome" role="alert"></span></label>
      <label>Coleção<input type="text" id="cColecao" maxlength="120"></label>
      <label>Código<input type="text" id="cCodigo" maxlength="30"></label>
      <label>Número<input type="text" id="cNumero" maxlength="30"></label>
      <label>Preço em euros<input type="text" id="cPreco" inputmode="decimal" maxlength="12"><span class="erro" id="ePreco" role="alert"></span></label>
      <label class="longo2">Endereço da imagem (opcional)<input type="url" id="cImg" maxlength="1000">
        <small>No site, clique com o botão direito na imagem e escolha Copiar endereço da imagem</small><span class="erro" id="eImg" role="alert"></span></label>
      <label class="longo2">Ligação (Cardmarket ou CollectHolo)<input type="url" id="cUrl" maxlength="1000"><span class="erro" id="eUrl" role="alert"></span></label>
      </div>
      </details>
      </div>
      <div id="cPreviaCaixa"><div class="arte" id="cPrevia"></div></div>
      <div id="cAcoes"><button type="submit" id="cGuardar">Guardar</button><button type="button" id="cCancelar">Cancelar</button></div>
    </form>
  </div>
</dialog>
<script>
"use strict";
const CARTAS = __CARTAS__;
/* Código de coleção (em minúsculas) para a pasta das imagens no CollectHolo. */
const IMAGENS = __IMAGENS__;
const CHAVE = "binder-toploaders-v1";
/* Todas as opções de "Escolher cartas". */
const CATALOGO = __CATALOGO__;
/* Ficheiro deste binder no ramo "dados" do repositório. */
const SYNC = { owner: "FredSa90", repo: "binder-pokemon", branch: "dados", path: "sync/toploaders.json" };
/* Hora da última alteração de cada elemento do estado. */
function limparMods(mod) {
  const limpo = {};
  if (mod && typeof mod === "object") {
    for (const [k, t] of Object.entries(mod)) if (/^[opxchd]:/.test(k) && Number.isFinite(t) && t > 0) limpo[k] = t;
  }
  return limpo;
}
const TOTAL = CARTAS.length;
/* Tamanho de cada página do binder. */
const COLS = 3, ROWS = 3, POR_PAGINA = COLS * ROWS;
/* Páginas do binder físico. */
const PAGINAS = __PAGINAS__;
const EXTRAS = "Extras";
const LINGUAS = { EN: "Inglês", JP: "Japonês" };

const $ = (s) => document.getElementById(s);
const simples = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
function euros(v) {
  if (v === null) return "Sem preço";
  const [inteiro, decimal] = v.toFixed(2).split(".");
  return inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") + "," + decimal + "\u00a0€";
}

function el(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto !== undefined) e.textContent = texto;
  return e;
}

const semZeros = (n) => n.replace(/^0+(?=.)/, "");
const numeroLongo = (n) => (/^\d+$/.test(n) ? n.padStart(3, "0") : n);
const legenda = (c) => [c.cc, numeroLongo(c.num)].filter(Boolean).join(" ");
const nomeCompleto = (c) => [legenda(c), c.n].filter(Boolean).join(" ");

/* Só são aceites endereços http e https. */
function enderecoSeguro(texto) {
  try {
    const u = new URL(texto);
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : "";
  } catch (e) { return ""; }
}

function limparPersonalizada(m) {
  if (!m || typeof m !== "object" || !/^u[1-9]\d*$/.test(m.id)) return null;
  const texto = (v) => (typeof v === "string" ? v.trim().slice(0, 1000) : "");
  if (!texto(m.nome)) return null;
  return {
    id: m.id, nome: texto(m.nome), colecao: texto(m.colecao), codigo: texto(m.codigo), numero: texto(m.numero),
    preco: typeof m.preco === "number" && Number.isFinite(m.preco) && m.preco >= 0 ? m.preco : null,
    img: enderecoSeguro(texto(m.img)), url: enderecoSeguro(texto(m.url)),
    ...(texto(m.raridade) ? { raridade: texto(m.raridade) } : {}), ...(texto(m.cat) ? { cat: texto(m.cat) } : {}),
  };
}
const paraCarta = (m) => ({
  id: m.id, r: m.raridade || "", cat: m.cat || "", n: m.nome, cc: m.codigo, c: m.colecao, num: m.numero, p: m.preco, g: EXTRAS, s: EXTRAS,
  img: m.img, url: m.url, lg: "", ref: "", meu: true,
});

/* Estado guardado no navegador. Sem acesso ao armazenamento, a página continua a funcionar. */
const idsBase = new Set(CARTAS.map((c) => c.id));
/* Disposição guardada: ordem das páginas (identificadores estáveis: "p" as do ficheiro, "n" as novas,
   "a" as abertas sozinhas) e lugar das cartas adicionadas, como [página, bolsa]. */
function limparDisp(d) {
  if (!d || typeof d !== "object" || !Array.isArray(d.ordem)) return null;
  const ordem = [...new Set(d.ordem.filter((p) => typeof p === "string" && /^[pna]\d+$/.test(p)))].slice(0, 500);
  if (!ordem.length) return null;
  const pos = {}, dados = d.pos && typeof d.pos === "object" ? d.pos : {};
  for (const k of Object.keys(dados).sort()) {
    const v = dados[k];
    if (/^(u\d+|tl-\d+-\d+)$/.test(k) && Array.isArray(v) && ordem.includes(v[0]) && Number.isInteger(v[1]) && v[1] >= 1 && v[1] <= POR_PAGINA) pos[k] = [v[0], v[1]];
  }
  /* Pokémon atribuído a uma página. Só existe quando há algum, para não alterar o que já estava guardado. */
  const esp = {}, atribuidas = d.esp && typeof d.esp === "object" ? d.esp : {};
  for (const k of Object.keys(atribuidas).sort()) if (ordem.includes(k) && typeof atribuidas[k] === "string" && atribuidas[k]) esp[k] = atribuidas[k].slice(0, 40);
  return Object.keys(esp).length ? { ordem, pos, esp } : { ordem, pos };
}
function limparEstado(dados) {
  const objeto = (o) => o && typeof o === "object" && !Array.isArray(o);
  if (!objeto(dados) || dados.binder !== CHAVE || !objeto(dados.owned)) return null;
  const limpo = { binder: CHAVE, owned: {}, custom: [],
    vista: dados.vista === "grelha" ? "grelha" : "binder",
    pagina: Number.isInteger(dados.pagina) && dados.pagina >= 0 ? dados.pagina : 0 };
  limpo.historico = (Array.isArray(dados.historico) ? dados.historico : [])
    .filter((h) => h && /^\d{4}-\d{2}-\d{2}$/.test(h.date) && Number.isFinite(h.value) && h.value >= 0)
    .map((h) => ({ date: h.date, value: h.value }));
  for (const k of ["graficoFechado", "painelOculto", "cabecalhoOculto"]) if (typeof dados[k] === "boolean") limpo[k] = dados[k];
  const vistos = new Set();
  for (const bruta of Array.isArray(dados.custom) ? dados.custom : []) {
    const m = limparPersonalizada(bruta);
    if (!m || vistos.has(m.id)) continue;
    vistos.add(m.id);
    limpo.custom.push(m);
  }
  const maior = Math.max(0, ...limpo.custom.map((m) => Number(m.id.slice(1))));
  limpo.mod = limparMods(dados.mod);
  const disp = limparDisp(dados.disp);
  if (disp) limpo.disp = disp;
  limpo.seq = Math.max(maior + 1, Number.isInteger(dados.seq) ? dados.seq : 1);
  for (const [k, v] of Object.entries(dados.owned)) if (v === true && (idsBase.has(k) || vistos.has(k))) limpo.owned[k] = true;
  return limpo;
}
/* Todas as cartas do binder são cartas que o dono tem. Sem marca guardada (mod) contam como "Tenho",
   com a hora mais antiga possível: qualquer alteração feita à mão ganha sempre. */
function comPosse(e) {
  e.mod = e.mod || {};
  for (const c of CARTAS) {
    if (e.mod["o:" + c.id]) continue;
    e.owned[c.id] = true;
    e.mod["o:" + c.id] = 1;
  }
  return e;
}
function ler() {
  try { return limparEstado(JSON.parse(localStorage.getItem(CHAVE))); } catch (e) { return null; }
}

/* Modo de leitura: só edita quem tem neste aparelho uma chave não recusada.
   Aberta a partir de um ficheiro, a página continua editável. */
let chaveRecusada = false, chavePorValidar = false;
function temChave() {
  try { return Boolean(localStorage.getItem("binder-sync-chave")); } catch (e) { return false; }
}
const calcularModo = () => (location.protocol !== "http:" && location.protocol !== "https:") || (temChave() && !chaveRecusada && !chavePorValidar);
let modoEdicao = calcularModo();
const podeEditar = () => modoEdicao;
const SINCRONIZADOS = ["owned", "pick", "extras", "custom", "mod", "seq", "historico", "posse", "disp"];
const preferencias = () => Object.fromEntries(Object.entries(estado).filter(([k]) => !SINCRONIZADOS.includes(k)));
/* Cópia local tal como estava: um visitante não lhe altera as marcas. */
let guardado = null;
function lerGuardado() { return ler() || guardado; }
function gravarPreferencias() {
  const local = lerGuardado();
  if (!local) return false;
  for (const k of new Set([...Object.keys(local), ...Object.keys(estado)])) {
    if (SINCRONIZADOS.includes(k)) continue;
    if (k in estado) local[k] = estado[k]; else delete local[k];
  }
  try { localStorage.setItem(CHAVE, JSON.stringify(local)); return true; } catch (e) { return false; }
}

function gravar() {
  if (!podeEditar()) return gravarPreferencias();
  marcarAlteracoes();
  try {
    localStorage.setItem(CHAVE, JSON.stringify(estado));
    return true;
  } catch (e) {
    $("aviso").textContent = "Não foi possível guardar neste navegador. Use Exportar cópia.";
    return false;
  }
}

let estado = comPosse(ler() || { binder: CHAVE, owned: {}, vista: "binder", pagina: 0, custom: [], seq: 1, historico: [] });
/* Bolsa aberta na janela. */
let aberta = null;
/* Formulário aberto: { id } para editar, { id: null } para carta nova. */
let formulario = null;

/* Bolsas: uma por carta. */
const base = CARTAS.map((c) => ({ chave: c.id, carta: c }));
let extras = [];
const todas = () => base.concat(extras);
const porChave = new Map(base.map((b) => [b.chave, b]));

/* Filtros */
function filtros() {
  return {
    texto: simples($("procura").value.trim()),
    estado: $("fEstado").value,
  };
}
function visivel(b, f) {
  const c = b.carta;
  if (f.texto) {
    const n = /^#?(\d+)$/.exec(f.texto);
    if (n ? semZeros(c.num.split("/")[0]) !== semZeros(n[1]) : !simples([nomeCompleto(c), c.num, c.c, c.ref].join(" | ")).includes(f.texto)) return false;
  }
  if (f.estado === "tenho" && !estado.owned[b.chave]) return false;
  if (f.estado === "falta" && estado.owned[b.chave]) return false;
  return true;
}

/* Imagens */
/* Carta sem foto: nome e referência em texto. */
function semFoto(carta) {
  const d = el("div", "semImagem texto");
  d.append(el("strong", "", carta.n));
  const ref = carta.ref || [carta.c, carta.num].filter(Boolean).join(" ");
  if (ref) d.append(el("small", "", ref));
  return d;
}
function imagem(carta) {
  if (!carta.img) return semFoto(carta);
  const img = el("img");
  img.loading = "lazy";
  img.decoding = "async";
  img.referrerPolicy = "no-referrer";
  img.alt = carta.n;
  img.draggable = false;
  img.onerror = () => img.replaceWith(semFoto(carta));
  img.src = carta.img;
  return img;
}

function pintarBotao(botao, tenho, nome) {
  botao.textContent = tenho ? "Tenho" : "Falta";
  if (botao.tagName !== "BUTTON") { botao.dataset.tenho = String(tenho); return; }
  botao.setAttribute("aria-pressed", String(tenho));
  botao.title = tenho ? "Marcar como em falta" : "Marcar como comprada";
  botao.setAttribute("aria-label", nome + ": " + botao.textContent + ". " + botao.title);
}

/* Ligação para a pesquisa no Cardmarket. Para mudar o formato da pesquisa, alterar só esta função. */
function cardmarketUrl(card) {
  return "https://www.cardmarket.com/en/Pokemon/Products/Search?searchString=" +
    encodeURIComponent([card.n, card.num].filter(Boolean).join(" "));
}

function ligacaoExterna(classe, texto, url) {
  const a = el("a", classe, texto);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

/* Etiqueta curta da raridade, quando é conhecida. */
const RARIDADE_CURTA = { IR: "IR", SIR: "SIR", "Illustration Rare": "IR", "Special Illustration Rare": "SIR",
  "Futuristic Rare": "FR", "Mew RGB": "RGB", Promo: "Promo", CHR: "CHR", CSR: "CSR" };
/* Construção das bolsas */
function criarBolsa(b) {
  const c = b.carta, raiz = el("article", "bolsa");
  raiz.dataset.chave = b.chave;
  const arte = el("button", "arte");
  arte.type = "button";
  arte.dataset.acao = "abrir";
  arte.setAttribute("aria-label", "Ver a carta " + nomeCompleto(c));
  arte.append(imagem(c));
  const titulo = el("div", "titulo");
  if (legenda(c)) titulo.append(el("span", "", legenda(c)));
  titulo.append(c.n);
  titulo.title = nomeCompleto(c);
  const linha = el("div", "info");
  const curta = RARIDADE_CURTA[c.r];
  if (curta) linha.append(el("span", "raridade r-" + curta, curta));
  linha.append(el("span", "preco", euros(c.p)));
  const etiquetas = el("div", "info");
  etiquetas.append(ligacaoExterna("cm", "Cardmarket", cardmarketUrl(c)));
  const botao = el("button", "estado");
  botao.type = "button";
  botao.dataset.acao = "estado";
  raiz.replaceChildren(arte, titulo, linha, etiquetas, botao);
  b.ui = { raiz, botao };
  return raiz;
}
function atualizarBolsa(b) {
  const tenho = Boolean(estado.owned[b.chave]);
  b.ui.raiz.classList.toggle("tenho", tenho);
  b.ui.raiz.classList.toggle("falta", !tenho);
  pintarBotao(b.ui.botao, tenho, b.carta.n);
}

/* Bolsas que passam os filtros, pela ordem do binder. */
let filtradas = base;
let filtrosAtivos = false;
let sequencia = [];
let dupla = false;
let vistaAnterior = null;
const emBinder = () => estado.vista === "binder";

const lista = () => (filtrosAtivos ? filtradas : sequencia);
const totalPaginas = () => Math.max(1, Math.ceil(lista().length / POR_PAGINA));
const paginaDe = (b) => Math.floor(lista().indexOf(b) / POR_PAGINA) + 1;
/* Uma "vista" é o que se vê de cada vez. Com o livro aberto em duas folhas: 0 é a capa,
   1 é a contracapa e a página 1, depois as páginas 2 e 3, 4 e 5, e assim por diante.
   Com uma só folha: 0 é a capa e cada página é uma vista. */
const vistaDePagina = (p) => (!dupla || p < 2 ? p : Math.floor(p / 2) + 1);
const paginaDaVista = (v) => (!dupla || v < 2 ? v : 2 * v - 2);
const ultimaVista = () => vistaDePagina(totalPaginas());
const primeiraVista = () => (filtrosAtivos ? 1 : 0);
const vistaAtualDoEstado = () => vistaDePagina(estado.pagina);

/* Páginas à esquerda e à direita numa vista. */
function paginasDaVista(v) {
  if (v === 0) return { esq: null, dir: null };
  if (!dupla) return { esq: v, dir: null };
  if (v === 1) return { esq: null, dir: 1 };
  const esq = 2 * v - 2;
  return { esq, dir: esq + 1 <= totalPaginas() ? esq + 1 : null };
}

function rotulo(v) {
  const total = totalPaginas(), { esq, dir } = paginasDaVista(v);
  if (v === 0) return "Capa";
  if (dupla && v === 1) return "Contracapa e página 1 de " + total;
  return (dir ? "Páginas " + esq + " e " + dir : "Página " + esq) + " de " + total;
}

/* As cartas adicionadas pertencem ao grupo "Extras". */
function aplicarPersonalizadas() {
  for (const b of extras) { porChave.delete(b.chave); b.ui.raiz.remove(); }
  extras = estado.custom.map((m) => ({ chave: m.id, carta: paraCarta(m) }));
  for (const b of extras) porChave.set(b.chave, b);
  $("grelhaPokedex").append(...extras.map(criarBolsa));
  montarSequencia();
}

/* Identificadores das páginas pela ordem atual. */
let paginasIds = [];
/* A sequência tem 9 lugares por página; null é uma bolsa vazia. Sem disposição guardada vale a do
   ficheiro. As cartas adicionadas sem lugar guardado, ou com o lugar já ocupado, vão para as
   primeiras bolsas vazias e, sem nenhuma livre, abrem páginas novas. */
function montarSequencia() {
  const d = estado.disp;
  const ordem = d ? d.ordem.slice() : Array.from({ length: PAGINAS }, (_, i) => "p" + (i + 1));
  /* Lugar guardado de uma carta, se a página ainda existir. */
  const guardada = (b) => { const p = d && d.pos[b.chave]; return p && ordem.includes(p[0]) ? p : null; };
  for (const b of base) if (!guardada(b) && !ordem.includes("p" + b.carta.pg)) ordem.push("p" + b.carta.pg);
  sequencia = Array(ordem.length * POR_PAGINA).fill(null);
  const lugar = (pagina, bolsa) => ordem.indexOf(pagina) * POR_PAGINA + bolsa - 1;
  const soltas = [];
  const por = (b, i) => { if (!sequencia[i]) sequencia[i] = b; else soltas.push(b); };
  /* Primeiro as originais que não foram mexidas, depois as movidas e por fim as adicionadas. */
  for (const b of base) if (!guardada(b)) por(b, lugar("p" + b.carta.pg, b.carta.bo));
  for (const b of base) if (guardada(b)) por(b, lugar(...guardada(b)));
  for (const b of extras) { if (guardada(b)) por(b, lugar(...guardada(b))); else soltas.push(b); }
  let livre = 0, automatica = 1;
  for (const b of soltas) {
    while (livre < sequencia.length && sequencia[livre]) livre++;
    if (livre === sequencia.length) {
      while (ordem.includes("a" + automatica)) automatica++;
      ordem.push("a" + automatica);
      sequencia.push(...Array(POR_PAGINA).fill(null));
    }
    sequencia[livre] = b;
  }
  paginasIds = ordem;
  ordemAlterada = true;
}

/* A disposição que está no ecrã, pronta a alterar. */
function copiaDisposicao() {
  const pos = {};
  for (const b of todas()) {
    const i = sequencia.indexOf(b);
    if (i < 0) continue;
    const p = [paginasIds[Math.floor(i / POR_PAGINA)], i % POR_PAGINA + 1];
    /* Das originais só se guarda o que difere do ficheiro. */
    if (b.carta.meu || !noLugarDoFicheiro(b, p)) pos[b.chave] = p;
  }
  return { ordem: paginasIds.slice(), pos, esp: { ...((estado.disp && estado.disp.esp) || {}) } };
}
const noLugarDoFicheiro = (b, p) => p[0] === "p" + b.carta.pg && p[1] === b.carta.bo;
const novaPaginaId = () => "n" + (Date.now() * 1000 + Math.floor(Math.random() * 1000));
const cartasDaPagina = (i) => sequencia.slice(i * POR_PAGINA, (i + 1) * POR_PAGINA).filter(Boolean);
function mudarDisposicao(alterar) {
  if (!podeEditar()) return;
  const d = copiaDisposicao();
  alterar(d);
  /* Uma original que volta ao lugar do ficheiro deixa de ter lugar guardado. */
  for (const b of base) if (d.pos[b.chave] && noLugarDoFicheiro(b, d.pos[b.chave])) delete d.pos[b.chave];
  estado.disp = limparDisp(d);
  montarSequencia();
  gravar();
  aplicar();
}
function resumoPagina(i) {
  const cartas = cartasDaPagina(i);
  if (!cartas.length) return "Vazia";
  const nomes = cartas.slice(0, 3).map((b) => b.carta.n).join(", ");
  return cartas.length > 3 ? nomes + " e mais " + (cartas.length - 3) : nomes;
}
function linhaPagina(i, botoes) {
  const li = el("li"), nome = el("div", "nomePagina", "Página " + (i + 1));
  nome.append(el("small", "", resumoPagina(i)));
  li.append(nome, ...botoes);
  return li;
}
function botaoPagina(texto, descricao, acao) {
  const e = el("button", "", texto);
  e.type = "button";
  e.setAttribute("aria-label", descricao);
  e.onclick = acao;
  return e;
}
function acrescentarPagina() {
  if (!podeEditar()) return;
  fecharMenu();
  $("limpar").onclick();
  mudarDisposicao((d) => d.ordem.push(novaPaginaId()));
  irPagina(totalPaginas());
  $("aviso").textContent = "Página " + paginasIds.length + " acrescentada no fim.";
}
function listarRemover() {
  const vazias = paginasIds.map((_, i) => i).filter((i) => !cartasDaPagina(i).length);
  $("listaRemover").replaceChildren(...vazias.map((i) => linhaPagina(i, [botaoPagina("Remover", "Remover a página " + (i + 1), () => {
    const id = paginasIds[i];
    mudarDisposicao((d) => { d.ordem = d.ordem.filter((p) => p !== id); });
    listarRemover();
    posicionar();
  })])));
  if (!vazias.length) $("listaRemover").append(el("li", "", "Não há páginas vazias."));
}
function moverPagina(i, sentido) {
  const j = i + sentido;
  if (j < 0 || j >= paginasIds.length) return;
  mudarDisposicao((d) => { [d.ordem[i], d.ordem[j]] = [d.ordem[j], d.ordem[i]]; });
  listarOrdenar();
  /* O foco acompanha a página que se moveu. */
  const botoes = $("listaOrdenar").children[j].querySelectorAll("button");
  const alvo = botoes[sentido < 0 ? 0 : 1];
  (alvo.disabled ? botoes[sentido < 0 ? 1 : 0] : alvo).focus();
}
function listarOrdenar() {
  $("listaOrdenar").replaceChildren(...paginasIds.map((_, i) => {
    const subir = botaoPagina("▲", "Subir a página " + (i + 1), () => moverPagina(i, -1));
    const descer = botaoPagina("▼", "Descer a página " + (i + 1), () => moverPagina(i, 1));
    subir.disabled = i === 0;
    descer.disabled = i === paginasIds.length - 1;
    return linhaPagina(i, [subir, descer]);
  }));
}

/* Cartas pela ordem das bolsas. */
const doBinder = () => sequencia.filter(Boolean);
function posicao(b) {
  const i = sequencia.indexOf(b);
  return "Página " + (Math.floor(i / POR_PAGINA) + 1) + ", bolsa " + (i % POR_PAGINA + 1);
}

function pintarEstadoDialogo(tenho, nome) {
  pintarBotao($("dEstado"), tenho, nome);
  pintarBotao($("dEtiqueta"), tenho, nome);
}
/* Para visitantes os botões "Tenho" e "Falta" passam a simples etiquetas. */
function ajustarEtiquetas() {
  const tipo = podeEditar() ? "BUTTON" : "SPAN";
  for (const b of todas()) {
    if (b.ui.botao.tagName === tipo) continue;
    const novo = el(tipo.toLowerCase(), "estado");
    if (tipo === "BUTTON") { novo.type = "button"; novo.dataset.acao = "estado"; }
    b.ui.botao.replaceWith(novo);
    b.ui.botao = novo;
  }
}

function aplicar() {
  ajustarEtiquetas();
  const f = filtros();
  filtrosAtivos = Boolean(f.texto || f.estado);
  indicarFiltros([f.texto, f.estado].filter(Boolean).length);
  $("abrirFiltros").textContent = filtrosAtivos ? "Filtros (ativos)" : "Filtros";
  /* Com filtros ativos a capa dá lugar à primeira página. */
  if (filtrosAtivos && estado.pagina === 0) estado.pagina = 1;
  filtradas = doBinder().filter((b) => visivel(b, f));
  for (const b of todas()) atualizarBolsa(b);
  $("semResultados").classList.toggle("hidden", filtradas.length > 0);
  if (aMover && (filtrosAtivos || !podeEditar() || !porChave.has(aMover) || !emBinder())) cancelarMover();
  resumo();
  paginar();
}

/* Os elementos de uma página do binder. */
function montarFolha(pagina, primeiraBranca) {
  const folha = lista().slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA);
  let b = primeiraBranca;
  return Array.from({ length: POR_PAGINA }, (_, i) => {
    if (folha[i]) return folha[i].ui.raiz;
    const vazia = brancas[b++];
    /* Com filtros os espaços do fim não são bolsas do binder. */
    if (!filtrosAtivos && podeEditar()) vazia.append(botaoMais(pagina, i + 1));
    return vazia;
  });
}
function botaoMais(pagina, bolsa) {
  const e = el("button", "mais", "+");
  e.type = "button";
  e.dataset.acao = "mais";
  e.dataset.pagina = paginasIds[pagina - 1];
  e.dataset.bolsa = bolsa;
  e.title = "Adicionar carta nesta bolsa";
  e.setAttribute("aria-label", "Adicionar carta na página " + pagina + ", bolsa " + bolsa);
  return e;
}

function animar(sentido) {
  for (const id of ["folha", "folhaDir", "capa", "contracapa", "verso"]) {
    $(id).classList.remove("virar", "tras");
    void $(id).offsetWidth;
    $(id).classList.add("virar");
    if (sentido < 0) $(id).classList.add("tras");
  }
}

/* Mostra todas as bolsas filtradas (Grelha) ou a vista atual do livro (Binder). */
function paginar() {
  const binder = emBinder(), total = totalPaginas();
  const esquerda = $("grelhaPokedex"), direita = $("grelhaDireita");
  const foco = $("livro").contains(document.activeElement) ? document.activeElement : null;
  if (binder && estado.pagina > total) { estado.pagina = total; gravar(); }

  const v = vistaAtualDoEstado();
  for (const e of brancas) e.replaceChildren();
  const { esq, dir } = binder ? paginasDaVista(v) : { esq: null, dir: null };
  const folhaEsq = !binder ? filtradas.map((b) => b.ui.raiz) : esq ? montarFolha(esq, 0) : [];
  const folhaDir = dir ? montarFolha(dir, POR_PAGINA) : [];
  esquerda.dataset.pagina = esq ? paginasIds[esq - 1] : "";
  direita.dataset.pagina = dir ? paginasIds[dir - 1] : "";
  cabecalho("folha", esq);
  cabecalho("folhaDir", dir);

  esquerda.append(...direita.children);
  const mostrar = new Set([...folhaEsq, ...folhaDir]);
  for (const e of esquerda.children) e.classList.toggle("hidden", !mostrar.has(e));
  /* A ordem no documento acompanha a ordem nas folhas, também para o teclado. */
  if (binder) {
    for (const e of mostrar) e.classList.remove("hidden");
    esquerda.append(...folhaEsq);
    direita.append(...folhaDir);
    ordemAlterada = true;
  } else if (ordemAlterada) {
    esquerda.append(...doBinder().map((b) => b.ui.raiz));
    ordemAlterada = false;
  }
  $("livro").classList.toggle("hidden", !filtradas.length);
  $("barraPaginas").classList.toggle("hidden", !filtradas.length);
  $("capa").classList.toggle("hidden", !binder || v !== 0);
  $("contracapa").classList.toggle("hidden", !binder || !dupla || v !== 1);
  $("verso").classList.toggle("hidden", !binder || !dupla || v < 2 || Boolean(dir));
  /* Na capa de duas folhas, a metade esquerda fica vazia mas ocupa o mesmo espaço. */
  $("folha").classList.toggle("hidden", binder && !esq && !(dupla && v === 0));
  $("folha").classList.toggle("semFolha", binder && !esq);
  $("folhaDir").classList.toggle("hidden", !dir);
  $("lombada").classList.toggle("fechada", binder && v === 0);
  if (foco && !foco.closest(".hidden")) foco.focus({ preventScroll: true });
  if (!binder) { vistaAnterior = null; return; }

  $("folha").querySelector(".numero").textContent = esq || "";
  $("folhaDir").querySelector(".numero").textContent = dir || "";
  const inicio = v <= primeiraVista(), fim = v >= ultimaVista();
  for (const id of ["setaAnterior", "bAnterior", "bPrimeira", "cantoAnterior"]) $(id).disabled = inicio;
  for (const id of ["setaSeguinte", "bSeguinte", "bUltima"]) $(id).disabled = fim;
  $("deslizador").min = primeiraVista();
  $("deslizador").max = ultimaVista();
  $("deslizador").value = v;
  $("deslizadorTexto").textContent = rotulo(v);
  const numeroEsq = $("folha").querySelector(".numero"), numeroDir = $("folhaDir").querySelector(".numero");
  numeroEsq.disabled = dupla ? inicio : fim;
  numeroEsq.title = dupla ? "Página anterior" : "Página seguinte";
  numeroDir.disabled = fim;
  numeroDir.title = "Página seguinte";
  $("paginaIr").max = total;
  if (vistaAnterior !== null && vistaAnterior !== v) animar(v - vistaAnterior);
  vistaAnterior = v;
}

/* Passa à vista seguinte ou anterior. */
function virar(sentido) {
  const nova = Math.min(ultimaVista(), Math.max(primeiraVista(), vistaAtualDoEstado() + sentido));
  if (nova !== vistaAtualDoEstado()) irPagina(paginaDaVista(nova));
}

function irPagina(n) {
  if (!emBinder() || !Number.isFinite(n)) return;
  const nova = Math.min(totalPaginas(), Math.max(primeiraVista(), Math.trunc(n)));
  if (nova === estado.pagina) return;
  estado.pagina = nova;
  gravar();
  paginar();
}

/* Calcula o tamanho das bolsas para o livro caber na janela. */
/* Painel lateral em ecrãs largos; cabeçalho no topo nos estreitos e na aplicação instalada. */
const modoInstalado = window.matchMedia("(display-mode: standalone)");
const usaLateral = () => window.innerWidth >= 1100 && !modoInstalado.matches && navigator.standalone !== true;
const alturaCabecalho = () => (usaLateral() || estado.cabecalhoOculto ? 0 : $("cabecalho").offsetHeight);

function aplicarEsquema() {
  const lateral = usaLateral(), corpo = document.body;
  const recolhido = lateral && Boolean(estado.painelOculto), semCabecalho = !lateral && Boolean(estado.cabecalhoOculto);
  corpo.classList.toggle("lateral", lateral);
  corpo.classList.toggle("cabecalho-topo", !lateral);
  corpo.classList.toggle("painel-oculto", recolhido);
  corpo.classList.toggle("sem-cabecalho", semCabecalho);
  /* "Ocultar painel" é um item do menu; recolhido ou no topo, é um botão do cabeçalho. */
  const casa = !lateral ? document.querySelector(".menuFila") : recolhido ? $("cabecalho") : $("menu");
  if ($("bPainel").parentElement !== casa) {
    if (lateral) casa.append($("bPainel")); else casa.insertBefore($("bPainel"), $("menuResumo"));
  }
  const texto = !lateral ? "Ocultar cabeçalho" : recolhido ? "Mostrar painel" : "Ocultar painel";
  if ($("bPainel").textContent !== texto) $("bPainel").textContent = texto;
  $("bPainel").setAttribute("aria-expanded", String(!recolhido));
  $("bMostrar").classList.toggle("hidden", !semCabecalho);
}

function redispor() {
  dimensionar();
  paginar();
  desenharGrafico();
  dimensionar();
}

function alternarPainel() {
  if (usaLateral()) estado.painelOculto = !estado.painelOculto;
  else estado.cabecalhoOculto = !estado.cabecalhoOculto;
  gravar();
  fecharMenu();
  redispor();
  $(!usaLateral() && estado.cabecalhoOculto ? "bMostrar" : "bPainel").focus({ preventScroll: true });
}
$("bPainel").onclick = alternarPainel;
$("bMostrar").onclick = alternarPainel;
modoInstalado.addEventListener("change", redispor);

function dimensionar() {
  aplicarEsquema();
  const binder = emBinder(), corpo = document.body;
  const telemovel = window.innerWidth < 700;
  dupla = binder && window.innerWidth >= 1100;
  corpo.classList.toggle("modo-binder", binder);
  corpo.classList.toggle("dupla", dupla);
  corpo.classList.toggle("sob", binder && telemovel);
  $("modoBinder").setAttribute("aria-pressed", String(binder));
  $("modoGrelha").setAttribute("aria-pressed", String(!binder));
  if (!binder) return;

  const folhas = dupla ? 2 : 1;
  const lateral = usaLateral();
  const lombada = telemovel ? 12 : lateral ? 22 : dupla ? 32 : 24;
  /* Margens, contorno e folgas de cada folha. */
  /* Largura e altura de uma folha para além das bolsas: margens, contorno e folgas entre bolsas. */
  const folga_ = telemovel ? 3 : lateral ? 4 : 5;
  const extra = (telemovel ? 10 : lateral ? 14 : 22) + (COLS - 1) * folga_;
  const cabeca = podeEditar() && ESPECIES.length ? 28 : 0;
  const extraAltura = (telemovel ? 24 : lateral ? 26 : 32) + (ROWS - 1) * folga_ + cabeca;
  /* Setas ao lado das folhas. */
  const lados = telemovel ? 18 : lateral ? 2 * 16 : 2 * 40;
  const largura = document.querySelector("main").clientWidth - (telemovel ? 8 : 16) - lados;
  const maxColuna = Math.floor((largura - lombada - folhas * extra) / (COLS * folhas));
  let coluna = maxColuna, alt;
  if (telemovel) {
    /* Sem cabeçalho, a folha e a barra de baixo têm de caber no ecrã. */
    if (estado.cabecalhoOculto) {
      const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) + parseFloat(getComputedStyle(document.body).paddingBottom);
      const cabe = Math.floor((window.innerHeight - folga - ($("barraPaginas").offsetHeight || 68) - extraAltura) / ROWS);
      coluna = Math.min(coluna, Math.floor((cabe - 72) * 63 / 88) + 6);
    }
    alt = Math.ceil((coluna - 6) * 88 / 63) + 72;
  } else {
    const rodape = 0;
    const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) - 8;
    const barra = $("barraMover").offsetHeight ? $("barraMover").offsetHeight + 6 : 0;
    const altura = window.innerHeight - alturaCabecalho() - rodape - 18 - 38 - folga - barra;
    const linha = Math.max(150, Math.floor((altura - extraAltura) / ROWS));
    coluna = Math.min(maxColuna, Math.floor((linha - 8) * 63 / 88) + 8);
    alt = Math.floor((coluna - 8) * 88 / 63) + 8;
  }
  $("livro").style.setProperty("--cols", COLS);
  $("livro").style.setProperty("--col", coluna + "px");
  $("livro").style.setProperty("--alt", alt + "px");
  /* A capa e a contracapa têm o tamanho de uma folha. */
  const larguraFolha = COLS * coluna + extra;
  let alturaFolha = ROWS * alt + extraAltura;
  if (telemovel) alturaFolha = Math.min(alturaFolha, Math.max(320, window.innerHeight - alturaCabecalho() - 70));
  $("livro").style.setProperty("--fw", larguraFolha + "px");
  $("livro").style.setProperty("--fh", alturaFolha + "px");
}

function mudarModo(modo) {
  estado.vista = modo;
  gravar();
  dimensionar();
  paginar();
  window.scrollTo(0, 0);
}

/* Histórico semanal do valor */
const dataLocal = (d) => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
const diaUtc = (texto) => Date.parse(texto + "T00:00:00Z");

/* Semana ISO de uma data, por exemplo "2026-53". */
function semanaIso(texto) {
  const d = new Date(diaUtc(texto));
  d.setUTCDate(d.getUTCDate() + 4 - (d.getUTCDay() || 7));
  const ano = d.getUTCFullYear();
  const semana = Math.ceil(((d - Date.UTC(ano, 0, 1)) / 86400000 + 1) / 7);
  return ano + "-" + String(semana).padStart(2, "0");
}

/* Cria ou atualiza o ponto da semana de hoje. */
function registarValor(valor) {
  if (!podeEditar()) return;
  const hoje = dataLocal(new Date()), semana = semanaIso(hoje);
  const ponto = estado.historico.find((h) => semanaIso(h.date) === semana);
  if (ponto && ponto.value === valor) return;
  if (ponto) ponto.value = valor; else estado.historico.push({ date: hoje, value: valor });
  gravar();
}

/* Um ponto por semana, a partir do estado guardado. Pontos antigos só têm um valor. */
function serie() {
  const porSemana = new Map();
  for (const h of [...estado.historico].sort((a, z) => a.date.localeCompare(z.date))) {
    porSemana.set(semanaIso(h.date), { date: h.date, value: h.value });
  }
  return [...porSemana.values()];
}

function svg(tag, atributos, texto) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(atributos)) e.setAttribute(k, v);
  if (texto !== undefined) e.textContent = texto;
  return e;
}

const diaMes = (texto) => texto.slice(8, 10) + "/" + texto.slice(5, 7);
const graficoFechado = () => (estado.graficoFechado === undefined ? window.innerWidth < 700 : estado.graficoFechado);

function desenharGrafico() {
  const fechado = graficoFechado();
  $("grafico").classList.toggle("fechado", fechado);
  $("graficoCorpo").classList.toggle("hidden", fechado);
  $("graficoTitulo").classList.toggle("hidden", fechado);
  $("graficoBotao").textContent = fechado ? "Mostrar gráfico" : "Ocultar";
  $("graficoBotao").setAttribute("aria-expanded", String(!fechado));
  $("graficoDica").classList.add("hidden");
  if (fechado) return;

  const pontos = serie(), primeiro = pontos[0], ultimo = pontos[pontos.length - 1];
  const umSo = pontos.length < 2;
  $("graficoUm").classList.toggle("hidden", !umSo);
  $("graficoSvg").classList.toggle("hidden", umSo);
  $("graficoVariacao").classList.toggle("hidden", umSo);
  if (umSo) {
    $("graficoUm").replaceChildren(el("b", "", euros(ultimo ? ultimo.value : 0)), "O gráfico ganha forma a partir da segunda semana");
    return;
  }
  const diferenca = Math.round((ultimo.value - primeiro.value) * 100) / 100;
  const percentagem = primeiro.value ? Math.abs(diferenca / primeiro.value * 100).toFixed(1).replace(".", ",") + "\u00a0%" : "";
  const variacao = $("graficoVariacao");
  variacao.className = diferenca > 0 ? "sobe" : diferenca < 0 ? "desce" : "";
  variacao.replaceChildren(
    el("div", "", diferenca > 0 ? "▲ Subiu" : diferenca < 0 ? "▼ Desceu" : "Sem alteração"),
    el("div", "", euros(Math.abs(diferenca)) + " (" + percentagem + ")"),
    el("div", "sub", "desde " + diaMes(primeiro.date)));

  const quadro = $("graficoSvg"), largura = Math.max(160, quadro.clientWidth), altura = quadro.clientHeight || 62;
  const esquerda = 40, direita = 52, cima = 6, baixo = 14;
  const valores = pontos.map((p) => p.value);
  const minimo = Math.min(...valores), maximo = Math.max(...valores);
  const t0 = diaUtc(primeiro.date), t1 = diaUtc(ultimo.date);
  const x = (p) => esquerda + (t1 === t0 ? 0 : (diaUtc(p.date) - t0) / (t1 - t0)) * (largura - esquerda - direita);
  const y = (v) => (maximo === minimo ? (altura - baixo) / 2 : cima + (maximo - v) / (maximo - minimo) * (altura - baixo - cima - 2));
  const numero = (v) => v.toFixed(2).replace(".", ",");

  const partes = [
    svg("title", { id: "gTitulo" }, "Valor das cartas que tenho, por semana"),
    svg("desc", { id: "gDesc" }, pontos.map((p) => diaMes(p.date) + ": " + euros(p.value)).join("; ")),
    svg("text", { x: esquerda - 6, y: y(maximo) + 3, "text-anchor": "end" }, numero(maximo)),
  ];
  if (maximo !== minimo) partes.push(svg("text", { x: esquerda - 6, y: y(minimo) + 3, "text-anchor": "end" }, numero(minimo)));
  partes.push(svg("polyline", { points: pontos.map((p) => x(p) + "," + y(p.value)).join(" ") }));
  /* Datas no eixo, da mais recente para a mais antiga, sem se sobreporem. */
  let limite = Infinity;
  for (let i = pontos.length - 1; i >= 0; i--) {
    const px = x(pontos[i]);
    if (limite - px < 32) continue;
    limite = px;
    partes.push(svg("text", { x: px, y: altura - 2, "text-anchor": "middle" }, diaMes(pontos[i].date)));
  }
  partes.push(svg("text", { class: "ultimo", x: x(ultimo) + 7, y: y(ultimo.value) + 3 }, numero(ultimo.value)));
  for (const p of pontos) {
    const texto = p.date.split("-").reverse().join("/") + ": " + euros(p.value);
    const g = svg("g", { tabindex: "0", role: "img", "aria-label": texto });
    g.append(svg("circle", { class: "marca", cx: x(p), cy: y(p.value), r: 3 }), svg("circle", { class: "alvo", cx: x(p), cy: y(p.value), r: 9 }));
    const mostrar = () => {
      const dica = $("graficoDica");
      dica.textContent = texto;
      dica.classList.remove("hidden");
      const caixa = $("grafico").getBoundingClientRect(), meio = dica.offsetWidth / 2;
      const alvo = quadro.getBoundingClientRect().left - caixa.left + x(p);
      dica.style.left = Math.min(caixa.width - meio - 2, Math.max(meio + 2, alvo)) + "px";
    };
    const esconder = () => $("graficoDica").classList.add("hidden");
    for (const tipo of ["pointerenter", "focus", "click"]) g.addEventListener(tipo, mostrar);
    for (const tipo of ["pointerleave", "blur"]) g.addEventListener(tipo, esconder);
    partes.push(g);
  }
  quadro.replaceChildren(...partes);
}

$("graficoBotao").onclick = () => {
  estado.graficoFechado = !graficoFechado();
  gravar();
  desenharGrafico();
  dimensionar();
};

/* Capa: todas as cartas espalhadas ao molhe. A posição de cada carta vem de uma
   semente fixa, por isso não muda ao recarregar. As que tenho ficam a cores e por cima. */
function sorteio(semente) {
  return () => {
    semente = semente + 0x6D2B79F5 | 0;
    let t = Math.imul(semente ^ semente >>> 15, 1 | semente);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
const monte = new Map();
function cartaDoMonte(c, i) {
  const rand = sorteio(i * 977 + 31);
  const d = el("div", "monte falta");
  d.dataset.chave = c.id;
  /* Sequência quase regular com um desvio pequeno: cobre a capa toda sem parecer uma grelha. */
  const x = (i * 0.7548776662 + (rand() - 0.5) * 0.06 + 1) % 1;
  const y = (i * 0.5698402909 + (rand() - 0.5) * 0.06 + 1) % 1;
  d.style.left = (x * 100).toFixed(2) + "%";
  d.style.top = (y * 100).toFixed(2) + "%";
  d.style.setProperty("--r", (rand() * 60 - 30).toFixed(1) + "deg");
  d.style.setProperty("--f", (0.9 + rand() * 0.22).toFixed(3));
  const altura = Math.floor(rand() * 900);
  d.style.zIndex = 1 + altura;
  const texto = () => el("div", "semImagem", c.n);
  if (c.img) {
    const img = el("img");
    img.alt = ""; img.loading = "lazy"; img.decoding = "async"; img.referrerPolicy = "no-referrer";
    img.onerror = () => img.replaceWith(texto());
    img.src = c.img;
    d.append(img);
  } else d.append(texto());
  return { d, altura, tenho: false };
}
/* Só mexe no que mudou. */
function atualizarPilha() {
  const cartas = todas();
  for (const [chave, m] of monte) if (!cartas.some((b) => b.chave === chave && b.carta.img === m.img && b.carta.n === m.nome)) { m.d.remove(); monte.delete(chave); }
  cartas.forEach((b, i) => {
    let m = monte.get(b.chave);
    if (!m) {
      m = { ...cartaDoMonte(b.carta, i), img: b.carta.img, nome: b.carta.n };
      monte.set(b.chave, m);
      $("pilha").append(m.d);
    }
    const tenho = Boolean(estado.owned[b.chave]);
    if (m.tenho !== tenho) {
      m.tenho = tenho;
      m.d.classList.toggle("falta", !tenho);
      m.d.classList.toggle("tenho", tenho);
      m.d.style.zIndex = (tenho ? 1000 : 1) + m.altura;
    }
  });
}
function resumo() {
  atualizarPilha();
  let tenho = 0, valor = 0;
  const total = todas().length;
  for (const b of todas()) {
    if (!estado.owned[b.chave]) continue;
    tenho++;
    valor += b.carta.p || 0;
  }
  $("rTenho").textContent = tenho;
  $("rTotal").textContent = total;
  $("rDe").classList.toggle("hidden", tenho === total);
  $("rValor").textContent = euros(valor);
  $("kTenho").textContent = tenho === total ? String(total) : tenho + " de " + total;
  $("kValor").textContent = euros(valor);
  TODOS.meu({ tenho, total, valor: Math.round(valor * 100) / 100 });
  /* Sem nenhum preço ainda, não se guarda um ponto a zero no gráfico. */
  if (todas().some((b) => b.carta.p !== null)) registarValor(Math.round(valor * 100) / 100);
  desenharGrafico();
}

function alternar(b) {
  if (!podeEditar()) return;
  if (estado.owned[b.chave]) delete estado.owned[b.chave]; else estado.owned[b.chave] = true;
  gravar();
  aplicar();
  if (aberta === b) desenharDialogo();
}

/* Janela de uma carta */
function controlosDialogo(modo) {
  formulario = modo === "formulario" ? formulario : null;
  $("dEtiqueta").classList.toggle("hidden", modo !== "carta");
  $("dEstado").classList.toggle("hidden", modo !== "carta");
  $("dFicha").classList.toggle("hidden", modo !== "carta");
  $("dForm").classList.toggle("hidden", modo !== "formulario");
  $("dEscolha").classList.toggle("hidden", modo !== "escolher" && modo !== "atribuir");
  if (modo !== "escolher" && modo !== "atribuir") { janela = null; $("dOpcoes").replaceChildren(); }
}

/* Botões Editar e Remover, com confirmação na própria página. */
function gerir(c) {
  const caixa = el("div", "gerir");
  const botao = (texto, acao) => {
    const e = el("button", "", texto);
    e.type = "button";
    e.onclick = acao;
    return e;
  };
  const normal = () => {
    caixa.replaceChildren(botao("Editar", () => abrirFormulario(c.id)), botao("Remover", () => {
      caixa.replaceChildren(el("span", "", "Remover esta carta?"), botao("Confirmar", () => remover(c.id)), botao("Cancelar", normal));
      caixa.querySelector("button").focus();
    }));
  };
  normal();
  return caixa;
}

function remover(id) {
  if (!podeEditar()) return;
  /* As outras cartas adicionadas ficam onde estão. */
  if (extras.some((b) => b.chave !== id && !(estado.disp && estado.disp.pos[b.chave]))) estado.disp = limparDisp(copiaDisposicao());
  estado.custom = estado.custom.filter((x) => x.id !== id);
  delete estado.owned[id];
  $("dialogo").close();
  aplicarPersonalizadas();
  gravar();
  aplicar();
}

function desenharDialogo() {
  controlosDialogo("carta");
  const b = aberta, c = b.carta;
  $("dTitulo").textContent = c.n;
  pintarEstadoDialogo(Boolean(estado.owned[b.chave]), c.n);
  const arte = el("div", "arte");
  arte.append(imagem(c));
  const dados = el("div", "dados");
  if (c.meu) dados.append(el("span", "etiqueta minha", "Adicionada por mim"));
  const campos = [["Coleção", c.c], ["Número", c.num], ["Raridade", c.r], ["Posição", posicao(b)]];
  if (!c.meu) campos.push(["Língua", LINGUAS[c.lg] || c.lg], ["Lido na carta", c.ref]);
  for (const [rotulo_, valor] of campos) dados.append(el("div", "dado", rotulo_ + ": " + (valor || "Sem informação")));
  const preco = el("div", "dado", "Preço: ");
  preco.append(el("span", "preco", euros(c.p)));
  dados.append(preco);
  if (c.meu) {
    if (c.url) dados.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
  } else if (c.url) {
    dados.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
  }
  dados.append(ligacaoExterna("", "Ver no Cardmarket", cardmarketUrl(c)));
  if (podeEditar() && emBinder()) {
    const mover = el("button", "moverCarta", "Mover");
    mover.type = "button";
    mover.onclick = () => comecarMover(b.chave);
    dados.append(mover);
  }
  if (c.meu && podeEditar()) dados.append(gerir(c));
  const ficha = el("div", "ficha");
  ficha.append(arte, dados);
  $("dFicha").replaceChildren(ficha);
}

function abrirDialogo() {
  desenharDialogo();
  $("dialogo").showModal();
  $("dialogo").scrollTop = 0;
}

function nomeLigacao(url) {
  const host = new URL(url).hostname;
  const em = (dominio) => host === dominio || host.endsWith("." + dominio);
  return em("cardmarket.com") ? "Ver no Cardmarket" : em("collectholo.com") ? "Ver no CollectHolo" : "Abrir ligação";
}

/* Ler uma ligação do Cardmarket ou do CollectHolo: aqui só se usa o próprio endereço e as
   cartas já incluídas. Para as outras, completarCarta procura imagem e preço. */
const palavra = (w) => {
  const m = w.toLowerCase();
  if (m === "ex") return "ex";
  if (["v", "vmax", "vstar", "gx"].includes(m)) return m.toUpperCase();
  return w.charAt(0).toUpperCase() + w.slice(1);
};
const deSlug = (partes) => partes.filter(Boolean).map(palavra).join(" ");
const caminho = (url) => new URL(url).pathname.replace(/\/+$/, "");
const comLigacao = CARTAS.filter((c) => c.url);
const colecaoPorCodigo = new Map(CARTAS.filter((c) => c.cc).map((c) => [c.cc.toLowerCase(), c]));
const colecaoPorSlug = new Map(comLigacao.map((c) => [caminho(c.url).split("/")[1], c]));

function lerLigacao(texto) {
  const url = enderecoSeguro(texto.trim());
  if (!url) return { erro: "Só são aceites ligações que comecem por http ou https." };
  const desconhecida = { erro: "Ligação não reconhecida. Use a ligação de uma carta do Cardmarket ou do CollectHolo." };
  const u = new URL(url);
  const em = (dominio) => u.hostname === dominio || u.hostname.endsWith("." + dominio);
  let partes;
  try { partes = u.pathname.split("/").filter(Boolean).map(decodeURIComponent); } catch (e) { return desconhecida; }
  if (em("cardmarket.com")) {
    const i = partes.indexOf("Singles");
    if (i < 2 || partes[i - 2] !== "Pokemon" || partes.length < i + 3) return desconhecida;
    const pedacos = partes[i + 2].split("-");
    const fim = /^([A-Za-z0-9]*[A-Za-z])(\d+)$/.exec(pedacos[pedacos.length - 1]);
    if (fim) pedacos.pop();
    if (/^V\d+$/i.test(pedacos[pedacos.length - 1])) pedacos.pop();
    const codigo = fim ? fim[1] : "", numero = fim ? fim[2] : "";
    const carta = fim && CARTAS.find((c) => c.cc.toLowerCase() === codigo.toLowerCase() && semZeros(c.num) === semZeros(numero));
    const conhecida = fim && colecaoPorCodigo.get(codigo.toLowerCase());
    return {
      url, carta: carta || null, nome: deSlug(pedacos), numero,
      codigo: conhecida ? conhecida.cc : codigo, colecao: conhecida ? conhecida.c : deSlug(partes[i + 1].split("-")),
      procura: { lingua: "", slug: partes[i + 1], nome: pedacos.join("-"), codigo, numero },
    };
  }

  if (em("collectholo.com")) {
    const resto = partes[0] === "jp" ? partes.slice(1) : partes;
    if (resto.length !== 2) return desconhecida;
    const [slug, ultimo] = resto;
    const exata = comLigacao.find((c) => caminho(c.url) === "/" + resto.join("/"));
    const fim = /^(\d+)-(.+)$/.exec(ultimo);
    if (!exata && !fim) return desconhecida;
    const numero = fim ? fim[1] : "";
    const carta = exata || (partes[0] !== "jp" && comLigacao.find((c) => caminho(c.url).split("/")[1] === slug && semZeros(c.num.split("/")[0]) === semZeros(numero)));
    const conhecida = partes[0] !== "jp" && colecaoPorSlug.get(slug);
    return {
      url, carta: carta || null, nome: deSlug((fim ? fim[2] : ultimo).split("-")), numero,
      codigo: conhecida ? conhecida.cc : partes[0] === "jp" && Object.prototype.hasOwnProperty.call(SETS_JP, slug) ? SETS_JP[slug] : "",
      colecao: conhecida ? conhecida.c : deSlug(slug.split("-")),
      procura: { lingua: partes[0] === "jp" ? "jp" : "en", slug, nome: fim ? fim[2] : ultimo, codigo: "", numero },
    };
  }
  return desconhecida;
}

/* Endereço provável da imagem de uma carta que não está incluída. */
function palpiteImagem(codigo, numero) {
  const prefixo = IMAGENS[codigo.toLowerCase()];
  return prefixo && numero ? "https://images.collectholo.com/product/" + prefixo + "-" + semZeros(numero) + "/small.webp" : "";
}

/* Procura de imagem e preço de uma carta que não está incluída. O CollectHolo e o Cardmarket não
   deixam outra página ler os dados (sem CORS): usa-se a TCGdex, que traz os preços do Cardmarket em euros.
   Só aceita a carta com o mesmo número; o nome (ou o número da Pokédex) serve de confirmação. */
const SETS_JP = __SETSJP__;
const chavesNome = (t) => [t.normalize("NFD").replace(/[\u0300-\u036f]/g, ""), t.replace(/[^\x00-\x7f]/g, "")]
  .map((v) => v.toLowerCase().replace(/[^a-z0-9]/g, ""));
const mesmoNome = (a, b) => chavesNome(String(a)).some((v) => v && chavesNome(String(b)).includes(v));
const textoCurto = (v) => (typeof v === "string" ? v.trim().slice(0, 100) : "");

async function procurarCarta(p) {
  if (!/^\d{1,4}$/.test(p.numero)) return null;
  const controlo = new AbortController();
  const limite = setTimeout(() => controlo.abort(), 8000);
  const pedirJson = async (rota) => {
    const r = await fetch("https://api.tcgdex.net/v2/" + rota, { signal: controlo.signal, referrerPolicy: "no-referrer", credentials: "omit" });
    if (r.status === 404) return null;
    if (!r.ok) throw new Error("rede");
    return r.json();
  };
  /* undefined: a coleção não existe; null: não tem a carta com este número. */
  const naColecao = async (lingua, id) => {
    const s = await pedirJson(lingua + "/sets/" + encodeURIComponent(id));
    if (!s || !Array.isArray(s.cards)) return undefined;
    const mesmo = (c) => c && semZeros(String(c.localId)) === semZeros(p.numero);
    const resumo = s.cards.find(mesmo);
    const c = resumo && await pedirJson(lingua + "/cards/" + encodeURIComponent(resumo.id));
    return mesmo(c) ? { c, s, lingua } : null;
  };
  try {
    let en = null;
    if (p.lingua !== "jp") {
      const lista = await pedirJson("en/sets");
      const colecao = Array.isArray(lista) && lista.find((s) => s && mesmoNome(s.name, p.slug));
      if (colecao) en = await naColecao("en", colecao.id);
      if (en && !mesmoNome(en.c.name, p.nome)) en = null;
    }
    /* No Cardmarket, um código diferente do inglês indica a coleção japonesa. */
    const abreviatura = textoCurto(en && en.s.abbreviation && en.s.abbreviation.official);
    let codigoJp = "";
    if (p.lingua === "jp") codigoJp = Object.prototype.hasOwnProperty.call(SETS_JP, p.slug) ? SETS_JP[p.slug] : "";
    else if (p.lingua === "" && p.codigo && (!en || (abreviatura && abreviatura.toLowerCase() !== p.codigo.toLowerCase()))) codigoJp = p.codigo;
    let jp = codigoJp ? await naColecao("ja", codigoJp) : undefined;
    /* Os nomes japoneses não se comparam: no Binder Pokédex confirma-se o número da Pokédex. */
    if (jp && typeof NOMES !== "undefined" && Array.isArray(jp.c.dexId) && jp.c.dexId.length &&
      !jp.c.dexId.some((d) => NOMES[d - 1] && chavesNome(p.nome)[0].includes(chavesNome(NOMES[d - 1])[0]))) jp = null;
    const achado = jp === undefined ? en : jp;
    if (!achado) return null;
    const { c, s } = achado;
    const ingles = achado.lingua === "en";
    const cm = c.pricing && c.pricing.cardmarket;
    const valido = (v) => typeof v === "number" && Number.isFinite(v) && v > 0 && v < 1e7;
    let preco = null, tipoPreco = "";
    if (cm && cm.unit === "EUR") {
      if (valido(cm.low)) { preco = cm.low; tipoPreco = "baixo"; }
      else if (valido(cm.trend)) { preco = cm.trend; tipoPreco = "tendencia"; }
    }
    let img = typeof c.image === "string" ? enderecoSeguro(c.image + "/high.webp") : "";
    if (img && !img.startsWith("https://assets.tcgdex.net/")) img = "";
    return {
      nome: ingles ? textoCurto(c.name) : "", colecao: ingles ? textoCurto(s.name) : "",
      codigo: ingles ? textoCurto(s.abbreviation && s.abbreviation.official) : textoCurto(s.id),
      numero: textoCurto(c.localId), total: s.cardCount && Number.isInteger(s.cardCount.official) ? s.cardCount.official : 0,
      raridade: textoCurto(c.rarity), preco, tipoPreco, img,
    };
  } finally {
    clearTimeout(limite);
  }
}

/* Cada pedido tem um número: uma resposta atrasada é ignorada. */
let pedidoAtual = 0;
const A_PROCURAR = "A procurar imagem e preço...";
function cancelarProcura() {
  pedidoAtual++;
  if ($("cAviso").textContent === A_PROCURAR) $("cAviso").textContent = "";
}

const imagemCarrega = (url) => new Promise((resolver) => {
  const img = new Image();
  const limite = setTimeout(() => resolver(false), 8000);
  img.referrerPolicy = "no-referrer";
  img.onload = () => { clearTimeout(limite); resolver(true); };
  img.onerror = () => { clearTimeout(limite); resolver(false); };
  img.src = url;
});

async function completarCarta(procura) {
  const pedido = ++pedidoAtual, form = formulario;
  $("cAviso").textContent = A_PROCURAR;
  let dados = null;
  try { dados = await procurarCarta(procura); } catch (e) { dados = null; }
  const provavel = !(dados && dados.img) && form.palpite ? await imagemCarrega(form.palpite) : false;
  if (pedido !== pedidoAtual || formulario !== form) return;
  const por = (campo, valor) => {
    const e = $(campo);
    if (e && valor) e.value = e.maxLength > 0 ? valor.slice(0, e.maxLength) : valor;
  };
  const avisos = [];
  if (dados) {
    const n = semZeros(dados.numero);
    por("cNome", dados.nome);
    por("cColecao", dados.colecao);
    por("cCodigo", dados.codigo);
    /* O Binder Pokédex escreve o número com o total da coleção, como 64/63. */
    por("cNumero", typeof NOMES !== "undefined" && dados.total ? n + "/" + dados.total : n);
    const r = dados.raridade.toLowerCase();
    if (r === "special illustration rare") por("cRaridade", "SIR");
    else if (r === "illustration rare") por("cRaridade", /^(sv|m)/i.test(dados.codigo) || procura.lingua !== "jp" ? "IR" : "");
    else if (r !== "none") por("cRaridade", dados.raridade);
    if (dados.preco !== null) {
      por("cPreco", precoTexto(dados.preco));
      avisos.push(dados.tipoPreco === "baixo"
        ? "Preço da TCGdex: o mais baixo no Cardmarket, em qualquer estado e idioma."
        : "Preço da TCGdex: tendência do Cardmarket.");
    }
    if (dados.img) {
      por("cImg", dados.img);
      form.palpite = "";
      avisos.push("Imagem da TCGdex.");
    }
  }
  const temPreco = Boolean(dados && dados.preco !== null), temImg = Boolean(dados && dados.img) || provavel;
  if (!temPreco && !temImg) avisos.push("Não foi possível obter automaticamente a imagem e o preço: preencha à mão.");
  else if (!temPreco) avisos.push("Não foi possível obter automaticamente o preço: preencha à mão.");
  else if (!temImg) avisos.push("Não foi possível obter automaticamente a imagem: preencha à mão.");
  if (provavel) avisos.push("A imagem é a provável do CollectHolo: confirme que é a carta certa.");
  if (!temPreco || !temImg) $("cDetalhes").open = true;
  $("cAviso").textContent = avisos.join(" ");
  previa();
}

const CAMPOS = ["cNome", "cColecao", "cCodigo", "cNumero", "cPreco", "cImg", "cUrl"];
const precoTexto = (p) => (p === null ? "" : p.toFixed(2).replace(".", ","));
function preencher(valores) {
  for (const [campo, valor] of Object.entries(valores)) $(campo).value = valor;
}

/* Uma carta já incluída leva diretamente à sua bolsa. */
function irParaBolsa(c) {
  const b = porChave.get(c.id);
  $("dialogo").close();
  $("limpar").onclick();
  if (emBinder()) irPagina(paginaDe(b)); else b.ui.raiz.scrollIntoView({ block: "center" });
  b.ui.raiz.querySelector(".arte").focus();
}

function aplicarLigacao(info) {
  cancelarProcura();
  if (info.erro) { $("cAviso").textContent = info.erro; return; }
  const c = info.carta;
  const repetida = c && !formulario.id ? porChave.get(c.id) : null;
  $("cIr").classList.toggle("hidden", !repetida);
  if (repetida) {
    $("cIr").textContent = "Ver a que já está no binder";
    $("cIr").onclick = () => irParaBolsa(c);
  }
  formulario.palpite = c ? "" : palpiteImagem(info.codigo, info.numero);
  preencher(c ? { cNome: c.n, cColecao: c.c, cCodigo: c.cc, cNumero: c.num, cPreco: precoTexto(c.p), cImg: c.img, cUrl: info.url }
    : { cNome: info.nome, cColecao: info.colecao, cCodigo: info.codigo, cNumero: info.numero, cPreco: "", cImg: formulario.palpite, cUrl: info.url });
  $("cAviso").textContent = repetida ? "Esta carta já está no binder (" + posicao(repetida) + "). Ao guardar, acrescenta outra."
    : c ? "Carta reconhecida: dados preenchidos automaticamente." : "";
  for (const e of ["eNome", "ePreco", "eImg", "eUrl"]) $(e).textContent = "";
  $("cDetalhes").open = !$("cNome").value || !$("cPreco").value;
  previa();
  if (!c) completarCarta(info.procura);
}

function previa() {
  const url = enderecoSeguro($("cImg").value.trim());
  const caixa = $("cPrevia");
  if (!url) { caixa.replaceChildren(el("div", "semImagem", "Pré-visualização da imagem")); return; }
  const img = el("img");
  img.referrerPolicy = "no-referrer";
  img.alt = "Pré-visualização da imagem";
  img.onerror = () => {
    /* Um endereço adivinhado que não funciona é retirado sem aviso. */
    if (formulario && formulario.palpite === url && img.isConnected) {
      $("cImg").value = "";
      formulario.palpite = "";
      previa();
      return;
    }
    img.replaceWith(el("div", "semImagem", "Não foi possível mostrar a imagem."));
  };
  img.src = url;
  caixa.replaceChildren(img);
}

/* Bolsas livres de uma página, contando a da própria carta que se está a mover. */
const bolsasLivres = (i, propria) => Array.from({ length: POR_PAGINA }, (_, k) => k + 1)
  .filter((n) => { const b = sequencia[i * POR_PAGINA + n - 1]; return !b || b.chave === propria; });
function lugarDe(chave) {
  const i = sequencia.findIndex((b) => b && b.chave === chave);
  return i < 0 ? null : { pagina: paginasIds[Math.floor(i / POR_PAGINA)], bolsa: i % POR_PAGINA + 1 };
}
function preencherBolsas(bolsa) {
  const id = $("cPagina").value;
  const livres = bolsasLivres(id === "nova" ? paginasIds.length : paginasIds.indexOf(id), formulario && formulario.id);
  $("cBolsa").replaceChildren(...livres.map((n) => new Option("Bolsa " + n, n)));
  if (livres.includes(bolsa)) $("cBolsa").value = bolsa;
}
function preencherLugares(escolhido) {
  const propria = formulario.id;
  const opcoes = paginasIds.map((id, i) => [id, i]).filter(([, i]) => bolsasLivres(i, propria).length)
    .map(([id, i]) => new Option("Página " + (i + 1), id));
  if (!opcoes.length) opcoes.push(new Option("Página nova, no fim", "nova"));
  $("cPagina").replaceChildren(...opcoes);
  /* Por omissão, a primeira bolsa vazia. */
  if (escolhido && opcoes.some((o) => o.value === escolhido.pagina)) $("cPagina").value = escolhido.pagina;
  preencherBolsas(escolhido && escolhido.bolsa);
}

function abrirFormulario(id, onde) {
  if (!podeEditar()) return;
  if (!id) aberta = null;
  cancelarProcura();
  const m = id && estado.custom.find((x) => x.id === id);
  formulario = { id: id || null, palpite: "" };
  controlosDialogo("formulario");
  preencherLugares(id ? lugarDe(id) : onde);
  $("eLugar").textContent = "";
  $("cIr").classList.add("hidden");
  $("dTitulo").textContent = m ? "Editar carta" : "Adicionar carta";
  preencher({
    cNome: m ? m.nome : "", cColecao: m ? m.colecao : "", cCodigo: m ? m.codigo : "", cNumero: m ? m.numero : "",
    cPreco: m ? precoTexto(m.preco) : "", cImg: m ? m.img : "", cUrl: m ? m.url : "", cLigacao: "",
  });
  for (const e of ["eNome", "ePreco", "eImg", "eUrl"]) $(e).textContent = "";
  $("cAviso").textContent = "";
  $("cDetalhes").open = true;
  previa();
  if (!$("dialogo").open) $("dialogo").showModal();
  $("dialogo").scrollTop = 0;
  $("cLigacao").focus();
}

function guardarFormulario(ev) {
  ev.preventDefault();
  if (!podeEditar()) return;
  const valor = (campo) => $(campo).value.trim();
  const preco = valor("cPreco").replace(/[€\s]/g, "");
  const erros = {
    eNome: valor("cNome") ? "" : "Indique o nome da carta.",
    ePreco: !preco || /^\d{1,7}([.,]\d{1,2})?$/.test(preco) ? "" : "Indique um preço válido, por exemplo 13,95.",
    eImg: !valor("cImg") || enderecoSeguro(valor("cImg")) ? "" : "Só são aceites endereços que comecem por http ou https.",
    eUrl: !valor("cUrl") || enderecoSeguro(valor("cUrl")) ? "" : "Só são aceites endereços que comecem por http ou https.",
  };
  for (const [e, texto] of Object.entries(erros)) $(e).textContent = texto;
  if (Object.values(erros).some(Boolean)) {
    $("cDetalhes").open = true;
    return;
  }

  const antiga = formulario.id && estado.custom.find((x) => x.id === formulario.id);
  let pagina = $("cPagina").value;
  const bolsa = Number($("cBolsa").value);
  const livre = pagina === "nova" || (paginasIds.includes(pagina) && bolsasLivres(paginasIds.indexOf(pagina), formulario.id).includes(bolsa));
  if (!livre) {
    preencherLugares();
    $("eLugar").textContent = "Essa bolsa já não está livre. Escolha outra.";
    return;
  }
  /* A raridade e a origem de uma carta escolhida mantêm-se enquanto a ligação for a mesma. */
  const herdado = antiga && antiga.url === enderecoSeguro(valor("cUrl")) ? { raridade: antiga.raridade, cat: antiga.cat } : {};
  const m = limparPersonalizada({ ...herdado,
    id: antiga ? antiga.id : novoId(), nome: valor("cNome"), colecao: valor("cColecao"), codigo: valor("cCodigo"),
    numero: valor("cNumero"), preco: preco ? Number(preco.replace(",", ".")) : null, img: valor("cImg"), url: valor("cUrl"),
  });
  const anterior = antiga && lugarDe(antiga.id);
  /* A disposição só muda (e ganha nova data) quando a carta é nova ou muda de bolsa. */
  if (!anterior || anterior.pagina !== pagina || anterior.bolsa !== bolsa) {
    const d = copiaDisposicao();
    if (pagina === "nova") { pagina = novaPaginaId(); d.ordem.push(pagina); }
    d.pos[m.id] = [pagina, bolsa];
    estado.disp = limparDisp(d);
  }
  if (antiga) estado.custom[estado.custom.indexOf(antiga)] = m;
  else { estado.seq++; estado.custom.push(m); estado.owned[m.id] = true; }
  formulario = null;
  aplicarPersonalizadas();
  gravar();
  aplicar();
  aberta = porChave.get(m.id);
  if (!filtrosAtivos) irPagina(paginaDe(aberta));
  desenharDialogo();
  $("dFechar").focus();
}

function fecharFormulario() {
  formulario = null;
  if (aberta) desenharDialogo(); else $("dialogo").close();
}

/* "Escolher cartas": nas páginas de um Pokémon, o dono toca nas que quer pôr nessa página. */
const ESPECIES = [...new Set(CATALOGO.map((c) => c.e))].sort((a, z) => a.localeCompare(z, "pt"));
/* "Nidoran ♀" também aparece sem espaço; Porygon2 e Porygon-Z são outros Pokémon. */
const PADROES = ESPECIES.map((e) => [e, new RegExp("(^|[^a-z])" + simples(e).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  .replace(/ (?=[♀♂])/, "\\s*") + (e === "Porygon" ? "(?!2|-z)" : "") + "($|[^a-z])")]);
const especiesDoNome = (nome) => PADROES.filter(([, r]) => r.test(simples(nome))).map(([e]) => e);
const atribuida = (id) => { const e = estado.disp && estado.disp.esp && estado.disp.esp[id]; return ESPECIES.includes(e) ? e : ""; };
/* Uma página é de um Pokémon quando todas as cartas são dele; vazia, vale o que lhe foi atribuído. */
function especieDaPagina(i) {
  const cartas = cartasDaPagina(i);
  if (!cartas.length) return atribuida(paginasIds[i]);
  const comuns = cartas.map((b) => especiesDoNome(b.carta.n)).reduce((a, z) => a.filter((e) => z.includes(e)));
  return comuns.includes(atribuida(paginasIds[i])) ? atribuida(paginasIds[i]) : comuns[0] || "";
}
function cabecalho(folha, numero) {
  const caixa = $(folha).querySelector(".cabPagina");
  caixa.classList.toggle("reservado", ESPECIES.length > 0);
  caixa.replaceChildren();
  if (!numero || filtrosAtivos || !podeEditar() || !ESPECIES.length) return;
  const i = numero - 1, id = paginasIds[i], especie = especieDaPagina(i);
  if (especie) {
    const b = el("button", "escolherCartas", "Escolher cartas");
    b.type = "button";
    b.onclick = () => abrirEscolha(id, especie);
    caixa.append(el("h2", "", especie), b);
  } else if (!cartasDaPagina(i).length) {
    const b = el("button", "atribuir", "Atribuir Pokémon");
    b.type = "button";
    b.onclick = () => abrirAtribuir(id);
    caixa.append(b);
  }
}

/* Janela aberta: { modo: "escolher" | "atribuir", pagina, especie }. */
let janela = null;
const caminhoCarta = (url) => {
  try { const u = new URL(url); return u.hostname.replace(/^www\./, "") + u.pathname.replace(/\/+$/, "").toLowerCase(); } catch (e) { return ""; }
};
const mesmaCarta = (b, c) => b.carta.cat === c.id || Boolean(c.url && caminhoCarta(b.carta.url) === caminhoCarta(c.url));
const opcoesDe = (especie) => CATALOGO.filter((c) => c.e === especie || c.o.includes(especie))
  .sort((a, z) => (a.dt || "9999").localeCompare(z.dt || "9999") || a.c.localeCompare(z.c) || a.num.localeCompare(z.num, "pt", { numeric: true }));
/* Na página da janela: "posta" é a que foi escolhida aqui (e se pode tirar); "fixa" é outra igual. */
function naPaginaEscolhida(c) {
  const cartas = cartasDaPagina(paginasIds.indexOf(janela.pagina)).filter((b) => mesmaCarta(b, c));
  return { posta: cartas.filter((b) => b.carta.meu && b.carta.cat === c.id).pop(), fixa: cartas.length > 0 };
}
function opcao(c) {
  const { posta, fixa } = naPaginaEscolhida(c);
  const o = el("div", "opcao" + (fixa ? " escolhida" : ""));
  o.dataset.id = c.id;
  const arte = el("button", "arte");
  arte.type = "button";
  arte.setAttribute("aria-label", (posta ? "Tirar da página " : "Pôr na página ") + c.n + " " + c.num);
  arte.disabled = fixa && !posta;
  arte.append(imagem(c));
  arte.onclick = () => tocarOpcao(c);
  const preco = el("div", "dado", "Preço: ");
  preco.append(el("span", "preco", euros(c.p)));
  o.append(arte, el("div", "titulo", c.n), el("div", "dado", "Coleção: " + (c.c || "Sem informação")),
    el("div", "dado", "Número: " + (c.num || "Sem informação")), el("div", "dado", "Ano: " + (c.dt.slice(0, 4) || "Sem informação")), preco);
  if (c.r) o.append(el("div", "dado", "Raridade: " + c.r));
  if (!fixa) {
    const noutra = sequencia.findIndex((b) => b && mesmaCarta(b, c));
    if (noutra >= 0) o.append(el("div", "dado", "Está na página " + (Math.floor(noutra / POR_PAGINA) + 1)));
  }
  if (c.url) {
    const ligacoes = el("div", "info");
    ligacoes.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
    o.append(ligacoes);
  }
  const botao = el("button", "porTirar", posta ? "Tirar da página" : fixa ? "Na página" : "Pôr na página");
  botao.type = "button";
  botao.disabled = fixa && !posta;
  botao.onclick = () => tocarOpcao(c);
  o.append(botao);
  return o;
}
function contarOpcoes() {
  const todas = opcoesDe(janela.especie), n = todas.filter((c) => naPaginaEscolhida(c).fixa).length;
  $("dNotaEscolha").textContent = "Página " + (paginasIds.indexOf(janela.pagina) + 1) + ": " + todas.length +
    (todas.length === 1 ? " opção, " : " opções, ") + n + " na página.";
}
/* Depois de um toque só muda o cartão em causa: a lista não salta. */
function refrescarOpcao(c) {
  const antigo = $("dOpcoes").querySelector('.opcao[data-id="' + CSS.escape(c.id) + '"]');
  if (!antigo || ($("dSo").checked && !naPaginaEscolhida(c).fixa)) { desenharEscolha(); $("dFechar").focus(); return; }
  const novo = opcao(c);
  antigo.replaceWith(novo);
  contarOpcoes();
  const alvo = novo.querySelector(".porTirar:not(:disabled)");
  if (alvo) alvo.focus({ preventScroll: true });
}
/* Põe uma carta do catálogo na primeira bolsa vazia da página (como carta adicionada, "Tenho"). */
function porCarta(c, pagina, especie, novaDepoisDe) {
  const d = copiaDisposicao();
  let bolsa = 1;
  if (novaDepoisDe) d.ordem.splice(d.ordem.indexOf(novaDepoisDe) + 1, 0, pagina);
  else bolsa = bolsasLivres(paginasIds.indexOf(pagina))[0];
  const m = limparPersonalizada({ id: novoId(), nome: c.n, colecao: c.c, codigo: c.cc, numero: c.num, preco: c.p,
    img: c.img, url: c.url, raridade: c.r, cat: c.id });
  d.pos[m.id] = [pagina, bolsa];
  d.esp[pagina] = especie;
  estado.disp = limparDisp(d);
  estado.seq++;
  estado.custom.push(m);
  estado.owned[m.id] = true;
  aplicarPersonalizadas();
  gravar();
  aplicar();
}
function tirarCarta(id) {
  const d = copiaDisposicao();
  delete d.pos[id];
  estado.disp = limparDisp(d);
  estado.custom = estado.custom.filter((x) => x.id !== id);
  delete estado.owned[id];
  aplicarPersonalizadas();
  gravar();
  aplicar();
}
function tocarOpcao(c) {
  if (!podeEditar() || !janela) return;
  const { posta, fixa } = naPaginaEscolhida(c);
  $("dCheia").classList.add("hidden");
  if (posta) tirarCarta(posta.chave);
  else if (fixa) return;
  else if (bolsasLivres(paginasIds.indexOf(janela.pagina)).length) porCarta(c, janela.pagina, janela.especie);
  else { avisarCheia(c); return; }
  refrescarOpcao(c);
}
/* Página cheia: continua na seguinte se for do mesmo Pokémon e tiver lugar; se não, abre uma a seguir. */
function avisarCheia(c) {
  const i = paginasIds.indexOf(janela.pagina);
  const seguinte = i + 1 < paginasIds.length && especieDaPagina(i + 1) === janela.especie && bolsasLivres(i + 1).length ? paginasIds[i + 1] : "";
  const botao = el("button", "", seguinte ? "Continuar na página " + (i + 2) : "Continuar numa página nova");
  botao.type = "button";
  botao.id = "dContinuar";
  botao.onclick = () => {
    if (!podeEditar() || !janela || paginasIds.indexOf(janela.pagina) !== i) return;
    const pagina = seguinte || novaPaginaId(), especie = janela.especie, atual = janela.pagina;
    janela.pagina = pagina;
    porCarta(c, pagina, especie, seguinte ? "" : atual);
    irPagina(paginasIds.indexOf(pagina) + 1);
    desenharEscolha();
    $("dialogo").scrollTop = 0;
  };
  $("dCheia").replaceChildren(el("span", "", "A página está cheia."), botao);
  $("dCheia").classList.remove("hidden");
  $("dialogo").scrollTop = 0;
  botao.focus();
}
function desenharEscolha() {
  if (!janela) return;
  const i = paginasIds.indexOf(janela.pagina);
  if (!podeEditar() || i < 0) { $("dialogo").close(); return; }
  const atribuir = janela.modo === "atribuir";
  controlosDialogo(janela.modo);
  $("dEscolha").querySelector(".barraEscolha").classList.toggle("hidden", atribuir);
  $("dCheia").classList.add("hidden");
  if (atribuir) {
    $("dTitulo").textContent = "Atribuir Pokémon à página " + (i + 1);
    $("dNotaEscolha").textContent = "Escolha o Pokémon desta página.";
    $("dOpcoes").replaceChildren(...ESPECIES.map((e) => {
      const b = el("button", "especie", e);
      b.type = "button";
      b.onclick = () => atribuirEspecie(e);
      return b;
    }));
    return;
  }
  $("dTitulo").textContent = "Escolher cartas: " + janela.especie;
  $("dMudar").classList.toggle("hidden", cartasDaPagina(i).length > 0);
  const termos = simples($("dProcura").value).split(/\s+/).filter(Boolean);
  const lista = opcoesDe(janela.especie).filter((c) => (!$("dSo").checked || naPaginaEscolhida(c).fixa) &&
    termos.every((t) => simples([c.n, c.c, c.cc, c.num, c.r, c.dt.slice(0, 4)].join(" ")).includes(t)));
  contarOpcoes();
  $("dOpcoes").replaceChildren(...lista.map(opcao));
  if (!lista.length) $("dOpcoes").append(el("p", "", "Nenhuma carta encontrada."));
}
function abrirJanela(nova) {
  if (!podeEditar()) return;
  fecharMenu();
  aberta = null;
  formulario = null;
  janela = nova;
  desenharEscolha();
  if (!$("dialogo").open) $("dialogo").showModal();
  $("dialogo").scrollTop = 0;
}
function abrirEscolha(pagina, especie) {
  $("dProcura").value = "";
  $("dSo").checked = false;
  abrirJanela({ modo: "escolher", pagina, especie });
}
const abrirAtribuir = (pagina) => abrirJanela({ modo: "atribuir", pagina });
function atribuirEspecie(especie) {
  if (!podeEditar() || !janela) return;
  const pagina = janela.pagina;
  mudarDisposicao((d) => { d.esp[pagina] = especie; });
  abrirEscolha(pagina, especie);
}

/* Mover uma carta para outra bolsa: vazia recebe a carta, ocupada troca com ela. */
const podeMover = () => podeEditar() && emBinder() && !filtrosAtivos;
let avisoMover = null;
function moverCarta(chave, pagina, bolsa) {
  const b = porChave.get(chave), de = lugarDe(chave), i = paginasIds.indexOf(pagina);
  if (!podeMover() || !b || !de || i < 0) return;
  const outra = sequencia[i * POR_PAGINA + bolsa - 1];
  if (outra === b) return;
  mudarDisposicao((d) => {
    d.pos[chave] = [pagina, bolsa];
    if (outra) d.pos[outra.chave] = [de.pagina, de.bolsa];
  });
  const texto = outra ? b.carta.n + " e " + outra.carta.n + " trocaram de lugar."
    : b.carta.n + " passou para a página " + (i + 1) + ", bolsa " + bolsa + ".";
  $("aviso").textContent = texto;
  clearTimeout(avisoMover);
  avisoMover = setTimeout(() => { if ($("aviso").textContent === texto) $("aviso").textContent = ""; }, 4000);
}
/* A bolsa (com carta ou vazia) debaixo de um elemento, numa das folhas abertas. */
function bolsaDe(alvo) {
  const e = alvo && alvo.closest && alvo.closest(".bolsa, .branca");
  const grelha = e && e.parentElement;
  if (!grelha || !grelha.dataset.pagina) return null;
  const visiveis = [...grelha.children].filter((x) => !x.classList.contains("hidden"));
  return { e, pagina: grelha.dataset.pagina, bolsa: visiveis.indexOf(e) + 1 };
}

/* Modo "Mover": para toque e para páginas distantes. */
let aMover = null;
function marcarOrigem(chave) {
  for (const b of todas()) b.ui.raiz.classList.toggle("origem", b.chave === chave);
}
function comecarMover(chave) {
  if (!podeEditar() || !emBinder() || !porChave.has(chave)) return;
  $("dialogo").close();
  aberta = null;
  fecharMenu();
  if (filtrosAtivos) $("limpar").onclick();
  aMover = chave;
  $("barraMoverTexto").textContent = "A mover: " + porChave.get(chave).carta.n + ". Toque na bolsa de destino.";
  $("barraMover").classList.remove("hidden");
  document.body.classList.add("movendo");
  marcarOrigem(chave);
  dimensionar();
  irPagina(paginaDe(porChave.get(chave)));
  paginar();
  $("cancelarMover").focus({ preventScroll: true });
}
function cancelarMover() {
  if (!aMover) return;
  aMover = null;
  $("barraMover").classList.add("hidden");
  document.body.classList.remove("movendo");
  marcarOrigem(null);
  dimensionar();
}
$("cancelarMover").onclick = cancelarMover;
/* Enquanto se move, um toque numa bolsa é o destino e não abre nem marca nada. */
$("livro").addEventListener("click", (ev) => {
  if (!aMover) return;
  const alvo = bolsaDe(ev.target);
  if (!alvo) return;
  ev.preventDefault();
  ev.stopPropagation();
  const chave = aMover;
  cancelarMover();
  moverCarta(chave, alvo.pagina, alvo.bolsa);
}, true);
document.addEventListener("keydown", (ev) => {
  if (ev.key !== "Escape") return;
  if (arrasto && arrasto.ativo) { ev.preventDefault(); largar(); return; }
  if (!aMover || $("dialogo").open || menuAberto() || ev.defaultPrevented) return;
  ev.preventDefault();
  cancelarMover();
});

/* Arrastar e largar com o rato. Um clique simples (sem afastar o ponteiro) continua a abrir a ficha. */
let arrasto = null, engolirClique = false;
function largar() {
  if (!arrasto) return;
  if (arrasto.fantasma) arrasto.fantasma.remove();
  for (const e of document.querySelectorAll("#livro .destino")) e.classList.remove("destino");
  if (!aMover) marcarOrigem(null);
  document.body.classList.remove("arrastar");
  if (arrasto.ativo) {
    engolirClique = true;
    setTimeout(() => { engolirClique = false; }, 0);
  }
  arrasto = null;
}
$("livro").addEventListener("pointerdown", (ev) => {
  if (ev.pointerType !== "mouse" || ev.button !== 0 || aMover || !podeMover()) return;
  const raiz = ev.target.closest(".bolsa");
  if (!raiz || ev.target.closest(".estado, a")) return;
  arrasto = { chave: raiz.dataset.chave, x: ev.clientX, y: ev.clientY, ativo: false, fantasma: null };
});
document.addEventListener("pointermove", (ev) => {
  if (!arrasto) return;
  if (!(ev.buttons & 1) || !podeMover() || !porChave.has(arrasto.chave)) { largar(); return; }
  if (!arrasto.ativo) {
    if (Math.hypot(ev.clientX - arrasto.x, ev.clientY - arrasto.y) < 7) return;
    const arte = porChave.get(arrasto.chave).ui.raiz.querySelector(".arte");
    const fantasma = el("div");
    fantasma.id = "fantasma";
    fantasma.style.width = arte.offsetWidth + "px";
    fantasma.append(...[...arte.children].map((x) => x.cloneNode(true)));
    document.body.append(fantasma);
    Object.assign(arrasto, { ativo: true, fantasma });
    document.body.classList.add("arrastar");
    marcarOrigem(arrasto.chave);
  }
  arrasto.fantasma.style.left = ev.clientX + "px";
  arrasto.fantasma.style.top = ev.clientY + "px";
  const alvo = bolsaDe(document.elementFromPoint(ev.clientX, ev.clientY));
  for (const e of document.querySelectorAll("#livro .destino")) if (!alvo || e !== alvo.e) e.classList.remove("destino");
  if (alvo && alvo.e.dataset.chave !== arrasto.chave) alvo.e.classList.add("destino");
});
document.addEventListener("pointerup", (ev) => {
  if (!arrasto) return;
  const { chave, ativo } = arrasto;
  const alvo = ativo ? bolsaDe(document.elementFromPoint(ev.clientX, ev.clientY)) : null;
  largar();
  if (alvo) moverCarta(chave, alvo.pagina, alvo.bolsa);
});
document.addEventListener("pointercancel", largar);
document.addEventListener("click", (ev) => {
  if (!engolirClique) return;
  engolirClique = false;
  ev.preventDefault();
  ev.stopPropagation();
}, true);
$("livro").addEventListener("dragstart", (ev) => ev.preventDefault());

/* Ligações aos controlos */
const brancas = Array.from({ length: 2 * POR_PAGINA }, () => el("div", "branca hidden"));
let ordemAlterada = false;
for (const b of base) $("grelhaPokedex").append(criarBolsa(b));
$("grelhaPokedex").append(...brancas);

/* Menu e painel flutuante */
const vooAberto = () => !$("voo").classList.contains("hidden");
const menuAberto = () => !$("menu").classList.contains("hidden");
let itemAberto = null;

function posicionar() {
  if (!menuAberto()) return;
  const botao = $("bMenu").getBoundingClientRect(), menu = $("menu"), voo = $("voo");
  menu.style.left = Math.max(8, Math.min(botao.left, window.innerWidth - menu.offsetWidth - 8)) + "px";
  menu.style.top = Math.max(8, Math.min(botao.bottom + 4, window.innerHeight - menu.offsetHeight - 8)) + "px";
  if (!vooAberto()) return;
  const caixa = menu.getBoundingClientRect();
  let esquerda = usaLateral() ? $("cabecalho").offsetWidth + 8 : caixa.right + 8;
  if (esquerda + voo.offsetWidth > window.innerWidth - 8) esquerda = 8;
  voo.style.left = esquerda + "px";
  voo.style.top = Math.max(8, Math.min(caixa.top, window.innerHeight - voo.offsetHeight - 8)) + "px";
}
function fecharVoo() {
  $("voo").classList.add("hidden");
  if (itemAberto) itemAberto.setAttribute("aria-expanded", "false");
}
function fecharMenu() {
  fecharVoo();
  $("menu").classList.add("hidden");
  $("bMenu").setAttribute("aria-expanded", "false");
  $("aviso").textContent = "";
}
function abrirVoo(item) {
  fecharVoo();
  itemAberto = item;
  item.setAttribute("aria-expanded", "true");
  for (const parte of $("voo").querySelectorAll("[data-parte]")) parte.classList.toggle("hidden", parte.dataset.parte !== item.dataset.voo);
  $("vooTitulo").textContent = item.textContent.replace(" (ativos)", "");
  $("voo").classList.remove("hidden");
  posicionar();
}
$("bMenu").onclick = () => {
  if (menuAberto()) { fecharMenu(); return; }
  $("menu").classList.remove("hidden");
  $("bMenu").setAttribute("aria-expanded", "true");
  posicionar();
  $("menu").querySelector("button:not(.hidden)").focus({ preventScroll: true });
};
for (const item of document.querySelectorAll("#menu [data-voo]")) item.onclick = () => abrirVoo(item);
$("vooFechar").onclick = () => { fecharVoo(); if (itemAberto) itemAberto.focus(); };
document.addEventListener("pointerdown", (ev) => { if (menuAberto() && !ev.target.closest("#menu, #voo, #bMenu")) fecharMenu(); });
document.addEventListener("keydown", (ev) => {
  if (ev.key !== "Escape" || !menuAberto()) return;
  ev.preventDefault();
  if (vooAberto()) { fecharVoo(); if (itemAberto) itemAberto.focus(); } else { fecharMenu(); $("bMenu").focus(); }
});
window.addEventListener("resize", posicionar);

/* Marca no botão Menu com o que está a esconder cartas. */
function indicarFiltros(n) {
  $("menuBadge").textContent = n;
  $("menuBadge").classList.toggle("hidden", !n);
  $("menuResumo").classList.toggle("hidden", !n);
  $("menuResumoTexto").textContent = "Filtros ativos: " + n;
}

for (const id of ["setaAnterior", "bAnterior", "cantoAnterior"]) $(id).onclick = () => virar(-1);
for (const id of ["setaSeguinte", "bSeguinte"]) $(id).onclick = () => virar(1);
$("bPrimeira").onclick = () => irPagina(0);
$("capa").onclick = (ev) => {
  const carta = ev.target.closest(".monte");
  if (carta) irPagina(paginaDe(porChave.get(carta.dataset.chave))); else virar(1);
};
$("bUltima").onclick = () => irPagina(totalPaginas());
$("folha").querySelector(".numero").onclick = () => virar(dupla ? -1 : 1);
$("folhaDir").querySelector(".numero").onclick = () => virar(1);
/* Enquanto se arrasta mostra a página; muda quando se larga. */
$("deslizador").addEventListener("input", () => {
  $("deslizadorTexto").textContent = rotulo(Number($("deslizador").value));
});
$("deslizador").addEventListener("change", () => {
  irPagina(paginaDaVista(Number($("deslizador").value)));
  paginar();
});
/* A roda do rato vira a folha, exceto quando a página tem deslocamento vertical. */
let ultimaRoda = 0;
$("livro").addEventListener("wheel", (ev) => {
  if (!emBinder() || ev.ctrlKey || document.documentElement.scrollHeight > window.innerHeight) return;
  if (Math.abs(ev.deltaY) < Math.abs(ev.deltaX) || Math.abs(ev.deltaY) < 10) return;
  ev.preventDefault();
  if (ev.timeStamp - ultimaRoda < 350) return;
  ultimaRoda = ev.timeStamp;
  virar(ev.deltaY > 0 ? 1 : -1);
}, { passive: false });

$("modoBinder").onclick = () => { fecharMenu(); mudarModo("binder"); };
$("modoGrelha").onclick = () => { fecharMenu(); cancelarMover(); mudarModo("grelha"); };
$("paginaIr").addEventListener("change", () => {
  irPagina(Number($("paginaIr").value || NaN));
  $("paginaIr").value = "";
});
document.addEventListener("keydown", (ev) => {
  const passos = { ArrowLeft: -1, ArrowRight: 1, PageUp: -1, PageDown: 1, Home: 0, End: 0 };
  if (!(ev.key in passos)) return;
  if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey || $("dialogo").open || menuAberto()) return;
  if (ev.target.closest("input, select, textarea")) return;
  if (!emBinder()) return;
  ev.preventDefault();
  if (ev.key === "Home") irPagina(0);
  else if (ev.key === "End") irPagina(totalPaginas());
  else virar(passos[ev.key]);
});
/* Deslizar o dedo na folha muda de página. */
let toque = null;
$("livro").addEventListener("touchstart", (ev) => {
  toque = ev.touches.length === 1 ? { x: ev.touches[0].clientX, y: ev.touches[0].clientY } : null;
}, { passive: true });
$("livro").addEventListener("touchend", (ev) => {
  if (!toque) return;
  const dx = ev.changedTouches[0].clientX - toque.x, dy = ev.changedTouches[0].clientY - toque.y;
  toque = null;
  if (Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) virar(dx < 0 ? 1 : -1);
}, { passive: true });
window.addEventListener("resize", () => { desenharGrafico(); dimensionar(); paginar(); });
new ResizeObserver(() => requestAnimationFrame(dimensionar)).observe($("cabecalho"));
/* Um filtro novo começa na primeira página. */
const filtrar = () => { if (estado.pagina > 0) estado.pagina = 1; aplicar(); };
$("procura").addEventListener("input", filtrar);
$("fEstado").addEventListener("change", filtrar);
$("limpar").onclick = () => {
  for (const id of ["procura", "fEstado"]) $(id).value = "";
  $("aviso").textContent = "";
  aplicar();
};

document.querySelector("main").addEventListener("click", (ev) => {
  const botao = ev.target.closest("button[data-acao]");
  if (!botao) return;
  if (botao.dataset.acao === "mais") { abrirFormulario(null, { pagina: botao.dataset.pagina, bolsa: Number(botao.dataset.bolsa) }); return; }
  const b = porChave.get(botao.closest(".bolsa").dataset.chave);
  if (botao.dataset.acao === "estado") { alternar(b); return; }
  aberta = b;
  abrirDialogo();
});

$("dEstado").onclick = () => alternar(aberta);
$("menuLimpar").onclick = () => $("limpar").onclick();
$("novaCarta").onclick = () => { fecharMenu(); abrirFormulario(null); };
$("cPagina").addEventListener("change", () => preencherBolsas());
$("mAcrescentar").onclick = acrescentarPagina;
$("mRemover").onclick = () => { abrirVoo($("mRemover")); listarRemover(); posicionar(); };
$("mOrdenar").onclick = () => { abrirVoo($("mOrdenar")); listarOrdenar(); posicionar(); };
$("dForm").addEventListener("submit", guardarFormulario);
$("cCancelar").onclick = fecharFormulario;
$("cImg").addEventListener("input", previa);
/* Um campo alterado à mão anula a procura em curso. */
for (const campo of CAMPOS) $(campo).addEventListener("input", cancelarProcura);
const lerFormulario = () => aplicarLigacao(lerLigacao($("cLigacao").value));
$("cPreencher").onclick = lerFormulario;
$("cLigacao").addEventListener("paste", () => setTimeout(lerFormulario, 0));
$("cLigacao").addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter") return;
  ev.preventDefault();
  lerFormulario();
});
/* Escape no formulário de edição volta à carta, sem fechar a janela. */
$("dialogo").addEventListener("cancel", (ev) => {
  if (!formulario || !aberta) return;
  ev.preventDefault();
  fecharFormulario();
});
$("dFechar").onclick = () => $("dialogo").close();
/* Um clique fora da caixa acerta no próprio elemento dialog. Escape é tratado pelo navegador. */
$("dialogo").addEventListener("click", (ev) => { if (ev.target === $("dialogo") && !formulario) $("dialogo").close(); });
/* O evento de fecho chega depois: só limpa se a janela continuar fechada. */
$("dialogo").addEventListener("close", () => { if (!$("dialogo").open) { aberta = null; formulario = null; janela = null; $("dOpcoes").replaceChildren(); } });
$("dProcura").addEventListener("input", desenharEscolha);
$("dSo").addEventListener("change", desenharEscolha);
$("dMudar").onclick = () => { if (janela) abrirAtribuir(janela.pagina); };

$("exportar").onclick = () => {
  const ligacao = el("a");
  ligacao.href = URL.createObjectURL(new Blob([JSON.stringify(estado, null, 1)], { type: "application/json" }));
  ligacao.download = "binder_toploaders_copia.json";
  document.body.append(ligacao);
  ligacao.click();
  ligacao.remove();
  setTimeout(() => URL.revokeObjectURL(ligacao.href), 1000);
  $("aviso").textContent = "Cópia exportada.";
};
$("importar").onclick = () => $("ficheiro").click();
$("ficheiro").onchange = async () => {
  if (!podeEditar()) return;
  const ficheiro = $("ficheiro").files[0];
  if (!ficheiro) return;
  let dados = null;
  try { dados = limparEstado(JSON.parse(await ficheiro.text())); } catch (e) { dados = null; }
  $("ficheiro").value = "";
  if (!dados) {
    $("aviso").textContent = "Este ficheiro não é uma cópia válida. Nada foi alterado.";
    return;
  }
  dados.seq = Math.max(dados.seq, estado.seq);
  estado = dados;
  aplicarPersonalizadas();
  $("aviso").textContent = "Cópia importada.";
  gravar();
  dimensionar();
  aplicar();
};

/* Sincronização entre dispositivos através da API de conteúdos do GitHub.
   O estado é comparado carta a carta: em cada uma ganha a alteração mais recente. */
const CHAVE_ACESSO = "binder-sync-chave";
const SINC_URL = "https://api.github.com/repos/" + SYNC.owner + "/" + SYNC.repo + "/contents/" + SYNC.path;

/* Estado como lista de elementos: "tipo:id" para valor. */
function elementos(e) {
  const itens = new Map();
  for (const k of Object.keys(e.owned)) itens.set("o:" + k, true);
  for (const [k, v] of Object.entries(e.pick || {})) itens.set("p:" + k, v);
  for (const [k, v] of Object.entries(e.extras || {})) itens.set("x:" + k, { card: v.card, owned: v.owned });
  for (const m of e.custom) itens.set("c:" + m.id, m);
  for (const h of e.historico) itens.set("h:" + semanaIso(h.date), { date: h.date, value: h.value });
  /* A disposição vai inteira: vence a alteração mais recente. */
  if (e.disp) itens.set("d:disp", e.disp);
  return itens;
}
/* Forma de comparar dois valores. Num ponto do gráfico só conta o valor. */
const assinar = (chave, v) => JSON.stringify(chave.startsWith("h:") && v ? [v.value, v.sem] : chave.startsWith("d:") && v ? limparDisp(v) : v);
const assinaturas = (e) => new Map([...elementos(e)].map(([k, v]) => [k, assinar(k, v)]));

/* Cartas criadas antes da sincronização tinham ids "u1", "u2", iguais em aparelhos diferentes.
   Passam a ter um id calculado a partir do conteúdo. */
function idDoConteudo(m) {
  let a = 2166136261, b = 5381;
  for (const letra of JSON.stringify({ ...m, id: "" })) {
    a = Math.imul(a ^ letra.codePointAt(0), 16777619) >>> 0;
    b = (Math.imul(b, 33) + letra.codePointAt(0)) >>> 0;
  }
  return "u" + (1e12 + (a % 1000000) * 1000000 + (b % 1000000));
}
const novoId = () => "u" + (Date.now() * 1000 + Math.floor(Math.random() * 1000));
function converterIds() {
  for (const m of estado.custom) {
    const antigo = m.id;
    if (Number(antigo.slice(1)) >= 1e12 || mods["c:" + antigo]) continue;
    const novo = idDoConteudo(m);
    m.id = novo;
    if (estado.owned[antigo]) { delete estado.owned[antigo]; estado.owned[novo] = true; }
    for (const k of Object.keys(estado.pick || {})) if (estado.pick[k] === antigo) estado.pick[k] = novo;
    for (const x of Object.values(estado.extras || {})) if (x.card === antigo) x.card = novo;
  }
}

let mods = limparMods(estado.mod);
converterIds();
let vistos = assinaturas(estado);
estado.mod = mods;

/* Regista a hora de cada elemento alterado. As remoções ficam registadas sem valor. */
function marcarAlteracoes() {
  const atuais = assinaturas(estado);
  const agora = Date.now();
  let mudou = false;
  for (const k of new Set([...vistos.keys(), ...atuais.keys()])) {
    if (vistos.get(k) === atuais.get(k)) continue;
    mods[k] = Math.max(agora, (mods[k] || 0) + 1);
    mudou = true;
  }
  vistos = atuais;
  estado.mod = mods;
  if (mudou) agendar();
}

let temporizador = null, ocupado = false, repetir = false, ultimaLeitura = 0, pausaAte = 0;
const semRede = () => location.protocol !== "http:" && location.protocol !== "https:";

function lerChave() {
  try { return localStorage.getItem(CHAVE_ACESSO) || ""; } catch (e) { return ""; }
}
function mostrarChave() {
  const chave = lerChave();
  $("sincGuardada").textContent = chave ? "Chave guardada, termina em " + chave.slice(-4) : "Sem chave neste dispositivo.";
  $("sincRemover").disabled = !chave;
}
function situacao(texto, cor) {
  $("sincTexto").textContent = $("sincTextoMini").textContent = texto;
  $("sincPonto").className = cor || "";
  $("sincPontoMini").className = "ponto " + (cor || "");
}

function agendar(espera) {
  if (semRede() || !lerChave()) return;
  clearTimeout(temporizador);
  temporizador = setTimeout(sincronizar, espera || 2500);
}

function paraBase64(texto) {
  let binario = "";
  for (const b of new TextEncoder().encode(texto)) binario += String.fromCharCode(b);
  return btoa(binario);
}
const deBase64 = (texto) => new TextDecoder().decode(Uint8Array.from(atob(texto.replace(/\s/g, "")), (c) => c.charCodeAt(0)));

class ErroSinc extends Error {
  constructor(tipo, ate) { super(tipo); this.tipo = tipo; this.ate = ate || 0; }
}

/* Único sítio de onde a chave sai do navegador, e só para api.github.com. */
async function pedir(chave, corpo, url = SINC_URL) {
  const cabecalhos = { Accept: "application/vnd.github+json" };
  if (chave) cabecalhos.Authorization = "Bearer " + chave;
  if (corpo) cabecalhos["Content-Type"] = "application/json";
  let resposta;
  try {
    resposta = await fetch(corpo ? url : url + "?ref=" + SYNC.branch, {
      method: corpo ? "PUT" : "GET", headers: cabecalhos, cache: "no-store",
      body: corpo ? JSON.stringify(corpo) : undefined,
      signal: AbortSignal.timeout ? AbortSignal.timeout(20000) : undefined,
    });
  } catch (e) { throw new ErroSinc("rede"); }
  if (resposta.status === 401) throw new ErroSinc("chave");
  if (resposta.status === 403 || resposta.status === 429) {
    let mensagem = "";
    try { mensagem = String((await resposta.json()).message); } catch (e) { mensagem = ""; }
    const esgotado = resposta.headers.get("x-ratelimit-remaining") === "0";
    const espera = Number(resposta.headers.get("retry-after"));
    if (resposta.status === 429 || esgotado || espera || /rate limit/i.test(mensagem)) {
      const reposto = esgotado ? Number(resposta.headers.get("x-ratelimit-reset")) * 1000 : 0;
      throw new ErroSinc("limite", Math.max(Date.now() + (espera || 60) * 1000, reposto || 0));
    }
    throw new ErroSinc("chave");
  }
  return resposta;
}

/* Estado remoto: { itens, sha }. Sem ficheiro, devolve uma lista vazia. */
async function lerRemoto(chave) {
  const resposta = await pedir(chave);
  if (resposta.status === 404) return { itens: {}, sha: null };
  if (!resposta.ok) throw new ErroSinc("github");
  try {
    const dados = await resposta.json();
    const itens = JSON.parse(deBase64(dados.content)).itens;
    if (!itens || typeof itens !== "object" || typeof dados.sha !== "string") throw new Error();
    return { itens, sha: dados.sha };
  } catch (e) { throw new ErroSinc("ficheiro"); }
}

/* Junta o estado remoto ao local e devolve o que falta enviar. */
function juntar(remoto) {
  const locais = elementos(estado);
  const final = new Map(), horas = {};
  let mudaLocal = false, enviar = false;
  for (const k of new Set([...locais.keys(), ...Object.keys(mods), ...Object.keys(remoto)])) {
    if (!/^[opxchd]:/.test(k)) continue;
    const temLocal = locais.has(k) || Boolean(mods[k]);
    const aqui = temLocal ? { t: mods[k] || 0, v: locais.has(k) ? locais.get(k) : null } : null;
    const r = remoto[k];
    const la = r && typeof r === "object" && Number.isFinite(r.t) ? { t: r.t, v: r.v === undefined ? null : r.v } : null;
    let ganha;
    if (!aqui || !la) ganha = aqui || la;
    else if (aqui.t !== la.t) ganha = aqui.t > la.t ? aqui : la;
    else if (la.v === null) ganha = aqui;
    else if (k.startsWith("x:") && aqui.v && aqui.v.owned && !la.v.owned) ganha = aqui;
    else ganha = la;
    if (!ganha) continue;
    if (la && assinar(k, ganha.v) === assinar(k, la.v)) ganha = la;
    else if (ganha.v !== null || ganha.t > 1) enviar = true;
    horas[k] = ganha.t;
    if (ganha.v !== null) final.set(k, ganha.v);
    if (assinar(k, ganha.v) !== assinar(k, locais.has(k) ? locais.get(k) : null)) mudaLocal = true;
  }
  return { final, horas, mudaLocal, enviar };
}

/* Reconstrói o estado com o resultado da junção e volta a desenhar. */
function adotar({ final, horas, mudaLocal }) {
  mods = horas;
  estado.mod = mods;
  if (!mudaLocal) { gravar(); return; }
  const novo = { ...estado, owned: {}, custom: [], historico: [], mod: horas };
  delete novo.disp;
  if (estado.pick) Object.assign(novo, { pick: {}, extras: {} });
  for (const k of [...final.keys()].sort()) {
    const tipo = k[0], id = k.slice(2), v = final.get(k);
    if (tipo === "o") novo.owned[id] = v === true;
    else if (tipo === "p" && novo.pick) novo.pick[id] = v;
    else if (tipo === "x" && novo.extras) novo.extras[id] = v;
    else if (tipo === "c") novo.custom.push(v);
    else if (tipo === "h") novo.historico.push(v);
    else if (tipo === "d") novo.disp = v;
  }
  const limpo = limparEstado(novo);
  if (!limpo) return;
  estado = comPosse(limpo);
  estado.mod = mods;
  vistos = assinaturas(estado);
  aplicarPersonalizadas();
  gravar();
  aplicar();
  atualizarJanela();
}

/* Estado que um visitante vê: o remoto ou, sem ele, o que vem na página. */
function estadoDeLeitura(itens) {
  const novo = { ...preferencias(), owned: {}, custom: [], historico: [], mod: {}, seq: 1 };
  /* Todas contam como "Tenho", menos as que o dono desmarcou. */
  for (const c of CARTAS) novo.owned[c.id] = true;
  if (itens) {
    for (const k of Object.keys(itens).sort()) {
      const v = itens[k] ? itens[k].v : null, tipo = k[0], id = k.slice(2);
      if (v === null || v === undefined) {
        if (tipo === "o") delete novo.owned[id];
        continue;
      }
      if (tipo === "o") novo.owned[id] = v === true;
      else if (tipo === "p" && novo.pick) novo.pick[id] = v;
      else if (tipo === "x" && novo.extras) novo.extras[id] = v;
      else if (tipo === "c") novo.custom.push(v);
      else if (tipo === "h") novo.historico.push(v);
      else if (tipo === "d") novo.disp = v;
    }
  }
  return limparEstado(novo);
}
let remotoVisto = "";
function mostrarEstado(novo) {
  if (!novo) return;
  estado = novo;
  aplicarPersonalizadas();
  aplicar();
  atualizarJanela();
}
function mostrarRemoto(remoto) {
  /* Sem ficheiro remoto fica o estado que vem na página. */
  if (!remoto.sha || remoto.sha === remotoVisto) return;
  remotoVisto = remoto.sha;
  mostrarEstado(estadoDeLeitura(remoto.itens));
}
function pintarModo() {
  const leitura = !podeEditar();
  document.body.classList.toggle("leitura", leitura);
  $("seloLeitura").classList.toggle("hidden", !leitura);
  $("sincExplica").classList.toggle("hidden", !leitura);
  $("menuSinc").textContent = leitura ? "Editar (dono)" : "Sincronização";
  for (const id of ["dEstado", "dTrocar", "dRetirar", "dAdicionar", "novaCarta", "mAcrescentar", "mRemover", "mOrdenar", "importar", "repor", "reporSim"]) if ($(id)) $(id).disabled = leitura;
  for (const e of document.querySelectorAll(".bolsa.livre")) e.dataset.carta = "";
  dimensionar();
}
function fecharJanela() {
  cancelarMover();
  largar();
  if (itemAberto && ["mRemover", "mOrdenar"].includes(itemAberto.id)) fecharVoo();
  if ($("dialogo").open) $("dialogo").close();
  aberta = null;
  formulario = null;
  janela = null;
}
function paraLeitura() {
  if (!podeEditar()) return;
  fecharJanela();
  clearTimeout(temporizador);
  modoEdicao = false;
  remotoVisto = "";
  pintarModo();
  mostrarEstado(estadoDeLeitura(null));
}
/* Volta à cópia local, que a seguir é junta com a remota como sempre. */
function paraEdicao() {
  fecharJanela();
  const local = lerGuardado() || estadoDeLeitura(null), prefs = preferencias();
  modoEdicao = true;
  estado = { ...local, ...prefs };
  estado.mod = limparMods(estado.mod);
  comPosse(estado);
  mods = estado.mod;
  converterIds();
  vistos = assinaturas(estado);
  estado.mod = mods;
  pintarModo();
  aplicarPersonalizadas();
}

async function trocar(chave) {
  /* Três novas tentativas se outro aparelho escrever entretanto. */
  for (let tentativa = 0; tentativa <= 3; tentativa++) {
    const remoto = await lerRemoto(chave);
    ultimaLeitura = Date.now();
    /* A chave mudou enquanto se lia: recomeça. */
    if (chave && lerChave() !== chave) { repetir = true; return; }
    let entrou = false;
    if (chave && !podeEditar()) {
      chavePorValidar = false;
      paraEdicao();
      entrou = true;
    }
    if (!podeEditar()) { mostrarRemoto(remoto); TODOS.confirmado(remoto.itens); return; }
    const junto = juntar(remoto.itens);
    adotar(junto);
    if (entrou) { aplicar(); atualizarJanela(); }
    TODOS.confirmado(remoto.itens);
    if (!chave) return;
    const doBinder = TODOS.paraEnviar(remoto.itens);
    if (!junto.enviar && !doBinder.mudou) return;
    const itens = {};
    const agora = elementos(estado);
    for (const k of new Set([...agora.keys(), ...Object.keys(mods)])) itens[k] = { t: mods[k] || 0, v: agora.has(k) ? agora.get(k) : null };
    /* Resumo para o bloco "Todos os binders"; a junção ignora este item. */
    if (doBinder.item) itens["r:resumo"] = doBinder.item;
    const corpo = { message: "Sincronizar binder", content: paraBase64(JSON.stringify({ versao: 1, itens })), branch: SYNC.branch };
    if (remoto.sha) corpo.sha = remoto.sha;
    const resposta = await pedir(chave, corpo);
    if (resposta.ok) return;
    if (resposta.status === 404) throw new ErroSinc("escrita");
    if (resposta.status !== 409 && resposta.status !== 422) throw new ErroSinc("github");
  }
  throw new ErroSinc("github");
}

const horaAtual = () => new Date().toLocaleTimeString("pt-PT", { hour: "2-digit", minute: "2-digit" });
const SEM_CHAVE = "Só leitura: falta a chave neste dispositivo";

async function sincronizar() {
  if (semRede()) { situacao("Sincronização desligada: página aberta a partir de um ficheiro"); return; }
  if (ocupado) { repetir = true; return; }
  if (Date.now() < pausaAte) { situacao("Limite do GitHub atingido, tento mais tarde", "aviso"); return; }
  clearTimeout(temporizador);
  ocupado = true;
  situacao("A sincronizar", "ativo");
  if (!lerChave()) paraLeitura();
  const chave = chaveRecusada ? "" : lerChave();
  try {
    await trocar(chave);
    if (chaveRecusada) situacao("Chave recusada", "mau");
    else if (chave) situacao("Sincronizado às " + horaAtual(), "bom");
    else situacao("Atualizado às " + horaAtual(), "bom");
  } catch (e) {
    const tipo = e instanceof ErroSinc ? e.tipo : "";
    if (tipo === "chave" && chave) {
      /* Chave recusada: volta à leitura, com o estado remoto. */
      chaveRecusada = true;
      chavePorValidar = false;
      paraLeitura();
      try { await trocar(""); } catch (outro) { /* fica só o aviso */ }
      situacao("Chave recusada", "mau");
    } else if (tipo === "limite") {
      pausaAte = e.ate;
      situacao("Limite do GitHub atingido, tento mais tarde", "aviso");
      clearTimeout(temporizador);
      temporizador = setTimeout(sincronizar, Math.min(3600000, Math.max(1000, e.ate - Date.now() + 1000)));
    } else if (!podeEditar()) situacao(chaveRecusada ? "Chave recusada" : "Sem ligação", "mau");
    else if (tipo === "rede") situacao("Sem ligação", "mau");
    else if (tipo === "escrita") situacao("Não foi possível escrever: confirme o ramo dados e a chave", "mau");
    else if (tipo === "ficheiro") situacao("Ficheiro remoto inválido, nada foi alterado", "mau");
    else situacao("Erro na sincronização, tento mais tarde", "mau");
  } finally {
    ocupado = false;
    if (repetir) { repetir = false; if (lerChave()) agendar(500); else setTimeout(sincronizar, 500); }
  }
}

function guardarChave() {
  const chave = $("sincChave").value.trim();
  if (!/^[A-Za-z0-9_]{10,255}$/.test(chave)) { situacao("A chave não tem um formato válido", "mau"); return; }
  try { localStorage.setItem(CHAVE_ACESSO, chave); } catch (e) { situacao("Não foi possível guardar a chave neste navegador", "mau"); return; }
  $("sincChave").value = "";
  pausaAte = 0;
  chaveRecusada = false;
  if (!podeEditar()) chavePorValidar = true;
  mostrarChave();
  if (ocupado) repetir = true; else sincronizar();
}
$("sincGuardar").onclick = guardarChave;
$("sincChave").addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter") return;
  ev.preventDefault();
  guardarChave();
});
$("sincRemover").onclick = () => {
  $("sincConfirmar").classList.remove("hidden");
  $("sincSim").focus();
};
$("sincNao").onclick = () => $("sincConfirmar").classList.add("hidden");
$("sincSim").onclick = () => {
  $("sincConfirmar").classList.add("hidden");
  try { localStorage.removeItem(CHAVE_ACESSO); } catch (e) { /* nada a remover */ }
  clearTimeout(temporizador);
  $("sincChave").value = "";
  chaveRecusada = chavePorValidar = false;
  mostrarChave();
  if (semRede()) return;
  paraLeitura();
  sincronizar();
};
$("sincAgora").onclick = () => sincronizar();
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && Date.now() - ultimaLeitura >= 60000) sincronizar();
});
window.addEventListener("online", () => sincronizar());
window.addEventListener("offline", () => { if (!semRede()) situacao("Sem ligação", "mau"); });
mostrarChave();

function atualizarJanela() {
  if (!$("dialogo").open) return;
  if (janela) { const y = $("dialogo").scrollTop; desenharEscolha(); $("dialogo").scrollTop = y; return; }
  if (formulario || !aberta) return;
  aberta = porChave.get(aberta.chave) || null;
  if (aberta) desenharDialogo(); else $("dialogo").close();
}

guardado = JSON.parse(JSON.stringify(estado));
if (!podeEditar()) estado = estadoDeLeitura(null);
pintarModo();
aplicarPersonalizadas();
gravar();
dimensionar();
aplicar();
dimensionar();
desenharGrafico();
sincronizar();
</script>
</body>
</html>
"""

html = (MODELO.replace("__PAGINAS__", str(PAGINAS)).replace("__PRECOS__", PRECOS)
        .replace("__IMAGENS__", compacto(imagens)).replace("__CARTAS__", compacto(linhas)).replace("__SETSJP__", compacto(sets_jp))
        .replace("__CATALOGO__", compacto(list(catalogo.values()))))
sys.path.insert(0, str(PASTA.parent / "comum"))
import resumos

html = resumos.injetar(html, "toploaders")
saida = PASTA / "binder_toploaders.html"
saida.write_text(html, encoding="utf-8")
print("cartas:", len(linhas), "| bytes:", saida.stat().st_size)
