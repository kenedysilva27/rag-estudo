# RAG Estudo

Estudos de RAG (Retrieval-Augmented Generation) com LangChain, rodando localmente.

## Cap03: RAG com PDF

O [`app.py`](Cap03/app.py) lê um PDF, divide o texto em pedaços, gera os embeddings e guarda tudo em um banco vetorial FAISS, para buscar os trechos mais relevantes para uma pergunta.

### Como rodar

1. Instale as dependências:

   ```bash
   cd Cap03
   pip install -r requirements.txt
   ```

2. Coloque um PDF chamado `ArtigoDSA1.pdf` na pasta `Cap03`, ou troque o nome no `app.py`. O PDF não está no repositório.

3. Rode:

   ```bash
   python app.py
   ```

Para as próximas etapas, que usam o modelo de linguagem, é preciso ter o [Ollama](https://ollama.com) instalado, com o modelo baixado:

```bash
ollama pull deepseek-r1:1.5b
```
