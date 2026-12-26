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

## Como responder em uma entrevista

O entrevistador quer ver três coisas:

1. Você sabe que não existe número mágico.
2. Você entende o trade-off.
3. Você escolheria os valores **medindo**, não chutando.

### Resposta em português (~1 minuto)

> "Não existe um valor universal. Depende do tipo de documento, das perguntas e do modelo de embedding.
>
> O trade-off é precisão versus contexto. Chunks menores deixam a busca mais precisa, porque cada vetor representa uma ideia só, mas podem perder contexto. Chunks maiores mantêm mais contexto, mas o embedding mistura vários assuntos, a busca fica menos precisa e cada chunk ocupa mais espaço no prompt.
>
> O overlap garante que uma ideia cortada na fronteira entre dois chunks apareça inteira em pelo menos um deles. Um ponto de partida comum é de 10 a 20% do tamanho do chunk.
>
> Na prática, eu começo com algo entre 500 e 1000 caracteres e 10–20% de overlap para texto geral. Depois ajusto com um conjunto de avaliação: perguntas em que eu sei qual trecho tem a resposta. Meço se a busca traz esse trecho e mudo um parâmetro de cada vez. No meu projeto de RAG eu usei 800 caracteres com overlap de 150 e testei outros tamanhos com as mesmas perguntas."

### Answer in English (~1 minute)

> "There's no universal value. It depends on the documents, the type of questions, and the embedding model.
>
> The trade-off is precision versus context. Smaller chunks give more precise retrieval, because each vector represents a single idea, but they can lose context. Larger chunks keep more context, but the embedding mixes several topics, so retrieval gets less precise, and each chunk takes more space in the prompt.
>
> Overlap makes sure an idea that's cut at a chunk boundary still appears complete in at least one chunk. A common starting point is 10 to 20 percent of the chunk size.
>
> In practice, I start with something like 500 to 1000 characters and 10–20% overlap for general text. Then I tune it with an evaluation set: questions where I know which passage holds the answer. I measure whether retrieval brings back that passage, and I change one parameter at a time. In my RAG project I used 800 characters with 150 overlap, and I tested other sizes against the same questions."

**Atenção:** a última frase só vale se você fizer o exercício acima antes da entrevista, porque podem perguntar o que você descobriu.

## Perguntas de follow-up

**"Caracteres ou tokens?"**
O `RecursiveCharacterTextSplitter` conta caracteres por padrão. Dá para dividir por tokens com `from_tiktoken_encoder` quando é preciso controlar o custo do prompt ou o limite de tokens de um modelo.

**"Por que *Recursive*?"**
Ele tenta cortar primeiro no ponto mais natural: parágrafo (`\n\n`), depois linha (`\n`), depois espaço. Só passa para o próximo separador se o pedaço ainda estiver grande demais. Por isso o texto tende a quebrar em lugares que fazem sentido.

**"Que outras formas de chunking existem além do tamanho fixo?"**
- Por estrutura do documento: títulos, seções, Markdown, HTML.
- Semântico: corta onde o assunto muda, comparando embeddings de frases vizinhas.

**"Como você sabe se o seu RAG está bom?"**
Avaliando a busca e a geração separadamente:
- **Busca:** o chunk certo aparece no top-k? Métricas: hit rate, recall@k.
- **Geração:** a resposta é fiel ao contexto e não inventa nada? Isso também é chamado de *faithfulness* ou *groundedness*.

**Dica:** "depende, o trade-off é este, e eu mediria assim", junto com um exemplo real do seu projeto, já é uma resposta de nível sênior.
