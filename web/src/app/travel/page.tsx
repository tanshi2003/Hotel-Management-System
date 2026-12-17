"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };

export default function TravelPage() {
  const [messages,setMessages] = useState<Message[]>([]);
  const [input,setInput] = useState("");
  const [conversationId,setConversationId] = useState<string>();
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = input.trim();
    if (!content || busy) return;
    setInput(""); setError(""); setMessages(current => [...current,{role:"user",content}]); setBusy(true);
    try {
      const response = await fetch("/api/assistant/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:content,conversationId})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error ?? "Unable to contact Voyage AI.");
      setConversationId(data.conversationId);
      setMessages(current => [...current,{role:"assistant",content:data.answer}]);
    } catch (e) { setError(e instanceof Error ? e.message : "Something went wrong."); }
    finally { setBusy(false); }
  }

  return <main className="shell" style={{maxWidth:850}}><Link className="brand" href="/">STAYWISE</Link><section className="hero"><div className="eyebrow">Your intelligent travel concierge</div><h1>Where should we take you?</h1><p className="muted">Tell Voyage AI your destination, dates, budget and travel style. We'll shape the plan together.</p></section><section className="panel" style={{minHeight:360,display:"flex",flexDirection:"column",gap:14}}><div style={{flex:1,display:"flex",flexDirection:"column",gap:12}}>{messages.length===0?<div className="notice">Try: “Plan a 3-day Jaipur trip for two, under ₹18,000. I love heritage sites and local food.”</div>:messages.map((m,i)=><div key={i} className={m.role==="user"?"notice":"panel"} style={{maxWidth:"90%",alignSelf:m.role==="user"?"flex-end":"flex-start",whiteSpace:"pre-wrap"}}>{m.content}</div>)}</div>{error&&<div className="notice error">{error}</div>}<form onSubmit={send} className="row"><input aria-label="Your travel request" value={input} onChange={e=>setInput(e.target.value)} placeholder="Tell me about your trip..." style={{flex:1,minWidth:180,border:"1px solid #e2e8f0",borderRadius:10,padding:12}}/><button className="button" disabled={busy}>{busy?"Planning...":"Send"}</button></form><p className="muted small">Voyage AI provides planning estimates, not live availability or confirmed bookings.</p></section></main>;
}
