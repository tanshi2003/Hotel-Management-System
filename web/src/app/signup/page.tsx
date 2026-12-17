"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";

export default function SignupPage() {
  const [name,setName] = useState("");
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [message,setMessage] = useState("");
  const [busy,setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const supabase = createClient();
      const { error } = await supabase.auth.signUp({
        email, password,
        options: {
          data: { display_name: name.trim() },
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) throw error;
      setMessage("Account request created. Check your email to confirm your account before signing in.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to create your account.");
    } finally { setBusy(false); }
  }

  return <main className="shell" style={{maxWidth:520}}><Link className="brand" href="/">STAYWISE</Link><section className="panel" style={{marginTop:36}}><div className="eyebrow">Become a guest</div><h1>Create your account</h1><form onSubmit={submit}><label className="field">Full name<input required maxLength={100} autoComplete="name" value={name} onChange={e=>setName(e.target.value)}/></label><label className="field">Email<input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)}/></label><label className="field">Password<input type="password" required minLength={10} autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="button" disabled={busy}>{busy?"Creating...":"Create account"}</button></form>{message&&<p className="notice">{message}</p>}<p className="small muted">Already registered? <Link href="/login">Sign in</Link>.</p></section></main>;
}
