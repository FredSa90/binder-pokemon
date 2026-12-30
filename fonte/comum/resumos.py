"""Bloco "Todos os binders" do painel lateral, igual nos quatro binders.

Cada binder calcula o seu resumo com os números do próprio painel (TODOS.meu, chamado em resumo()),
guarda-o em localStorage["binder-resumos"] e no item "r:resumo" do seu ficheiro de sincronização.
Os resumos dos outros binders são lidos dos respetivos ficheiros, uma vez ao abrir.
"""
import json
import time

# identificador, nome no bloco, ficheiro no ramo "dados", mostra o total do binder
BINDERS = [
    ["pokedex", "Pokédex", "sync/pokedex.json", True],
    ["30", "30.º Aniversário", "sync/30-aniversario.json", True],
    ["toploaders", "Toploaders", "sync/toploaders.json", False],
    ["bulk2", "Bulk 2.0", "sync/bulk2.json", False],
]

CSS = """/* Todos os binders */
#todos { display:flex; flex-direction:column; min-width:0; }
#todos h2 { margin:0; }
body.lateral #todos { margin-top:auto; }
body.lateral #todos ~ .sincMini { margin-top:0; }
body.lateral #todos .linha { height:18px; }
body.lateral #todos .rot { font-size:10px; }
body.lateral #todos .val { font-size:13px; }
body.cabecalho-topo #todos { order:1; flex:1 1 100%; flex-direction:row; flex-wrap:wrap; gap:4px; align-items:center; }
body.cabecalho-topo #todos h2 { margin:0 2px 0 0; }
@media (max-height:820px) { body.lateral #todos .linha { height:17px; } }
/* Telemóvel: sem caixas e com letra mais pequena, para o cabeçalho crescer o menos possível */
@media (max-width:640px) {
  body.cabecalho-topo #todos { gap:0 10px; line-height:15px; }
  body.cabecalho-topo #todos h2 { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  body.cabecalho-topo #todos .linha { background:none; border:0; padding:0; gap:4px; }
  body.cabecalho-topo #todos .rot { font-size:9px; letter-spacing:0; }
  body.cabecalho-topo #todos .val { font-size:11.5px; }
}
"""

