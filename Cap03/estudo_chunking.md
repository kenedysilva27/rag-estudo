# Chunking em RAG: `chunk_size` e `chunk_overlap`

Notas de estudo baseadas no [app.py](app.py) deste capítulo, que usa `chunk_size=800` e `chunk_overlap=150`.

## Resumo em uma frase

Não existe regra fixa: existe um trade-off entre **precisão** e **contexto**, um ponto de partida comum e um jeito de **medir** qual valor funciona para os seus documentos.

## A unidade de medida

No `RecursiveCharacterTextSplitter`, `chunk_size` e `chunk_overlap` são contados em **caracteres**, não em palavras nem em tokens.

Em português, 800 caracteres dão mais ou menos 120 a 150 palavras, cerca de um ou dois parágrafos.

Para contar em tokens, use `RecursiveCharacterTextSplitter.from_tiktoken_encoder(...)`. Isso ajuda quando você precisa controlar o custo do prompt ou o limite de tokens de um modelo.

## `chunk_size`: o trade-off

| Chunks pequenos (~200–400) | Chunks grandes (~1500–3000) |
|---|---|
| Busca precisa: cada vetor representa uma ideia | Cada vetor mistura várias ideias, e a busca fica menos precisa |
| Cada chunk pode perder contexto ("esta etapa"... qual etapa?) | Mais contexto dentro de cada chunk |
| Precisa de um `k` maior para dar texto suficiente ao modelo | Poucos chunks já enchem o prompt |

## `chunk_overlap`: para que serve

O overlap repete o final de um chunk no começo do próximo. Assim, se uma frase for cortada no meio, ela aparece inteira em pelo menos um dos dois chunks.

- Regra prática: **10 a 20% do `chunk_size`**. No `app.py`, 150 de 800 dá cerca de 19%.
- Acima de ~25%, o overlap passa a gerar mais conteúdo duplicado do que ajuda.

## Pontos de partida por tipo de documento

| Tipo de documento | Ponto de partida |
|---|---|
| Texto geral (relatórios, artigos, manuais) | 500–1000 caracteres, overlap de 10–20% |
| Itens curtos e independentes (FAQ, descrições de produto) | Chunks pequenos, ou um chunk por item |
| Explicações técnicas longas, textos jurídicos | 1000–2000, porque o sentido depende do texto ao redor |

## Limites que existem de verdade

- **Modelo de embedding:** o `text-embedding-3-small` aceita até 8191 tokens por chunk. Com tamanhos normais, você não chega nesse limite.
- **Tamanho do prompt:** entram no prompt cerca de `chunk_size × k` caracteres. Com 800 × 3, são uns 2.400 caracteres. Se você aumentar os dois, cada pergunta fica mais cara.

## Como escolher na prática

1. Escreva umas 10 perguntas cuja resposta você sabe que está no PDF.
2. Para cada configuração (por exemplo, 400/60, 800/150 e 1500/200), veja se o `similarity_search` traz o chunk que contém a resposta.
3. Fique com a configuração que acerta mais vezes. Mude **um parâmetro de cada vez**.

### Exercício com o PDF deste projeto

O PDF tem 6 páginas. Com 800/150, ele vira 21 chunks.

- [ ] Rodar 400/60, 800/150 e 1500/200 com as mesmas perguntas
- [ ] Anotar, para cada configuração, quantas perguntas trouxeram o chunk certo no top-3
- [ ] Anotar aqui qual configuração ganhou e por quê

| Configuração | Nº de chunks | Acertos no top-3 (de 10) | Observações |
|---|---|---|---|
| 400 / 60 | | | |
| 800 / 150 | 21 | | |
| 1500 / 200 | | | |

## Por que o splitter se chama *Recursive*

Ele tenta cortar primeiro no ponto mais natural: parágrafo (`\n\n`), depois linha (`\n`), depois espaço. Só passa para o próximo separador se o pedaço ainda estiver grande demais. Por isso o texto tende a quebrar em lugares que fazem sentido.

Passar `separators=['/']`, como numa versão anterior do `app.py`, desliga esse comportamento: o texto só pode ser cortado onde houver `/`, e os chunks saem muito maiores que o `chunk_size` (no PDF deste projeto, chegaram a 1561 caracteres com `chunk_size=200`).

## Outras estratégias de chunking

- **Tamanho fixo** (o que o `app.py` usa): simples e previsível.
- **Por estrutura do documento:** títulos, seções, Markdown, HTML. Cada chunk respeita uma unidade de sentido do documento.
- **Semântico:** corta onde o assunto muda, comparando embeddings de frases vizinhas.

## Como avaliar se o chunking está bom

Avaliar a busca e a geração separadamente:

- **Busca:** o chunk certo aparece no top-k? Métricas: hit rate, recall@k.
- **Geração:** a resposta é fiel ao contexto e não inventa nada? Isso é chamado de *faithfulness* ou *groundedness*.

Se a busca não traz o chunk certo, nenhum prompt resolve. Por isso vale começar pela busca.
