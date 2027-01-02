"""Gera binder_bulk2.html: um binder por Pokémon, 4 por 3, com as cartas escolhidas em cada página.

Uso:
  python3 make_binder_bulk2.py                 lê cards_bulk2.json, tenho_bulk2.json e paginas_bulk2.json desta pasta
  python3 make_binder_bulk2.py <pasta>         lê os mesmos três ficheiros de outra pasta (por exemplo, ensaio)
  BULK2_DADOS=<pasta> python3 ...              o mesmo, por variável de ambiente
"""
import collections
import json
import os
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
# Data em que os preços do catálogo foram lidos. Atualizar quando o catálogo for relido.
DATA_PRECOS = "2026-12-29"

indicada = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BULK2_DADOS")
DADOS = Path(indicada).resolve() if indicada else PASTA
FICHEIROS = ("cards_bulk2.json", "tenho_bulk2.json", "paginas_bulk2.json")
em_falta = [f for f in FICHEIROS if not (DADOS / f).is_file()]
if em_falta:
    sys.exit("Faltam dados do Bulk 2.0 em " + str(DADOS) + ": " + ", ".join(em_falta)
             + ". Para um ensaio: python3 " + str(Path(__file__).resolve()) + " " + str(PASTA / "ensaio"))
cartas, tenho, paginas = (json.loads((DADOS / f).read_text(encoding="utf-8")) for f in FICHEIROS)

repetidos = [i for i, n in collections.Counter(c["id"] for c in cartas).items() if n > 1]
if repetidos:
    sys.exit("Há ids repetidos no catálogo: " + ", ".join(repetidos[:10]))
conhecidas = {c["id"]: c for c in cartas}
perdidas = sorted({t["id"] for t in tenho if t["id"] not in conhecidas})
if perdidas:
    sys.exit("Há cartas em tenho_bulk2.json que não estão no catálogo: " + ", ".join(perdidas[:10]))

linhas = [{
    "id": c["id"], "e": c["especie"], "d": c.get("dex"), "n": c["nome"], "l": c.get("lingua") or "en",
    "c": c.get("colecao") or "", "cc": c.get("colecao_codigo") or "", "num": str(c.get("numero") or ""),
    "dt": c.get("data_lancamento") or "", "r": c.get("raridade") or "", "p": c.get("preco_eur"),
    "img": c.get("imagem") or "", "url": c.get("pagina") or "",
    # Cartas com vários Pokémon (por exemplo Tag Team) são opção em todos.
    "o": c.get("outras_especies") or [], "nt": c.get("nota") or "",
} for c in cartas]

# Cópias de cada carta e a página física onde está a primeira. Entradas com a mesma posição são cópias
# na mesma bolsa; a mesma carta em posições diferentes ocupa uma bolsa por posição.
posse, fisica = collections.Counter(), {}
posicoes = collections.defaultdict(collections.Counter)
for t in tenho:
    posse[t["id"]] += 1
    fisica.setdefault(t["id"], t.get("pagina_fisica"))
    posicoes[t["id"]][(t.get("pagina_fisica"), t.get("linha"), t.get("coluna"))] += 1
bolsas = {i: [p[k] for k in sorted(p, key=str)] for i, p in posicoes.items() if len(p) > 1}

folhas = [{"id": "f" + str(p["pagina"]), "e": p.get("especie") or ""} for p in paginas]
if len({f["id"] for f in folhas}) != len(folhas):
    sys.exit("Há números de página repetidos em paginas_bulk2.json")
com_especie = collections.Counter(f["e"] for f in folhas if f["e"])
duplas = [e for e, n in com_especie.items() if n > 1]
if duplas:
    print("aviso: espécies em mais de uma página (as cartas ficam na primeira):", ", ".join(duplas), file=sys.stderr)
# Espécies sem página própria cuja carta está na página de outro Pokémon (por exemplo, Snorlax Doll).
especie_pagina = {p["pagina"]: p.get("especie") or "" for p in paginas}
hospede = {}
for i in posse:
    c = conhecidas[i]
    if not any(e in com_especie for e in [c["especie"], *(c.get("outras_especies") or [])]):
        onde = especie_pagina.get(fisica[i])
        if onde:
            hospede[c["especie"]] = onde
if hospede:
    print("aviso: espécies sem página própria:", ", ".join(k + " (na página de " + v + ")" for k, v in hospede.items()), file=sys.stderr)

prefixos = collections.defaultdict(collections.Counter)
for c in linhas:
    achado = re.search(r"/product/(cards(?:-\w\w)?/[^/]+?)-\d+(?:--[^/]*)?/small\.webp", c["img"])
    if achado and c["cc"]:
        prefixos[c["cc"].lower()][achado.group(1)] += 1
imagens = {codigo: contagem.most_common(1)[0][0] for codigo, contagem in prefixos.items()}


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
<title>Bulk 2.0</title>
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
/* Mudar de página: setas, separadores, cantos e barra inferior */
.seta, #cantoAnterior, #barraPaginas { display:none; }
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
.amostra.a-quero { border:2px solid var(--ouro); }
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
/* Bulk 2.0: páginas de 4 por 3, uma por Pokémon, com o nome no topo */
.cabPagina { display:flex; align-items:center; justify-content:space-between; gap:8px; min-height:26px; margin-bottom:4px; }
.cabPagina h2 { margin:0; font-size:15px; color:var(--ouro); overflow:hidden; white-space:nowrap; text-overflow:ellipsis; min-width:0; }
.semFoto { flex-direction:column; gap:2px; font-size:11px; line-height:1.25; overflow:hidden; }
body.modo-binder:not(.sob) .bolsa .semFoto { justify-content:flex-start; padding-top:18px; }
.cabPagina button { flex:none; font-size:11px; padding:1px 9px; }
#listaGrelha .pagina { margin-bottom:22px; }
#listaGrelha .cabPagina { border-bottom:1px solid var(--linha); padding-bottom:4px; margin-bottom:8px; }
#listaGrelha .vaziaNota { color:var(--suave); margin:0; }
body.modo-binder .grelha { grid-template-columns:repeat(4, var(--col)); }
body.modo-binder #listaGrelha { display:none; }
.bolsa.quero { border:2px solid var(--ouro); padding:6px; }
body.modo-binder .bolsa.quero { border:2px solid var(--ouro); padding:2px; }
body.modo-binder:not(.sob) .bolsa.quero .arte { inset:2px; }
body.modo-binder:not(.sob) .bolsa.quero::after { content:""; position:absolute; z-index:1; left:3px; right:3px; bottom:3px; height:39px;
  background:rgba(12,14,18,.87); border-radius:0 0 7px 7px; pointer-events:none; }
