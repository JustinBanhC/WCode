const API_URL = process.env.API_URL || "http://localhost:8000";

export async function POST(request: Request) {
  const body = await request.json();

  const res = await fetch(`${API_URL}/analyze-ticket`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const error = await res.text();
    return Response.json(
      { error: error || "Backend request failed" },
      { status: res.status }
    );
  }

  const data = await res.json();
  return Response.json(data);
}
