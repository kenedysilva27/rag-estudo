# Workflow para deploy eficiente de LLM e RAG

Resumo de estudo sobre o workflow de deploy, continuação de [LLMOps](estudo_llmops.md). Cada etapa tem uma seção "No meu projeto", que liga a ideia ao RAG do [app.py](app.py).

## A ideia geral

Colocar um LLM com RAG em produção exige um fluxo de trabalho organizado, para que o sistema seja rápido, aguente muitos usuários e seja confiável. O fluxo vai da preparação da infraestrutura até o monitoramento e a otimização contínuos, para que o sistema entregue respostas precisas e relevantes em tempo real.

## As 5 etapas

| # | Etapa | O que se decide | Exemplos de ferramentas |
|---|---|---|---|
| 1 | Infraestrutura | Onde roda o modelo e onde ficam os vetores | AWS, Google Cloud, Azure, Hugging Face Spaces, Databricks · FAISS, LanceDB, Milvus, Weaviate |
| 2 | Indexação do conhecimento | Como os documentos viram embeddings pesquisáveis | Sentence-BERT, OpenAI Embeddings · re-ranking |
| 3 | Deploy do modelo | Responder na hora (API) ou pré-calcular (batch) | FastAPI, Flask, Triton Inference Server |
| 4 | Monitoramento e otimização | Medir e reduzir custo e latência | Prometheus, Grafana, OpenTelemetry · quantização, distilação |
| 5 | Segurança e conformidade | Proteger os dados e cumprir a lei | Autenticação, autorização, criptografia · LGPD, GDPR, HIPAA |

### 1. Preparar a infraestrutura

Primeiro, escolha o ambiente de execução. Quem roda o próprio LLM precisa de **GPU** e de armazenamento otimizado para busca vetorial. Nuvens como AWS, Google Cloud e Azure, além de Hugging Face Spaces e Databricks, são comuns porque escalam e aguentam cargas pesadas.

Também é aqui que se escolhe o **banco de dados vetorial**, onde ficam os embeddings dos documentos. Exemplos: FAISS, LanceDB, Milvus e Weaviate.

**No meu projeto:**
- Como uso a API da OpenAI, **não preciso de GPU**: o modelo roda nos servidores deles. A GPU só entra se eu quiser rodar um modelo próprio (por exemplo, pelo Hugging Face ou pelo Ollama).
- O banco vetorial hoje é o `InMemoryVectorStore`, que some quando o programa termina. Para produção, eu trocaria por um destes. O FAISS é o passo mais simples, porque roda local e salva em arquivo.

### 2. Indexar e armazenar o conhecimento

No RAG, os documentos viram embeddings para permitir busca por significado (busca semântica). Isso pode ser feito com modelos como **Sentence-BERT** (local, gratuito) ou **OpenAI Embeddings** (via API, pago). Com os embeddings indexados no banco vetorial, a busca fica rápida e precisa.

**Re-ranking** melhora a qualidade: a busca vetorial traz, por exemplo, 20 candidatos, e um segundo modelo, mais preciso e mais lento, reordena esses candidatos e passa só os melhores ao LLM.

**No meu projeto:**
- É o que o `app.py` já faz: pypdf → chunks de 800/150 → `text-embedding-3-small` → banco vetorial.
- O Sentence-BERT era a opção do `HuggingFaceEmbeddings` que deixamos de lado por causa do torch.
- Ainda não tem re-ranking: os 3 chunks do `similarity_search` vão direto para o prompt.

### 3. Fazer o deploy do modelo

Duas formas principais:

| | Tempo real (inferência via API) | Batch (pré-processamento) |
|---|---|---|
| Como funciona | Cada pergunta é respondida na hora | As respostas são calculadas antes e guardadas |
| Quando usar | Perguntas livres e imprevisíveis (chatbot) | Perguntas conhecidas e repetidas (FAQ, relatórios) |
| Vantagem | Responde qualquer pergunta | Latência e custo muito menores na hora de responder |
| Ferramentas | FastAPI, Flask, Triton Inference Server | Jobs agendados + banco ou cache |