.estado[data-estado="tenho"] { background:var(--verde); border-color:var(--verde); color:#06210f; }
.estado[data-estado="quero"] { background:var(--ouro); border-color:var(--ouro); color:#17130a; }
.opcao.escolhida { border-color:var(--ouro); }
body:not(.modo-binder) .bolsa .etiqueta { align-self:flex-start; }
.marcas { display:flex; gap:4px; }
.marcas button { flex:1; padding:3px 4px; font-size:12px; }
.marcas button[aria-pressed="true"][data-marca="tenho"] { background:var(--verde); border-color:var(--verde); color:#06210f; }
.marcas button[aria-pressed="true"][data-marca=""] { background:#3a4152; border-color:var(--suave); color:var(--texto); }
.quantidade { display:flex; align-items:center; gap:6px; font-size:12px; }
.quantidade input { width:64px; padding:2px 6px; }
.opcao .porTirar { margin:0; font-weight:700; }
.topo label.marcar { font-size:13px; }
#dialogo.um { width:min(360px, 94vw); }
#dialogo.um .opcoes { grid-template-columns:1fr; }
#dForm label.marcar { flex-direction:row; grid-column:span 2; align-items:center; }
#dForm label.marcar input { width:auto; }
/* Gestão de páginas */
#voo.medio { width:min(520px, calc(100vw - 16px)); }
.novaPagina { display:flex; flex-wrap:wrap; gap:6px; align-items:flex-end; margin-bottom:10px; }
.novaPagina label { display:flex; flex-direction:column; gap:2px; font-size:11px; color:var(--suave); }
.novaPagina select { max-width:220px; }
.novaPagina input, .listaPaginas input { width:64px; padding:2px 6px; }
.listaPaginas { list-style:none; margin:0; padding:0; }
.listaPaginas li { display:flex; flex-wrap:wrap; align-items:center; gap:4px; padding:4px 0; border-bottom:1px solid rgba(255,255,255,.08); }
.listaPaginas .nomePagina { flex:1 1 150px; min-width:0; }
.listaPaginas small { color:var(--suave); margin-left:5px; }
.listaPaginas button { font-size:12px; padding:2px 8px; }
.listaPaginas button:disabled { opacity:.35; }
.listaPaginas .confirmar { flex:1 1 100%; display:flex; gap:6px; align-items:center; justify-content:flex-end; font-size:12px; }
#pilha { container-type:inline-size; }
#pilha .monte { width:calc(21cqw * var(--f)); }
#graficoUm { font-size:12px; color:var(--suave); padding:6px 0; }
#graficoUm b { display:block; font-size:20px; color:var(--ouro); }
body.lateral #graficoUm:not(.hidden) { min-height:80px; display:flex; flex-direction:column; justify-content:center; text-align:center; }
body.leitura :is(.atribuir, .escolherCartas, .porTirar, .marcas, .quantidade, .gerir, #dAdicionar, #dForm, #novaCarta, #importar, #menuPaginas, [data-parte="paginas"]) { display:none !important; }
</style>
</head>
<body>
<header id="cabecalho">
  <div class="cimo">
    <h1>Binders</h1>
    <nav class="troca" aria-label="Escolher binder" style="display:inline-flex;flex-wrap:wrap;gap:4px;margin-left:8px"><a href="pokedex.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Pokédex</a><a href="30-aniversario.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">30.º Aniversário</a><a href="toploaders.html" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #2a2f3a;color:#e8eaf0;background:transparent">Toploaders</a><a href="bulk-2.html" aria-current="page" style="padding:6px 12px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid #f2c14e;color:#111;background:#f2c14e">Bulk 2.0</a></nav>
    <script>try{localStorage.setItem("binder-ultimo","bulk-2.html")}catch(e){}</script>
  </div>
  <div class="menuFila">
    <button type="button" id="bMenu" aria-expanded="false" aria-controls="menu">Menu<span id="menuBadge" class="hidden"></span></button>
    <button type="button" id="bPainel">Ocultar painel</button>
    <p id="menuResumo" class="hidden"><span id="menuResumoTexto"></span> <button type="button" id="menuLimpar">Limpar</button></p>
  </div>
  <div id="resumo" aria-live="polite">
    <div class="grupo">
      <div class="linha"><span class="rot">Pokémon com página</span><span class="val"><b id="rEspecies">0</b></span></div>
      <div class="linha"><span class="rot">Cartas escolhidas</span><span class="val"><b id="rEscolhidas">0</b></span></div>
      <div class="linha"><span class="rot">Tenho</span><span class="val chave"><b id="rTenho">0</b></span></div>
      <div class="linha"><span class="rot">Quero</span><span class="val"><b id="rQuero">0</b></span></div>
      <div class="linha"><span class="rot">Valor do que tenho</span><span class="val chave"><b id="rValor"></b></span></div>
      <div class="linha"><span class="rot">Valor do que quero</span><span class="val"><b id="rValorQuero"></b></span></div>
    </div>
  </div>
  <div id="barra" role="progressbar" aria-label="Cartas escolhidas que tenho" aria-valuemin="0" aria-valuemax="0"><div></div></div>
  <section id="grafico" aria-label="Evolução do valor">
    <div class="gTopo">
      <h2 id="graficoTitulo">Valor das cartas que tenho, por semana (Cardmarket, Near Mint)</h2>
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
  <button type="button" id="menuPaginas" data-voo="paginas" aria-expanded="false">Páginas</button>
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
  <div data-parte="filtros" class="hidden">
  <div id="filtros">
    <div class="fila">
      <input type="search" id="procura" placeholder="Pokémon, carta, coleção ou número" aria-label="Procurar por Pokémon, carta, coleção ou número">
      <select id="fColecao" aria-label="Coleção"><option value="">Todas as coleções</option></select>
      <select id="fEstado" aria-label="Estado">
        <option value="">Todas</option><option value="tenho">Tenho</option><option value="quero">Quero</option><option value="nenhum">Sem estado</option>
      </select>
      <button type="button" id="limpar">Limpar filtros</button>
    </div>
  </div>
  </div>
  <div data-parte="paginas" class="hidden"></div>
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
    <footer>Preços Cardmarket (Near Mint, a partir de), via CollectHolo, em __DATA_PT__. Os preços de 104 Pokémon de Kanto acrescentados ao catálogo foram lidos a 02/01/2027.</footer>
    <p class="ajudaTexto">Os valores somam o preço de cada cópia marcada Tenho ou Quero. Cartas sem preço contam zero.</p>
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
        <li><span class="amostra a-quero"></span>Quero</li>
        <li><span class="amostra a-falta"></span>Sem estado</li>
      </ul>
      <h2>Totais</h2>
      <dl>
        <dt>Pokémon com página</dt><dd id="kEspecies"></dd>
        <dt>Cartas escolhidas</dt><dd id="kEscolhidas"></dd>
        <dt>Tenho</dt><dd id="kTenho"></dd>
        <dt>Quero</dt><dd id="kQuero"></dd>
        <dt>Valor do que tenho</dt><dd id="kValor"></dd>
        <dt>Valor do que quero</dt><dd id="kValorQuero"></dd>
      </dl>
    </section>
    <section class="folha" id="folha">
      <div class="cabPagina"></div>
      <div class="grelha" id="grelhaEsquerda"></div>
      <button type="button" id="cantoAnterior" aria-label="Página anterior" title="Página anterior">‹</button>
      <button type="button" class="numero"></button>
    </section>
    <div id="lombada" aria-hidden="true"><span></span><span></span><span></span><span></span><span></span><span></span></div>
    <section class="folha" id="folhaDir">
      <div class="cabPagina"></div>
      <div class="grelha" id="grelhaDireita"></div>
      <button type="button" class="numero"></button>
    </section>
    <div class="capa hidden" id="capa" role="region" aria-label="Capa do Binder Bulk 2.0">
      <h2 class="so-leitor">Bulk 2.0</h2>
      <div id="pilha" aria-hidden="true"></div>
    </div>
    <section class="painel hidden" id="verso" aria-label="Verso da contracapa"></section>
    <button type="button" class="seta" id="setaSeguinte" aria-label="Página seguinte" title="Página seguinte">›</button>
  </div>
  <div id="listaGrelha"></div>
  <div id="barraPaginas">
    <button type="button" id="bPrimeira">Primeira</button>
    <button type="button" id="bAnterior">Anterior</button>
    <input type="range" id="deslizador" min="0" max="1" step="1" value="0" aria-label="Escolher a página">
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
      <label class="marcar" id="dSoRotulo"><input type="checkbox" id="dSo"> Só as escolhidas</label>
      <button type="button" id="dAdicionar">Adicionar carta</button>
      <button type="button" id="dFechar">Fechar</button>
      <input type="search" id="dProcura" placeholder="Coleção, nome, número ou ano" aria-label="Procurar nas opções">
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
      <label class="longo2">Pokémon (obrigatório)<input type="text" id="cEspecie" maxlength="60" list="especies"><span class="erro" id="eEspecie" role="alert"></span></label>
      <label class="longo2">Nome da carta (obrigatório)<input type="text" id="cNome" maxlength="120"><span class="erro" id="eNome" role="alert"></span></label>
      <label>Coleção<input type="text" id="cColecao" maxlength="120"></label>
      <label>Código<input type="text" id="cCodigo" maxlength="30"></label>
      <label>Número<input type="text" id="cNumero" maxlength="30"></label>
      <label>Data de saída<input type="date" id="cData"></label>
      <label>Raridade<input type="text" id="cRaridade" maxlength="30"></label>
      <label>Preço em euros<input type="text" id="cPreco" inputmode="decimal" maxlength="12"><span class="erro" id="ePreco" role="alert"></span></label>
      <label class="longo2">Endereço da imagem (opcional)<input type="url" id="cImg" maxlength="1000">
        <small>No site, clique com o botão direito na imagem e escolha Copiar endereço da imagem</small><span class="erro" id="eImg" role="alert"></span></label>
      <label class="longo2">Ligação (Cardmarket ou CollectHolo)<input type="url" id="cUrl" maxlength="1000"><span class="erro" id="eUrl" role="alert"></span></label>
      <label class="marcar" id="rotuloPor"><input type="checkbox" id="cPor" checked> Pôr na página</label>
      </div>
      </details>
      </div>
      <div id="cPreviaCaixa"><div class="arte" id="cPrevia"></div></div>
      <div id="cAcoes"><button type="submit" id="cGuardar">Guardar</button><button type="button" id="cCancelar">Cancelar</button></div>
      <datalist id="especies"></datalist>
    </form>
  </div>
</dialog>
<script>
"use strict";
const CARTAS = __CARTAS__;
/* Cartas que o dono tinha quando a página foi gerada: id para número de cópias. */
const TENHO = __TENHO__;
/* Página física onde está cada uma, para as de espécies sem página própria. */
const FISICA = __FISICA__;
/* Cartas que ocupam mais de uma bolsa: cópias em cada uma. */
const BOLSAS = __BOLSAS__;
/* Espécie sem página própria para o Pokémon em cuja página está. */
const HOSPEDE = __HOSPEDE__;
/* Ordem inicial das páginas: espelha o binder físico. */
const PAGINAS = __PAGINAS__;
/* Código de coleção (em minúsculas) para a pasta das imagens no CollectHolo. */
const IMAGENS = __IMAGENS__;
const DATA_PRECOS = __DATA_PRECOS__;
const CHAVE = "binder-bulk2-v1";
/* Ficheiro deste binder no ramo "dados" do repositório. */
const SYNC = { owner: "FredSa90", repo: "binder-pokemon", branch: "dados", path: "sync/bulk2.json" };
const COLS = 4, ROWS = 3, POR_PAGINA = COLS * ROWS;
const ITEM = /^[spcgh]:/;
const ESTADOS = ["", "quero", "tenho"];
const NOME_ESTADO = { "": "Sem estado", quero: "Quero", tenho: "Tenho" };

const $ = (s) => document.getElementById(s);
const simples = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const objeto = (o) => Boolean(o) && typeof o === "object" && !Array.isArray(o);
const tem = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
function euros(v) {
  if (v === null || v === undefined) return "Sem preço";
  const [inteiro, decimal] = v.toFixed(2).split(".");
  return inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") + "," + decimal + "\u00a0€";
}
function el(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto !== undefined) e.textContent = texto;
  return e;
}
function botaoDe(texto, classe, acao) {
  const b = el("button", classe, texto);
  b.type = "button";
  if (acao) b.onclick = acao;
  return b;
}
/* Só são aceites endereços http e https. */
function enderecoSeguro(texto) {
  try {
    const u = new URL(texto);
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : "";
  } catch (e) { return ""; }
}
function limparMods(mod) {
  const limpo = {};
  if (objeto(mod)) for (const [k, t] of Object.entries(mod)) if (ITEM.test(k) && Number.isFinite(t) && t > 0) limpo[k] = t;
  return limpo;
}

/* Cartas adicionadas pelo utilizador */
function limparPersonalizada(m) {
  if (!objeto(m) || !/^u[1-9]\d*$/.test(m.id)) return null;
  const texto = (v) => (typeof v === "string" ? v.trim().slice(0, 1000) : "");
  if (!texto(m.nome) || !texto(m.especie)) return null;
  return {
    id: m.id, especie: texto(m.especie), nome: texto(m.nome), colecao: texto(m.colecao), codigo: texto(m.codigo), numero: texto(m.numero),
    data: /^\d{4}-\d{2}-\d{2}$/.test(m.data) ? m.data : "", raridade: texto(m.raridade),
    preco: typeof m.preco === "number" && Number.isFinite(m.preco) && m.preco >= 0 ? m.preco : null,
    img: enderecoSeguro(texto(m.img)), url: enderecoSeguro(texto(m.url)),
  };
}
const paraCarta = (m) => ({
  id: m.id, e: m.especie, d: null, n: m.nome, l: "", c: m.colecao, cc: m.codigo, num: m.numero, dt: m.data, r: m.raridade,
  p: m.preco, img: m.img, url: m.url, o: [], meu: true,
});

/* Estado guardado no navegador. Só se guarda o que difere do que vem na página:
   sel = cartas postas ou tiradas, marca = estado e quantidade, ordem = páginas. */
function limparEstado(dados) {
  if (!objeto(dados) || !objeto(dados.sel) || !objeto(dados.marca)) return null;
  const limpo = { binder: CHAVE, sel: {}, marca: {}, ordem: null,
    vista: dados.vista === "grelha" ? "grelha" : "binder",
    pagina: Number.isInteger(dados.pagina) && dados.pagina >= 0 ? dados.pagina : 0 };
  for (const [k, v] of Object.entries(dados.sel)) if (typeof v === "boolean" || (typeof v === "string" && v)) limpo.sel[k] = typeof v === "string" ? v.slice(0, 60) : v;
  for (const [k, v] of Object.entries(dados.marca)) {
    if (objeto(v) && ESTADOS.includes(v.e)) limpo.marca[k] = { e: v.e, q: Number.isInteger(v.q) && v.q >= 1 && v.q <= 999 ? v.q : 1 };
  }
  if (Array.isArray(dados.ordem)) {
    const vistas = new Set();
    limpo.ordem = dados.ordem.filter((x) => Array.isArray(x) && typeof x[0] === "string" && typeof x[1] === "string" && !vistas.has(x[0]) && vistas.add(x[0]))
      .map((x) => [x[0].slice(0, 80), x[1].slice(0, 60)]);
  }
  limpo.historico = (Array.isArray(dados.historico) ? dados.historico : [])
    .filter((h) => h && /^\d{4}-\d{2}-\d{2}$/.test(h.date) && Number.isFinite(h.value) && h.value >= 0)
    .map((h) => ({ date: h.date, value: h.value }));
  for (const k of ["graficoFechado", "painelOculto", "cabecalhoOculto"]) if (typeof dados[k] === "boolean") limpo[k] = dados[k];
  limpo.custom = [];
  const ids = new Set();
  for (const bruta of Array.isArray(dados.custom) ? dados.custom : []) {
    const m = limparPersonalizada(bruta);
    if (!m || ids.has(m.id)) continue;
    ids.add(m.id);
    limpo.custom.push(m);
  }
  limpo.mod = limparMods(dados.mod);
  return limpo;
}
const estadoVazio = () => ({ binder: CHAVE, sel: {}, marca: {}, ordem: null, vista: "binder", pagina: 0, custom: [], historico: [], mod: {} });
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
const SINCRONIZADOS = ["sel", "marca", "ordem", "custom", "mod", "historico"];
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
let estado = ler() || estadoVazio();

/* Cartas, escolhas e marcas */
const porId = new Map(CARTAS.map((c) => [c.id, c]));
let idsPersonalizados = [];
function aplicarPersonalizadas() {
  for (const id of idsPersonalizados) { porId.delete(id); bolsas.delete(id + "\n0"); }
  idsPersonalizados = estado.custom.map((m) => m.id);
  for (const m of estado.custom) porId.set(m.id, paraCarta(m));
  preencherFiltros();
}
const todasCartas = () => CARTAS.concat(idsPersonalizados.map((id) => porId.get(id)));
const naPagina = (id) => (tem(estado.sel, id) ? Boolean(estado.sel[id]) : tem(TENHO, id));
const especiesDe = (c) => (tem(HOSPEDE, c.e) ? [c.e, ...c.o, HOSPEDE[c.e]] : [c.e, ...c.o]);
/* Em que página fica uma carta escolhida. Só uma carta com vários Pokémon pode ficar noutra que não a principal:
   na que o dono indicou ou, à partida, naquela onde está no binder físico. */
function especieDe(c) {
  if (typeof estado.sel[c.id] === "string") return estado.sel[c.id];
  if (especiesDe(c).length > 1 && tem(FISICA, c.id)) {
    const p = PAGINAS.find((x) => x.id === "f" + FISICA[c.id]);
    if (p && especiesDe(c).includes(p.e)) return p.e;
  }
  return c.e;
}
const naPaginaDe = (c, especie) => naPagina(c.id) && especieDe(c) === especie;
const marcaDe = (id) => (tem(estado.marca, id) ? estado.marca[id] : tem(TENHO, id) ? { e: "tenho", q: TENHO[id] } : { e: "", q: 1 });

/* Da mais antiga para a mais recente; sem data ficam no fim. */
const comparar = (a, z) => (a.dt || "9999").localeCompare(z.dt || "9999") || a.c.localeCompare(z.c, "en")
  || a.num.localeCompare(z.num, "en", { numeric: true }) || a.id.localeCompare(z.id);

/* Páginas pela ordem atual, cada uma com as cartas escolhidas. Uma carta escolhida nunca se perde:
   sem página da espécie, fica na página física ou numa página nova no fim. */
function paginasAtuais() {
  const base = estado.ordem ? estado.ordem.map(([id, e]) => ({ id, e })) : PAGINAS.map((p) => ({ id: p.id, e: p.e }));
  const paginas = base.map((p) => ({ ...p, cartas: [] }));
  const porEspecie = new Map(), porIdPagina = new Map(paginas.map((p) => [p.id, p]));
  for (const p of paginas) if (p.e && !porEspecie.has(p.e)) porEspecie.set(p.e, p);
  for (const c of todasCartas()) {
    if (!naPagina(c.id)) continue;
    const especie = especieDe(c);
    let p = porEspecie.get(especie) || (tem(FISICA, c.id) ? porIdPagina.get("f" + FISICA[c.id]) : null);
    if (!p) {
      p = { id: "v:" + especie, e: especie, cartas: [] };
      paginas.push(p);
      porEspecie.set(especie, p);
    }
    for (let i = 0; i < (tem(BOLSAS, c.id) ? BOLSAS[c.id].length : 1); i++) p.cartas.push(c);
  }
  for (const p of paginas) p.cartas.sort(comparar);
  return paginas;
}

/* Filtros */
function filtros() {
  return { texto: simples($("procura").value.trim()), colecao: $("fColecao").value, estado: $("fEstado").value };
}
const textoCarta = (c) => simples([c.e, ...c.o, c.n, c.c, c.cc, c.num, c.dt.slice(0, 4)].join(" "));
function corresponde(c, f) {
  if (f.colecao && c.c !== f.colecao) return false;
  if (f.estado && marcaDe(c.id).e !== (f.estado === "nenhum" ? "" : f.estado)) return false;
  return !f.texto || f.texto.split(/\s+/).every((t) => textoCarta(c).includes(t));
}
function preencherFiltros() {
  const select = $("fColecao"), antes = select.value;
  const nomes = [...new Set(todasCartas().filter((c) => naPagina(c.id) && c.c).map((c) => c.c))].sort((a, z) => a.localeCompare(z, "pt"));
  select.length = 1;
  for (const nome of nomes) select.add(new Option(nome, nome));
  select.value = nomes.includes(antes) ? antes : "";
}

/* Folhas do livro: 12 bolsas cada; uma página com mais cartas continua na folha seguinte. */
let paginas = [];
let folhas = [];
let filtrosAtivos = false;
function montarFolhas(f) {
  const lista = [];
  for (const p of paginas) {
    const cartas = filtrosAtivos ? p.cartas.filter((c) => corresponde(c, f)) : p.cartas;
    if (filtrosAtivos && !cartas.length) continue;
    const partes = Math.max(1, Math.ceil(cartas.length / POR_PAGINA));
    for (let i = 0; i < partes; i++) lista.push({ p, parte: i + 1, partes, cartas: cartas.slice(i * POR_PAGINA, (i + 1) * POR_PAGINA) });
  }
  return lista;
}
const tituloFolha = (f) => (f.p.e || "Página em branco") + (f.partes > 1 ? ", " + f.parte + " de " + f.partes : "");

/* Uma "vista" é o que se vê de cada vez. Com o livro aberto em duas folhas: 0 é a capa,
   1 é a contracapa e a página 1, depois as páginas 2 e 3, 4 e 5, e assim por diante.
   Com uma só folha: 0 é a capa e cada página é uma vista. */
let dupla = false;
let vistaAnterior = null;
const emBinder = () => estado.vista === "binder";
const totalPaginas = () => Math.max(1, folhas.length);
const vistaDePagina = (p) => (!dupla || p < 2 ? p : Math.floor(p / 2) + 1);
const paginaDaVista = (v) => (!dupla || v < 2 ? v : 2 * v - 2);
const ultimaVista = () => vistaDePagina(totalPaginas());
const primeiraVista = () => (filtrosAtivos ? 1 : 0);
const vistaAtualDoEstado = () => vistaDePagina(estado.pagina);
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

/* Imagens e ligações */
/* Sem foto: nome, coleção e número em texto. */
function semFoto(carta) {
  const e = el("div", "semImagem semFoto");
  for (const t of [carta.n, carta.c, carta.num]) if (t) e.append(el("span", "", t));
  return e;
}
function imagem(carta) {
  if (!carta.img) return semFoto(carta);
  const img = el("img");
  img.loading = "lazy";
  img.decoding = "async";
  img.referrerPolicy = "no-referrer";
  img.alt = carta.n;
  img.onerror = () => img.replaceWith(semFoto(carta));
  img.src = carta.img;
  return img;
}
/* Ligação para a pesquisa no Cardmarket. */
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
const LINGUAS = { ja: "Japonesa", ko: "Coreana", pt: "Portuguesa", zh: "Chinesa" };

/* Bolsas: um elemento por carta, reaproveitado entre desenhos. */
const bolsas = new Map();
/* Cópias mostradas em cada bolsa de uma carta que ocupa várias. */
function copiasNaBolsa(id, q, i) {
  if (!tem(BOLSAS, id)) return q;
  const n = BOLSAS[id].length;
  return q === TENHO[id] ? BOLSAS[id][i] : Math.floor(q / n) + (i < q % n ? 1 : 0);
}
/* Os elementos das bolsas de uma folha. A posição conta-se na página inteira,
   porque duas bolsas da mesma carta podem calhar em folhas diferentes. */
function elementosDe(folha) {
  const inicio = (folha.parte - 1) * POR_PAGINA;
  return folha.cartas.map((c, k) => bolsaDe(c, filtrosAtivos ? folha.cartas.slice(0, k).filter((x) => x === c).length
    : folha.p.cartas.slice(0, inicio + k).filter((x) => x === c).length));
}
function bolsaDe(c, i) {
  const chave = c.id + "\n" + i;
  let u = bolsas.get(chave);
  if (!u) {
    const raiz = el("article", "bolsa");
    raiz.dataset.id = c.id;
    const arte = botaoDe("", "arte");
    arte.dataset.acao = "ver";
    arte.setAttribute("aria-label", "Ver a carta " + c.n);
    arte.append(imagem(c));
    const titulo = el("div", "titulo", c.n);
    titulo.title = [c.n, c.c, c.num].filter(Boolean).join(" · ");
    const linha = el("div", "info");
    linha.append(el("span", "preco", euros(c.p)));
    const quantas = el("span", "etiqueta");
    u = { raiz, quantas, botao: null };
    raiz.append(arte, titulo, el("div", "sub", c.c), el("div", "sub", [c.cc, c.num, c.dt.slice(0, 4)].filter(Boolean).join(" · ")), linha, quantas);
    bolsas.set(chave, u);
  }
  const m = marcaDe(c.id), tipo = podeEditar() ? "BUTTON" : "SPAN";
  u.raiz.classList.toggle("tenho", m.e === "tenho");
  u.raiz.classList.toggle("quero", m.e === "quero");
  u.raiz.classList.toggle("falta", m.e !== "tenho");
  const q = copiasNaBolsa(c.id, m.q, i);
  u.quantas.textContent = "×" + q;
  u.quantas.dataset.curto = "×" + q;
  u.quantas.classList.toggle("hidden", !m.e || q < 2);
  if (!u.botao || u.botao.tagName !== tipo) {
    const novo = el(tipo.toLowerCase(), "estado");
    if (tipo === "BUTTON") { novo.type = "button"; novo.dataset.acao = "estado"; }
    if (u.botao) u.botao.replaceWith(novo); else u.raiz.append(novo);
    u.botao = novo;
  }
  u.botao.textContent = NOME_ESTADO[m.e];
  u.botao.dataset.estado = m.e;
  if (tipo === "BUTTON") u.botao.setAttribute("aria-label", c.n + ": " + NOME_ESTADO[m.e] + ". Mudar o estado");
  return u.raiz;
}

/* Cabeçalho de uma folha: o nome do Pokémon e, para o dono, "Escolher cartas". */
function cabecalhoFolha(caixa, folha) {
  const h = el("h2", "", tituloFolha(folha));
  h.title = tituloFolha(folha);
  caixa.replaceChildren(h);
  if (!folha.p.e && podeEditar()) caixa.append(botaoDe("Atribuir Pokémon", "atribuir", () => abrirAtribuir(folha.p.id)));
  if (folha.p.e && podeEditar()) {
    const b = botaoDe("Escolher cartas", "escolherCartas", () => abrirEscolha(folha.p.e));
    b.dataset.especie = folha.p.e;
    caixa.append(b);
  }
}
const brancas = Array.from({ length: 2 * POR_PAGINA }, () => el("div", "branca hidden"));
function encherFolha(id, numero, primeiraBranca) {
  const folha = folhas[numero - 1];
  cabecalhoFolha($(id).querySelector(".cabPagina"), folha);
  const itens = elementosDe(folha);
  for (let i = itens.length; i < POR_PAGINA; i++) {
    const b = brancas[primeiraBranca + i];
    b.classList.remove("hidden");
    itens.push(b);
  }
  $(id).querySelector(".grelha").replaceChildren(...itens);
}

function desenharGrelha() {
  $("listaGrelha").replaceChildren(...folhas.map((folha) => {
    const seccao = el("section", "pagina"), cab = el("div", "cabPagina"), grelha = el("div", "grelha");
    cabecalhoFolha(cab, folha);
    grelha.append(...elementosDe(folha));
    seccao.append(cab, grelha);
    if (!folha.cartas.length) seccao.append(el("p", "vaziaNota", folha.p.e ? "Sem cartas escolhidas." : "Sem Pokémon."));
    return seccao;
  }));
}

function animar(sentido) {
  for (const id of ["folha", "folhaDir", "capa", "contracapa", "verso"]) {
    $(id).classList.remove("virar", "tras");
    void $(id).offsetWidth;
    $(id).classList.add("virar");
    if (sentido < 0) $(id).classList.add("tras");
  }
}

/* Mostra todas as folhas (Grelha) ou a vista atual do livro (Binder). */
function paginar() {
  const binder = emBinder(), total = totalPaginas(), vazio = !folhas.length;
  if (binder && estado.pagina > total) { estado.pagina = total; gravar(); }
  const foco = document.activeElement;
  $("livro").classList.toggle("hidden", !binder || vazio);
  $("barraPaginas").classList.toggle("hidden", !binder || vazio);
  $("listaGrelha").classList.toggle("hidden", binder);
  if (!binder) {
    vistaAnterior = null;
    $("grelhaEsquerda").replaceChildren();
    $("grelhaDireita").replaceChildren();
    desenharGrelha();
    if (foco && foco.isConnected && !foco.closest(".hidden")) foco.focus({ preventScroll: true });
    return;
  }
  $("listaGrelha").replaceChildren();
  const v = vistaAtualDoEstado();
  const { esq, dir } = vazio ? { esq: null, dir: null } : paginasDaVista(v);
  if (esq) encherFolha("folha", esq, 0); else { $("grelhaEsquerda").replaceChildren(); $("folha").querySelector(".cabPagina").replaceChildren(); }
  if (dir) encherFolha("folhaDir", dir, POR_PAGINA); else $("grelhaDireita").replaceChildren();
  $("capa").classList.toggle("hidden", v !== 0);
  $("contracapa").classList.toggle("hidden", !dupla || v !== 1);
  $("verso").classList.toggle("hidden", !dupla || v < 2 || Boolean(dir));
  /* Na capa de duas folhas, a metade esquerda fica vazia mas ocupa o mesmo espaço. */
  $("folha").classList.toggle("hidden", !esq && !(dupla && v === 0));
  $("folha").classList.toggle("semFolha", !esq);
  $("folhaDir").classList.toggle("hidden", !dir);
  $("lombada").classList.toggle("fechada", v === 0);
  if (foco && foco.isConnected && !foco.closest(".hidden")) foco.focus({ preventScroll: true });

  const numeroEsq = $("folha").querySelector(".numero"), numeroDir = $("folhaDir").querySelector(".numero");
  numeroEsq.textContent = esq || "";
  numeroDir.textContent = dir || "";
  const noInicio = v <= primeiraVista(), noFim = v >= ultimaVista();
  for (const id of ["setaAnterior", "bAnterior", "bPrimeira", "cantoAnterior"]) $(id).disabled = noInicio;
  for (const id of ["setaSeguinte", "bSeguinte", "bUltima"]) $(id).disabled = noFim;
  $("deslizador").min = primeiraVista();
  $("deslizador").max = ultimaVista();
  $("deslizador").value = v;
  $("deslizadorTexto").textContent = rotulo(v);
  numeroEsq.disabled = dupla ? noInicio : noFim;
  numeroEsq.title = dupla ? "Página anterior" : "Página seguinte";
  numeroDir.disabled = noFim;
  numeroDir.title = "Página seguinte";
  $("paginaIr").max = total;
  if (vistaAnterior !== null && vistaAnterior !== v) animar(v - vistaAnterior);
  vistaAnterior = v;
}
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

/* Totais do painel */
function contas() {
  let tenho = 0, quero = 0, valor = 0, valorQuero = 0;
  for (const c of todasCartas()) {
    const m = marcaDe(c.id);
    if (m.e === "tenho") { tenho += m.q; valor += (c.p || 0) * m.q; }
    else if (m.e === "quero") { quero += m.q; valorQuero += (c.p || 0) * m.q; }
  }
  return { tenho, quero, valor: Math.round(valor * 100) / 100, valorQuero: Math.round(valorQuero * 100) / 100 };
}
function resumo() {
  atualizarPilha();
  const k = contas();
  const especies = new Set(paginas.filter((p) => p.e).map((p) => p.e)).size;
  const escolhidas = paginas.reduce((n, p) => n + p.cartas.length, 0);
  const minhas = paginas.reduce((n, p) => n + p.cartas.filter((c) => marcaDe(c.id).e === "tenho").length, 0);
  for (const [id, valor] of [["Especies", especies], ["Escolhidas", escolhidas], ["Tenho", k.tenho], ["Quero", k.quero],
    ["Valor", euros(k.valor)], ["ValorQuero", euros(k.valorQuero)]]) $("r" + id).textContent = $("k" + id).textContent = valor;
  $("barra").setAttribute("aria-valuemax", escolhidas);
  $("barra").setAttribute("aria-valuenow", minhas);
  $("barra").firstElementChild.style.width = (escolhidas ? minhas / escolhidas * 100 : 0) + "%";
  TODOS.meu({ tenho: k.tenho, valor: k.valor });
  registarValor(k.valor);
  desenharGrafico();
}

/* Marca no botão Menu com o que está a esconder cartas. */
function indicarFiltros(n) {
  $("menuBadge").textContent = n;
  $("menuBadge").classList.toggle("hidden", !n);
  $("menuResumo").classList.toggle("hidden", !n);
  $("menuResumoTexto").textContent = "Filtros ativos: " + n;
}
function aplicar() {
  preencherFiltros();
  const f = filtros();
  filtrosAtivos = Boolean(f.texto || f.colecao || f.estado);
  indicarFiltros([f.texto, f.colecao, f.estado].filter(Boolean).length);
  $("abrirFiltros").textContent = filtrosAtivos ? "Filtros (ativos)" : "Filtros";
  /* Com filtros ativos a capa dá lugar à primeira página. */
  if (filtrosAtivos && estado.pagina === 0) estado.pagina = 1;
  paginas = paginasAtuais();
  folhas = montarFolhas(f);
  $("semResultados").classList.toggle("hidden", folhas.length > 0);
  $("semResultados").textContent = filtrosAtivos ? "Nenhuma carta corresponde aos filtros." : "Este binder ainda não tem páginas.";
  resumo();
  paginar();
  if (vooAberto() && itemAberto === $("menuPaginas")) desenharPaginas();
}

/* Alterações feitas pelo dono */
function marcar(id, e, q) {
  if (!podeEditar()) return;
  const m = marcaDe(id);
  estado.marca[id] = { e: e === undefined ? m.e : e, q: q === undefined ? m.q : q };
  gravar();
  aplicar();
}
function porNaPagina(id, sim, especie) {
  if (!podeEditar()) return;
  estado.sel[id] = sim && especiesDe(porId.get(id)).length > 1 ? especie : sim;
  gravar();
  aplicar();
}

/* Janela: "escolher" lista todas as opções de um Pokémon; "ver" mostra uma carta. */
let janela = null;
/* Formulário aberto: { id } para editar, { id: null } para carta nova. */
let formulario = null;

function controlos(modo) {
  const escolher = modo === "escolher";
  if (modo !== "formulario") formulario = null;
  $("dialogo").classList.toggle("um", modo === "ver" || modo === "atribuir");
  $("dSoRotulo").classList.toggle("hidden", !escolher);
  $("dProcura").classList.toggle("hidden", !escolher);
  $("dNota").classList.toggle("hidden", !escolher);
  $("dAdicionar").classList.toggle("hidden", !escolher);
  $("dForm").classList.toggle("hidden", modo !== "formulario");
  $("dOpcoes").classList.toggle("hidden", modo === "formulario");
}
function nomeLigacao(url) {
  const host = new URL(url).hostname;
  const em = (dominio) => host === dominio || host.endsWith("." + dominio);
  return em("cardmarket.com") ? "Ver no Cardmarket" : em("collectholo.com") ? "Ver no CollectHolo" : "Abrir ligação";
}
const escapar = (s) => (window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/["\\]/g, "\\$&"));

/* Cartão de uma opção, com os comandos só para o dono. */
function opcao(c) {
  const especie = janela.modo === "escolher" ? janela.especie : especieDe(c);
  const m = marcaDe(c.id), dentro = naPaginaDe(c, especie);
  const o = el("div", "opcao" + (dentro ? " escolhida" : ""));
  o.dataset.id = c.id;
  const arte = el("div", "arte");
  arte.append(imagem(c));
  o.append(arte, el("div", "titulo", c.n));
  if (c.meu) o.append(el("span", "etiqueta minha", "Adicionada por mim"));
  const preco = el("div", "dado", "Preço: ");
  preco.append(el("span", "preco", euros(c.p)));
  o.append(el("div", "dado", "Coleção: " + (c.c || "Sem informação")),
    el("div", "dado", "Número: " + (c.num || "Sem informação")),
    el("div", "dado", "Ano: " + (c.dt.slice(0, 4) || "Sem informação")), preco);
  if (c.r) o.append(el("div", "dado", "Raridade: " + c.r));
  if (naPagina(c.id) && !dentro) o.append(el("div", "dado", "Está na página de " + especieDe(c)));
  if (c.nt) o.append(el("div", "dado", "Nota: " + c.nt));
  if (LINGUAS[c.l]) o.append(el("div", "dado", "Língua: " + LINGUAS[c.l]));
  const ligacoes = el("div", "info");
  if (c.url) ligacoes.append(ligacaoExterna("", nomeLigacao(c.url), c.url));
  ligacoes.append(ligacaoExterna("", "Pesquisar no Cardmarket", cardmarketUrl(c)));
  o.append(ligacoes);
  if (!podeEditar()) {
    const etiqueta = el("span", "estado", NOME_ESTADO[m.e] + (m.e && m.q > 1 ? " ×" + m.q : ""));
    etiqueta.dataset.estado = m.e;
    o.append(etiqueta);
    return o;
  }
  const por = botaoDe(dentro ? "Tirar da página" : "Pôr na página", "porTirar", () => { porNaPagina(c.id, !dentro, especie); refrescarOpcao(c.id, ".porTirar"); });
  const marcas = el("div", "marcas");
  marcas.setAttribute("role", "group");
  marcas.setAttribute("aria-label", "Estado");
  for (const e of ["tenho", "quero", ""]) {
    const b = botaoDe(NOME_ESTADO[e], "", () => { marcar(c.id, e); refrescarOpcao(c.id, '[data-marca="' + e + '"]'); });
    b.dataset.marca = e;
    b.setAttribute("aria-pressed", String(m.e === e));
    marcas.append(b);
  }
  const quantidade = el("label", "quantidade", "Quantidade");
  const campo = el("input");
  campo.type = "number";
  campo.min = "1";
  campo.max = "999";
  campo.value = m.q;
  campo.disabled = !m.e;
  campo.onchange = () => {
    const q = Math.min(999, Math.max(1, Math.trunc(Number(campo.value)) || 1));
    campo.value = q;
    marcar(c.id, undefined, q);
  };
  quantidade.append(campo);
  o.append(por, marcas, quantidade);
  if (c.meu) o.append(gerir(c));
  return o;
}
/* Depois de uma alteração só muda o cartão em causa: a lista não salta. */
function refrescarOpcao(id, foco) {
  const antigo = $("dOpcoes").querySelector('.opcao[data-id="' + escapar(id) + '"]');
  if (!antigo || (janela.modo === "escolher" && $("dSo").checked && !naPaginaDe(porId.get(id), janela.especie))) { desenharJanela(); $("dFechar").focus(); return; }
  const novo = opcao(porId.get(id));
  antigo.replaceWith(novo);
  if (janela.modo === "escolher") contarOpcoes();
  const alvo = foco && novo.querySelector(foco);
  if (alvo) alvo.focus({ preventScroll: true });
}
const opcoesDe = (especie) => todasCartas().filter((c) => especiesDe(c).includes(especie)).sort(comparar);
function contarOpcoes() {
  const todas = opcoesDe(janela.especie), n = todas.filter((c) => naPaginaDe(c, janela.especie)).length;
  $("dNota").textContent = todas.length + (todas.length === 1 ? " opção, " : " opções, ") + n + (n === 1 ? " na página." : " na página.");
}
function especiesLivres() {
  const usadas = new Set(paginas.map((p) => p.e));
  return especiesConhecidas().filter((e) => !usadas.has(e));
}
function atribuir(id, especie) {
  if (!podeEditar() || !especie || paginas.some((p) => p.e === especie)) return;
  guardarOrdem(paginas.map((p) => (p.id === id && !p.e ? { ...p, e: especie } : p)));
  $("aviso").textContent = "Página atribuída a " + especie + ".";
}
function abrirAtribuir(id) {
  if (!podeEditar()) return;
  janela = { modo: "atribuir", pagina: id };
  abrirJanela();
}
function desenharJanela() {
  if (!janela) return;
  if (janela.modo === "atribuir") {
    const i = paginas.findIndex((p) => p.id === janela.pagina);
    if (!podeEditar() || i < 0 || paginas[i].e) { $("dialogo").close(); return; }
    controlos("atribuir");
    $("dTitulo").textContent = "Atribuir Pokémon à página " + (i + 1) + " do binder";
    const caixa = el("div", "novaPagina"), rotulo = el("label", "", "Pokémon"), escolha = el("select");
    escolha.id = "atribuirEspecie";
    for (const e of especiesLivres()) escolha.add(new Option(e, e));
    rotulo.append(escolha);
    const ok = botaoDe("Atribuir", "", () => {
      const id = janela.pagina, especie = escolha.value;
      $("dialogo").close();
      atribuir(id, especie);
    });
    ok.id = "atribuirSim";
    ok.disabled = !escolha.options.length;
    caixa.append(rotulo, ok);
    $("dOpcoes").replaceChildren(caixa);
    return;
  }
  if (janela.modo === "ver") {
    const c = porId.get(janela.id);
    if (!c) { $("dialogo").close(); return; }
    controlos("ver");
    $("dTitulo").textContent = c.e;
    $("dOpcoes").replaceChildren(opcao(c));
    return;
  }
  if (!podeEditar()) { $("dialogo").close(); return; }
  controlos("escolher");
  $("dTitulo").textContent = "Escolher cartas: " + janela.especie;
  const termos = simples($("dProcura").value).split(/\s+/).filter(Boolean);
  const lista = opcoesDe(janela.especie).filter((c) => (!$("dSo").checked || naPaginaDe(c, janela.especie)) && termos.every((t) => textoCarta(c).includes(t)));
  contarOpcoes();
  $("dOpcoes").replaceChildren(...lista.map(opcao));
  if (!lista.length) $("dOpcoes").append(el("p", "", "Nenhuma carta encontrada."));
}
function abrirJanela() {
  fecharMenu();
  desenharJanela();
  if (!$("dialogo").open) $("dialogo").showModal();
  $("dialogo").scrollTop = 0;
}
function abrirEscolha(especie) {
  if (!podeEditar()) return;
  janela = { modo: "escolher", especie };
  $("dProcura").value = "";
  $("dSo").checked = false;
  abrirJanela();
}

/* Ler uma ligação do Cardmarket ou do CollectHolo. A página não descarrega nada:
   tudo vem do próprio endereço e das cartas já incluídas. */
const semZeros = (n) => n.replace(/^0+(?=.)/, "");
const numeroCurto = (c) => semZeros(c.num.split("/")[0]);
const palavra = (w) => {
  const m = w.toLowerCase();
  if (m === "ex") return "ex";
  if (["v", "vmax", "vstar", "gx"].includes(m)) return m.toUpperCase();
  return w.charAt(0).toUpperCase() + w.slice(1);
};
const deSlug = (partes) => partes.filter(Boolean).map(palavra).join(" ");
function partesDe(url) {
  try { return new URL(url).pathname.split("/").filter(Boolean); } catch (e) { return []; }
}
const colecaoPorCodigo = new Map(CARTAS.filter((c) => c.cc).map((c) => [c.cc.toLowerCase(), c]));
const colecaoPorSlug = new Map(CARTAS.map((c) => [partesDe(c.url)[0], c]));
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
      data: conhecida ? conhecida.dt : "",
    };
  }
  if (em("collectholo.com")) {
    const japonesa = partes[0] === "jp";
    const resto = japonesa ? partes.slice(1) : partes;
    if (resto.length !== 2) return desconhecida;
    const [slug, ultimo] = resto;
    const caminho = (x) => partesDe(x).join("/");
    const exata = CARTAS.find((c) => caminho(c.url) === caminho(url));
    const fim = /^(\d+)-(.+)$/.exec(ultimo);
    if (!exata && !fim) return desconhecida;
    const numero = fim ? fim[1] : "";
    const carta = exata || (!japonesa && CARTAS.find((c) => partesDe(c.url)[0] === slug && numeroCurto(c) === semZeros(numero)));
    const conhecida = !japonesa && colecaoPorSlug.get(slug);
    return {
      url, carta: carta || null, nome: deSlug((fim ? fim[2] : ultimo).split("-")), numero,
      codigo: conhecida ? conhecida.cc : "", colecao: conhecida ? conhecida.c : deSlug(slug.split("-")),
      data: conhecida ? conhecida.dt : "",
    };
  }
  return desconhecida;
}
/* Endereço provável da imagem de uma carta que não está incluída. */
function palpiteImagem(codigo, numero) {
  const prefixo = IMAGENS[codigo.toLowerCase()];
  return prefixo && numero ? "https://images.collectholo.com/product/" + prefixo + "-" + semZeros(numero) + "/small.webp" : "";
}
const precoTexto = (p) => (p === null ? "" : p.toFixed(2).replace(".", ","));
const ERROS = ["eEspecie", "eNome", "ePreco", "eImg", "eUrl"];
const especiesConhecidas = () => [...new Set(todasCartas().flatMap((c) => [c.e, ...c.o]))].filter((e) => !tem(HOSPEDE, e)).sort((a, z) => a.localeCompare(z, "pt"));

function aplicarLigacao(info) {
  $("cIr").classList.add("hidden");
  if (info.erro) { $("cAviso").textContent = info.erro; return; }
  const c = info.carta;
  formulario.palpite = "";
  if (c && !formulario.id) {
    /* Uma carta já incluída não se duplica: vai-se à lista do Pokémon dela. */
    $("cAviso").textContent = "Carta já incluída nas opções de " + c.e + ".";
    $("cIr").textContent = "Ver nas opções de " + c.e;
    $("cIr").classList.remove("hidden");
    $("cIr").onclick = () => {
      abrirEscolha(c.e);
      const alvo = $("dOpcoes").querySelector('.opcao[data-id="' + escapar(c.id) + '"]');
      if (!alvo) return;
      alvo.classList.add("corresponde");
      alvo.scrollIntoView({ block: "center" });
    };
    return;
  }
  formulario.palpite = palpiteImagem(info.codigo, info.numero);
  for (const [campo, valor] of Object.entries({
    cNome: info.nome || $("cEspecie").value, cColecao: info.colecao, cCodigo: info.codigo, cNumero: info.numero, cData: info.data,
    cRaridade: "", cPreco: "", cImg: formulario.palpite, cUrl: info.url,
  })) $(campo).value = valor;
  $("cAviso").textContent = "Preço e raridade não vêm na ligação: preencha se quiser.";
  for (const e of ERROS) $(e).textContent = "";
  $("cDetalhes").open = true;
  previa();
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
  const m = id && estado.custom.find((x) => x.id === id);
  const especie = janela && janela.modo === "escolher" ? janela.especie : "";
  if (!janela) janela = { modo: "escolher", especie: "" };
  formulario = { id: id || null, palpite: "" };
  controlos("formulario");
  $("dTitulo").textContent = m ? "Editar carta" : "Adicionar carta" + (especie ? ": " + especie : "");
  $("especies").replaceChildren(...especiesConhecidas().map((e) => new Option(e, e)));
  const valores = {
    cEspecie: m ? m.especie : especie, cNome: m ? m.nome : especie, cColecao: m ? m.colecao : "", cCodigo: m ? m.codigo : "",
    cNumero: m ? m.numero : "", cData: m ? m.data : "", cRaridade: m ? m.raridade : "", cPreco: m ? precoTexto(m.preco) : "",
    cImg: m ? m.img : "", cUrl: m ? m.url : "", cLigacao: "",
  };
  for (const [campo, valor] of Object.entries(valores)) $(campo).value = valor;
  for (const e of ERROS) $(e).textContent = "";
  $("rotuloPor").classList.toggle("hidden", Boolean(m));
  $("cPor").checked = true;
  $("cAviso").textContent = "";
  $("cIr").classList.add("hidden");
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
    eEspecie: valor("cEspecie") ? "" : "Indique o Pokémon.",
    eNome: valor("cNome") ? "" : "Indique o nome da carta.",
    ePreco: !preco || /^\d{1,7}([.,]\d{1,2})?$/.test(preco) ? "" : "Indique um preço válido, por exemplo 13,95.",
    eImg: !valor("cImg") || enderecoSeguro(valor("cImg")) ? "" : "Só são aceites endereços que comecem por http ou https.",
    eUrl: !valor("cUrl") || enderecoSeguro(valor("cUrl")) ? "" : "Só são aceites endereços que comecem por http ou https.",
  };
  for (const [e, texto] of Object.entries(erros)) $(e).textContent = texto;
  if (Object.values(erros).some(Boolean)) { $("cDetalhes").open = true; return; }
  const antiga = formulario.id && estado.custom.find((x) => x.id === formulario.id);
  /* O mesmo Pokémon escrito com outras maiúsculas não cria uma espécie nova. */
  const especie = especiesConhecidas().find((e) => simples(e) === simples(valor("cEspecie"))) || valor("cEspecie");
  const m = limparPersonalizada({
    id: antiga ? antiga.id : novoId(), especie, nome: valor("cNome"), colecao: valor("cColecao"), codigo: valor("cCodigo"),
    numero: valor("cNumero"), data: valor("cData"), raridade: valor("cRaridade"), preco: preco ? Number(preco.replace(",", ".")) : null,
    img: valor("cImg"), url: valor("cUrl"),
  });
  if (antiga) estado.custom[estado.custom.indexOf(antiga)] = m;
  else {
    estado.custom.push(m);
    if ($("cPor").checked) estado.sel[m.id] = true;
  }
  aplicarPersonalizadas();
  gravar();
  aplicar();
  formulario = null;
  janela = { modo: "escolher", especie: m.especie };
  /* Uma pesquisa anterior não pode esconder a carta acabada de guardar. */
  $("dProcura").value = "";
  $("dSo").checked = false;
  desenharJanela();
  $("dFechar").focus();
}
function fecharFormulario() {
  formulario = null;
  if (!janela || !janela.especie) { $("dialogo").close(); return; }
  desenharJanela();
  $("dAdicionar").focus();
}
/* Botões Editar e Remover, com confirmação na própria página. */
function gerir(c) {
  const caixa = el("div", "gerir");
  const normal = () => {
    caixa.replaceChildren(botaoDe("Editar", "", () => abrirFormulario(c.id)), botaoDe("Remover", "", () => {
      caixa.replaceChildren(el("span", "", "Remover esta carta?"), botaoDe("Confirmar", "", () => remover(c.id)), botaoDe("Cancelar", "", normal));
      caixa.querySelector("button").focus();
    }));
  };
  normal();
  return caixa;
}
function remover(id) {
  if (!podeEditar()) return;
  estado.custom = estado.custom.filter((x) => x.id !== id);
  aplicarPersonalizadas();
  gravar();
  aplicar();
  if (janela.modo === "ver") $("dialogo").close(); else { desenharJanela(); $("dFechar").focus(); }
}

/* Gestão de páginas, só para o dono. */
function guardarOrdem(lista) {
  estado.ordem = lista.map((p) => [p.id, p.e]);
  gravar();
  aplicar();
}
function moverPagina(i, destino) {
  if (!podeEditar() || !Number.isFinite(destino)) return;
  const lista = paginas.slice();
  const d = Math.min(lista.length - 1, Math.max(0, Math.trunc(destino)));
  if (d === i) return;
  const [p] = lista.splice(i, 1);
  lista.splice(d, 0, p);
  guardarOrdem(lista);
}
function removerPagina(id) {
  if (!podeEditar()) return;
  const p = paginas.find((x) => x.id === id);
  if (!p || p.cartas.length) return;
  guardarOrdem(paginas.filter((x) => x !== p));
}
function acrescentarPagina(especie, posicao) {
  if (!podeEditar()) return;
  if (especie && paginas.some((p) => p.e === especie)) return;
  const lista = paginas.slice();
  const i = Number.isFinite(posicao) ? Math.min(lista.length, Math.max(0, Math.trunc(posicao) - 1)) : lista.length;
  lista.splice(i, 0, { id: "n" + Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36), e: especie });
  guardarOrdem(lista);
  $("aviso").textContent = "Página acrescentada na posição " + (i + 1) + ".";
}
function desenharPaginas() {
  const caixa = $("voo").querySelector('[data-parte="paginas"]');
  if (!podeEditar()) { caixa.replaceChildren(); return; }
  const rolagem = $("voo").scrollTop;
  const usadas = new Set(paginas.map((p) => p.e));
  const forma = el("div", "novaPagina");
  const escolha = el("select");
  escolha.id = "novaEspecie";
  escolha.add(new Option("Página em branco", ""));
  for (const e of especiesConhecidas()) if (!usadas.has(e)) escolha.add(new Option(e, e));
  const posicao = el("input");
  posicao.type = "number";
  posicao.id = "novaPosicao";
  posicao.min = "1";
  posicao.max = paginas.length + 1;
  posicao.value = paginas.length + 1;
  const r1 = el("label", "", "Pokémon"), r2 = el("label", "", "Posição");
  r1.append(escolha);
  r2.append(posicao);
  const juntarB = botaoDe("Acrescentar página", "", () => acrescentarPagina(escolha.value, Number(posicao.value || NaN)));
  juntarB.id = "acrescentar";
  forma.append(r1, r2, juntarB);
  const lista = el("ol", "listaPaginas");
  paginas.forEach((p, i) => {
    const li = el("li");
    li.dataset.pagina = p.id;
    const nome = el("span", "nomePagina", (i + 1) + ". " + (p.e || "Página em branco"));
    nome.append(el("small", "", p.cartas.length === 1 ? "1 carta" : p.cartas.length + " cartas"));
    const cima = botaoDe("↑", "subir", () => moverPagina(i, i - 1)), baixo = botaoDe("↓", "descer", () => moverPagina(i, i + 1));
    cima.setAttribute("aria-label", "Mover para cima");
    baixo.setAttribute("aria-label", "Mover para baixo");
    cima.disabled = i === 0;
    baixo.disabled = i === paginas.length - 1;
    const para = el("input");
    para.type = "number";
    para.min = "1";
    para.max = paginas.length;
    para.value = i + 1;
    para.setAttribute("aria-label", "Nova posição");
    const mover = botaoDe("Mover", "mover", () => moverPagina(i, Number(para.value || NaN) - 1));
    const tirar = botaoDe("Remover", "removerPagina");
    tirar.disabled = p.cartas.length > 0;
    if (tirar.disabled) tirar.title = "Só se remove uma página sem cartas escolhidas";
    tirar.onclick = () => {
      const confirmar = el("span", "confirmar", "Remover esta página?");
      const nao = botaoDe("Cancelar", "", () => confirmar.remove());
      confirmar.append(botaoDe("Confirmar", "simRemover", () => removerPagina(p.id)), nao);
      li.querySelector(".confirmar")?.remove();
      li.append(confirmar);
      nao.focus();
    };
    li.append(nome, cima, baixo, para, mover, tirar);
    if (!p.e) li.append(botaoDe("Atribuir Pokémon", "atribuir", () => abrirAtribuir(p.id)));
    lista.append(li);
  });
  caixa.replaceChildren(forma, lista);
  $("voo").scrollTop = rolagem;
}

/* Capa: as cartas que tenho atiradas para cima da mesa. As posições dependem só do id, por isso não mudam. */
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
function cartaDoMonte(c, i) {
  let semente = 2166136261;
  for (const letra of c.id) semente = Math.imul(semente ^ letra.codePointAt(0), 16777619) >>> 0;
  const acaso = sorteio(semente);
  const raiz = el("div", "monte tenho");
  /* Sequência regular com um desvio ao acaso: cobre a capa toda sem parecer uma grelha. */
  const x = (i * 0.7548776662 + (acaso() - 0.5) * 0.09 + 1.5) % 1, y = (i * 0.5698402909 + (acaso() - 0.5) * 0.09 + 1.5) % 1;
  raiz.style.left = (x * 100).toFixed(2) + "%";
  raiz.style.top = (y * 100).toFixed(2) + "%";
  raiz.style.setProperty("--r", (acaso() * 70 - 35).toFixed(1) + "deg");
  raiz.style.setProperty("--f", (0.86 + acaso() * 0.28).toFixed(2));
  raiz.style.zIndex = 1 + Math.floor(acaso() * 900);
  raiz.dataset.id = c.id;
  const img = el("img");
  img.loading = "lazy";
  img.decoding = "async";
  img.referrerPolicy = "no-referrer";
  img.alt = "";
  img.onerror = () => img.classList.add("hidden");
  img.src = c.img;
  raiz.append(img);
  return { raiz, endereco: c.img };
}
function atualizarPilha() {
  const minhas = todasCartas().filter((c) => c.img && marcaDe(c.id).e === "tenho");
  const dentro = new Set(minhas.map((c) => c.id));
  for (const [id, m] of monte) if (!dentro.has(id)) { m.raiz.remove(); monte.delete(id); }
  minhas.forEach((c, i) => {
    const m = monte.get(c.id);
    if (m && m.endereco === c.img) return;
    if (m) m.raiz.remove();
    const nova = cartaDoMonte(c, i);
    monte.set(c.id, nova);
    $("pilha").append(nova.raiz);
  });
}

/* Altura do nome do Pokémon no topo de cada folha. */
const CABECA = 30;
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
  const lados = telemovel ? 18 : lateral ? 2 * 16 : 2 * 40;
  const largura = document.querySelector("main").clientWidth - (telemovel ? 8 : 16) - lados;
  const maxColuna = Math.floor((largura - lombada - folhas * extra) / (4 * folhas));
  let coluna = maxColuna, alt;
  if (telemovel) {
    /* Sem cabeçalho, a folha e a barra de baixo têm de caber no ecrã. */
    if (estado.cabecalhoOculto) {
      const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) + parseFloat(getComputedStyle(document.body).paddingBottom);
      const cabe = Math.floor((window.innerHeight - folga - ($("barraPaginas").offsetHeight || 68) - 63) / ROWS);
      coluna = Math.min(coluna, Math.floor((cabe - 62) * 63 / 88) + 6);
    }
    alt = Math.ceil((coluna - 6) * 88 / 63) + 62;
    coluna = Math.max(56, coluna);
  } else {
    const rodape = 0;
    const folga = parseFloat(getComputedStyle(document.querySelector("main")).paddingTop) - 8;
    const altura = window.innerHeight - alturaCabecalho() - rodape - 18 - 38 - folga;
    const linha = Math.max(150, Math.floor((altura - CABECA - (lateral ? 38 : 47)) / ROWS));
    coluna = Math.min(maxColuna, Math.floor((linha - 8) * 63 / 88) + 8);
    alt = Math.floor((coluna - 8) * 88 / 63) + 8;
  }
  $("livro").style.setProperty("--col", coluna + "px");
  $("livro").style.setProperty("--alt", alt + "px");
  /* A capa e a contracapa têm o tamanho de uma folha. */
  const larguraFolha = 4 * coluna + (telemovel ? 19 : lateral ? 26 : 37);
  let alturaFolha = ROWS * alt + CABECA + (telemovel ? 33 : lateral ? 38 : 47);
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
  if (semana < semanaIso(DATA_PRECOS)) return;
  const ponto = estado.historico.find((h) => semanaIso(h.date) === semana);
  if (ponto && ponto.value === valor) return;
  /* Na semana dos preços o ponto de partida já vem na página: só se guarda se for diferente. */
  if (!ponto && semana === semanaIso(DATA_PRECOS) && valor === VALOR_INICIAL) return;
  if (ponto) ponto.value = valor; else estado.historico.push({ date: hoje, value: valor });
  gravar();
}

