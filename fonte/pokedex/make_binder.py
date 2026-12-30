"""Gera binder_pokedex.html a partir de cards.json e species.csv."""
import collections
import csv
import json
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent

cartas = json.loads((PASTA / "cards.json").read_text(encoding="utf-8"))
with open(PASTA / "species.csv", newline="", encoding="utf-8") as f:
    especies = {int(r["id"]): r["identifier"] for r in csv.DictReader(f)}

nomes = [especies[d].replace("-", " ").title() for d in range(1, 1026)]

# O identificador de cada carta (coleção + número) tem de ser único.
ids = collections.Counter(c["colecao_codigo"] + "|" + c["numero"] for c in cartas)
repetidos = [i for i, n in ids.items() if n > 1]
vistos = collections.Counter()
# Grafia correta de alguns nomes de coleção.
NOMES_COLECAO = {
    "Vmax Climax": "VMAX Climax",
    "Vstar Universe": "VSTAR Universe",
    "Glory Of Team Rocket": "Glory of Team Rocket",
    "Mask Of Change": "Mask of Change",
    "Ruler Of The Black Flame": "Ruler of the Black Flame",
}
linhas = []
for c in cartas:
    cid = c["colecao_codigo"] + "|" + c["numero"]
    vistos[cid] += 1
    if vistos[cid] > 1:
        cid += "#" + str(vistos[cid])
    linhas.append({
        "id": cid, "d": c["dex"], "n": c["nome"], "r": c["raridade"],
        "cc": c["colecao_codigo"], "c": NOMES_COLECAO.get(c["colecao"], c["colecao"]), "num": c["numero"],
        "p": c["preco_eur"], "q": c["quantidade"], "img": c["imagem"], "url": c["pagina"],
    })


prefixos = collections.defaultdict(collections.Counter)
for c in cartas:
    achado = re.search(r"/product/(cards-\w\w/[^/]+?)-\d+(?:--[^/]*)?/small\.webp$", c["imagem"])
    if achado:
        prefixos[c["colecao_codigo"].lower()][achado.group(1)] += 1
imagens = {codigo: contagem.most_common(1)[0][0] for codigo, contagem in prefixos.items()}


# Coleções japonesas do CollectHolo (parte do endereço e código), tiradas dos dados dos dois binders.
sets_jp = {}
for ficheiro in (PASTA.parent / "pokedex" / "cards.json", PASTA.parent / "pokedex30" / "cards30.json"):
    for c in json.loads(ficheiro.read_text(encoding="utf-8")):
        achado = re.search(r"collectholo\.com/jp/([^/]+)/", c["pagina"])
        if achado:
            sets_jp.setdefault(achado.group(1), c["colecao_codigo"])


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
<title>Binder Pokédex</title>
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
body.modo-binder .grelha { grid-template-columns:repeat(4, var(--col)); grid-auto-rows:var(--alt); gap:5px; }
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
/* Por coleção */
#voo.largo { width:min(1010px, calc(100vw - 16px)); height:calc(100vh - 16px); display:flex; flex-direction:column; overflow:hidden; }
body.lateral #voo.largo { width:min(1010px, calc(100vw - var(--painel-largura) - 16px)); }
#voo.largo.hidden, #voo.largo [data-parte].hidden { display:none !important; }
#voo [data-parte="porcolecao"] { flex:1; min-height:0; display:flex; gap:12px; }
#colTabela { flex:0 0 470px; overflow:auto; min-height:0; }
#colVista { flex:1; overflow:auto; min-height:0; border-left:1px solid var(--linha); padding-left:12px; }
.tabCol { width:100%; border-collapse:collapse; font-size:12px; }
.tabCol th { position:sticky; top:0; background:var(--painel); padding:0; text-align:right; border-bottom:1px solid var(--linha); }
.tabCol th:first-child { text-align:left; }
.tabCol th button { border:0; background:none; border-radius:4px; padding:3px 4px; font-size:10px; text-transform:uppercase; letter-spacing:.04em; color:var(--suave); }
.tabCol th[aria-sort] button { color:var(--ouro); }
.tabCol td { padding:3px 4px; border-bottom:1px solid rgba(255,255,255,.08); text-align:right; white-space:nowrap;
  font-family:"Bahnschrift", "DIN Alternate", "Roboto Condensed", "Arial Narrow", ui-monospace, monospace; }
