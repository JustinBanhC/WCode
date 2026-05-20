"""Ingest Python source files into ChromaDB by parsing them into function/class chunks."""

import ast
import os
import sys

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "svn_codebase"


def extract_chunks_from_file(filepath: str) -> list[Document]:
    """Parse a Python file's AST and yield one Document per function/class definition."""
    with open(filepath, encoding="utf-8") as f:
        source = f.read()

    try:
        tree = ast.parse(source, filename=filepath)
    except SyntaxError:
        print(f"  Skipping {filepath} (syntax error)")
        return []

    documents: list[Document] = []
    lines = source.splitlines(keepends=True)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue

        start = node.lineno - 1
        end = node.end_lineno or (start + 1)
        chunk = "".join(lines[start:end])

        kind = "class" if isinstance(node, ast.ClassDef) else "function"
        documents.append(
            Document(
                page_content=chunk,
                metadata={
                    "file": filepath,
                    "name": node.name,
                    "kind": kind,
                    "start_line": node.lineno,
                    "end_line": end,
                },
            )
        )

    return documents


def ingest_directory(root_dir: str) -> int:
    """Walk a directory, chunk every .py file, and store embeddings in ChromaDB."""
    all_docs: list[Document] = []

    for dirpath, _, filenames in os.walk(root_dir):
        for fname in filenames:
            if not fname.endswith(".py"):
                continue
            filepath = os.path.join(dirpath, fname)
            print(f"Parsing {filepath}")
            all_docs.extend(extract_chunks_from_file(filepath))

    if not all_docs:
        print("No Python chunks found.")
        return 0

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )
    vectorstore.add_documents(all_docs)

    print(f"Ingested {len(all_docs)} chunks into ChromaDB at {CHROMA_DIR}")
    return len(all_docs)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ingest.py <path-to-code-directory>")
        sys.exit(1)

    target = sys.argv[1]
    if not os.path.isdir(target):
        print(f"Error: {target} is not a directory")
        sys.exit(1)

    ingest_directory(target)
