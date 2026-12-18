# RAG local: lê um PDF, guarda o conteúdo em um banco vetorial e busca os trechos
# mais relevantes para uma pergunta.

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
from langchain_huggingface import HuggingFaceEmbeddings               # Transforma texto em vetores
from langchain_ollama import OllamaLLM                                # Conversa com o modelo no Ollama
from langchain_community.document_loaders import PDFPlumberLoader     # Lê o PDF
from langchain_community.vectorstores import FAISS                    # Banco de dados vetorial
from langchain_text_splitters import RecursiveCharacterTextSplitter   # Divide o texto em pedaços
from langchain_core.prompts import PromptTemplate                     # Monta o prompt com variáveis
from langchain_core.output_parsers import StrOutputParser             # Devolve a resposta como texto
from pathlib import Path                                              # Monta caminhos de arquivo em qualquer sistema

# Esconde os avisos no terminal (inclusive os de código depreciado)
import warnings
warnings.filterwarnings('ignore')

# ---------------------------------------------------------------------------
# Etapa 1: carregar o PDF
# Cada página vira um Document, com o texto (page_content) e os metadados (metadata)
# ---------------------------------------------------------------------------
# O PDF deve ficar na mesma pasta deste script (ele não vai para o repositório)
caminho_pdf = Path(__file__).parent / "ArtigoDSA1.pdf"
loader = PDFPlumberLoader(str(caminho_pdf))
documents = loader.load()

# ---------------------------------------------------------------------------
# Etapa 2: dividir o texto em pedaços (chunks)
# Pedaços menores deixam a busca mais precisa e cabem no contexto do modelo
# ---------------------------------------------------------------------------
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,    # Tamanho máximo de cada chunk, em caracteres
    chunk_overlap=200   # Até 200 caracteres repetidos entre chunks vizinhos, para não perder o contexto no corte
            )

chunks = text_splitter.split_documents(documents)

# ---------------------------------------------------------------------------
# Etapa 3: gerar os embeddings e criar o banco vetorial
# Cada chunk vira um vetor; textos de sentido parecido ficam com vetores próximos
# ---------------------------------------------------------------------------
embeddings = HuggingFaceEmbeddings()                     # Sem parâmetros, usa o modelo padrão da biblioteca
vectorstore = FAISS.from_documents(chunks, embeddings)   # Fica só na memória: é recriado a cada execução

# ---------------------------------------------------------------------------
# Etapa 4: criar o retriever
# É quem recebe a pergunta e busca no banco os chunks mais parecidos com ela
# ---------------------------------------------------------------------------
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 5}   # Quantidade de chunks devolvidos por pergunta
)

# Mostra só a configuração do retriever; a busca acontece com retriever.invoke("pergunta")
print(retriever)