.tabCol td:first-child { text-align:left; white-space:normal; font-family:inherit; }
.tabCol td small { color:var(--suave); margin-left:5px; font-size:10px; }
.tabCol tbody tr.linhaCol { cursor:pointer; }
.tabCol tbody tr.linhaCol:hover, .tabCol tbody tr.vista { background:var(--bolsa); }
.tabCol tbody tr.fixa { box-shadow:inset 3px 0 0 var(--ouro); }
.tabCol tfoot td { font-weight:700; color:var(--ouro); border-top:1px solid var(--ouro); border-bottom:0; position:sticky; bottom:0; background:var(--painel); }
.tabCol tr.abaixo td { white-space:normal; text-align:left; padding:6px 0 10px; }
.vistaTopo { display:flex; flex-wrap:wrap; align-items:center; gap:6px 10px; margin-bottom:8px; font-size:12px; position:sticky; top:0; z-index:2; background:var(--painel); padding-bottom:6px; }
.vistaTopo h3 { margin:0; font-size:13px; flex:1 1 100%; }
.vistaTopo button { font-size:12px; padding:2px 10px; }
.vistaCartas { display:grid; grid-template-columns:repeat(auto-fill, minmax(92px, 1fr)); gap:8px; }
.vistaCarta { display:flex; flex-direction:column; align-items:stretch; gap:2px; padding:4px; border-radius:8px; text-align:left; min-width:0; font-size:11px; line-height:1.25; }
.vistaCarta .foto { display:block; aspect-ratio:63/88; border-radius:4px; overflow:hidden; background:var(--bolsa); }
.vistaCarta img { display:block; width:100%; height:100%; object-fit:cover; }
.vistaCarta .nome { overflow:hidden; white-space:nowrap; text-overflow:ellipsis; font-weight:600; }
.vistaCarta .dados { color:var(--suave); }
.vistaCarta .marca { align-self:flex-start; border-radius:10px; padding:0 6px; font-size:10px; font-weight:700; }
.vistaCarta .marca.sim { color:var(--verde); border:1px solid var(--verde); }
.vistaCarta .marca.nao { color:#111; background:var(--ouro); border:1px solid var(--ouro); }
#linhaColecoes { width:100%; border:0; background:none; border-radius:0; font:inherit; font-size:12px; color:var(--texto); cursor:pointer; text-align:left; padding:0; }
body.lateral #linhaColecoes { border-bottom:1px solid rgba(255,255,255,.08); }
body.cabecalho-topo #linhaColecoes { width:auto; background:var(--bolsa); border:1px solid var(--linha); border-radius:20px; padding:0 8px; }
.destaque { animation:destacar .6s ease-in-out 4; }
@keyframes destacar { 50% { box-shadow:0 0 0 4px var(--ouro), 0 0 18px 6px var(--ouro); } }
@media (max-width:759px) { #voo [data-parte="porcolecao"] { display:block; overflow:auto; } #colTabela { overflow:visible; } #colVista { display:none; }
  .tabCol td, .tabCol th button { padding-left:2px; padding-right:2px; } .tabCol td small { display:block; margin:0; } }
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
/* Capas ilustradas */
body.modo-binder .capa { overflow:hidden; padding:0; cursor:pointer; isolation:isolate; }
.capa .moldura { z-index:2100; }
#pilha { position:absolute; inset:0; --carta:56px; }
.monte { position:absolute; width:calc(var(--carta) * var(--f)); aspect-ratio:63/88; border-radius:4px; overflow:hidden;
  background:#2b3040; border:1px solid rgba(255,255,255,.14); box-shadow:0 3px 8px rgba(0,0,0,.6); transform:translate(-50%,-50%) rotate(var(--r)); }
.monte img { display:block; width:100%; height:100%; object-fit:cover; }
.monte.falta img, .monte.falta:not(.tenho) { filter:grayscale(1) brightness(.6); }
@media (max-width:699px) { #pilha { --carta:36px; } }
.so-leitor { position:absolute; width:1px; height:1px; margin:-1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
body.lateral #linhaColecoes { height:auto; min-height:22px; }
body.lateral #linhaColecoes .rot { white-space:normal; min-width:0; }
body.lateral #linhaColecoes .val { flex:none; }
/* Modo de leitura */
span.estado { display:block; box-sizing:border-box; text-align:center; border:1px solid var(--linha); border-radius:6px; padding:3px 8px; cursor:default; }
span.estado[data-tenho="true"] { background:var(--verde); border-color:var(--verde); color:#06210f; }
.selo { border:1px solid var(--ouro); color:var(--ouro); border-radius:10px; padding:0 7px; font-size:10px; font-weight:700; white-space:nowrap; flex:none; }
.sincMini { flex-wrap:wrap; }
#sincConfirmar p { margin:6px 0; }
body:not(.leitura) #dEtiqueta { display:none !important; }
body.leitura :is(#dEstado, #dTrocar, #dRetirar, #dAdicionar, #dForm, #dColar, #novaCarta, #importar, #repor, #reporConfirmar, .gerir) { display:none !important; }
</style>
</head>
<body>
<header id="cabecalho">
  <div class="cimo">
    <h1>Binders</h1>
    <nav class="troca" aria-label="Escolher binder" style="display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px"><a href="pokedex.html" aria-current="page" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #f2c14e;color:#111;background:#f2c14e">Pokédex</a><a href="30-aniversario.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">30.º Aniversário</a><a href="toploaders.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Toploaders</a><a href="bulk-2.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Bulk 2.0</a></nav>
    <script>try{localStorage.setItem("binder-ultimo","pokedex.html")}catch(e){}</script>
  </div>
  <div class="menuFila">
    <button type="button" id="bMenu" aria-expanded="false" aria-controls="menu">Menu<span id="menuBadge" class="hidden"></span></button>
    <button type="button" id="bPainel">Ocultar painel</button>
    <p id="menuResumo" class="hidden"><span id="menuResumoTexto"></span> <button type="button" id="menuLimpar">Limpar</button></p>
  </div>
  <div id="resumo" aria-live="polite">
    <div class="grupo">
      <div class="linha"><span class="rot">Tenho</span><span class="val chave"><b id="rTenho">0</b> de <span id="rDisponivel">0</span></span></div>
      <div class="linha"><span class="rot">Faltam</span><span class="val"><b id="rFaltam">0</b></span></div>
      <div class="linha"><span class="rot">Sem carta</span><span class="val"><b id="rSemCarta">0</b></span></div>
      <div class="linha"><span class="rot">Valor</span><span class="val chave"><b id="rValor"></b></span></div>
      <div class="linha"><span class="rot">Custo em falta</span><span class="val"><b id="rCusto"></b></span></div>
      <button type="button" class="linha" id="linhaColecoes"><span class="rot">Coleções com cartas em falta:</span><span class="val chave"><b id="rColecoes">0</b></span></button>
      <div class="linha hidden" id="chipLivres"><span class="rot">Bolsas livres</span><span class="val"><b id="rLivres">0</b></span></div>
    </div>
  </div>
  <div id="barra" role="progressbar" aria-label="Progresso da Pokédex" aria-valuemin="0" aria-valuemax="616"><div></div></div>
  <section id="grafico" aria-label="Evolução do valor">
    <div class="gTopo">
      <h2 id="graficoTitulo">Valor das cartas que tenho, por semana (Cardmarket, Near Mint)</h2>
      <button type="button" id="graficoBotao" aria-expanded="true" aria-controls="graficoCorpo">Ocultar</button>
    </div>
    <div class="gCorpo" id="graficoCorpo">
      <svg id="graficoSvg" role="group" aria-labelledby="gTitulo gDesc"></svg>
      <div id="graficoVariacao"></div>
    </div>
    <div id="graficoDica" class="hidden"></div>
  </section>
  <p class="sincMini"><span class="ponto" id="sincPontoMini" aria-hidden="true"></span><span id="sincTextoMini">A sincronizar</span><span class="selo hidden" id="seloLeitura">Modo de leitura</span></p>
</header>
<nav id="menu" class="hidden" aria-label="Menu">
  <button type="button" data-voo="vista" aria-expanded="false">Vista</button>
  <button type="button" id="abrirFiltros" data-voo="filtros" aria-expanded="false">Filtros</button>
  <button type="button" id="abrirColecoes" data-voo="porcolecao" aria-expanded="false">Por coleção</button>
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
      <input type="search" id="procura" placeholder="Nome ou número da Pokédex" aria-label="Procurar por nome ou número da Pokédex">
      <select id="fColecao" aria-label="Coleção"><option value="">Todas as coleções</option></select>
      <input type="text" id="fNumero" placeholder="Número da carta" aria-label="Número da carta">
      <select id="fRaridade" aria-label="Raridade"><option value="">Todas as raridades</option></select>
      <select id="fEstado" aria-label="Estado">
        <option value="">Todas</option><option value="tenho">Tenho</option><option value="falta">Faltam</option>
      </select>
      <button type="button" id="limpar">Limpar filtros</button>
      <label class="marcar" id="rotuloVazias"><input type="checkbox" id="fVazias" checked> Mostrar bolsas vazias</label>
    </div>
    <div class="fila geracoes" id="geracoes"></div>
    <div class="fila">
      <button type="button" id="repor">Repor escolhas: mais barata</button>
      <span id="reporConfirmar" class="hidden"><span id="reporPergunta"></span>
        <button type="button" id="reporSim">Confirmar</button>
        <button type="button" id="reporNao">Cancelar</button></span>
    </div>
  </div>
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
  <div data-parte="porcolecao" class="hidden">
    <div id="colTabela"></div>
    <div id="colVista"></div>
  </div>
  <div data-parte="precos" class="hidden">
    <footer>Preços Cardmarket (Near Mint, a partir de), via CollectHolo, em 29/12/2026. Cartas japonesas (AS6a e AS6b em chinês tradicional), raridades IR, SIR, CHR e CSR. Posse importada do Collectr em 29/12/2026.</footer>
    <p class="ajudaTexto">Os totais contam uma carta por Pokémon: a escolhida em cada bolsa, por omissão a mais barata.</p>
  </div>
</div>
<span id="aviso" role="status"></span>
<button type="button" id="bMostrar" class="hidden">Mostrar cabeçalho</button>
<main>
  <div id="livro">
    <button type="button" class="seta" id="setaAnterior" aria-label="Página anterior" title="Página anterior">‹</button>
    <section class="painel hidden" id="contracapa" aria-label="Contracapa">
      <h2>Legenda</h2>
      <ul>
        <li><span class="amostra a-tenho"></span>Tenho</li>
        <li><span class="amostra a-falta"></span>Falta</li>
        <li><span class="amostra a-livre"></span>Bolsa livre</li>
        <li><span class="amostra a-sem"></span>Sem carta</li>
        <li><span class="amostra a-minha"></span>Adicionada por mim</li>
      </ul>
      <h2>Totais</h2>
      <dl>
        <dt>Tenho</dt><dd id="kTenho"></dd>
        <dt>Faltam</dt><dd id="kFaltam"></dd>
        <dt>Sem carta</dt><dd id="kSemCarta"></dd>
        <dt>Valor das que tenho</dt><dd id="kValor"></dd>
        <dt>Custo das que faltam</dt><dd id="kCusto"></dd>
      </dl>
    </section>
    <section class="folha" id="folha">
      <div class="grelha" id="grelhaPokedex"></div>
      <button type="button" id="cantoAnterior" aria-label="Página anterior" title="Página anterior">‹</button>
      <button type="button" class="numero"></button>
    </section>
    <div id="lombada" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <section class="folha" id="folhaDir">
      <div class="grelha" id="grelhaDireita"></div>
      <button type="button" class="numero"></button>
    </section>
    <div class="capa hidden" id="capa" role="region" aria-label="Capa do Binder Pokédex">
      <h2 class="so-leitor">Binder Pokédex</h2>
      <div id="pilha" aria-hidden="true"></div>
    </div>
    <section class="painel hidden" id="verso" aria-label="Verso da contracapa"></section>
    <nav id="geracoesLivro" aria-label="Separadores por geração"></nav>
    <button type="button" class="seta" id="setaSeguinte" aria-label="Página seguinte" title="Página seguinte">›</button>
  </div>
  <div id="barraPaginas">
    <button type="button" id="bPrimeira">Primeira</button>
    <button type="button" id="bAnterior">Anterior</button>
    <input type="range" id="deslizador" min="1" max="65" step="1" value="1" aria-label="Escolher a página">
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
      <button type="button" id="dTrocar">Trocar carta</button>
      <button type="button" id="dRetirar">Retirar carta</button>
      <button type="button" id="dAdicionar">Adicionar carta</button>
      <button type="button" id="dFechar">Fechar</button>
      <input type="search" id="dProcura" placeholder="Nome, número da Pokédex ou código da coleção" aria-label="Procurar carta">
    </div>
    <p id="dResumo"></p>
    <div class="colar hidden" id="dColar">
      <label>Cole aqui a ligação do Cardmarket ou do CollectHolo<input type="url" id="dLigacao" maxlength="1000" autocomplete="off"></label>
      <button type="button" id="dPreencher">Preencher</button>
      <p id="dColarAviso" role="status"></p>
    </div>
    <p id="dNota" role="status"></p>
    <div class="opcoes" id="dOpcoes"></div>
    <form id="dForm" class="hidden" novalidate autocomplete="off">
      <div id="cEsquerda">
      <div class="colar">
        <label>Cole aqui a ligação do Cardmarket ou do CollectHolo<input type="url" id="cLigacao" maxlength="1000"></label>
        <button type="button" id="cPreencher">Preencher</button>
        <p id="cAviso" role="status"></p>
        <button type="button" id="cIr" class="hidden"></button>
      </div>
      <details id="cDetalhes" open>
      <summary>Ver e corrigir os dados</summary>
      <div id="cCampos">
      <label class="longo2">Nome da carta (obrigatório)<input type="text" id="cNome" maxlength="120"><span class="erro" id="eNome" role="alert"></span></label>
      <label>Coleção<input type="text" id="cColecao" maxlength="120"></label>
      <label>Código<input type="text" id="cCodigo" maxlength="30"></label>
      <label>Número<input type="text" id="cNumero" maxlength="30"></label>
      <label>Raridade<input type="text" id="cRaridade" maxlength="30" list="raridades"></label>
      <label class="longo2">Preço em euros<input type="text" id="cPreco" inputmode="decimal" maxlength="12"><span class="erro" id="ePreco" role="alert"></span></label>
      <label class="longo2">Endereço da imagem (opcional)<input type="url" id="cImg" maxlength="1000">
        <small>No site, clique com o botão direito na imagem e escolha Copiar endereço da imagem</small><span class="erro" id="eImg" role="alert"></span></label>
      <label class="longo2">Ligação (Cardmarket ou CollectHolo)<input type="url" id="cUrl" maxlength="1000"><span class="erro" id="eUrl" role="alert"></span></label>
      </div>
      </details>
      </div>
      <div id="cPreviaCaixa"><div class="arte" id="cPrevia"></div></div>
      <div id="cAcoes"><button type="submit" id="cGuardar">Guardar</button><button type="button" id="cCancelar">Cancelar</button></div>
      <datalist id="raridades"><option value="IR"></option><option value="SIR"></option><option value="CHR"></option><option value="CSR"></option>
        <option value="AR"></option><option value="SAR"></option><option value="UR"></option><option value="Promo"></option></datalist>
    </form>
  </div>
</dialog>
<script>
"use strict";
const CARTAS = __CARTAS__;
const NOMES = __NOMES__;
/* Código de coleção (em minúsculas) para a pasta das imagens no CollectHolo. */
const IMAGENS = __IMAGENS__;
const CHAVE = "binder-pokedex-v1";
/* Ficheiro deste binder no ramo "dados" do repositório. */
const SYNC = { owner: "FredSa90", repo: "binder-pokemon", branch: "dados", path: "sync/pokedex.json" };
const marcasPosse = new Set();
/* Hora da última alteração de cada elemento do estado. */
function limparMods(mod) {
  const limpo = {};
  if (mod && typeof mod === "object") {
    for (const [k, t] of Object.entries(mod)) if (/^[opxch]:/.test(k) && Number.isFinite(t) && t > 0) limpo[k] = t;
  }
  return limpo;
}
/* Mudar esta data volta a juntar a posse dos dados ao estado guardado. */
const DATA_POSSE = "2026-12-29c";
/* Quem já tinha a posse anterior só recebe estas bolsas novas. */
const POSSE_ANTERIOR = "2026-12-29b";
const BOLSAS_NOVAS = ["628", "802", "923", "944"];
/* Valor semanal das 275 cartas da coleção (Cardmarket, Near Mint). */
const HISTORICO = [
  { date: "2026-12-01", value: 552.67 },
  { date: "2026-12-08", value: 557.02 },
  { date: "2026-12-15", value: 543.57 },
  { date: "2026-12-22", value: 530.13 },
  { date: "2026-12-28", value: 544.87 },
];
const GERACOES = [[1,151],[152,251],[252,386],[387,493],[494,649],[650,721],[722,809],[810,905],[906,1025]];

const $ = (s) => document.getElementById(s);
const simples = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const soLetras = (s) => simples(s).replace(/[^a-z0-9]/g, "");
const numeroDex = (d) => "#" + String(d).padStart(4, "0");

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

/* Bolsas: uma por número da Pokédex. */
const pokedex = NOMES.map((nome, i) => ({ chave: String(i + 1), dex: i + 1, nome, cartas: [] }));
for (const c of CARTAS) { c.k = c.cc; pokedex[c.d - 1].cartas.push(c); }
const porChave = new Map(pokedex.map((b) => [b.chave, b]));
const valorOrdem = (c) => (c.p === null ? Infinity : c.p);
const porPreco = (a, z) => valorOrdem(a) - valorOrdem(z) || 0;
const textoBolsa = (b) => simples([b.nome, ...b.cartas.map((c) => c.n)].join(" | "));
for (const b of pokedex) {
  b.cartas.sort(porPreco);
  b.base = b.cartas.slice();
  b.texto = textoBolsa(b);
  b.assinatura = "[]";
}

/* Cartas adicionadas pelo utilizador */
const RARIDADES = ["IR", "SIR", "CHR", "CSR"];
const classeRaridade = (r) => "raridade" + (RARIDADES.includes(r) ? " r-" + r : "") + (r ? "" : " hidden");
const slotValido = (slot) => /^([1-9]\d{0,3}|1:(4|8|12))$/.test(slot) && (slot.includes(":") || Number(slot) <= 1025);

/* Só são aceites endereços http e https. */
function enderecoSeguro(texto) {
  try {
    const u = new URL(texto);
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : "";
  } catch (e) { return ""; }
}

function limparPersonalizada(m) {
  if (!m || typeof m !== "object" || !/^u[1-9]\d*$/.test(m.id) || typeof m.slot !== "string" || !slotValido(m.slot)) return null;
  const texto = (v) => (typeof v === "string" ? v.trim().slice(0, 1000) : "");
  if (!texto(m.nome)) return null;
  return {
    id: m.id, slot: m.slot, nome: texto(m.nome), colecao: texto(m.colecao), codigo: texto(m.codigo), numero: texto(m.numero),
    raridade: texto(m.raridade),
    preco: typeof m.preco === "number" && Number.isFinite(m.preco) && m.preco >= 0 ? m.preco : null,
    img: enderecoSeguro(texto(m.img)), url: enderecoSeguro(texto(m.url)),
  };
}

const paraCarta = (m) => ({
  id: m.id, d: m.slot.includes(":") ? null : Number(m.slot), n: m.nome, r: m.raridade, cc: m.codigo, c: m.colecao,
  k: m.codigo || m.colecao, num: m.numero, p: m.preco, q: 0, img: m.img, url: m.url, meu: true,
});

const escolhaInicial = (b) => b.cartas.find((c) => c.q > 0) || b.cartas[0];
const escolhida = (b) => b.cartas.find((c) => c.id === estado.pick[b.chave]) || escolhaInicial(b);

/* Estado guardado no navegador. Sem acesso ao armazenamento, a página continua a funcionar. */
/* Marca como "Tenho" as bolsas com cartas na coleção, uma vez por cada DATA_POSSE. */
function juntarPosse(dados) {
  if (dados.posse === DATA_POSSE) return dados;
  const soNovas = dados.posse === POSSE_ANTERIOR;
  for (const b of pokedex) {
    if (soNovas && !BOLSAS_NOVAS.includes(b.chave)) continue;
    const minha = b.cartas.find((c) => c.q > 0);
    if (!minha) continue;
    /* Uma alteração feita à mão sobrepõe-se à posse importada. */
    if (dados.mod && dados.mod["o:" + b.chave] > 1) continue;
    dados.owned[b.chave] = true;
    dados.pick[b.chave] = minha.id;
    marcasPosse.add("o:" + b.chave).add("p:" + b.chave);
  }
  dados.posse = DATA_POSSE;
  return dados;
}

const porId = new Map(CARTAS.map((c) => [c.id, c]));

function limparEstado(dados) {
  const objeto = (o) => o && typeof o === "object" && !Array.isArray(o);
  if (!objeto(dados) || !objeto(dados.owned) || !objeto(dados.pick)) return null;
  const limpo = { owned: {}, pick: {}, posse: dados.posse,
    vista: dados.vista === "grelha" ? "grelha" : "binder",
    pagina: Number.isInteger(dados.pagina) && dados.pagina >= 0 ? dados.pagina : 0, extras: {} };
  limpo.historico = (Array.isArray(dados.historico) ? dados.historico : [])
    .filter((h) => h && /^\d{4}-\d{2}-\d{2}$/.test(h.date) && Number.isFinite(h.value) && h.value >= 0)
    .map((h) => ({ date: h.date, value: h.value }));
  for (const k of ["graficoFechado", "painelOculto", "cabecalhoOculto"]) if (typeof dados[k] === "boolean") limpo[k] = dados[k];
  limpo.custom = [];
  const slots = new Map();
  for (const bruta of Array.isArray(dados.custom) ? dados.custom : []) {
    const m = limparPersonalizada(bruta);
    if (!m || slots.has(m.id)) continue;
    slots.set(m.id, m.slot);
    limpo.custom.push(m);
  }
  const maior = Math.max(0, ...limpo.custom.map((m) => Number(m.id.slice(1))));
  limpo.mod = limparMods(dados.mod);
  limpo.seq = Math.max(maior + 1, Number.isInteger(dados.seq) ? dados.seq : 1);
  if (objeto(dados.extras)) {
    for (const [k, v] of Object.entries(dados.extras)) {
      const existe = objeto(v) && (slots.has(v.card) || CARTAS.some((c) => c.id === v.card));
      if (/^1:(4|8|12)$/.test(k) && existe) limpo.extras[k] = { card: v.card, owned: v.owned === true };
    }
  }
  for (const [k, v] of Object.entries(dados.owned)) if (v === true && porChave.has(k)) limpo.owned[k] = true;
  for (const [k, v] of Object.entries(dados.pick)) {
    if (porChave.has(k) && (slots.get(v) === k || porChave.get(k).base.some((c) => c.id === v))) limpo.pick[k] = v;
  }
  return juntarPosse(limpo);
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
const SINCRONIZADOS = ["owned", "pick", "extras", "custom", "mod", "seq", "historico", "posse"];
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

let estado = ler() || juntarPosse({ owned: {}, pick: {}, vista: "binder", pagina: 0, extras: {}, custom: [], seq: 1, historico: [] });
let aberta = null;
/* Bolsa livre aberta na janela: { chave, procurar }. */
let livre = null;

/* Filtros */
function filtros() {
  return {
    texto: simples($("procura").value.trim()),
    colecao: $("fColecao").value,
    numero: $("fNumero").value.trim().toLowerCase(),
    raridade: $("fRaridade").value,
    estado: $("fEstado").value,
    vazias: $("fVazias").checked,
  };
}

const filtraCartas = (f) => Boolean(f.colecao || f.numero || f.raridade);
const corresponde = (c, f) =>
  (!f.colecao || c.k === f.colecao) &&
  (!f.numero || c.num.toLowerCase().startsWith(f.numero)) &&
  (!f.raridade || c.r === f.raridade);

function visivel(b, f) {
  if (f.texto) {
    const n = /^#?(\d+)$/.exec(f.texto);
    if (n ? b.dex !== Number(n[1]) : !b.texto.includes(f.texto)) return false;
  }
  if (f.estado === "tenho" && !estado.owned[b.chave]) return false;
  if (f.estado === "falta" && (estado.owned[b.chave] || !b.cartas.length)) return false;
  if (!b.cartas.length) return f.vazias && !filtraCartas(f);
  return !filtraCartas(f) || b.cartas.some((c) => corresponde(c, f));
}

/* Carta mostrada na bolsa: a escolhida ou, se o filtro a excluir, a mais barata que corresponde. */
function mostrada(b, f) {
  const c = escolhida(b);
  if (!filtraCartas(f) || corresponde(c, f)) return c;
  return b.cartas.find((x) => corresponde(x, f)) || c;
}

/* Imagens */
function imagem(carta) {
  const img = el("img");
  img.loading = "lazy";
  img.decoding = "async";
  img.referrerPolicy = "no-referrer";
  img.alt = carta.n;
  img.onerror = () => img.replaceWith(el("div", "semImagem", carta.n));
  if (!carta.img) return el("div", "semImagem", carta.n);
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
  const numero = card.num.split("/")[0].replace(/^0+(?=.)/, "");
  return "https://www.cardmarket.com/en/Pokemon/Products/Search?searchString=" +
    encodeURIComponent([card.n, card.cc, numero].filter(Boolean).join(" "));
}

function ligacaoExterna(classe, texto, url) {
  const a = el("a", classe, texto);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

/* Construção das bolsas. O elemento é sempre o mesmo, o conteúdo muda se as cartas mudarem. */
function criarBolsa(b) {
  b.ui = { raiz: el("article", "bolsa") };
  encherBolsa(b);
  return b.ui.raiz;
}

function encherBolsa(b) {
  const raiz = b.ui.raiz;
  const titulo = el("div", "titulo");
  titulo.append(el("span", "", numeroDex(b.dex)));
  titulo.append(b.nome);
  titulo.title = numeroDex(b.dex) + " " + b.nome;
  raiz.dataset.chave = b.chave;
  raiz.classList.remove("tenho", "falta");
  raiz.classList.toggle("vazia", !b.cartas.length);

  const arte = el("button", "arte");
  arte.type = "button";
  arte.dataset.acao = "abrir";
  if (!b.cartas.length) {
    arte.append(el("strong", "", numeroDex(b.dex)), el("div", "", b.nome), el("div", "", "Sem carta"));
    arte.title = "Adicionar uma carta";
    raiz.replaceChildren(arte);
    b.ui = { raiz };
    return;
  }

  const nomeCarta = el("div", "sub");
  const codigo = el("div", "sub");
  const linha = el("div", "info");
  const raridade = el("span");
  const preco = el("span", "preco");
  linha.append(raridade, preco);
  const etiquetas = el("div", "info");
  if (b.cartas.length > 1) {
    const quantas = el("span", "etiqueta", b.cartas.length + " opções");
    quantas.dataset.curto = b.cartas.length;
    etiquetas.append(quantas);
  }
  const doFiltro = el("span", "etiqueta filtro", "Opção do filtro");
  doFiltro.dataset.curto = "Filtro";
  const mercado = ligacaoExterna("cm", "Cardmarket", "");
  etiquetas.append(doFiltro, mercado);
  const botao = el("button", "estado");
  botao.type = "button";
  botao.dataset.acao = "estado";
  raiz.replaceChildren(arte, titulo, nomeCarta, codigo, linha, etiquetas, botao);
  b.ui = { raiz, arte, nomeCarta, codigo, raridade, preco, doFiltro, mercado, botao, id: null };
}

function atualizarBolsa(b, f) {
  if (!b.cartas.length) return;
  const u = b.ui, c = mostrada(b, f), tenho = Boolean(estado.owned[b.chave]);
  if (u.id !== c.id) {
    u.id = c.id;
    u.arte.replaceChildren(imagem(c));
    u.arte.setAttribute("aria-label", "Ver opções de " + b.nome);
    u.nomeCarta.textContent = c.n;
    u.nomeCarta.classList.toggle("hidden", soLetras(c.n) === soLetras(b.nome));
    u.codigo.textContent = [c.cc, c.num].filter(Boolean).join(" · ");
    u.raridade.textContent = c.r;
    u.raridade.className = classeRaridade(c.r);
    u.preco.textContent = euros(c.p);
    u.mercado.href = cardmarketUrl(c);
  }
  u.doFiltro.classList.toggle("hidden", c === escolhida(b));
  u.raiz.classList.toggle("tenho", tenho);
  u.raiz.classList.toggle("falta", !tenho);
  pintarBotao(u.botao, tenho, b.nome);
}

/* Bolsas que passam os filtros, pela ordem da Pokédex. */
let filtradas = pokedex;
let filtrosAtivos = false;
let ordemAlterada = false;
const emBinder = () => estado.vista === "binder";

/* Sem filtros, a página 1 tem 13 posições da sequência e 3 bolsas livres (4, 8 e 12).
   As páginas seguintes têm 16 posições seguidas. */
const POSICOES_PRIMEIRA = [1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15, 16];
const LIVRES = [4, 8, 12];
let sequencia = [];
let dupla = false;
let vistaAnterior = null;

const lista = () => (filtrosAtivos ? filtradas : sequencia);
const naPrimeira = () => (filtrosAtivos ? 16 : POSICOES_PRIMEIRA.length);
const inicio = (pagina) => (pagina === 1 ? 0 : naPrimeira() + (pagina - 2) * 16);
const totalPaginas = () => 1 + Math.max(0, Math.ceil((lista().length - naPrimeira()) / 16));
const paginaDe = (b) => {
  const i = lista().indexOf(b);
  return i < naPrimeira() ? 1 : Math.floor((i - naPrimeira()) / 16) + 2;
};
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

/* Junta as cartas do utilizador às bolsas e atualiza o que mudou. */
let idsPersonalizados = [];
function aplicarPersonalizadas() {
  for (const id of idsPersonalizados) porId.delete(id);
  idsPersonalizados = estado.custom.map((m) => m.id);
  for (const m of estado.custom) porId.set(m.id, paraCarta(m));
  for (const b of pokedex) {
    const minhas = estado.custom.filter((m) => m.slot === b.chave);
    const assinatura = JSON.stringify(minhas);
    if (assinatura === b.assinatura) continue;
    b.assinatura = assinatura;
    b.cartas = b.base.concat(minhas.map((m) => porId.get(m.id))).sort(porPreco);
    b.texto = textoBolsa(b);
    encherBolsa(b);
  }
  for (const e of livres) e.dataset.carta = "";
  preencherFiltros();
}

const todasCartas = () => CARTAS.concat(idsPersonalizados.map((id) => porId.get(id)));

function preencherFiltros() {
  const escolher = (select, opcoes) => {
    const antes = select.value;
    select.length = 1;
    for (const [valor, texto] of opcoes) select.add(new Option(texto, valor));
    select.value = opcoes.some(([valor]) => valor === antes) ? antes : "";
  };
  const colecoes = new Map();
  const raridades = new Set(RARIDADES);
  for (const c of todasCartas()) {
    if (c.k && !colecoes.has(c.k)) colecoes.set(c.k, c.cc && c.c ? c.c + " (" + c.cc + ")" : c.c || c.cc);
    if (c.r) raridades.add(c.r);
  }
  escolher($("fColecao"), [...colecoes].sort((a, b) => a[1].localeCompare(b[1], "pt")));
  escolher($("fRaridade"), [...raridades].map((r) => [r, r]));
}

function pintarEstadoDialogo(tenho, nome) {
  pintarBotao($("dEstado"), tenho, nome);
  pintarBotao($("dEtiqueta"), tenho, nome);
}
/* Para visitantes os botões "Tenho" e "Falta" passam a simples etiquetas. */
function ajustarEtiquetas() {
  const tipo = podeEditar() ? "BUTTON" : "SPAN";
  for (const b of pokedex) {
    if (!b.cartas.length) { b.ui.raiz.querySelector(".arte").title = podeEditar() ? "Adicionar uma carta" : ""; continue; }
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
  filtrosAtivos = Boolean(f.texto || f.colecao || f.numero || f.raridade || f.estado || !f.vazias);
  indicarFiltros([f.texto, f.colecao, f.numero, f.raridade, f.estado, !f.vazias].filter(Boolean).length);
  $("abrirFiltros").textContent = filtrosAtivos ? "Filtros (ativos)" : "Filtros";
  /* Com filtros ativos a capa dá lugar à primeira página. */
  if (filtrosAtivos && estado.pagina === 0) estado.pagina = 1;
  filtradas = pokedex.filter((b) => visivel(b, f));
  for (const b of pokedex) atualizarBolsa(b, f);
  $("semResultados").classList.toggle("hidden", filtradas.length > 0);
  resumo();
  paginar();
}

/* Os 16 elementos de uma página do binder. */
function montarFolha(pagina, primeiraBranca) {
  const folha = [];
  const itens = lista().slice(inicio(pagina), inicio(pagina + 1));
  if (pagina === 1 && !filtrosAtivos) {
    LIVRES.forEach((pos, i) => { pintarLivre(i, "1:" + pos); folha[pos - 1] = livres[i]; });
    itens.forEach((x, i) => { folha[POSICOES_PRIMEIRA[i] - 1] = x.ui.raiz; });
  } else {
    itens.forEach((x, i) => { folha[i] = x.ui.raiz; });
  }
  let b = primeiraBranca;
  for (let i = 0; i < 16; i++) if (!folha[i]) folha[i] = brancas[b++];
  return folha;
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
  const { esq, dir } = binder ? paginasDaVista(v) : { esq: null, dir: null };
  const folhaEsq = !binder ? filtradas.map((b) => b.ui.raiz) : esq ? montarFolha(esq, 0) : [];
  const folhaDir = dir ? montarFolha(dir, 16) : [];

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
    esquerda.append(...pokedex.map((b) => b.ui.raiz));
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

  const numeros = [...folhaEsq, ...folhaDir].filter((e) => e.dataset.dex).map((e) => Number(e.dataset.dex));
  const intervalo = !numeros.length ? ""
    : numeros.length === 1 ? " (" + numeros[0] + ")" : " (" + numeros[0] + " a " + numeros[numeros.length - 1] + ")";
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
  const atual = numeros.length ? GERACOES.findIndex(([, ate]) => numeros[numeros.length - 1] <= ate) : -1;
  [...$("geracoesLivro").children].forEach((e, i) => {
    e.disabled = !alvoGeracao(i);
    if (i === atual) e.setAttribute("aria-current", "true"); else e.removeAttribute("aria-current");
  });
  $("paginaIr").max = total;
  if (vistaAnterior !== null && vistaAnterior !== v) animar(v - vistaAnterior);
  vistaAnterior = v;
}

/* Passa à vista seguinte ou anterior. */
function virar(sentido) {
  const nova = Math.min(ultimaVista(), Math.max(primeiraVista(), vistaAtualDoEstado() + sentido));
  if (nova !== vistaAtualDoEstado()) irPagina(paginaDaVista(nova));
}

/* Bolsas livres: três elementos reutilizados em todas as páginas. */
function pintarLivre(i, chave) {
  const raiz = livres[i], extra = estado.extras[chave], c = extra && porId.get(extra.card);
  raiz.dataset.chave = chave;
  raiz.className = "bolsa livre " + (c ? (extra.owned ? "tenho" : "falta") : "");
  if (!c) {
    const arte = el("div", "arte porEncher", "Bolsa livre");
    raiz.replaceChildren(arte);
    if (podeEditar()) {
      const botao = el("button", "estado", "Escolher carta");
      botao.type = "button";
      botao.dataset.acao = "livre-abrir";
      raiz.append(botao);
    }
    raiz.dataset.carta = "";
    return;
  }
  if (raiz.dataset.carta !== c.id) {
    const arte = el("button", "arte");
    arte.type = "button";
    arte.dataset.acao = "livre-abrir";
    arte.setAttribute("aria-label", "Ver a carta " + c.n);
    arte.append(imagem(c));
    const linha = el("div", "info");
    linha.append(el("span", classeRaridade(c.r), c.r), el("span", "preco", euros(c.p)));
    const botao = el(podeEditar() ? "button" : "span", "estado");
    if (podeEditar()) { botao.type = "button"; botao.dataset.acao = "livre-estado"; }
    const titulo = el("div", "titulo", c.n);
    titulo.title = c.n;
    raiz.replaceChildren(arte, titulo, el("div", "sub", c.c), el("div", "sub", [c.cc, c.num].filter(Boolean).join(" · ")), linha, botao);
    raiz.dataset.carta = c.id;
  }
  pintarBotao(raiz.querySelector(".estado"), extra.owned, c.n);
}

function separador(geracao) {
  const raiz = el("article", "bolsa sep hidden");
  const arte = el("div", "arte");
  arte.append(el("div", "medalha", String(geracao)), el("strong", "", "Fim da Geração " + geracao));
  raiz.append(arte);
  return { ui: { raiz } };
}

/* Primeira bolsa visível de uma geração (0 a 8). */
const alvoGeracao = (i) => filtradas.find((b) => b.dex >= GERACOES[i][0] && b.dex <= GERACOES[i][1]);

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
  const extra = telemovel ? 10 + 9 : lateral ? 14 + 12 : 22 + 15;
  /* Setas e separadores de geração ao lado das folhas. */
  const lados = telemovel ? 18 : lateral ? 2 * 16 + 24 : 2 * 40 + 36;
  const largura = document.querySelector("main").clientWidth - (telemovel ? 8 : 16) - lados;
  const maxColuna = Math.floor((largura - lombada - folhas * extra) / (4 * folhas));
  let coluna = maxColuna, alt;
  if (telemovel) {
    /* Sem cabeçalho, a folha e a barra de baixo têm de caber no ecrã. */
    if (estado.cabecalhoOculto) {
      const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) + parseFloat(getComputedStyle(document.body).paddingBottom);
      const cabe = Math.floor((window.innerHeight - folga - ($("barraPaginas").offsetHeight || 68) - 33) / 4);
      coluna = Math.min(coluna, Math.floor((cabe - 62) * 63 / 88) + 6);
    }
    alt = Math.ceil((coluna - 6) * 88 / 63) + 62;
  } else {
    const rodape = 0;
    const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) - 8;
    const altura = window.innerHeight - alturaCabecalho() - rodape - 18 - 38 - folga;
    const linha = Math.max(150, Math.floor((altura - (lateral ? 38 : 47)) / 4));
    coluna = Math.min(maxColuna, Math.floor((linha - 8) * 63 / 88) + 8);
    alt = Math.floor((coluna - 8) * 88 / 63) + 8;
  }
  $("livro").style.setProperty("--col", coluna + "px");
  $("livro").style.setProperty("--alt", alt + "px");
  /* A capa e a contracapa têm o tamanho de uma folha. */
  const larguraFolha = 4 * coluna + (telemovel ? 19 : lateral ? 26 : 37);
  let alturaFolha = 4 * alt + (telemovel ? 33 : lateral ? 38 : 47);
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
  if (semana < semanaIso(HISTORICO[HISTORICO.length - 1].date)) return;
  const ponto = estado.historico.find((h) => semanaIso(h.date) === semana);
  if (ponto && ponto.value === valor) return;
  if (ponto) ponto.value = valor; else estado.historico.push({ date: hoje, value: valor });
  gravar();
}

/* Pontos do gráfico: os incluídos na página e depois um por semana. */
function serie() {
  const pontos = HISTORICO.map((h) => ({ date: h.date, value: h.value }));
  const ultima = semanaIso(pontos[pontos.length - 1].date);
  for (const h of [...estado.historico].sort((a, z) => a.date.localeCompare(z.date))) {
    const semana = semanaIso(h.date);
    if (semana === ultima) pontos[HISTORICO.length - 1].value = h.value;
    else if (semana > ultima) pontos.push(h);
  }
  return pontos;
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

/* Capa: as cartas atiradas para cima da mesa. As posições dependem só do número, por isso não mudam. */
function sorteio(semente) {
  let a = semente >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const monte = new Map();
function cartaDoMonte(b) {
  const acaso = sorteio(b.dex * 2654435761);
  const raiz = el("div", "monte");
  /* Sequência regular com um desvio ao acaso: cobre a capa toda sem parecer uma grelha. */
  const x = (b.dex * 0.7548776662 + (acaso() - 0.5) * 0.09 + 1) % 1, y = (b.dex * 0.5698402909 + (acaso() - 0.5) * 0.09 + 1) % 1;
  raiz.style.left = (x * 100).toFixed(2) + "%";
  raiz.style.top = (y * 100).toFixed(2) + "%";
  raiz.style.setProperty("--r", (acaso() * 70 - 35).toFixed(1) + "deg");
  raiz.style.setProperty("--f", (0.86 + acaso() * 0.28).toFixed(2));
  raiz.dataset.dex = b.dex;
  return { raiz, altura: Math.floor(acaso() * 900), img: null, endereco: null, tenho: null };
}
/* Cria cada carta uma vez e depois só altera as que mudaram. */
function atualizarPilha() {
  for (const b of pokedex) {
    let m = monte.get(b.chave);
    if (!b.cartas.length) {
      if (m) { m.raiz.remove(); monte.delete(b.chave); }
      continue;
    }
    if (!m) { m = cartaDoMonte(b); monte.set(b.chave, m); $("pilha").append(m.raiz); }
    const endereco = escolhida(b).img, tenho = Boolean(estado.owned[b.chave]);
    if (m.endereco !== endereco) {
      m.endereco = endereco;
      const img = el("img");
      img.loading = "lazy";
      img.decoding = "async";
      img.referrerPolicy = "no-referrer";
      img.alt = "";
      img.onerror = () => img.classList.add("hidden");
      if (endereco) img.src = endereco; else img.classList.add("hidden");
      m.raiz.replaceChildren(img);
    }
    if (m.tenho !== tenho) {
      m.tenho = tenho;
      m.raiz.classList.toggle("tenho", tenho);
      m.raiz.classList.toggle("falta", !tenho);
      /* As que tenho ficam por cima. */
      m.raiz.style.zIndex = (tenho ? 1000 : 1) + m.altura;
    }
  }
}

/* Vista "Por coleção": uma linha por coleção das cartas escolhidas, incluindo as bolsas livres. */
const colOrdem = { chave: "faltam", sentido: -1 };
const colVista = { vista: null, fixa: null, soFaltam: false };
const porDedo = () => window.matchMedia("(hover: none)").matches || window.innerWidth < 760;
function dadosColecoes() {
  const mapa = new Map();
  const juntar = (c, chave, nome, tenho) => {
    const k = c.k || "";
    let col = mapa.get(k);
    if (!col) mapa.set(k, col = { k, nome: c.c || c.cc || "Sem coleção", codigo: c.cc || "", cartas: [], tenho: 0, faltam: 0, custo: 0 });
    col.cartas.push({ c, chave, nome, tenho });
    if (tenho) col.tenho++; else { col.faltam++; col.custo += c.p || 0; }
  };
  for (const b of pokedex) if (b.cartas.length) juntar(escolhida(b), b.chave, b.nome, Boolean(estado.owned[b.chave]));
  for (const [chave, x] of Object.entries(estado.extras)) {
    const c = porId.get(x.card);
    if (c) juntar(c, chave, c.n, Boolean(x.owned));
  }
  return [...mapa.values()];
}
const colAberta = () => vooAberto() && itemAberto === $("abrirColecoes");

function cartasDaColecao(col) {
  const caixa = document.createDocumentFragment();
  const topo = el("div", "vistaTopo");
  topo.append(el("h3", "", col.nome + (col.codigo ? " (" + col.codigo + ")" : "")));
  const rotulo = el("label"), so = el("input");
  so.type = "checkbox";
  so.id = "colSoFaltam";
  so.checked = colVista.soFaltam;
  so.onchange = () => { colVista.soFaltam = so.checked; desenharColecoes(); const novo = $("colSoFaltam"); if (novo) novo.focus(); };
  rotulo.append(so, " Só as que faltam");
  const filtrar = el("button", "", "Filtrar binder por esta coleção");
  filtrar.type = "button";
  filtrar.id = "colFiltrar";
  filtrar.onclick = () => {
    fecharMenu();
    $("fColecao").value = col.k;
    estado.pagina = 1;
    aplicar();
    gravar();
  };
  topo.append(rotulo, filtrar);
  if (colVista.fixa === col.k && !porDedo()) {
    const fechar = el("button", "", "Fechar lista");
    fechar.type = "button";
    fechar.id = "colSoltar";
    fechar.onclick = () => { colVista.fixa = colVista.vista = null; desenharColecoes(); };
    topo.append(fechar);
  }
  const grelha = el("div", "vistaCartas");
  const ordem = col.cartas.filter((x) => !colVista.soFaltam || !x.tenho)
    .sort((a, z) => a.tenho - z.tenho || String(a.c.num).localeCompare(String(z.c.num), "pt", { numeric: true }));
  for (const x of ordem) {
    const botao = el("button", "vistaCarta");
    botao.type = "button";
    botao.dataset.alvo = x.chave;
    const foto = el("span", "foto");
    if (x.c.img) {
      const img = el("img");
      img.loading = "lazy";
      img.decoding = "async";
      img.referrerPolicy = "no-referrer";
      img.alt = "";
      img.onerror = () => img.classList.add("hidden");
      img.src = x.c.img;
      foto.append(img);
    }
    botao.append(foto, el("span", "nome", x.nome), el("span", "dados", (x.c.num || "Sem número") + " · " + (x.c.p === null || x.c.p === undefined ? "Sem preço" : euros(x.c.p))),
      el("span", "marca " + (x.tenho ? "sim" : "nao"), x.tenho ? "✓ Tenho" : "Falta"));
    botao.onclick = () => abrirNaBolsa(x.chave);
    grelha.append(botao);
  }
  caixa.append(topo, grelha);
  if (!ordem.length) caixa.append(el("p", "", "Não falta nenhuma carta desta coleção."));
  return caixa;
}

function abrirNaBolsa(chave) {
  fecharMenu();
  const livreI = chave.includes(":") ? LIVRES.indexOf(Number(chave.split(":")[1])) : -1;
  const b = porChave.get(chave);
  if (livreI >= 0 ? filtrosAtivos : !lista().includes(b)) $("limpar").onclick();
  const alvo = livreI >= 0 ? livres[livreI] : b.ui.raiz;
  if (emBinder()) irPagina(livreI >= 0 ? 1 : paginaDe(b)); else alvo.scrollIntoView({ block: "center" });
  alvo.classList.remove("destaque");
  void alvo.offsetWidth;
  alvo.classList.add("destaque");
  setTimeout(() => alvo.classList.remove("destaque"), 2600);
}

/* Mostra as cartas ao lado da tabela ou, ao toque, por baixo da linha. */
function mostrarColecao(dados) {
  const col = dados.find((x) => x.k === colVista.vista);
  for (const tr of $("colTabela").querySelectorAll("tr.linhaCol")) {
    tr.classList.toggle("vista", Boolean(col) && tr.dataset.col === col.k);
    tr.classList.toggle("fixa", tr.dataset.col === colVista.fixa);
    tr.setAttribute("aria-expanded", String(Boolean(col) && tr.dataset.col === col.k));
  }
  for (const tr of $("colTabela").querySelectorAll("tr.abaixo")) tr.remove();
  $("colVista").replaceChildren();
  if (!col) {
    $("colVista").append(el("p", "ajudaTexto", "Passe o rato por uma coleção para ver as cartas. Um clique fixa a lista."));
    return;
  }
  if (porDedo()) {
    const linha = [...$("colTabela").querySelectorAll("tr.linhaCol")].find((tr) => tr.dataset.col === col.k);
    const tr = el("tr", "abaixo"), td = el("td");
    td.colSpan = 5;
    td.append(cartasDaColecao(col));
    tr.append(td);
    linha.after(tr);
  } else $("colVista").append(cartasDaColecao(col));
}

function desenharColecoes() {
  const dados = dadosColecoes();
  const rolagem = $("colTabela").scrollTop;
  const colunas = [["nome", "Coleção"], ["cartas", "Cartas"], ["tenho", "Tenho"], ["faltam", "Faltam"], ["custo", "Custo em falta"]];
  const valor = (x, k) => (k === "cartas" ? x.cartas.length : x[k]);
  const ordem = dados.slice().sort((a, z) => (colOrdem.chave === "nome" ? a.nome.localeCompare(z.nome, "pt") : valor(a, colOrdem.chave) - valor(z, colOrdem.chave)) * colOrdem.sentido
    || z.cartas.length - a.cartas.length || a.nome.localeCompare(z.nome, "pt"));
  const tabela = el("table", "tabCol"), cabeca = el("thead"), corpo = el("tbody"), pe = el("tfoot"), trc = el("tr");
  for (const [k, texto] of colunas) {
    const th = el("th"), botao = el("button", "", texto);
    botao.type = "button";
    botao.dataset.ordem = k;
    if (colOrdem.chave === k) th.setAttribute("aria-sort", colOrdem.sentido > 0 ? "ascending" : "descending");
    botao.onclick = () => {
      colOrdem.sentido = colOrdem.chave === k ? -colOrdem.sentido : k === "nome" ? 1 : -1;
      colOrdem.chave = k;
      desenharColecoes();
      $("colTabela").querySelector('[data-ordem="' + k + '"]').focus();
    };
    th.append(botao);
    trc.append(th);
  }
  cabeca.append(trc);
  for (const col of ordem) {
    const tr = el("tr", "linhaCol"), nome = el("td", "", col.nome);
    tr.dataset.col = col.k;
    tr.tabIndex = 0;
    if (col.codigo) nome.append(el("small", "", col.codigo));
    tr.append(nome, el("td", "", col.cartas.length), el("td", "", col.tenho), el("td", "", col.faltam), el("td", "", euros(col.custo)));
    const ver = () => {
      if (porDedo() || colVista.fixa !== null || colVista.vista === col.k) return;
      colVista.vista = col.k;
      mostrarColecao(dados);
    };
    const fixar = () => {
      if (porDedo()) colVista.vista = colVista.fixa = colVista.vista === col.k ? null : col.k;
      else colVista.vista = colVista.fixa = col.k;
      mostrarColecao(dados);
    };
    tr.onmouseenter = ver;
    tr.onfocus = ver;
    tr.onclick = fixar;
    tr.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); fixar(); } };
    corpo.append(tr);
  }
  const soma = (f) => dados.reduce((n, x) => n + f(x), 0), tt = el("tr");
  tt.append(el("td", "", "Total (" + dados.length + " coleções)"), el("td", "", soma((x) => x.cartas.length)), el("td", "", soma((x) => x.tenho)),
    el("td", "", soma((x) => x.faltam)), el("td", "", euros(soma((x) => x.custo))));
  pe.append(tt);
  tabela.append(cabeca, corpo, pe);
  $("colTabela").replaceChildren(tabela);
  $("colTabela").scrollTop = rolagem;
  mostrarColecao(dados);
}

function resumo() {
  atualizarPilha();
  $("rColecoes").textContent = dadosColecoes().filter((x) => x.faltam).length;
  if (colAberta()) desenharColecoes();
  let tenho = 0, comCarta = 0, valor = 0, custo = 0;
  for (const b of pokedex) {
    if (!b.cartas.length) continue;
    comCarta++;
    if (estado.owned[b.chave]) { tenho++; valor += escolhida(b).p || 0; } else custo += escolhida(b).p || 0;
  }
  const extras = Object.values(estado.extras);
  for (const x of extras) {
    if (x.owned) valor += porId.get(x.card).p || 0; else custo += porId.get(x.card).p || 0;
  }
  $("rLivres").textContent = extras.length;
  $("chipLivres").classList.toggle("hidden", !extras.length);
  $("rTenho").textContent = tenho;
  $("rDisponivel").textContent = comCarta;
  $("rFaltam").textContent = comCarta - tenho;
  $("rSemCarta").textContent = pokedex.length - comCarta;
  $("rValor").textContent = euros(valor);
  $("rCusto").textContent = euros(custo);
  $("barra").setAttribute("aria-valuemax", comCarta);
  $("barra").setAttribute("aria-valuenow", tenho);
  $("barra").firstElementChild.style.width = (tenho / comCarta * 100) + "%";
  $("kTenho").textContent = tenho + " de " + comCarta + " com carta";
  $("kFaltam").textContent = comCarta - tenho;
  $("kSemCarta").textContent = pokedex.length - comCarta;
  $("kValor").textContent = euros(valor);
  $("kCusto").textContent = euros(custo);
  TODOS.meu({ tenho, total: pokedex.length, valor: Math.round(valor * 100) / 100 });
  registarValor(Math.round(valor * 100) / 100);
  desenharGrafico();
}

function alternar(b) {
  if (!podeEditar()) return;
  if (estado.owned[b.chave]) delete estado.owned[b.chave]; else estado.owned[b.chave] = true;
  gravar();
  aplicar();
  if (aberta === b) desenharDialogo();
}

/* Janela com as opções */
const resumoCarta = (c) => [c.c, c.cc, c.num].filter(Boolean).join(" · ");
/* Formulário aberto: { id } para editar, { id: null } para carta nova. */
let formulario = null;

function controlosDialogo(modo) {
  $("dColar").classList.toggle("hidden", !(modo === "procurar" && livre));
  formulario = modo === "formulario" ? formulario : null;
  $("dEtiqueta").classList.toggle("hidden", modo !== "pokemon" && modo !== "livre");
  $("dEstado").classList.toggle("hidden", modo !== "pokemon" && modo !== "livre");
  $("dTrocar").classList.toggle("hidden", modo !== "livre");
  $("dRetirar").classList.toggle("hidden", modo !== "livre");
  $("dAdicionar").classList.toggle("hidden", modo === "formulario");
  $("dFechar").classList.toggle("hidden", false);
  $("dProcura").classList.toggle("hidden", modo !== "procurar");
  $("dNota").classList.toggle("hidden", modo !== "procurar");
  $("dResumo").classList.toggle("hidden", modo === "procurar" || modo === "formulario");
  $("dForm").classList.toggle("hidden", modo !== "formulario");
  $("dOpcoes").classList.toggle("hidden", modo === "formulario");
}

const redesenhar = () => (livre ? desenharLivre() : desenharDialogo());

function nomeLigacao(url) {
  const host = new URL(url).hostname;
  const em = (dominio) => host === dominio || host.endsWith("." + dominio);
  return em("cardmarket.com") ? "Ver no Cardmarket" : em("collectholo.com") ? "Ver no CollectHolo" : "Abrir ligação";
}

/* Ler uma ligação do Cardmarket ou do CollectHolo: aqui só se usa o próprio endereço e as
   cartas já incluídas. Para as outras, completarCarta procura imagem e preço. */
const semZeros = (n) => n.replace(/^0+(?=.)/, "");
const numeroCurto = (c) => semZeros(c.num.split("/")[0]);
const palavra = (w) => {
  const m = w.toLowerCase();
  if (m === "ex") return "ex";
  if (["v", "vmax", "vstar", "gx"].includes(m)) return m.toUpperCase();
  return w.charAt(0).toUpperCase() + w.slice(1);
};
const deSlug = (partes) => partes.filter(Boolean).map(palavra).join(" ");
const caminho = (url) => new URL(url).pathname.replace(/\/+$/, "");
const colecaoPorCodigo = new Map(CARTAS.map((c) => [c.cc.toLowerCase(), c]));
const colecaoPorSlug = new Map(CARTAS.map((c) => [caminho(c.url).split("/")[2], c]));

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
    const carta = fim && CARTAS.find((c) => c.cc.toLowerCase() === codigo.toLowerCase() && numeroCurto(c) === semZeros(numero));
    const conhecida = fim && colecaoPorCodigo.get(codigo.toLowerCase());
    return {
      url, carta: carta || null, nome: deSlug(pedacos), numero,
      codigo: conhecida ? conhecida.cc : codigo, colecao: conhecida ? conhecida.c : deSlug(partes[i + 1].split("-")),
      procura: { lingua: "", slug: partes[i + 1], nome: pedacos.join("-"), codigo, numero },
    };
  }

  if (em("collectholo.com")) {
    const japonesa = partes[0] === "jp";
    const resto = japonesa ? partes.slice(1) : partes;
    if (resto.length !== 2) return desconhecida;
    const [slug, ultimo] = resto;
    const fim = /^(\d+)-(.+)$/.exec(ultimo);
    if (!fim) return desconhecida;
    const [, numero] = fim;
    /* As cartas incluídas são japonesas: uma ligação inglesa só coincide pelo endereço exato. */
    const carta = CARTAS.find((c) => caminho(c.url) === u.pathname.replace(/\/+$/, "")) ||
      (japonesa && CARTAS.find((c) => caminho(c.url).split("/")[2] === slug && numeroCurto(c) === semZeros(numero)));
    const conhecida = japonesa && colecaoPorSlug.get(slug);
    return {
      url, carta: carta || null, nome: deSlug(fim[2].split("-")), numero,
      codigo: conhecida ? conhecida.cc : "", colecao: conhecida ? conhecida.c : deSlug(slug.split("-")),
      procura: { lingua: japonesa ? "jp" : "en", slug, nome: fim[2], codigo: "", numero },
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

const CAMPOS = ["cNome", "cColecao", "cCodigo", "cNumero", "cRaridade", "cPreco", "cImg", "cUrl"];
const valoresFormulario = () => JSON.stringify(CAMPOS.map((campo) => $(campo).value.trim()));
const precoTexto = (p) => (p === null ? "" : p.toFixed(2).replace(".", ","));

function preencher(valores) {
  for (const [campo, valor] of Object.entries(valores)) $(campo).value = valor;
}

function aplicarLigacao(info) {
  cancelarProcura();
  $("cIr").classList.add("hidden");
  if (info.erro) { $("cAviso").textContent = info.erro; return; }
  const c = info.carta;
  formulario.reconhecida = null;
  formulario.palpite = "";
  if (c) {
    preencher({ cNome: c.n, cColecao: c.c, cCodigo: c.cc, cNumero: c.num, cRaridade: c.r, cPreco: precoTexto(c.p), cImg: c.img, cUrl: info.url });
    formulario.reconhecida = c.id;
    formulario.instantaneo = valoresFormulario();
    let aviso = "Carta reconhecida: dados preenchidos automaticamente.";
    if (aberta && c.d !== aberta.dex) {
      const onde = numeroDex(c.d);
      aviso += " Esta carta pertence a " + onde + " " + NOMES[c.d - 1] + ".";
      $("cIr").textContent = "Ir para a bolsa " + onde;
      $("cIr").classList.remove("hidden");
    } else if (!formulario.id) {
      aviso += livre ? " Guardar coloca a carta na bolsa livre." : " Já é uma opção desta bolsa: Guardar escolhe essa carta.";
    }
    $("cAviso").textContent = aviso;
  } else {
    formulario.palpite = palpiteImagem(info.codigo, info.numero);
    preencher({
      cNome: info.nome || (aberta ? aberta.nome : ""), cColecao: info.colecao, cCodigo: info.codigo, cNumero: info.numero,
      cRaridade: "", cPreco: "", cImg: formulario.palpite, cUrl: info.url,
    });
  }
  for (const e of ["eNome", "ePreco", "eImg", "eUrl"]) $(e).textContent = "";
  $("cDetalhes").open = !$("cNome").value;
  previa();
  if (!c) completarCarta(info.procura);
}

/* Abre a bolsa do Pokémon a que a carta reconhecida pertence. */
function irParaBolsa() {
  const c = porId.get(formulario.reconhecida), b = pokedex[c.d - 1];
  $("limpar").onclick();
  if (emBinder()) irPagina(paginaDe(b)); else b.ui.raiz.scrollIntoView({ block: "center" });
  livre = null;
  formulario = null;
  aberta = b;
  desenharDialogo();
  const opcao = $("dOpcoes").children[b.cartas.findIndex((x) => x.id === c.id)];
  opcao.classList.add("corresponde");
  (opcao.querySelector(":scope > button:not(:disabled)") || $("dFechar")).focus();
}

function colocarNaLivre(c) {
  if (!podeEditar()) return;
  estado.extras[livre.chave] = { card: c.id, owned: c.q > 0 };
  livre.procurar = false;
}

/* Campo de colar no topo de "Escolher carta" (bolsas livres). */
function colarNaProcura() {
  if (!podeEditar()) return;
  const info = lerLigacao($("dLigacao").value);
  if (info.erro) { $("dColarAviso").textContent = info.erro; return; }
  $("dColarAviso").textContent = "";
  if (info.carta) {
    colocarNaLivre(info.carta);
    gravar();
    aplicar();
    redesenhar();
    $("dResumo").textContent = "Carta reconhecida: dados preenchidos automaticamente. " + resumoCarta(info.carta);
    $("dFechar").focus();
    return;
  }
  abrirFormulario(null);
  $("cLigacao").value = info.url;
  aplicarLigacao(info);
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
  const m = estado.custom.find((x) => x.id === id);
  estado.custom = estado.custom.filter((x) => x !== m);
  if (estado.pick[m.slot] === id) delete estado.pick[m.slot];
  for (const [k, v] of Object.entries(estado.extras)) if (v.card === id) delete estado.extras[k];
  aplicarPersonalizadas();
  if (!m.slot.includes(":") && !porChave.get(m.slot).cartas.length) {
    delete estado.owned[m.slot];
    delete estado.pick[m.slot];
  }
  gravar();
  aplicar();
  redesenhar();
  $("dFechar").focus();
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

function abrirFormulario(id) {
  if (!podeEditar()) return;
  cancelarProcura();
  const m = id && estado.custom.find((x) => x.id === id);
  formulario = { id: id || null, reconhecida: null, instantaneo: "", palpite: "" };
  controlosDialogo("formulario");
  $("dTitulo").textContent = m ? "Editar carta" : "Adicionar carta" + (aberta ? ": " + numeroDex(aberta.dex) + " " + aberta.nome : "");
  const valores = {
    cNome: m ? m.nome : aberta ? aberta.nome : "",
    cColecao: m ? m.colecao : "", cCodigo: m ? m.codigo : "", cNumero: m ? m.numero : "", cRaridade: m ? m.raridade : "",
    cPreco: m ? precoTexto(m.preco) : "",
    cImg: m ? m.img : "", cUrl: m ? m.url : "",
  };
  for (const [campo, valor] of Object.entries(valores)) $(campo).value = valor;
  for (const e of ["eNome", "ePreco", "eImg", "eUrl"]) $(e).textContent = "";
  $("cLigacao").value = "";
  $("cAviso").textContent = "";
  $("cIr").classList.add("hidden");
  $("cDetalhes").open = true;
  previa();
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

  /* Uma carta reconhecida e não alterada usa a que já existe, sem criar um duplicado. */
  const igual = !formulario.id && formulario.reconhecida && valoresFormulario() === formulario.instantaneo
    ? porId.get(formulario.reconhecida) : null;
  if (igual && (livre || igual.d === aberta.dex)) {
    if (livre) colocarNaLivre(igual); else estado.pick[aberta.chave] = igual.id;
    formulario = null;
    gravar();
    aplicar();
    redesenhar();
    $("dFechar").focus();
    return;
  }

  const antiga = formulario.id && estado.custom.find((x) => x.id === formulario.id);
  const slot = antiga ? antiga.slot : livre ? livre.chave : aberta.chave;
  const m = limparPersonalizada({
    id: antiga ? antiga.id : novoId(), slot, nome: valor("cNome"), colecao: valor("cColecao"), codigo: valor("cCodigo"),
    numero: valor("cNumero"), raridade: valor("cRaridade"), preco: preco ? Number(preco.replace(",", ".")) : null,
    img: valor("cImg"), url: valor("cUrl"),
  });
  if (antiga) {
    estado.custom[estado.custom.indexOf(antiga)] = m;
  } else {
    /* Uma bolsa já marcada "Tenho" mantém a carta que mostrava. */
    const b = porChave.get(slot);
    if (b && b.cartas.length && estado.owned[slot] && !estado.pick[slot]) estado.pick[slot] = escolhida(b).id;
    estado.seq++;
    estado.custom.push(m);
    if (livre) {
      estado.extras[livre.chave] = { card: m.id, owned: false };
      livre.procurar = false;
    }
  }
  formulario = null;
  aplicarPersonalizadas();
  gravar();
  aplicar();
  redesenhar();
  $("dFechar").focus();
}

function fecharFormulario() {
  formulario = null;
  redesenhar();
  $("dAdicionar").focus();
}

/* Cartão de uma carta dentro da janela, sempre a cores. */
function cartao(c, rodape) {
  const o = el("div", "opcao");
  const arte = el("div", "arte");
  arte.append(imagem(c));
  const ligacoes = el("div", "info");
  if (c.meu) {
    if (c.url) ligacoes.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
    ligacoes.append(ligacaoExterna("", "Pesquisar no Cardmarket", cardmarketUrl(c)));
  } else {
    ligacoes.append(ligacaoExterna("", "Ver no CollectHolo", c.url), ligacaoExterna("", "Ver no Cardmarket", cardmarketUrl(c)));
  }
  o.append(arte, el("div", "titulo", c.n));
  if (c.q > 0) o.append(el("span", "etiqueta colecao", "Na coleção"));
  if (c.meu) o.append(el("span", "etiqueta minha", "Adicionada por mim"));
  const raridade = el("div", "dado", "Raridade: ");
  raridade.append(c.r ? el("span", classeRaridade(c.r), c.r) : "Sem informação");
  const preco = el("div", "dado", "Preço: ");
  preco.append(el("span", "preco", euros(c.p)));
  o.append(el("div", "dado", "Coleção: " + (c.c || "Sem informação")), el("div", "dado", "Código: " + (c.cc || "Sem informação")),
    el("div", "dado", "Número: " + (c.num || "Sem informação")), raridade, preco, ligacoes);
  if (c.meu && podeEditar()) o.append(gerir(c));
  if (rodape) o.append(rodape);
  return o;
}

function procurarCartas() {
  const termos = simples($("dProcura").value).split(/\s+/).filter(Boolean);
  const achadas = todasCartas().filter((c) => {
    const texto = simples([c.n, c.d ? NOMES[c.d - 1] : "", c.cc, c.meu ? c.c : ""].join(" | "));
    return termos.every((t) => (/^#?\d+$/.test(t) ? c.d === Number(t.replace("#", "")) : texto.includes(t)));
  }).sort((a, z) => (a.d || 0) - (z.d || 0) || porPreco(a, z));
  $("dNota").textContent = !achadas.length ? "Nenhuma carta encontrada."
    : achadas.length > 60 ? "A mostrar 60 de " + achadas.length + " cartas. Refine a pesquisa para ver as restantes."
    : achadas.length === 1 ? "1 carta." : achadas.length + " cartas.";
  $("dOpcoes").replaceChildren(...achadas.slice(0, 60).map((c) => {
    const botao = el("button", "", "Colocar aqui");
    botao.type = "button";
    botao.onclick = () => {
      if (!podeEditar()) return;
      const chave = livre.chave;
      estado.extras[chave] = { card: c.id, owned: c.q > 0 };
      gravar();
      $("dialogo").close();
      aplicar();
      const nova = livres.find((e) => e.dataset.chave === chave);
      if (nova) nova.querySelector("button").focus({ preventScroll: true });
    };
    return cartao(c, botao);
  }));
}

function desenharLivre() {
  const extra = estado.extras[livre.chave];
  if (!podeEditar()) { livre.procurar = false; if (!extra) { $("dialogo").close(); return; } }
  if (!extra || livre.procurar) {
    controlosDialogo("procurar");
    $("dTitulo").textContent = "Escolher carta";
    $("dLigacao").value = "";
    $("dColarAviso").textContent = "";
    procurarCartas();
    return;
  }
  const c = porId.get(extra.card);
  controlosDialogo("livre");
  $("dTitulo").textContent = "Bolsa livre: " + c.n;
  pintarEstadoDialogo(extra.owned, c.n);
  $("dResumo").textContent = resumoCarta(c);
  $("dOpcoes").replaceChildren(cartao(c));
}

function abrirDialogo() {
  if (livre) desenharLivre(); else desenharDialogo();
  $("dialogo").showModal();
  $("dialogo").scrollTop = 0;
}

function alternarLivre(chave) {
  if (!podeEditar()) return;
  const extra = estado.extras[chave];
  extra.owned = !extra.owned;
  gravar();
  aplicar();
  if (livre) desenharLivre();
}

function desenharDialogo() {
  controlosDialogo("pokemon");
  if (!aberta.cartas.length) {
    controlosDialogo("vazia");
    $("dTitulo").textContent = numeroDex(aberta.dex) + " " + aberta.nome;
    $("dResumo").textContent = podeEditar() ? "Sem carta. Pode adicionar uma carta que tenha encontrado no Cardmarket ou no CollectHolo." : "Sem carta.";
    $("dOpcoes").replaceChildren();
    return;
  }
  const b = aberta, f = filtros(), atual = escolhida(b), tenho = Boolean(estado.owned[b.chave]);
  $("dTitulo").textContent = numeroDex(b.dex) + " " + b.nome;
  pintarEstadoDialogo(tenho, b.nome);
  $("dResumo").textContent = resumoCarta(atual);
  const caixa = $("dOpcoes");
  caixa.replaceChildren(...b.cartas.map((c) => {
    const botao = el("button", "", c === atual ? "Escolhida" : "Escolher esta");
    botao.type = "button";
    botao.disabled = c === atual;
    botao.onclick = () => {
      if (!podeEditar()) return;
      estado.pick[b.chave] = c.id;
      gravar();
      aplicar();
      desenharDialogo();
      $("dFechar").focus();
    };
    const o = cartao(c, podeEditar() ? botao : c === atual ? el("span", "estado", "Escolhida") : null);
    if (c === atual) o.classList.add("escolhida");
    if (filtraCartas(f) && corresponde(c, f)) o.classList.add("corresponde");
    return o;
  }));
}

/* Ligações aos controlos */
for (const b of pokedex) $("grelhaPokedex").append(criarBolsa(b));
for (const b of pokedex) b.ui.raiz.dataset.dex = b.dex;
const brancas = Array.from({ length: 32 }, () => el("div", "branca hidden"));
const livres = LIVRES.map(() => el("article", "bolsa livre hidden"));
const separadores = GERACOES.map((g, i) => separador(i + 1));
sequencia = pokedex.flatMap((b) => {
  const g = GERACOES.findIndex(([, ate]) => ate === b.dex);
  return g < 0 ? [b] : [b, separadores[g]];
});
$("grelhaPokedex").append(...brancas, ...livres, ...separadores.map((x) => x.ui.raiz));

GERACOES.forEach(([de, ate], i) => {
  const botao = el("button", "", "Gen " + (i + 1) + " (" + de + " a " + ate + ")");
  botao.type = "button";
  botao.onclick = () => {
    const alvo = filtradas.find((b) => b.dex >= de && b.dex <= ate);
    $("aviso").textContent = alvo ? "" : "Sem bolsas visíveis na Gen " + (i + 1) + " com estes filtros.";
    if (!alvo) return;
    fecharMenu();
    if (emBinder()) { irPagina(paginaDe(alvo)); return; }
    const y = alvo.ui.raiz.getBoundingClientRect().top + window.scrollY - alturaCabecalho() - 8;
    window.scrollTo(0, y);
  };
  $("geracoes").append(botao);
});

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
  const largo = item === $("abrirColecoes");
  $("voo").classList.toggle("largo", largo);
  if (largo) { colVista.vista = colVista.fixa = null; desenharColecoes(); }
  posicionar();
}
$("linhaColecoes").onclick = () => {
  if (!menuAberto()) $("bMenu").onclick();
  abrirVoo($("abrirColecoes"));
  $("vooFechar").focus({ preventScroll: true });
};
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

/* Repor escolhas: só nas bolsas marcadas "Falta", com confirmação na própria página. */
const aRepor = () => Object.keys(estado.pick).filter((k) => !estado.owned[k]);
function fecharRepor() { $("reporConfirmar").classList.add("hidden"); }
$("repor").onclick = () => {
  const n = aRepor().length;
  if (!n) {
    fecharRepor();
    $("aviso").textContent = "Não há escolhas para repor nas bolsas marcadas Falta.";
    return;
  }
  $("aviso").textContent = "";
  $("reporPergunta").textContent = n === 1
    ? "Repor 1 escolha numa bolsa marcada Falta?"
    : "Repor " + n + " escolhas em bolsas marcadas Falta?";
  $("reporConfirmar").classList.remove("hidden");
  $("reporSim").focus();
};
$("reporNao").onclick = fecharRepor;
$("reporSim").onclick = () => {
  if (!podeEditar()) return;
  for (const k of aRepor()) delete estado.pick[k];
  fecharRepor();
  gravar();
  aplicar();
  $("aviso").textContent = "Escolhas repostas.";
};

for (const id of ["setaAnterior", "bAnterior", "cantoAnterior"]) $(id).onclick = () => virar(-1);
for (const id of ["setaSeguinte", "bSeguinte"]) $(id).onclick = () => virar(1);
$("bPrimeira").onclick = () => irPagina(0);
$("capa").onclick = (ev) => {
  const carta = ev.target.closest(".monte");
  if (carta) irPagina(paginaDe(porChave.get(carta.dataset.dex))); else virar(1);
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
GERACOES.forEach((g, i) => {
  const botao = el("button", "", "G" + (i + 1));
  botao.type = "button";
  botao.title = "Ir para a Geração " + (i + 1);
  botao.onclick = () => irPagina(paginaDe(alvoGeracao(i)));
  $("geracoesLivro").append(botao);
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
$("modoGrelha").onclick = () => { fecharMenu(); mudarModo("grelha"); };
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
for (const id of ["procura", "fNumero"]) $(id).addEventListener("input", aplicar);
for (const id of ["fColecao", "fRaridade", "fEstado", "fVazias"]) $(id).addEventListener("change", aplicar);
$("menuLimpar").onclick = () => $("limpar").onclick();
$("limpar").onclick = () => {
  for (const id of ["procura", "fColecao", "fNumero", "fRaridade", "fEstado"]) $(id).value = "";
  $("fVazias").checked = true;
  $("aviso").textContent = "";
  aplicar();
};

document.querySelector("main").addEventListener("click", (ev) => {
  const botao = ev.target.closest("button[data-acao]");
  if (!botao) return;
  const chave = botao.closest(".bolsa").dataset.chave;
  if (botao.dataset.acao === "livre-estado") { alternarLivre(chave); return; }
  if (botao.dataset.acao === "livre-abrir") {
    livre = { chave, procurar: false };
    $("dProcura").value = "";
    abrirDialogo();
    return;
  }
  const b = porChave.get(chave);
  if (botao.dataset.acao === "estado") { alternar(b); return; }
  aberta = b;
  abrirDialogo();
});

$("dEstado").onclick = () => (livre ? alternarLivre(livre.chave) : alternar(aberta));
$("dTrocar").onclick = () => {
  livre.procurar = true;
  $("dProcura").value = "";
  desenharLivre();
  $("dProcura").focus();
};
$("dRetirar").onclick = () => {
  if (!podeEditar()) return;
  delete estado.extras[livre.chave];
  gravar();
  $("dialogo").close();
  aplicar();
};
$("dProcura").addEventListener("input", procurarCartas);
$("dAdicionar").onclick = () => abrirFormulario(null);
$("dForm").addEventListener("submit", guardarFormulario);
$("cCancelar").onclick = fecharFormulario;
$("cImg").addEventListener("input", previa);
/* Um campo alterado à mão anula a procura em curso. */
for (const campo of CAMPOS) $(campo).addEventListener("input", cancelarProcura);
const lerFormulario = () => aplicarLigacao(lerLigacao($("cLigacao").value));
$("cPreencher").onclick = lerFormulario;
$("dPreencher").onclick = colarNaProcura;
$("cIr").onclick = irParaBolsa;
for (const [campo, ler_] of [["cLigacao", lerFormulario], ["dLigacao", colarNaProcura]]) {
  $(campo).addEventListener("paste", () => setTimeout(ler_, 0));
  $(campo).addEventListener("keydown", (ev) => {
    if (ev.key !== "Enter") return;
    ev.preventDefault();
    ler_();
  });
}
/* Escape no formulário volta às cartas, sem fechar a janela. */
$("dialogo").addEventListener("cancel", (ev) => {
  if (!formulario) return;
  ev.preventDefault();
  fecharFormulario();
});
$("dFechar").onclick = () => $("dialogo").close();
/* Um clique fora da caixa acerta no próprio elemento dialog. Escape é tratado pelo navegador. */
$("dialogo").addEventListener("click", (ev) => { if (ev.target === $("dialogo") && !formulario) $("dialogo").close(); });
$("dialogo").addEventListener("close", () => { aberta = null; livre = null; formulario = null; });

$("exportar").onclick = () => {
  const ligacao = el("a");
  ligacao.href = URL.createObjectURL(new Blob([JSON.stringify(estado, null, 1)], { type: "application/json" }));
  ligacao.download = "binder_pokedex_copia.json";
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
  return itens;
}
/* Forma de comparar dois valores. Num ponto do gráfico só conta o valor. */
const assinar = (chave, v) => JSON.stringify(chave.startsWith("h:") && v ? v.value : v);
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
/* A posse importada vale o mínimo: nunca se sobrepõe a uma marca feita à mão. */
for (const k of marcasPosse) if (!mods[k]) mods[k] = 1;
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
    if (!/^[opxch]:/.test(k)) continue;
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
  if (estado.pick) Object.assign(novo, { pick: {}, extras: {} });
  for (const k of [...final.keys()].sort()) {
    const tipo = k[0], id = k.slice(2), v = final.get(k);
    if (tipo === "o") novo.owned[id] = v === true;
    else if (tipo === "p" && novo.pick) novo.pick[id] = v;
    else if (tipo === "x" && novo.extras) novo.extras[id] = v;
    else if (tipo === "c") novo.custom.push(v);
    else if (tipo === "h") novo.historico.push(v);
  }
  const limpo = limparEstado(novo);
  if (!limpo) return;
  estado = limpo;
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
  novo.pick = {}; novo.extras = {};
  if (itens) {
    novo.posse = DATA_POSSE;
    for (const k of Object.keys(itens).sort()) {
      const v = itens[k] ? itens[k].v : null, tipo = k[0], id = k.slice(2);
      if (v === null || v === undefined) continue;
      if (tipo === "o") novo.owned[id] = v === true;
      else if (tipo === "p" && novo.pick) novo.pick[id] = v;
      else if (tipo === "x" && novo.extras) novo.extras[id] = v;
      else if (tipo === "c") novo.custom.push(v);
      else if (tipo === "h") novo.historico.push(v);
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
  for (const id of ["dEstado", "dTrocar", "dRetirar", "dAdicionar", "novaCarta", "importar", "repor", "reporSim"]) if ($(id)) $(id).disabled = leitura;
  for (const e of document.querySelectorAll(".bolsa.livre")) e.dataset.carta = "";
}
function fecharJanela() {
  if ($("dialogo").open) $("dialogo").close();
  aberta = null;
  formulario = null;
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
  if (!("ambito" in prefs)) delete estado.ambito;
  mods = limparMods(estado.mod);
  converterIds();
  for (const k of marcasPosse) if (!mods[k]) mods[k] = 1;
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

function atualizarJanela() { if ($("dialogo").open && !formulario) redesenhar(); }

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

html = MODELO.replace("__CARTAS__", compacto(linhas)).replace("__NOMES__", compacto(nomes)).replace("__IMAGENS__", compacto(imagens)).replace("__SETSJP__", compacto(sets_jp))
sys.path.insert(0, str(PASTA.parent / "comum"))
import resumos

html = resumos.injetar(html, "pokedex")
saida = PASTA / "binder_pokedex.html"
saida.write_text(html, encoding="utf-8")
print("cartas:", len(linhas), "| ids repetidos:", repetidos or "nenhum", "| bytes:", saida.stat().st_size)
