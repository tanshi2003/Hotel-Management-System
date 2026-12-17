import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const backend = (process.env.DJANGO_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const target = new URL("/api/catalog/", backend);
  request.nextUrl.searchParams.forEach((value, key) => target.searchParams.set(key, value));

  try {
    const response = await fetch(target, { cache: "no-store" });
    const body = await response.text();
    return new NextResponse(body, {
      status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") || "application/json" },
    });
  } catch {
    return NextResponse.json(
      { error: "Cannot reach the Django API. Start the backend on port 8000 and try again." },
      { status: 503 },
    );
  }
}
