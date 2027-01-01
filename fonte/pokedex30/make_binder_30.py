"""Gera binder_30_aniversario.html a partir de cards30.json."""
import collections
import json
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
cartas = json.loads((PASTA / "cards30.json").read_text(encoding="utf-8"))

linhas = [{
    "id": c["colecao_codigo"] + "|" + c["numero"], "s": c["secao"], "g": c["grupo"], "n": c["nome"],
    "c": c["colecao"], "cc": c["colecao_codigo"], "num": c["numero"], "p": c["preco_eur"],
    "ini": c["starter_base"], "r": c["raridade"], "fam": c["starter_familia"], "img": c["imagem"], "url": c["pagina"],
} for c in cartas]
assert len({x["id"] for x in linhas}) == len(linhas), "ids repetidos"

prefixos = collections.defaultdict(collections.Counter)
for c in cartas:
    achado = re.search(r"/product/(cards/[^/]+?)-\d+/small\.webp$", c["imagem"])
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
        # Foto provável das cartas japonesas, a partir das que os dados já têm.
        foto = re.search(r"/product/(cards-jp/[^/]+?)-\d+(?:--[^/]*)?/small\.webp$", c["imagem"])
        if foto:
            imagens.setdefault(c["colecao_codigo"].lower(), foto.group(1))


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
<title>Binder 30.º Aniversário</title>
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
.cabecalhoSeccao { grid-column:1 / -1; margin:8px 0 0; font-size:16px; color:var(--ouro); }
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
</style>
</head>
<body>
<header id="cabecalho">
  <div class="cimo">
    <h1>Binders</h1>
    <nav class="troca" aria-label="Escolher binder" style="display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px"><a href="pokedex.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Pokédex</a><a href="30-aniversario.html" aria-current="page" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #f2c14e;color:#111;background:#f2c14e">30.º Aniversário</a><a href="toploaders.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Toploaders</a><a href="bulk-2.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Bulk 2.0</a></nav>
    <script>try{localStorage.setItem("binder-ultimo","30-aniversario.html")}catch(e){}</script>
  </div>
  <div class="menuFila">
    <button type="button" id="bMenu" aria-expanded="false" aria-controls="menu">Menu<span id="menuBadge" class="hidden"></span></button>
    <button type="button" id="bPainel">Ocultar painel</button>
    <p id="menuResumo" class="hidden"><span id="menuResumoTexto"></span> <button type="button" id="menuLimpar">Limpar</button></p>
  </div>
  <div id="resumo" aria-live="polite">
    <div class="grupo">
      <div class="linha"><span class="rot">Tenho</span><span class="val chave"><b id="rTenho">0</b> de <span id="rTotal">221</span></span></div>
      <div class="linha"><span class="rot">Faltam</span><span class="val"><b id="rFaltam">0</b></span></div>
      <div class="linha"><span class="rot">Valor</span><span class="val chave"><b id="rValor"></b></span></div>
      <div class="linha"><span class="rot">Custo em falta</span><span class="val"><b id="rCusto"></b></span></div>
      <div class="linha hidden" id="chipExtras"><span class="rot">Extras</span><span class="val"><b id="rExtras">0</b></span></div>
    </div>
    <h2 class="subtitulo2">Tenho por tipo</h2>
    <div class="grupo">
      <div class="linha"><span class="rot">Principal</span><span class="val tipo"><b id="tPrincipal">0</b> / <span id="tPrincipaltotal">128</span></span></div>
      <div class="linha"><span class="rot">IR</span><span class="val tipo"><b id="tIR">0</b> / <span id="tIRtotal">18</span></span></div>
      <div class="linha"><span class="rot">SIR</span><span class="val tipo"><b id="tSIR">0</b> / <span id="tSIRtotal">10</span></span></div>
      <div class="linha"><span class="rot">Futuristic Rare</span><span class="val tipo"><b id="tFR">0</b> / <span id="tFRtotal">2</span></span></div>
      <div class="linha"><span class="rot">Mew RGB</span><span class="val tipo"><b id="tMew">0</b> / <span id="tMewtotal">3</span></span></div>
      <div class="linha" id="linhaPromos"><span class="rot">Promos</span><span class="val tipo"><b id="tPromo">0</b> / <span id="tPromototal">45</span></span></div>
      <div class="linha" id="linhaMcD"><span class="rot">McDonald's 2026</span><span class="val tipo"><b id="tMcD">0</b> / <span id="tMcDtotal">15</span></span></div>
    </div>
  </div>
  <div id="barra" role="progressbar" aria-label="Progresso do binder" aria-valuemin="0" aria-valuemax="221"><div></div></div>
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
  <button type="button" data-voo="colecao" aria-expanded="false">Coleção</button>
  <button type="button" id="abrirFiltros" data-voo="filtros" aria-expanded="false">Filtros</button>
  <button type="button" data-voo="starters" aria-expanded="false">Starters</button>
  <button type="button" id="novaCarta">Adicionar carta</button>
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
  <div data-parte="colecao" class="hidden">
    <div class="escolhas" id="ambito" role="group" aria-label="Que cartas mostrar">
      <button type="button" data-ambito="com" aria-pressed="true">30th Celebration com promos</button>
      <button type="button" data-ambito="sem" aria-pressed="false">30th Celebration sem promos</button>
    </div>
  </div>
  <div data-parte="starters" class="hidden">
    <div class="escolhas" role="group" aria-label="Starters">
      <button type="button" data-starters="" aria-pressed="true">Todos</button>
      <button type="button" data-starters="base" aria-pressed="false">Só iniciais</button>
      <button type="button" data-starters="familia" aria-pressed="false">Iniciais e evoluções</button>
    </div>
  </div>
  <div data-parte="filtros" class="hidden">
  <div id="filtros">
    <div class="fila">
      <input type="search" id="procura" placeholder="Nome ou número da carta" aria-label="Procurar por nome ou número da carta">
      <select id="fGrupo" aria-label="Secção ou grupo"></select>
      <select id="fRaridade" aria-label="Raridade">
        <option value="">Todas as raridades</option><option value="IR">IR</option><option value="SIR">SIR</option><option value="Futuristic Rare">Futuristic Rare</option>
        <option value="Mew RGB">Mew RGB</option><option value="Promo">Promo</option><option value="Principal">Principal</option>
      </select>
      <select id="fEstado" aria-label="Estado">
        <option value="">Todas</option><option value="tenho">Tenho</option><option value="falta">Faltam</option>
      </select>
      <select id="fStarters" aria-label="Starters">
        <option value="">Todos os Pokémon</option><option value="base">Só iniciais</option><option value="familia">Iniciais e evoluções</option>
      </select>
      <button type="button" id="limpar">Limpar filtros</button>
    </div>
    <div class="fila geracoes" id="geracoes"></div>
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
  <div data-parte="precos" class="hidden">
    <footer>Preços Cardmarket, via CollectHolo, em 29/12/2026. Cartas em inglês: 30th Celebration (30C), Mega Evolution Black Star Promos (MEP) e McDonald's Collection 2026 (M26), esta com preços de 01/01/2027.</footer>
    <p class="ajudaTexto">Tenho, Faltam e o progresso contam as <span id="ajudaTotal">221</span> cartas. Os valores incluem também as cartas extra.</p>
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
        <li><span class="amostra a-minha"></span>Adicionada por mim</li>
      </ul>
      <h2>Totais</h2>
      <dl>
        <dt>Tenho</dt><dd id="kTenho"></dd>
        <dt>Faltam</dt><dd id="kFaltam"></dd>
        <dt>Valor das que tenho</dt><dd id="kValor"></dd>
        <dt>Custo das que faltam</dt><dd id="kCusto"></dd>
        <dt>Principal</dt><dd id="kPrincipal"></dd>
        <dt>IR</dt><dd id="kIR"></dd>
        <dt>SIR</dt><dd id="kSIR"></dd>
        <dt>Futuristic Rare</dt><dd id="kFR"></dd>
        <dt>Mew RGB</dt><dd id="kMew"></dd>
        <dt class="soPromos">Promos</dt><dd id="kPromo" class="soPromos"></dd>
        <dt class="soPromos">McDonald's 2026</dt><dd id="kMcD" class="soPromos"></dd>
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
    <div class="capa hidden" id="capa" role="region" aria-label="Capa do Binder 30.º Aniversário">
      <h2 class="so-leitor">Binder 30.º Aniversário</h2>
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
    <input type="range" id="deslizador" min="1" max="13" step="1" value="1" aria-label="Escolher a página">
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
const CHAVE = "binder-30-v1";
/* Ficheiro deste binder no ramo "dados" do repositório. */
const SYNC = { owner: "FredSa90", repo: "binder-pokemon", branch: "dados", path: "sync/30-aniversario.json" };
const marcasPosse = new Set();
/* Hora da última alteração de cada elemento do estado. */
function limparMods(mod) {
  const limpo = {};
  if (mod && typeof mod === "object") {
    for (const [k, t] of Object.entries(mod)) if (/^[opxch]:/.test(k) && Number.isFinite(t) && t > 0) limpo[k] = t;
  }
  return limpo;
}
const TOTAL = CARTAS.length;
/* Tamanho de cada página do binder. */
const COLS = 3, ROWS = 3, POR_PAGINA = COLS * ROWS;
const SECRETAS = "Raras secretas", PROMOS = "Promos com selo 30 anos", EXTRAS = "Extras";
const MCD = "McDonald's 2026";
/* Secções que começam sempre em página nova na vista Binder, precedidas de páginas em branco.
   Na Grelha têm só um cabeçalho. Com filtros, as cartas aparecem seguidas. */
