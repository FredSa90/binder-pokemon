# Binders Pokémon do Frederico

Site estático no GitHub Pages: https://fredsa90.github.io/binder-pokemon/
Repositório: FredSa90/binder-pokemon. Ramo `main` é o que está publicado. Ramo `dados` guarda as marcações sincronizadas (não editar à mão).

## O que existe

| Página publicada | Gerador | Dados |
|---|---|---|
| `pokedex.html` (Binder Pokédex, cartas japonesas IR, SIR, CHR, CSR, 1 a 1025) | `fonte/pokedex/make_binder.py` | `fonte/pokedex/cards.json`, `fonte/pokedex/species.csv` |
| `30-aniversario.html` (30th Celebration, promos com selo 30 anos e McDonald's 2026, 3x3) | `fonte/pokedex30/make_binder_30.py` | `fonte/pokedex30/cards30.json` |
| `toploaders.html` (Binder Toploaders, espelho do binder físico, 3x3) | `fonte/toploaders/make_binder_toploaders.py` | `fonte/toploaders/cards_toploaders.json`, `disposicao.json` |
| `bulk-2.html` (Bulk 2.0, uma página de 4x3 por Pokémon) | `fonte/bulk2/make_binder_bulk2.py` | `fonte/bulk2/cards_bulk2.json`, `tenho_bulk2.json`, `paginas_bulk2.json` |
| `index.html` | escrito à mão | redireciona para o último binder aberto (`localStorage["binder-ultimo"]`) |

Cada gerador escreve um HTML único, sem bibliotecas, com os dados embutidos. Nunca editar `pokedex.html`, `30-aniversario.html`, `toploaders.html` nem `bulk-2.html` à mão: alterar o gerador e publicar.

## Publicar

```
python3 fonte/publicar.py      # corre os geradores e copia para a raiz com o aviso "Nova versão disponível"
git add -A && git commit -m "..." && git push origin main
```

O GitHub Pages demora cerca de um minuto. As páginas abertas mostram "Nova versão disponível" com o botão "Atualizar".

## Regras do utilizador

- Todo o texto da interface e das respostas em português de Portugal. Sem travessões nem hífenes como pontuação. Sem itálicos.
- Não desenhar Pokémon, logótipos nem marcas oficiais. As únicas imagens são as fotos das cartas, por ligação direta ao CollectHolo (campo `imagem`), nunca copiadas para o repositório. Única exceção ao CollectHolo: uma carta acrescentada em "Adicionar carta" pode usar a foto de `assets.tcgdex.net`, também por ligação direta.
- Usar sempre o endereço exato da foto que o CollectHolo mostra em cada carta, incluindo o sufixo de versão. O endereço simplificado sem sufixo mostra por vezes outra carta.
- O utilizador prefere que o Sonnet execute e que o modelo principal reveja.
- Preços: Cardmarket, Near Mint, "a partir de", lidos através do CollectHolo. Indicar a data no rodapé.

## Funcionalidades comuns aos binders (manter em qualquer binder novo)

- Vista Binder em formato de livro (capa só com cartas ao molhe, contracapa, páginas em pares) e vista Grelha.
- Painel lateral só com estatísticas, gráfico semanal e estado da sincronização; tudo o resto no botão "Menu". Sem scroll no painel a 1440x900, 1920x1080 e 1366x768. Em ecrãs estreitos e web app: cabeçalho em cima com "Ocultar cabeçalho".
- Seletor de binder no topo (`nav.troca`). Um binder novo tem de ser acrescentado a esse seletor em TODOS os geradores e à lista de destinos válidos em `index.html`.
- Estado em `localStorage` com chave própria por binder (`binder-pokedex-v1`, `binder-30-v1`, `binder-toploaders-v1`, `binder-bulk2-v1`). Um binder novo usa uma chave nova.
- Sincronização automática pela API de conteúdos do GitHub: ficheiro `sync/<nome>.json` no ramo `dados`, um por binder. Junção por item, vence a alteração mais recente. A chave de acesso é colada pelo utilizador na página e fica em `localStorage["binder-sync-chave"]`; nunca pedir a chave na conversa, nunca a escrever em ficheiros nem em registos.
- Modo de leitura: sem chave válida a página mostra o estado do dono e não permite editar. Só edita quem tem a chave.
- Bloco "Todos os binders" no fundo do painel (`fonte/comum/resumos.py`, injetado por todos os geradores): "Valor total", "Pokédex tenho/1025", "30.º Aniversário tenho/total" (binder inteiro, com promos, mesmo com a vista "sem promos"), "Toploaders" e "Bulk 2.0" só com o número de cartas. "…" e "Valor total (parcial)" enquanto faltar o resumo de algum binder.
  - Cada binder chama `TODOS.meu({ tenho, total, valor })` em `resumo()` com os números do painel. Fica em `localStorage["binder-resumos"]` e no item `r:resumo` do respetivo `sync/<nome>.json` (`{t, v:{tenho,total,valor,dados}}`; `t` é a última alteração das marcas, `dados` a geração da página). Vence o mais recente. Ao abrir, a página lê uma vez os ficheiros dos outros três.
  - A junção ignora `r:`. Uma página antiga ainda aberta apaga o item ao gravar; a próxima abertura com chave do binder volta a escrevê-lo.
  - O resumo de um binder só chega aos outros aparelhos depois de o dono abrir esse binder com a chave.
- "Adicionar carta" colando a ligação do Cardmarket ou do CollectHolo; "Exportar cópia" e "Importar cópia".
  Para cartas não incluídas, imagem, preço e raridade vêm da TCGdex (`api.tcgdex.net`, fotos em `assets.tcgdex.net`), porque o CollectHolo e o Cardmarket não permitem leitura a partir de outra página (sem CORS).
  O preço é o mais baixo do Cardmarket em qualquer estado e idioma (não é o Near Mint). Sem foto na TCGdex, tenta a foto provável do CollectHolo e pede confirmação.

## Binder Toploaders

- Disposição fixa: `fonte/toploaders/disposicao.json` diz que carta está em cada página e bolsa (1 a 9, por linhas; `null` é bolsa vazia). O identificador de cada carta é a posição (`tl-pagina-bolsa`), e é um rótulo estável de origem: mudar a carta de bolsa em `disposicao.json` muda o identificador e a marca não a acompanha. A posição que se vê vem da disposição guardada no estado.
- Todas as cartas contam como "Tenho" até o dono as desmarcar. O dono adiciona cartas pelo "+" de cada bolsa vazia ou pelo Menu (escolhe página e bolsa), e pode removê-las.
- Mover (só com chave, na vista Binder, todas as cartas): arrastar com o rato para uma bolsa das folhas abertas, ou "Mover" na ficha e tocar na bolsa de destino (Esc ou "Cancelar" desiste). Bolsa vazia recebe a carta, ocupada troca. O identificador `tl-pagina-bolsa` e as marcas não mudam; `disp.pos` guarda o lugar das originais só quando difere do ficheiro.
- Páginas: o Menu tem "Acrescentar página", "Remover página" (só vazias) e "Ordenar páginas". A disposição (`estado.disp`: `ordem` com identificadores de página `p1`... do ficheiro, `n...` novas, `a...` automáticas, e `pos` das cartas adicionadas e das originais movidas) fica em `localStorage` e em `sync/toploaders.json` (item `d:disp`); vence inteira a alteração mais recente, as marcas juntam por item. Sem `disp` vale o ficheiro. Uma página nova em `disposicao.json` com cartas aparece no fim.
- Dados: `python3 fonte/toploaders/juntar.py` junta os `dados_collectholo_*.json` em `cards_toploaders.json` por página e bolsa. Depois publicar. A data dos preços é `DATA_PRECOS` no gerador.
- Em `cards_toploaders.json`, `pagina` é a página do binder e a ligação da carta está em `ligacao`.
- Sincronização em `sync/toploaders.json`.
- "Escolher cartas" (só com chave, na vista Binder): aparece no topo das páginas em que todas as cartas são do mesmo Pokémon com catálogo (pelo nome da carta, também nas japonesas). Lista todas as opções da espécie, da mais antiga para a mais recente; tocar põe a carta na primeira bolsa vazia da página (carta adicionada, "Tenho", com `cat` e `raridade`) ou tira a que foi posta assim. Página cheia: continua na seguinte do mesmo Pokémon ou numa nova logo a seguir. Uma página vazia tem "Atribuir Pokémon" (guardado em `disp.esp`).
- Catálogo: `fonte/toploaders/catalogo_toploaders.json` (mesmo esquema de `cards_bulk2.json`, pode não existir) mais todas as espécies de Kanto (dex 1 a 151) de `fonte/bulk2/cards_bulk2.json`, só inglesas, sem repetir ids. Uma carta com vários Pokémon cuja espécie principal não é de Kanto entra pela de Kanto. `CATALOGO_TOPLOADERS=<ficheiro>` indica outro para ensaios; não publicar uma página de ensaio.

## 30.º Aniversário: secção McDonald's 2026

- 15 cartas (`M26|1` a `M26|15`, coleção "McDonald's Collection 2026"). Contam nos totais e, como são promos, saem na vista "sem promos".
- `SECCOES_A_PARTE` no gerador: na vista Binder a secção começa em página nova, depois de uma página em branco. Na Grelha tem só o cabeçalho e com filtros as cartas aparecem seguidas. As cartas adicionadas ficam antes da página em branco.

## O que o Bulk 2.0 tem de diferente

- Catálogo (`cards_bulk2.json`): cartas inglesas de todos os 151 Pokémon de Kanto (dex 1 a 151) e das espécies de outras gerações que o dono já tinha. Nidoran aparece como "Nidoran ♀" e "Nidoran ♂", como no CollectHolo. Preços das cartas acrescentadas a 02/01/2027 (as 104 espécies que faltavam e duas cartas de Gyarados de trainer kit) lidos nesse dia; os restantes a 29/12/2026 (`DATA_PRECOS`, que também marca o início do gráfico).
- Os dados vêm de `collectholo.com/api/products/search?pokemon=<dex>&type=cards&ja=0&zh=0&page=N&pageSize=100&sort=release_date`, pedida a partir de uma página do próprio site. Fotos que não são de `images.collectholo.com` (imagem genérica do site) ficam em branco.

- Páginas de 4 colunas por 3 linhas, uma por Pokémon, com o nome no topo. `paginas_bulk2.json` dá a ordem inicial (espelha o binder físico); as páginas sem espécie ficam em branco.
- Cada página mostra só as cartas escolhidas, da mais antiga para a mais recente. À partida são as de `tenho_bulk2.json` (duas entradas com a mesma posição são duas cópias numa só bolsa, "×2"; posições diferentes são bolsas diferentes). Mais de 12 continuam numa folha "Pokémon, 2 de 2". O programa nunca escolhe cartas pelo dono.
- "Escolher cartas" (só com chave) lista todas as opções do Pokémon no catálogo: pôr ou tirar da página, "Tenho", "Quero" ou sem estado, e quantidade.
- Uma carta com vários Pokémon (`outras_especies` no catálogo) é opção em todos e fica na página onde o dono a puser.
- Uma espécie sem página cuja carta está na página de outro Pokémon (Snorlax Doll na do Snorlax) não ganha página: as suas opções aparecem na lista desse Pokémon.
- Uma página em branco pode receber um Pokémon ("Atribuir Pokémon").
- Menu "Páginas" (só com chave): acrescentar, mover e remover páginas sem cartas.
- Sincronização em `sync/bulk2.json`: `p:<id>` (na página), `s:<id>` (estado e quantidade), `g:ordem` (ordem das páginas), `c:<id>` (cartas adicionadas), `h:<semana>`. Só se guarda o que difere dos dados, por isso atualizar `tenho_bulk2.json` chega a quem não alterou essa carta.
- Ensaio: `python3 fonte/bulk2/make_binder_bulk2.py fonte/bulk2/ensaio` (ou `BULK2_DADOS=...`). Sem os dados reais, `publicar.py` avisa e salta este binder. Não publicar um `bulk-2.html` de ensaio.
- Ao reler preços, atualizar `DATA_PRECOS` no gerador.

## Criar um binder novo

1. Pedir ao utilizador a ligação da coleção no CollectHolo (por exemplo `https://www.collectholo.com/sets/<coleção>`) e o âmbito: que cartas entram, quantas bolsas por página (o Pokédex usa 4x4, o 30.º Aniversário usa 3x3), filtros ou contagens específicas.
2. Abrir a página no Chrome do utilizador (as imagens e o CollectHolo não são acessíveis a partir do ambiente de trabalho). Extrair por script na página: nome, número, preço, endereço exato da foto e ligação da carta. A raridade não vem na lista da coleção: lê-se na página de cada carta. Trazer os dados em blocos pequenos e confirmar com uma soma de verificação calculada na página e repetida no ambiente de trabalho.
3. Guardar os dados em `fonte/<binder>/cards_<binder>.json` e copiar `fonte/pokedex30/make_binder_30.py` como base (um bolso por carta). Para um binder por Pokémon com várias opções por bolsa, a base é `fonte/pokedex/make_binder.py`.
4. Ajustar título, chave de `localStorage`, ficheiro de sincronização, páginas, filtros e estatísticas. Acrescentar o binder a `BINDERS` em `fonte/publicar.py` e em `fonte/comum/resumos.py` (com as chamadas `TODOS.meu`, `TODOS.confirmado`, `TODOS.paraEnviar` e `resumos.injetar`, como nos outros geradores), ao seletor `nav.troca` de todos os geradores e a `index.html`.
5. Verificar com Playwright (fotos e API do GitHub simuladas): sem erros de página, sem scroll no painel, modo de leitura sem controlos de edição, sincronização com uma escrita e uma leitura.
6. Publicar e confirmar online no Chrome do utilizador que as fotos carregam.

## Pendentes conhecidos

- Atualização semanal dos preços (o gráfico só reflete o mercado quando os preços são relidos e publicados).
- Mawile (Ascended Heroes 246/217) e Shroodle (Mega Evolution 149/132) inglesas por acrescentar ao Binder Pokédex.
- Data e preço de compra por carta.
