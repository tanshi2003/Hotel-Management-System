"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [message,setMessage] = useState("");
  const [busy,setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const supabase = createClient();
      const { error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      window.location.assign("/my-bookings");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to sign in.");
    } finally { setBusy(false); }
  }

  return <main className="shell" style={{maxWidth:520}}><Link className="brand" href="/">STAYWISE</Link><section className="panel" style={{marginTop:36}}><div className="eyebrow">Welcome back</div><h1>Sign in to your stay</h1><p className="muted">Access your reservations and travel plans.</p><form onSubmit={submit}><label className="field">Email<input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)}/></label><label className="field">Password<input type="password" required autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="button" disabled={busy}>{busy?"Signing in...":"Sign in"}</button></form>{message&&<p className="notice error">{message}</p>}<p className="small muted">Guest registration will be enabled with the auth onboarding flow.</p></section></main>;
}