/* Um ponto por semana: o da página e depois os guardados. */
const VALOR_INICIAL = Math.round(CARTAS.reduce((n, c) => n + (tem(TENHO, c.id) ? (c.p || 0) * TENHO[c.id] : 0), 0) * 100) / 100;
function serie() {
  const porSemana = new Map([[semanaIso(DATA_PRECOS), { date: DATA_PRECOS, value: VALOR_INICIAL }]]);
  for (const h of [...estado.historico].sort((a, z) => a.date.localeCompare(z.date))) {
    if (semanaIso(h.date) >= semanaIso(DATA_PRECOS)) porSemana.set(semanaIso(h.date), { date: h.date, value: h.value });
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
  const paginasAbertas = item === $("menuPaginas");
  $("voo").classList.toggle("medio", paginasAbertas);
  if (paginasAbertas) desenharPaginas();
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

/* Ligações aos controlos */
for (const id of ["setaAnterior", "bAnterior", "cantoAnterior"]) $(id).onclick = () => virar(-1);
for (const id of ["setaSeguinte", "bSeguinte"]) $(id).onclick = () => virar(1);
$("bPrimeira").onclick = () => irPagina(0);
$("capa").onclick = (ev) => {
  const carta = ev.target.closest(".monte");
  const i = carta ? folhas.findIndex((f) => f.cartas.some((c) => c.id === carta.dataset.id)) : -1;
  if (i >= 0) irPagina(i + 1); else virar(1);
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
for (const id of ["fColecao", "fEstado"]) $(id).addEventListener("change", aplicar);
$("procura").addEventListener("input", aplicar);
$("menuLimpar").onclick = () => $("limpar").onclick();
$("limpar").onclick = () => {
  for (const id of ["procura", "fColecao", "fEstado"]) $(id).value = "";
  $("aviso").textContent = "";
  aplicar();
};

document.querySelector("main").addEventListener("click", (ev) => {
  const botao = ev.target.closest("button[data-acao]");
  if (!botao) return;
  const raiz = botao.closest(".bolsa"), id = raiz.dataset.id;
  if (botao.dataset.acao === "estado") {
    marcar(id, ESTADOS[(ESTADOS.indexOf(marcaDe(id).e) + 1) % ESTADOS.length]);
    const u = [...bolsas.values()].find((x) => x.raiz === raiz);
    if (u && u.raiz.isConnected) u.botao.focus({ preventScroll: true });
    return;
  }
  janela = { modo: "ver", id };
  abrirJanela();
});

$("dProcura").addEventListener("input", desenharJanela);
$("dSo").addEventListener("change", desenharJanela);
$("dAdicionar").onclick = () => abrirFormulario(null);
$("novaCarta").onclick = () => { fecharMenu(); janela = null; abrirFormulario(null); };
$("dForm").addEventListener("submit", guardarFormulario);
$("cCancelar").onclick = fecharFormulario;
$("cImg").addEventListener("input", previa);
const lerFormulario = () => aplicarLigacao(lerLigacao($("cLigacao").value));
$("cPreencher").onclick = lerFormulario;
$("cLigacao").addEventListener("paste", () => setTimeout(lerFormulario, 0));
$("cLigacao").addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter") return;
  ev.preventDefault();
  lerFormulario();
});
/* Escape no formulário volta às cartas, sem fechar a janela. */
$("dialogo").addEventListener("cancel", (ev) => {
  if (!formulario || !janela || !janela.especie) return;
  ev.preventDefault();
  fecharFormulario();
});
$("dFechar").onclick = () => $("dialogo").close();
/* Um clique fora da caixa acerta no próprio elemento dialog. Escape é tratado pelo navegador. */
$("dialogo").addEventListener("click", (ev) => { if (ev.target === $("dialogo") && !formulario) $("dialogo").close(); });
$("dialogo").addEventListener("close", () => { janela = null; formulario = null; });

$("exportar").onclick = () => {
  const ligacao = el("a");
  ligacao.href = URL.createObjectURL(new Blob([JSON.stringify(estado, null, 1)], { type: "application/json" }));
  ligacao.download = "binder_bulk2_copia.json";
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
  try {
    const lido = JSON.parse(await ficheiro.text());
    dados = lido && lido.binder === CHAVE ? limparEstado(lido) : null;
  } catch (e) { dados = null; }
  $("ficheiro").value = "";
  if (!dados) {
    $("aviso").textContent = "Este ficheiro não é uma cópia válida. Nada foi alterado.";
    return;
  }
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

/* Estado como lista de elementos: "tipo:id" para valor. A ordem das páginas é um só elemento. */
function elementos(e) {
  const itens = new Map();
  for (const [k, v] of Object.entries(e.sel)) itens.set("p:" + k, v);
  for (const [k, v] of Object.entries(e.marca)) itens.set("s:" + k, { e: v.e, q: v.q });
  if (e.ordem) itens.set("g:ordem", e.ordem);
  for (const m of e.custom) itens.set("c:" + m.id, m);
  for (const h of e.historico) itens.set("h:" + semanaIso(h.date), { date: h.date, value: h.value });
  return itens;
}
/* Forma de comparar dois valores. Num ponto do gráfico só conta o valor. */
const assinar = (chave, v) => JSON.stringify(chave.startsWith("h:") && v ? v.value : v);
const assinaturas = (e) => new Map([...elementos(e)].map(([k, v]) => [k, assinar(k, v)]));

const novoId = () => "u" + (Date.now() * 1000 + Math.floor(Math.random() * 1000));

let mods = limparMods(estado.mod);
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
    if (!ITEM.test(k)) continue;
    const temLocal = locais.has(k) || Boolean(mods[k]);
    const aqui = temLocal ? { t: mods[k] || 0, v: locais.has(k) ? locais.get(k) : null } : null;
    const r = remoto[k];
    const la = r && typeof r === "object" && Number.isFinite(r.t) ? { t: r.t, v: r.v === undefined ? null : r.v } : null;
    let ganha;
    if (!aqui || !la) ganha = aqui || la;
    else if (aqui.t !== la.t) ganha = aqui.t > la.t ? aqui : la;
    else if (la.v === null) ganha = aqui;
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

/* Parte sincronizada do estado a partir de uma lista "tipo:id" para valor. */
function reconstruir(itens) {
  const novo = { sel: {}, marca: {}, ordem: null, custom: [], historico: [] };
  for (const k of [...itens.keys()].sort()) {
    const tipo = k[0], id = k.slice(2), v = itens.get(k);
    if (v === null || v === undefined) continue;
    if (tipo === "p") novo.sel[id] = v;
    else if (tipo === "s") novo.marca[id] = v;
    else if (tipo === "g") novo.ordem = v;
    else if (tipo === "c") novo.custom.push(v);
    else if (tipo === "h") novo.historico.push(v);
  }
  return novo;
}

/* Reconstrói o estado com o resultado da junção e volta a desenhar. */
function adotar({ final, horas, mudaLocal }) {
  mods = horas;
  estado.mod = mods;
  if (!mudaLocal) { gravar(); return; }
  const novo = { ...estado, ...reconstruir(final), mod: horas };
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
  const lista = new Map(Object.entries(itens || {}).map(([k, x]) => [k, x ? x.v : null]));
  return limparEstado({ ...preferencias(), ...reconstruir(lista), mod: {} });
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
  for (const id of ["novaCarta", "menuPaginas", "importar"]) {
    $(id).disabled = leitura;
    $(id).classList.toggle("hidden", leitura);
  }
  if (leitura && itemAberto === $("menuPaginas")) fecharVoo();
}
function fecharJanela() {
  if ($("dialogo").open) $("dialogo").close();
  janela = null;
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
  mods = limparMods(estado.mod);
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

function atualizarJanela() { if ($("dialogo").open && !formulario) desenharJanela(); }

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

html = MODELO
for marca, valor in (("__CARTAS__", linhas), ("__TENHO__", posse), ("__FISICA__", fisica), ("__PAGINAS__", folhas),
                     ("__BOLSAS__", bolsas), ("__HOSPEDE__", hospede),
                     ("__IMAGENS__", imagens), ("__DATA_PRECOS__", DATA_PRECOS)):
    html = html.replace(marca, compacto(valor))
html = html.replace("__DATA_PT__", "/".join(reversed(DATA_PRECOS.split("-"))))
sys.path.insert(0, str(PASTA.parent / "comum"))
import resumos

html = resumos.injetar(html, "bulk2")
saida = PASTA / "binder_bulk2.html"
saida.write_text(html, encoding="utf-8")
print("cartas:", len(linhas), "| tenho:", sum(posse.values()), "| páginas:", len(folhas), "| dados:", DADOS, "| bytes:", saida.stat().st_size)