JS = r"""/* Resumo dos quatro binders */
const TODOS = (() => {
  const LISTA = __LISTA__, EU = "__EU__", GERADO = __GERADO__;
  const CHAVE_RESUMOS = "binder-resumos", ITEM_RESUMO = "r:resumo";
  let atual = null, tRemoto = 0, memoria = {};
  const numero = (n) => typeof n === "number" && Number.isFinite(n) && n >= 0;
  /* Um resumo é { t, v }: t é a hora da última alteração das marcas, v.dados a geração da página que o calculou. */
  const valido = (r) => (r && typeof r === "object" && numero(r.t) && r.v && numero(r.v.tenho) && numero(r.v.valor) && numero(r.v.dados) ? r : null);
  /* Positivo se "a" é mais recente do que "z". */
  const comparar = (a, z) => a.t - z.t || a.v.dados - z.v.dados;
  const iguais = (a, z) => a.v.tenho === z.v.tenho && a.v.total === z.v.total && a.v.valor === z.v.valor;

  function ler() {
    try {
      const dados = JSON.parse(localStorage.getItem(CHAVE_RESUMOS));
      if (dados && typeof dados === "object") memoria = { ...memoria, ...dados };
    } catch (e) { /* sem armazenamento fica o que está em memória */ }
    return memoria;
  }
  /* Guarda se for pelo menos tão recente como o guardado, ou sempre quando confirmado com o remoto. */
  function guardar(id, r, sempre) {
    const antes = valido(ler()[id]);
    if (antes && !sempre && comparar(r, antes) < 0) return;
    if (antes && !comparar(r, antes) && iguais(r, antes)) return;
    memoria = { ...memoria, [id]: r };
    try { localStorage.setItem(CHAVE_RESUMOS, JSON.stringify(memoria)); } catch (e) { /* fica em memória */ }
  }
  /* Os pontos do gráfico ("h:") não contam: registar o valor da semana não é alterar as marcas. */
  const ultima = (pares) => Math.max(0, ...pares.filter(([k, t]) => k !== ITEM_RESUMO && !k.startsWith("h:") && numero(t)).map(([, t]) => t));
  const meuResumo = () => atual && { t: modoEdicao ? ultima(Object.entries(mods)) : tRemoto, v: { ...atual, dados: GERADO } };

  function desenhar() {
    const guardados = ler(), altura = $("cabecalho").offsetHeight;
    let soma = 0, faltam = false;
    for (const [id, , , comTotal] of LISTA) {
      /* A linha deste binder mostra sempre o que o painel mostra. */
      const r = id === EU ? meuResumo() : valido(guardados[id]);
      $("todos-" + id).textContent = r ? String(r.v.tenho) + (comTotal ? "/" + r.v.total : "") : "…";
      if (r) soma += r.v.valor; else faltam = true;
    }
    $("todosValor").textContent = euros(Math.round(soma * 100) / 100);
    $("todosRotulo").textContent = faltam ? "Valor total (parcial)" : "Valor total";
    if (!usaLateral() && $("cabecalho").offsetHeight !== altura) dimensionar();
  }

  /* Uma leitura por ficheiro ao abrir. Qualquer falha fica em silêncio. */
  async function lerOutros() {
    if (semRede()) return;
    await Promise.all(LISTA.filter((b) => b[0] !== EU).map(async ([id, , ficheiro]) => {
      try {
        const url = "https://api.github.com/repos/" + SYNC.owner + "/" + SYNC.repo + "/contents/" + ficheiro;
        const resposta = await pedir(chaveRecusada ? "" : lerChave(), null, url);
        if (!resposta.ok) return;
        const r = valido(JSON.parse(deBase64((await resposta.json()).content)).itens[ITEM_RESUMO]);
        if (r) guardar(id, r);
      } catch (e) { /* fica o resumo que já havia */ }
    }));
    desenhar();
  }

  window.addEventListener("storage", (ev) => {
    if (ev.key !== CHAVE_RESUMOS && ev.key !== null) return;
    memoria = {};
    desenhar();
  });

  return {
    /* Chamado por resumo() com os números do painel. */
    meu(v) {
      atual = v;
      /* A hora das marcas só fica registada depois de gravar(): guarda-se no fim da alteração em curso. */
      queueMicrotask(() => { guardar(EU, meuResumo()); desenhar(); });
    },
    /* O estado mostrado acabou de ser comparado com o ficheiro deste binder. */
    confirmado(itens) {
      tRemoto = ultima(Object.entries(itens).map(([k, x]) => [k, x && x.t]));
      if (!atual) return;
      const meu = meuResumo(), la = valido(itens[ITEM_RESUMO]);
      guardar(EU, !modoEdicao && la && comparar(la, meu) > 0 && iguais(la, meu) ? la : meu, true);
      desenhar();
    },
    /* Item a incluir na escrita do ficheiro e se, só por ele, é preciso escrever. */
    paraEnviar(itens) {
      const meu = meuResumo(), la = valido(itens[ITEM_RESUMO]);
      if (!meu) return { item: la, mudou: false };
      if (la && comparar(la, meu) > 0) return { item: la, mudou: false };
      return { item: meu, mudou: !la || la.t !== meu.t || !iguais(la, meu) };
    },
    lerOutros,
  };
})();
"""


def _trocar(texto, antes, depois):
    assert texto.count(antes) == 1, "resumos: esperava uma vez " + repr(antes)
    return texto.replace(antes, depois)


def injetar(html, eu):
    """Acrescenta o bloco a um binder já montado."""
    linhas = ['    <h2 class="subtitulo2">Todos os binders</h2>',
              '    <div class="linha" title="Soma do valor das cartas que tenho nos binders com resumo">'
              '<span class="rot" id="todosRotulo">Valor total</span><span class="val chave"><b id="todosValor">…</b></span></div>']
    linhas += ['    <div class="linha"><span class="rot">%s</span><span class="val"><b id="todos-%s">…</b></span></div>' % (nome, ident)
               for ident, nome, _, _ in BINDERS]
    bloco = '  <section id="todos" aria-label="Todos os binders">\n' + "\n".join(linhas) + "\n  </section>\n"
    js = (JS.replace("__LISTA__", json.dumps(BINDERS, ensure_ascii=False, separators=(",", ":")))
          .replace("__EU__", eu).replace("__GERADO__", str(int(time.time()))))
    html = _trocar(html, "</style>", CSS + "</style>")
    html = _trocar(html, '  <p class="sincMini">', bloco + '  <p class="sincMini">')
    html = _trocar(html, "guardado = JSON.parse(JSON.stringify(estado));\n", js + "\nguardado = JSON.parse(JSON.stringify(estado));\n")
    return _trocar(html, "\nsincronizar();\n</script>", "\nsincronizar().then(TODOS.lerOutros);\n</script>")
