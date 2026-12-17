import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { createAdminClient } from "@/lib/supabase/admin";

export const dynamic = "force-dynamic";

const SYSTEM_PROMPT = `You are Voyage AI, a practical hotel and travel concierge. Help guests plan realistic trips, compare destinations, organize day-wise itineraries and understand hotel services. Ask concise follow-up questions when destination, dates, travelers, budget or interests are missing. Separate estimates from verified prices. You do not have live maps, weather, attraction availability or hotel inventory unless the application explicitly supplies that data. Never invent room availability, rates, discounts, payment status or booking confirmations. Never claim a booking is complete. The booking API alone creates reservations. Never request card numbers, passwords or government IDs.`;

export async function POST(request: NextRequest) {
  const supabase = await createClient();
  const { data: claims, error: authError } = await supabase.auth.getClaims();
  const userId = claims?.claims?.sub;
  if (authError || typeof userId !== "string") return NextResponse.json({ error: "Sign in to use Voyage AI." }, { status: 401 });

  let body: unknown;
  try { body = await request.json(); } catch { return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 }); }
  if (!body || typeof body !== "object") return NextResponse.json({ error: "Invalid message." }, { status: 400 });
  const input = body as Record<string, unknown>;
  const message = input.message;
  const conversationId = input.conversationId;
  if (typeof message !== "string" || !message.trim() || message.length > 4000) return NextResponse.json({ error: "Message must contain 1 to 4,000 characters." }, { status: 400 });

  let id: string;
  if (typeof conversationId === "string") {
    const { data, error } = await supabase.from("travel_conversations").select("id").eq("id", conversationId).single();
    if (error || !data) return NextResponse.json({ error: "Conversation not found." }, { status: 404 });
    id = data.id;
  } else {
    const { data, error } = await supabase.from("travel_conversations").insert({ user_id: userId, title: message.trim().slice(0, 72) }).select("id").single();
    if (error || !data) return NextResponse.json({ error: "Unable to start a conversation." }, { status: 500 });
    id = data.id;
  }

  const { error: saveUserError } = await supabase.from("travel_messages").insert({ conversation_id: id, role: "user", content: message.trim() });
  if (saveUserError) return NextResponse.json({ error: "Unable to save your message." }, { status: 500 });

  const { data: history, error: historyError } = await supabase.from("travel_messages")
    .select("role,content").eq("conversation_id", id).order("created_at", { ascending: false }).limit(16);
  if (historyError) return NextResponse.json({ error: "Unable to load conversation history." }, { status: 500 });

  const apiKey = process.env.GEMINI_API_KEY;
  const model = process.env.GEMINI_MODEL ?? "gemini-2.5-flash";
  if (!apiKey) return NextResponse.json({ error: "Voyage AI is not configured on the server." }, { status: 503 });

  try {
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${apiKey}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: AbortSignal.timeout(35000),
      body: JSON.stringify({
        system_instruction: { parts: [{ text: SYSTEM_PROMPT }] },
        contents: (history ?? []).reverse().map(item => ({ role: item.role === "assistant" ? "model" : "user", parts: [{ text: item.content }] })),
        generationConfig: { temperature: 0.65, maxOutputTokens: 1200 },
      }),
    });
    if (!response.ok) throw new Error("Gemini provider returned an error.");
    const result = await response.json();
    const answer = result.candidates?.[0]?.content?.parts?.map((part: {text?:string}) => part.text ?? "").join("\n").trim();
    if (!answer) throw new Error("Gemini returned an empty answer.");
    const admin = createAdminClient();
    const { error: saveAssistantError } = await admin.from("travel_messages").insert({ conversation_id: id, role: "assistant", content: answer });
    if (saveAssistantError) throw new Error("Unable to save assistant reply.");
    return NextResponse.json({ conversationId: id, answer }, { headers: { "Cache-Control": "private, no-store" } });
  } catch {
    return NextResponse.json({ error: "Voyage AI is temporarily unavailable. Please try again." }, { status: 502 });
  }
}
