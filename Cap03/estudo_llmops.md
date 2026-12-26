# LLMOps

Notas de estudo, escritas com minhas palavras, sobre o próximo tópico do curso. Cada conceito tem uma seção "No meu projeto", que liga a ideia ao RAG do [app.py](app.py).

## O que é

**LLMOps** (Large Language Model Operations) é o conjunto de práticas, ferramentas e processos para colocar LLMs em produção e mantê-los funcionando bem: com eficiência, confiabilidade e segurança.

É a versão do **MLOps** para LLMs. A ideia é a mesma, cuidar do ciclo de vida inteiro, do desenvolvimento à manutenção contínua. A diferença é que LLMs têm necessidades próprias: são muito grandes, caros de rodar, dão respostas abertas (texto livre, não um número) e podem inventar coisas ou responder de forma enviesada.

## Os 7 componentes

| # | Componente | Pergunta que ele responde |
|---|---|---|
| 1 | Implantação e escalabilidade | Aguenta muitos usuários ao mesmo tempo? |
| 2 | Treinamento e atualização contínuos | O modelo e os dados continuam atuais? |
| 3 | Monitoramento e observabilidade | Como sei se está funcionando em produção? |
| 4 | Gestão de dados e segurança | Os dados são confiáveis, seguros e estão em conformidade? |
| 5 | Experimentação e avaliação contínua | Como sei se uma mudança melhorou ou piorou? |
| 6 | Otimização de custo | Quanto custa cada resposta, e dá para gastar menos? |
| 7 | Mitigação de riscos e vieses | Como evito respostas erradas, enviesadas ou prejudiciais? |

### 1. Implantação e escalabilidade

LLMs precisam de infraestrutura forte. Para atender muitas requisições ao mesmo tempo, distribui-se a carga com técnicas como sharding (dividir o modelo ou os dados entre máquinas), paralelização e GPUs de alto desempenho.

**No meu projeto:** quem roda o modelo são os servidores da OpenAI, então essa parte fica com eles. Do meu lado, a escalabilidade estaria no banco vetorial (trocar o `InMemoryVectorStore` por um banco de verdade) e em transformar o script em um serviço (por exemplo, com Streamlit ou uma API).

### 2. Treinamento e atualização contínuos

O mundo muda, e um modelo parado fica desatualizado. LLMOps inclui práticas para treinar, ajustar (fine-tuning) e re-treinar regularmente, para o modelo continuar relevante e com menos vieses.

**No meu projeto:** o RAG é justamente uma forma de manter as respostas atuais **sem re-treinar o modelo**. Basta atualizar os documentos e refazer os embeddings. A "atualização contínua" aqui é re-indexar o PDF quando ele mudar.

### 3. Monitoramento e observabilidade

Acompanhar o modelo em produção de forma contínua: latência, uso de recursos, erros e qualidade das respostas, além de checar a segurança para pegar respostas inesperadas ou enviesadas.

**No meu projeto:** hoje não tem nada disso. Um primeiro passo seria registrar, para cada pergunta, o tempo de resposta, os tokens usados, os chunks recuperados e a resposta. Ferramentas como o **LangSmith** (que já está no `requirements.txt`) fazem isso para aplicações LangChain.

### 4. Gestão de dados e segurança

Os dados usados para ajustar e operar o LLM precisam ser atuais, confiáveis e seguros. Como LLMs costumam lidar com informações sensíveis, o pipeline de dados precisa atender a requisitos de conformidade e privacidade (como a LGPD).

**No meu projeto:**
- A chave da API fica no `.env`, fora do Git.
- Os PDFs ficam fora do repositório (`*.pdf` no `.gitignore`).
- O texto dos chunks é enviado para a OpenAI. Com documentos internos ou sensíveis, é preciso checar se isso é permitido.

### 5. Experimentação e avaliação contínua

LLMs precisam de ajustes para cada contexto. Testar em vários cenários e avaliar de forma contínua garante que o sistema atenda ao negócio e aos usuários, e mostra se uma mudança melhorou ou piorou.

**No meu projeto:** é o exercício do [estudo_chunking.md](estudo_chunking.md). Montar um conjunto de perguntas com resposta conhecida e medir a busca (o chunk certo veio no top-k?) e a geração (a resposta é fiel ao contexto?) a cada mudança de `chunk_size`, `k`, prompt ou modelo.

### 6. Otimização de custo

LLMs consomem muitos recursos, tanto no treinamento quanto na inferência. LLMOps busca gastar menos: uso eficiente de computação, compressão de modelos (como quantização e distilação) e APIs de inferência sob demanda (você paga só pelo que usa).

**No meu projeto:**
- Uso API sob demanda (OpenAI), então pago por token.
- Hoje os embeddings são recriados a cada execução. Salvar os vetores em disco evitaria esse custo repetido.
- `chunk_size × k` define o tamanho do prompt: quanto maior, mais caro cada pergunta.
- O modelo de embedding escolhido (`text-embedding-3-small`) já é a opção mais barata.

### 7. Mitigação de riscos e vieses

LLMs podem ser enviesados ou gerar respostas inesperadas, incorretas ou prejudiciais. LLMOps inclui estratégias para detectar e reduzir esses problemas, além de revisar as respostas continuamente.

**No meu projeto:** o prompt já tem uma proteção simples: *"Responda usando só o contexto abaixo. Se a resposta não estiver no contexto, diga que não sabe."* Isso reduz alucinação. Mostrar as fontes (arquivo e página) junto da resposta ajudaria a conferir.

## Conclusão

LLMOps virou essencial porque LLMs passaram a ser peças críticas em muitas aplicações. Com boas práticas, dá para usar LLMs em escala de forma confiável e eficiente, com o mínimo de risco e de custo.

## Para entrevista: a resposta curta

> "LLMOps é o MLOps aplicado a LLMs: as práticas para colocar e manter um LLM em produção. Cobre implantação e escala, atualização do modelo ou dos dados, monitoramento (latência, custo, qualidade), segurança e privacidade dos dados, avaliação contínua, controle de custo e mitigação de alucinação e viés. A diferença para o MLOps clássico é que a saída é texto livre, então a avaliação é mais difícil, e o custo por requisição é alto, então custo vira uma métrica de primeira classe."

## Checklist: o que falta no meu RAG para ter "LLMOps"

- [ ] Registrar perguntas, respostas, chunks recuperados, latência e tokens (LangSmith)
- [ ] Conjunto de avaliação com perguntas e respostas esperadas
- [ ] Salvar os vetores em disco, em vez de recriar a cada execução
- [ ] Mostrar as fontes (arquivo e página) na resposta
- [ ] Re-indexar automaticamente quando um documento mudar