**No meu projeto:** hoje é um script que roda uma vez no terminal. O próximo passo natural para "tempo real" seria uma API com **FastAPI** (um endpoint `/perguntar`) ou uma interface com **Streamlit**. As duas carregariam o banco vetorial uma vez só, na inicialização.

#### Batch em detalhe

Batch é **fazer a predição antes e guardar o resultado para usar depois**. O que define batch é a predição ser feita antes de alguém precisar e sem ninguém esperando, **não a quantidade**. Pré-calcular 3 respostas já é batch. Costuma ser muita coisa de uma vez porque é aí que compensa.

```
[antes, uma vez: de madrugada ou quando o documento muda]
perguntas conhecidas → para cada uma: busca chunks → chama o LLM → guarda a resposta

[depois, quantas vezes for]
usuário pergunta → procura a resposta guardada → devolve na hora (sem LLM, sem custo)
```

Exemplo de script batch para o meu RAG:

```python
import json

perguntas_frequentes = [
    "Como o relatório é gerado?",
    "De onde vêm os dados?",
    "Quem analisa os KPIs?",
]

respostas = {}
for pergunta in perguntas_frequentes:
    trechos = vectorstore.similarity_search(pergunta, k=3)
    contexto = "\n\n".join(t.page_content for t in trechos)
    prompt = f"Responda usando só o contexto...\n\n{contexto}\n\nPergunta: {pergunta}"
    respostas[pergunta] = llm.invoke(prompt).content   # chama o LLM agora

with open("respostas_prontas.json", "w", encoding="utf-8") as f:
    json.dump(respostas, f, ensure_ascii=False, indent=2)
```

E na aplicação:

```python
if pergunta in respostas:
    print(respostas[pergunta])   # pronta: instantânea e sem custo
else:
    ...                          # pergunta nova: fluxo em tempo real
```

Em produção, o JSON viraria um banco de dados ou um cache como o Redis.

**Batch nem sempre é sobre perguntas.** O caso mais comum é processar muitos itens sem ninguém esperando: resumir todos os contratos, classificar os tickets do dia, gerar um texto por produto. O próprio PDF do projeto descreve um batch assim: os KPIs de cada hospital são analisados com IA e os highlights voltam num `.txt`, que depois o HTML só lê.

**Ponto fraco:** a resposta guardada fica desatualizada se o documento mudar (é preciso rodar o batch de novo), e ela não cobre perguntas novas. Por isso os sistemas costumam **misturar** batch e tempo real.

A OpenAI tem uma **Batch API** para isso: você envia um arquivo com muitos pedidos, recebe as respostas em até 24 horas e paga menos do que nas chamadas normais. Confira o desconto atual na documentação.

#### Cache semântico

O `if pergunta in respostas` acima só acerta se a pergunta for **idêntica**, letra por letra. "Como o relatório é feito?" não encontraria a resposta guardada de "Como o relatório é gerado?", mesmo sendo a mesma pergunta.

O **cache semântico** resolve isso comparando o **significado**, com a mesma técnica de embeddings do RAG:

1. Cada pergunta respondida é guardada junto com o **embedding** dela.
2. Quando chega uma pergunta nova, calcula-se o embedding dela e busca-se a pergunta guardada **mais parecida**.
3. Se a similaridade passar de um limite (por exemplo, 0,90), devolve a resposta guardada. Se não passar, chama o LLM e guarda a nova resposta no cache.

```
"Como o relatório é feito?"
        │ embedding
        ▼
busca no cache ──► mais parecida: "Como o relatório é gerado?" (similaridade 0,95)
        │
   0,95 ≥ 0,90 ? ── sim ──► devolve a resposta guardada (sem LLM)
        │
        não
        ▼
   fluxo RAG normal → chama o LLM → guarda pergunta + embedding + resposta no cache
```

Exemplo simples, reaproveitando o que já existe no `app.py`:

