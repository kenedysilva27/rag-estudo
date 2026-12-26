from pathlib import Path

import pypdf
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.vectorstores import InMemoryVectorStore
from dotenv import load_dotenv
load_dotenv()


file_path = str(Path(__file__).parent.parent / "relatorio_executivo_mg_como_geramos.pdf")


def load_pdf_pages(file_path: str) -> list[Document]:
    reader = pypdf.PdfReader(file_path)
    return [
        Document(
            page_content=page.extract_text() or "",
            metadata={"source": file_path, "page": i},
        )
        for i, page in enumerate(reader.pages)
    ]


docs = load_pdf_pages(file_path)

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150
)

chunks = splitter.split_documents(docs)


embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = InMemoryVectorStore.from_documents(chunks, embeddings)

llm = ChatOpenAI(model="gpt-6-luna")

pergunta = "Como o relatório é gerado?"
retriever = vectorstore.similarity_search(pergunta, k=3)
contexto = "\n\n".join(t.page_content for t in retriever)

prompt = f"""Responda usando só o contexto abaixo.
Se a resposta não estiver no contexto, diga que não sabe.

Contexto:
{contexto}

Pergunta: {pergunta}"""

print(llm.invoke(prompt).content)