"""Query ChromaDB for code chunks most relevant to a Trac ticket description."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "svn_codebase"


def get_vectorstore() -> Chroma:
    """Load the existing ChromaDB collection."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=OpenAIEmbeddings(model="text-embedding-3-small"),
        persist_directory=CHROMA_DIR,
    )


def retrieve_relevant_chunks(
    query: str,
    k: int = 3,
) -> list[Document]:
    """Embed *query* and return the top-k most similar code chunks from ChromaDB."""
    vectorstore = get_vectorstore()
    return vectorstore.similarity_search(query, k=k)


if __name__ == "__main__":
    sample_query = "TypeError when parsing date fields in the import handler"
    results = retrieve_relevant_chunks(sample_query)

    print(f"Query: {sample_query}\n")
    for i, doc in enumerate(results, 1):
        meta = doc.metadata
        print(f"--- Result {i} [{meta.get('file')}:{meta.get('name')}] ---")
        print(doc.page_content[:300])
        print()