```python
from langchain_core.vectorstores import InMemoryVectorStore

cache = InMemoryVectorStore(embeddings)   # mesmo modelo de embedding do RAG
LIMITE = 0.90

def responder(pergunta: str) -> str:
    # 1. Procura uma pergunta parecida no cache
    achados = cache.similarity_search_with_score(pergunta, k=1)
    if achados and achados[0][1] >= LIMITE:
        doc, score = achados[0]
        return doc.metadata["resposta"]            # cache hit: sem chamar o LLM

    # 2. Cache miss: fluxo RAG normal
    trechos = vectorstore.similarity_search(pergunta, k=3)
    contexto = "\n\n".join(t.page_content for t in trechos)
    prompt = f"Responda usando só o contexto...\n\n{contexto}\n\nPergunta: {pergunta}"
    resposta = llm.invoke(prompt).content

    # 3. Guarda no cache para a próxima vez
    cache.add_texts([pergunta], metadatas=[{"resposta": resposta}])
    return resposta
```

Cuidados:
- **O limite é um trade-off:** baixo demais, devolve a resposta de uma pergunta diferente ("como o relatório é gerado?" ≠ "quando o relatório é gerado?"); alto demais, quase nunca acerta. Ajuste com testes, como o `chunk_size`.
- **Ainda há uma chamada de embedding** por pergunta, mas ela é muito mais barata e rápida do que chamar o LLM.
- **Invalidação:** quando o documento muda, as respostas guardadas podem ficar erradas. Limpe o cache sempre que re-indexar.
- **Dados de usuários diferentes:** se as respostas dependem de quem pergunta (permissões, dados pessoais), o cache não pode misturar usuários.

Como entra no workflow: o batch **pré-aquece** o cache com as perguntas frequentes, e o cache semântico cuida das variações e das perguntas novas que forem se repetindo.

### 4. Monitorar e otimizar

Depois do deploy, é preciso acompanhar o sistema. **Prometheus**, **Grafana** e **OpenTelemetry** medem tempo de resposta, taxa de erro e uso de recursos.

Para gastar menos computação sem perder qualidade:
- **Quantização:** guardar os pesos do modelo com menos precisão (por exemplo, 8 ou 4 bits em vez de 16), o que deixa o modelo menor e mais rápido.
- **Distilação:** treinar um modelo menor para imitar um maior.

Em produção, o modelo também pode melhorar com **feedback supervisionado** (por exemplo, usuários avaliando as respostas) e **aprendizado contínuo** (continual learning).

**No meu projeto:**
- Quantização e distilação só valem para quem roda o próprio modelo. Com a API da OpenAI, a otimização está na escolha do modelo, no tamanho do prompt (`chunk_size × k`) e em não refazer os embeddings a cada execução.
- Para monitorar uma aplicação LangChain, o **LangSmith** é mais direto do que montar Prometheus e Grafana.
- Um botão de 👍/👎 nas respostas, numa futura interface Streamlit, já seria feedback supervisionado.

### 5. Segurança e conformidade

Sistemas de IA costumam lidar com dados sensíveis. Por isso precisam de:
- **Autenticação:** saber quem está usando.
- **Autorização:** controlar o que cada pessoa pode ver. No RAG, isso inclui quais documentos cada usuário pode consultar.
- **Criptografia:** dos dados em trânsito e armazenados.
- **Auditorias regulares** e conformidade com leis como **LGPD** (Brasil), **GDPR** (União Europeia) e **HIPAA** (dados de saúde, EUA).

**No meu projeto:**
- A chave da API fica no `.env`, fora do Git.
- O texto dos documentos é enviado para a OpenAI. Para dados pessoais ou de saúde, isso precisa ser avaliado à luz da LGPD antes de usar.
- Se virar uma API, ela precisaria de autenticação antes de ser exposta na internet.

## Resumo em uma frase

Infraestrutura → indexação → deploy → monitoramento → segurança: cada etapa responde a uma pergunta (onde roda, como busca, como responde, como sei que está bom, como protejo) e precisa ser revisada continuamente.

## Checklist: próximos passos no meu RAG

- [ ] Trocar o `InMemoryVectorStore` por FAISS salvo em disco
- [ ] Experimentar re-ranking (buscar 10–20 chunks e reordenar)
- [ ] Expor o RAG como API (FastAPI) ou interface (Streamlit)
- [ ] Adicionar cache semântico e testar limites de similaridade (0,85 / 0,90 / 0,95)
- [ ] Monitorar com LangSmith: latência, tokens, chunks recuperados
- [ ] Adicionar feedback 👍/👎 nas respostas
