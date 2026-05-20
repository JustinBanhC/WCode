"""FastAPI server that maps Trac ticket descriptions to SVN codebase locations."""

from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel

from retrieve import retrieve_relevant_chunks

app = FastAPI(title="SVN–Trac RAG Analyzer")
client = OpenAI()

SYSTEM_PROMPT = (
    "You are a senior software engineer performing root cause analysis. "
    "You will receive a bug ticket description and relevant source code chunks "
    "retrieved from the codebase. Provide:\n"
    "1. A concise root cause analysis explaining why the bug occurs.\n"
    "2. A proposed unified diff that fixes the issue.\n"
    "Be specific—reference exact function names and line numbers from the provided code."
)


class TicketRequest(BaseModel):
    ticket_description: str


class AnalysisResponse(BaseModel):
    ticket_description: str
    root_cause: str
    proposed_diff: str
    matched_files: list[dict]


@app.post("/analyze-ticket", response_model=AnalysisResponse)
def analyze_ticket(payload: TicketRequest):
    chunks = retrieve_relevant_chunks(payload.ticket_description, k=3)

    if not chunks:
        raise HTTPException(status_code=404, detail="No relevant code found in the vector store.")

    code_context = ""
    matched_files = []
    for i, doc in enumerate(chunks, 1):
        meta = doc.metadata
        matched_files.append(
            {
                "file": meta.get("file", "unknown"),
                "name": meta.get("name", "unknown"),
                "kind": meta.get("kind", "unknown"),
                "start_line": meta.get("start_line"),
                "end_line": meta.get("end_line"),
            }
        )
        code_context += (
            f"\n### Chunk {i} — {meta.get('file')}:{meta.get('name')} "
            f"(lines {meta.get('start_line')}–{meta.get('end_line')})\n"
            f"```python\n{doc.page_content}\n```\n"
        )

    user_message = (
        f"## Bug Ticket\n{payload.ticket_description}\n\n"
        f"## Relevant Code\n{code_context}"
    )

    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,
    )

    reply = completion.choices[0].message.content

    # Split the LLM response into root cause and diff sections
    if "```diff" in reply:
        parts = reply.split("```diff", 1)
        root_cause = parts[0].strip()
        proposed_diff = "```diff" + parts[1].split("```")[0] + "```"
    else:
        root_cause = reply
        proposed_diff = "(No diff block generated — see root_cause for details.)"

    return AnalysisResponse(
        ticket_description=payload.ticket_description,
        root_cause=root_cause,
        proposed_diff=proposed_diff,
        matched_files=matched_files,
    )