const SECCOES_A_PARTE = [{ grupo: MCD, paginasEmBranco: 1 }];
const aParte = (c) => SECCOES_A_PARTE.some((s) => s.grupo === c.g);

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
  };
}
const paraCarta = (m) => ({
  id: m.id, r: "", n: m.nome, cc: m.codigo, c: m.colecao, num: m.numero, p: m.preco, g: EXTRAS, s: EXTRAS,
  ini: false, fam: false, img: m.img, url: m.url, meu: true,
});

/* Estado guardado no navegador. Sem acesso ao armazenamento, a página continua a funcionar. */
const idsBase = new Set(CARTAS.map((c) => c.id));
function limparEstado(dados) {
  const objeto = (o) => o && typeof o === "object" && !Array.isArray(o);
  if (!objeto(dados) || dados.binder !== CHAVE || !objeto(dados.owned)) return null;
  const limpo = { binder: CHAVE, owned: {}, custom: [],
    vista: dados.vista === "grelha" ? "grelha" : "binder",
    pagina: Number.isInteger(dados.pagina) && dados.pagina >= 0 ? dados.pagina : 0, porPagina: POR_PAGINA };
  /* Uma página guardada noutro tamanho (antes 4 por 4) passa à que tem a mesma primeira carta. */
  const antes = Number.isInteger(dados.porPagina) && dados.porPagina > 0 ? dados.porPagina : 16;
  if (limpo.pagina > 0) limpo.pagina = Math.floor((limpo.pagina - 1) * antes / POR_PAGINA) + 1;
  limpo.historico = (Array.isArray(dados.historico) ? dados.historico : [])
    .filter((h) => h && /^\d{4}-\d{2}-\d{2}$/.test(h.date) && Number.isFinite(h.value) && h.value >= 0)
    .map((h) => (Number.isFinite(h.sem) && h.sem >= 0 ? { date: h.date, value: h.value, sem: h.sem } : { date: h.date, value: h.value }));
  /* Que cartas se veem: preferência deste aparelho. */
  if (dados.ambito === "sem") limpo.ambito = "sem";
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
  limpo.seq = Math.max(maior + 1, Number.isInteger(dados.seq) ? dados.seq : 1);
  for (const [k, v] of Object.entries(dados.owned)) if (v === true && (idsBase.has(k) || vistos.has(k))) limpo.owned[k] = true;
  return limpo;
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

let estado = ler() || { binder: CHAVE, owned: {}, vista: "binder", pagina: 0, porPagina: POR_PAGINA, custom: [], seq: 1, historico: [] };
/* Bolsa aberta na janela. */
let aberta = null;
/* Formulário aberto: { id } para editar, { id: null } para carta nova. */
let formulario = null;

/* Bolsas: uma por carta. */
const base = CARTAS.map((c) => ({ chave: c.id, carta: c }));
let extras = [];
/* As cartas adicionadas ficam onde sempre ficaram, antes das secções à parte. */
const todas = () => base.filter((b) => !aParte(b.carta)).concat(extras, base.filter((b) => aParte(b.carta)));
const porChave = new Map(base.map((b) => [b.chave, b]));

/* Filtros */
function filtros() {
  return {
    texto: simples($("procura").value.trim()),
    grupo: $("fGrupo").value,
    raridade: $("fRaridade").value,
    estado: $("fEstado").value,
    starters: $("fStarters").value,
  };
}
function visivel(b, f) {
  const c = b.carta;
  if (f.texto) {
    const n = /^#?(\d+)$/.exec(f.texto);
    if (n ? semZeros(c.num) !== semZeros(n[1]) : !simples(c.n + " | " + c.num + " | " + nomeCompleto(c)).includes(f.texto)) return false;
  }
  if (f.grupo && f.grupo !== "s:" + c.s && f.grupo !== "g:" + c.g) return false;
  if (f.raridade && c.r !== f.raridade) return false;
  if (f.estado === "tenho" && !estado.owned[b.chave]) return false;
  if (f.estado === "falta" && estado.owned[b.chave]) return false;
  if (f.starters === "base" && !c.ini) return false;
  if (f.starters === "familia" && !c.fam) return false;
  return true;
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

/* Etiqueta curta da raridade; as cartas da coleção principal não têm. */
const RARIDADE_CURTA = { IR: "IR", SIR: "SIR", "Futuristic Rare": "FR", "Mew RGB": "RGB", Promo: "Promo" };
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
/* "sem" deixa de fora as promos; as cartas adicionadas veem-se sempre. */
const semPromos = () => estado.ambito === "sem";
const ePromo = (c) => c.s === PROMOS || c.s === MCD;
const noAmbito = (b) => !(semPromos() && ePromo(b.carta));
const doAmbito = () => todas().filter(noAmbito);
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

/* As cartas adicionadas ficam na secção "Extras". */
function aplicarPersonalizadas() {
  for (const b of extras) { porChave.delete(b.chave); b.ui.raiz.remove(); }
  extras = estado.custom.map((m) => ({ chave: m.id, carta: paraCarta(m) }));
  for (const b of extras) porChave.set(b.chave, b);
  $("grelhaPokedex").append(...extras.map(criarBolsa));
  montarSequencia();
}

/* Bolsas do binder, página a página: null é uma bolsa vazia. */
function comPaginasNovas(bolsas) {
  const casas = bolsas.filter((b) => !aParte(b.carta));
  for (const s of SECCOES_A_PARTE) {
    const dela = bolsas.filter((b) => b.carta.g === s.grupo);
    if (!dela.length) continue;
    const ate = Math.ceil(casas.length / POR_PAGINA) * POR_PAGINA + s.paginasEmBranco * POR_PAGINA;
    while (casas.length < ate) casas.push(null);
    casas.push(...dela);
  }
  return casas;
}
/* Cabeçalhos das secções à parte, só na Grelha. */
const cabecalhos = SECCOES_A_PARTE.map((s) => ({ grupo: s.grupo, raiz: el("h2", "cabecalhoSeccao hidden", s.grupo) }));

function montarSequencia() {
  sequencia = comPaginasNovas(doAmbito());
  ordemAlterada = true;
  for (const botao of document.querySelectorAll("[data-ambito]")) botao.setAttribute("aria-pressed", String((botao.dataset.ambito === "sem") === semPromos()));
  /* O botão das promos só existe com promos. */
  for (const id of ["geracoesLivro", "geracoes"]) for (const i of [2, 3]) $(id).children[i].classList.toggle("hidden", semPromos());
  preencherGrupos();
}

function mudarAmbito(valor) {
  if (valor === "sem") estado.ambito = "sem"; else delete estado.ambito;
  estado.pagina = 0;
  montarSequencia();
  gravar();
  aplicar();
}

function preencherGrupos() {
  const select = $("fGrupo"), antes = select.value;
  const opcoes = [["", "Todas as secções"], ["s:30th Celebration", "30th Celebration (todas)"],
    ["g:Coleção principal", "Coleção principal"], ["g:" + SECRETAS, SECRETAS]];
  if (!semPromos()) opcoes.push(["g:" + PROMOS, PROMOS], ["g:" + MCD, MCD]);
  if (extras.length) opcoes.push(["g:" + EXTRAS, EXTRAS]);
  select.replaceChildren(...opcoes.map(([v, t]) => new Option(t, v)));
  select.value = opcoes.some(([v]) => v === antes) ? antes : "";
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
  filtrosAtivos = Boolean(f.texto || f.grupo || f.raridade || f.estado || f.starters);
  indicarFiltros([f.texto, f.grupo, f.raridade, f.estado, f.starters, semPromos()].filter(Boolean).length);
  $("abrirFiltros").textContent = filtrosAtivos ? "Filtros (ativos)" : "Filtros";
  for (const botao of document.querySelectorAll("[data-starters]")) {
    botao.setAttribute("aria-pressed", String(botao.dataset.starters === f.starters));
  }
  /* Com filtros ativos a capa dá lugar à primeira página. */
  if (filtrosAtivos && estado.pagina === 0) estado.pagina = 1;
  filtradas = doAmbito().filter((b) => visivel(b, f));
  for (const b of todas()) atualizarBolsa(b);
  $("semResultados").classList.toggle("hidden", filtradas.length > 0);
  resumo();
  paginar();
}

/* Os elementos de uma página do binder. */
function montarFolha(pagina, primeiraBranca) {
  const casas = lista().slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA);
  let b = primeiraBranca;
  const folha = Array.from({ length: POR_PAGINA }, (_, i) => (casas[i] ? casas[i].ui.raiz : brancas[b++]));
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
  const folhaDir = dir ? montarFolha(dir, POR_PAGINA) : [];

  esquerda.append(...direita.children);
  const mostrar = new Set([...folhaEsq, ...folhaDir]);
  const visiveisCab = binder ? [] : cabecalhos.filter((s) => filtradas.some((b) => b.carta.g === s.grupo));
  for (const s of visiveisCab) mostrar.add(s.raiz);
  for (const e of esquerda.children) e.classList.toggle("hidden", !mostrar.has(e));
  /* A ordem no documento acompanha a ordem nas folhas, também para o teclado. */
  if (binder) {
    for (const e of mostrar) e.classList.remove("hidden");
    esquerda.append(...folhaEsq);
    direita.append(...folhaDir);
    ordemAlterada = true;
  } else if (ordemAlterada) {
    esquerda.append(...todas().map((b) => b.ui.raiz));
    ordemAlterada = false;
  }
  for (const s of visiveisCab) {
    porChave.get(filtradas.find((b) => b.carta.g === s.grupo).chave).ui.raiz.before(s.raiz);
    s.raiz.classList.remove("hidden");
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
  const visiveis = [...folhaEsq, ...folhaDir].filter((e) => e.dataset.chave);
  const primeira = visiveis.length && porChave.get(visiveis[0].dataset.chave);
  /* Vale a primeira carta da página, salvo logo depois de carregar num separador. */
  if (pedida && pedida.vista !== v) pedida = null;
  const atual = pedida ? pedida.i : primeira ? SECCOES.findIndex((s) => s.contem(primeira.carta)) : -1;
  [...$("geracoesLivro").children].forEach((e, i) => {
    e.disabled = !alvoSeccao(i);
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

const SECCOES = [
  { nome: "Principal", contem: (c) => c.g === "Coleção principal" },
  { nome: "Secretas", contem: (c) => c.g === SECRETAS },
  { nome: "Promos", contem: (c) => c.g === PROMOS },
  { nome: "McDonald's", contem: (c) => c.g === MCD },
];
/* Primeira bolsa visível de uma secção. */
const alvoSeccao = (i) => filtradas.find((b) => SECCOES[i].contem(b.carta));
/* Página onde está a primeira carta da secção. */
const paginaDaSeccao = (i) => paginaDe(alvoSeccao(i));
/* Secção pedida num separador lateral, válida enquanto se estiver nessa vista. */
let pedida = null;
function irSeccao(i) {
  const pagina = paginaDaSeccao(i);
  pedida = { i, vista: vistaDePagina(pagina) };
  irPagina(pagina);
  paginar();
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
  const extraAltura = (telemovel ? 24 : lateral ? 26 : 32) + (ROWS - 1) * folga_;
  /* Setas e separadores de geração ao lado das folhas. */
  const lados = telemovel ? 18 : lateral ? 2 * 16 + 24 : 2 * 40 + 36;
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
    const altura = window.innerHeight - alturaCabecalho() - rodape - 18 - 38 - folga;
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
function registarValor(valor, sem) {
  if (!podeEditar()) return;
  const hoje = dataLocal(new Date()), semana = semanaIso(hoje);
  const ponto = estado.historico.find((h) => semanaIso(h.date) === semana);
  if (ponto && ponto.value === valor && ponto.sem === sem) return;
  if (ponto) Object.assign(ponto, { value: valor, sem }); else estado.historico.push({ date: hoje, value: valor, sem });
  gravar();
}

/* Um ponto por semana, a partir do estado guardado. Pontos antigos só têm um valor. */
function serie() {
  const porSemana = new Map();
  for (const h of [...estado.historico].sort((a, z) => a.date.localeCompare(z.date))) {
    porSemana.set(semanaIso(h.date), { date: h.date, value: semPromos() && h.sem !== undefined ? h.sem : h.value });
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

/* Capa: todas as cartas do âmbito espalhadas ao molhe. A posição de cada carta vem de uma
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
/* Que cartas entram na capa: as secretas, todas as Pikachu e todas as ex. */
const naCapa = (c) => ["IR", "SIR", "Futuristic Rare", "Mew RGB"].includes(c.r) || c.n.includes("Pikachu") || c.n.endsWith(" ex");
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
  const img = el("img");
  img.alt = ""; img.loading = "lazy"; img.decoding = "async"; img.referrerPolicy = "no-referrer";
  img.onerror = () => img.classList.add("hidden");
  img.src = c.img;
  d.append(img);
  return { d, altura, tenho: false };
}
/* Só mexe no que mudou: entram ou saem cartas com o âmbito, e muda a que foi marcada. */
function atualizarPilha(base) {
  const dentro = new Set();
  for (const b of base) {
    if (!b.carta.img || !naCapa(b.carta)) continue;
    dentro.add(b.chave);
    let m = monte.get(b.chave);
    if (!m) {
      /* A ordem é contada só entre as cartas da capa, para ficarem bem espalhadas. */
      m = cartaDoMonte(b.carta, CARTAS.filter(naCapa).indexOf(b.carta));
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
  }
  for (const [chave, m] of monte) if (!dentro.has(chave)) { m.d.remove(); monte.delete(chave); }
}
function resumo() {
  atualizarPilha(base.filter(noAmbito));
  let tenho = 0, valor = 0, custo = 0, comPromos = 0, semElas = 0, tenhoBinder = 0;
  const total = base.filter(noAmbito).length;
  for (const b of todas()) {
    const p = b.carta.p || 0, minha = Boolean(estado.owned[b.chave]);
    /* O gráfico guarda os dois valores, seja qual for a escolha. */
    if (minha) { comPromos += p; if (!ePromo(b.carta)) semElas += p; if (!b.carta.meu) tenhoBinder++; }
    if (!noAmbito(b)) continue;
    if (minha) { if (!b.carta.meu) tenho++; valor += p; } else custo += p;
  }
  $("ajudaTotal").textContent = total;
  for (const [id, raridade] of [["Principal", "Principal"], ["IR", "IR"], ["SIR", "SIR"], ["FR", "Futuristic Rare"], ["Mew", "Mew RGB"], ["Promo", "Promo"], ["McD", "Promo"]]) {
    /* As duas linhas de promos separam-se pela secção. */
    const cartas = base.filter((b) => b.carta.r === raridade && (raridade !== "Promo" || b.carta.s === (id === "McD" ? MCD : PROMOS)));
    const tidas = cartas.filter((b) => estado.owned[b.chave]).length;
    $("t" + id).textContent = tidas;
    $("t" + id + "total").textContent = cartas.length;
    $("k" + id).textContent = tidas + " / " + cartas.length;
  }
  for (const e of document.querySelectorAll(".soPromos")) e.classList.toggle("hidden", semPromos());
  $("linhaPromos").classList.toggle("hidden", semPromos());
  $("linhaMcD").classList.toggle("hidden", semPromos());
  $("rExtras").textContent = extras.length;
  $("chipExtras").classList.toggle("hidden", !extras.length);
  $("rTenho").textContent = tenho;
  $("rTotal").textContent = total;
  $("rFaltam").textContent = total - tenho;
  $("rValor").textContent = euros(valor);
  $("rCusto").textContent = euros(custo);
  $("barra").setAttribute("aria-valuemax", total);
  $("barra").setAttribute("aria-valuenow", tenho);
  $("barra").firstElementChild.style.width = (tenho / total * 100) + "%";
  $("kTenho").textContent = tenho + " de " + total;
  $("kFaltam").textContent = total - tenho;
  $("kValor").textContent = euros(valor);
  /* O resumo conta o binder inteiro, com promos, seja qual for a vista deste aparelho. */
  TODOS.meu({ tenho: tenhoBinder, total: base.length, valor: Math.round(comPromos * 100) / 100 });
  $("kCusto").textContent = euros(custo);
  registarValor(Math.round(comPromos * 100) / 100, Math.round(semElas * 100) / 100);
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
  for (const [rotulo_, valor] of [["Coleção", c.c], ["Código", c.cc], ["Número", c.num], ["Grupo", c.g], ["Raridade", c.r]]) {
    dados.append(el("div", "dado", rotulo_ + ": " + (valor || "Sem informação")));
  }
  const preco = el("div", "dado", "Preço: ");
  preco.append(el("span", "preco", euros(c.p)));
  dados.append(preco);
  if (c.meu) {
    if (c.url) dados.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
  } else {
    dados.append(ligacaoExterna("", "Ver no CollectHolo", c.url));
  }
  dados.append(ligacaoExterna("", "Ver no Cardmarket", cardmarketUrl(c)));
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
const colecaoPorCodigo = new Map(CARTAS.map((c) => [c.cc.toLowerCase(), c]));
const colecaoPorSlug = new Map(CARTAS.map((c) => [caminho(c.url).split("/")[1], c]));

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
    const exata = CARTAS.find((c) => caminho(c.url) === "/" + resto.join("/"));
    const fim = /^(\d+)-(.+)$/.exec(ultimo);
    if (!exata && !fim) return desconhecida;
    const numero = fim ? fim[1] : "";
    const carta = exata || (partes[0] !== "jp" && CARTAS.find((c) => caminho(c.url).split("/")[1] === slug && semZeros(c.num) === semZeros(numero)));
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
  /* Uma promo escondida volta a mostrar as promos. */
  if (!noAmbito(b)) mudarAmbito("com");
  if (emBinder()) irPagina(paginaDe(b)); else b.ui.raiz.scrollIntoView({ block: "center" });
  b.ui.raiz.querySelector(".arte").focus();
}

function aplicarLigacao(info) {
  cancelarProcura();
  if (info.erro) { $("cAviso").textContent = info.erro; return; }
  if (info.carta && !formulario.id) { irParaBolsa(info.carta); return; }
  const c = info.carta;
  formulario.palpite = c ? "" : palpiteImagem(info.codigo, info.numero);
  preencher(c ? { cNome: c.n, cColecao: c.c, cCodigo: c.cc, cNumero: c.num, cPreco: precoTexto(c.p), cImg: c.img, cUrl: info.url }
    : { cNome: info.nome, cColecao: info.colecao, cCodigo: info.codigo, cNumero: info.numero, cPreco: "", cImg: formulario.palpite, cUrl: info.url });
  $("cAviso").textContent = c ? "Carta reconhecida: dados preenchidos automaticamente." : "";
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

function abrirFormulario(id) {
  if (!podeEditar()) return;
  cancelarProcura();
  const m = id && estado.custom.find((x) => x.id === id);
  formulario = { id: id || null, palpite: "" };
  controlosDialogo("formulario");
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
  const m = limparPersonalizada({
    id: antiga ? antiga.id : novoId(), nome: valor("cNome"), colecao: valor("cColecao"), codigo: valor("cCodigo"),
    numero: valor("cNumero"), preco: preco ? Number(preco.replace(",", ".")) : null, img: valor("cImg"), url: valor("cUrl"),
  });
  if (antiga) estado.custom[estado.custom.indexOf(antiga)] = m;
  else { estado.seq++; estado.custom.push(m); }
  formulario = null;
  aplicarPersonalizadas();
  gravar();
  aplicar();
  aberta = porChave.get(m.id);
  desenharDialogo();
  $("dFechar").focus();
}

function fecharFormulario() {
  formulario = null;
  if (aberta) desenharDialogo(); else $("dialogo").close();
}

/* Ligações aos controlos */
const brancas = Array.from({ length: 2 * POR_PAGINA }, () => el("div", "branca hidden"));
let ordemAlterada = false;
for (const b of base) $("grelhaPokedex").append(criarBolsa(b));
$("grelhaPokedex").append(...brancas, ...cabecalhos.map((s) => s.raiz));

SECCOES.forEach((s, i) => {
  const botao = el("button", "", s.nome);
  botao.type = "button";
  botao.onclick = () => {
    const alvo = alvoSeccao(i);
    $("aviso").textContent = alvo ? "" : "Sem cartas visíveis nesta secção com estes filtros.";
    if (!alvo) return;
    fecharMenu();
    if (emBinder()) { irSeccao(i); return; }
    const antes = alvo.ui.raiz.previousElementSibling;
    const topo = antes && antes.classList.contains("cabecalhoSeccao") ? antes : alvo.ui.raiz;
    window.scrollTo(0, topo.getBoundingClientRect().top + window.scrollY - alturaCabecalho() - 8);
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
SECCOES.forEach((s, i) => {
  const botao = el("button", "", s.nome);
  botao.type = "button";
  botao.title = "Ir para a secção " + s.nome;
  botao.onclick = () => irSeccao(i);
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
/* Um filtro novo começa na primeira página. */
const filtrar = () => { if (estado.pagina > 0) estado.pagina = 1; aplicar(); };
$("procura").addEventListener("input", filtrar);
for (const id of ["fGrupo", "fRaridade", "fEstado", "fStarters"]) $(id).addEventListener("change", filtrar);
for (const botao of document.querySelectorAll("[data-starters]")) {
  botao.onclick = () => { $("fStarters").value = botao.dataset.starters; fecharMenu(); filtrar(); };
}
$("limpar").onclick = () => {
  for (const id of ["procura", "fGrupo", "fRaridade", "fEstado", "fStarters"]) $(id).value = "";
  $("aviso").textContent = "";
  aplicar();
};

document.querySelector("main").addEventListener("click", (ev) => {
  const botao = ev.target.closest("button[data-acao]");
  if (!botao) return;
  const b = porChave.get(botao.closest(".bolsa").dataset.chave);
  if (botao.dataset.acao === "estado") { alternar(b); return; }
  aberta = b;
  abrirDialogo();
});

$("dEstado").onclick = () => alternar(aberta);
for (const botao of document.querySelectorAll("[data-ambito]")) botao.onclick = () => { fecharMenu(); mudarAmbito(botao.dataset.ambito); };
$("menuLimpar").onclick = () => {
  $("limpar").onclick();
  if (semPromos()) mudarAmbito("com");
};
$("novaCarta").onclick = () => { fecharMenu(); abrirFormulario(null); };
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
$("dialogo").addEventListener("close", () => { if (!$("dialogo").open) { aberta = null; formulario = null; } });

$("exportar").onclick = () => {
  const ligacao = el("a");
  ligacao.href = URL.createObjectURL(new Blob([JSON.stringify(estado, null, 1)], { type: "application/json" }));
  ligacao.download = "binder_30_copia.json";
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
const assinar = (chave, v) => JSON.stringify(chave.startsWith("h:") && v ? [v.value, v.sem] : v);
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
  
  if (itens) {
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
  if (!$("dialogo").open || formulario || !aberta) return;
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

html = MODELO.replace("__CARTAS__", compacto(linhas)).replace("__IMAGENS__", compacto(imagens)).replace("__SETSJP__", compacto(sets_jp))
sys.path.insert(0, str(PASTA.parent / "comum"))
import resumos

html = resumos.injetar(html, "30")
saida = PASTA / "binder_30_aniversario.html"
saida.write_text(html, encoding="utf-8")
print("cartas:", len(linhas), "| bytes:", saida.stat().st_size)
