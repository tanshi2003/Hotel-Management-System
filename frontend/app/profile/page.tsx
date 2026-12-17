"use client";

import { FormEvent, useEffect, useState } from "react";
import { ArrowLeft, Check, LockKeyhole, LogOut, UserRound, ShieldCheck } from "lucide-react";

const API=(process.env.NEXT_PUBLIC_API_BASE_URL||"http://127.0.0.1:8000").replace(/\/$/,"");
type Profile={name:string;email:string;phone:string;city:string;country:string;zip_code:string};
const blank:Profile={name:"",email:"",phone:"",city:"",country:"",zip_code:""};

export default function CustomerProfilePage(){
 const [token,setToken]=useState("");
 const [profile,setProfile]=useState<Profile>(blank);
 const [password,setPassword]=useState({current_password:"",new_password:""});
 const [loading,setLoading]=useState(true);
 const [saving,setSaving]=useState(false);
 const [error,setError]=useState("");
 const [notice,setNotice]=useState("");
 const [signedOut,setSignedOut]=useState(false);

 useEffect(()=>{
  const saved=window.localStorage.getItem("haven_customer_token")||"";
  setToken(saved);
  if(!saved){setLoading(false);return;}
  void (async()=>{
   try{
    const response=await fetch(API+"/api/customer/profile/",{headers:{Authorization:"Bearer "+saved}});
    const data=await response.json();
    if(!response.ok)throw new Error(data.error||"Could not load your profile.");
    setProfile({...blank,...data});
   }catch(e){setError(e instanceof Error?e.message:"Could not load your profile.");}
   finally{setLoading(false);}
  })();
 },[]);

 async function saveProfile(e:FormEvent){
  e.preventDefault();setSaving(true);setError("");setNotice("");
  try{
   const response=await fetch(API+"/api/customer/profile/update/",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify(profile)});
   const data=await response.json();if(!response.ok)throw new Error(data.error||"Could not update your profile.");
   setProfile({...blank,...data.profile});
   window.localStorage.setItem("haven_customer_name",data.profile.name);
   setNotice("Your profile has been updated.");
  }catch(e){setError(e instanceof Error?e.message:"Could not update your profile.");}
  finally{setSaving(false);}
 }
 async function changePassword(e:FormEvent){
  e.preventDefault();setSaving(true);setError("");setNotice("");
  try{
   const response=await fetch(API+"/api/customer/password/",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify(password)});
   const data=await response.json();if(!response.ok)throw new Error(data.error||"Could not change your password.");
   setPassword({current_password:"",new_password:""});setNotice("Password changed successfully.");
  }catch(e){setError(e instanceof Error?e.message:"Could not change your password.");}
  finally{setSaving(false);}
 }
 function logout(){
  window.localStorage.removeItem("haven_customer_token");
  window.localStorage.removeItem("haven_customer_name");
  setToken("");setSignedOut(true);
 }
 const home="/Hotel-Management-System/";

 return <main className="customer-profile-page">
  <header className="profile-page-header"><a className="profile-page-brand" href={home}>SUNSET POINT <small>HOTEL</small></a><a href={home} className="profile-back"><ArrowLeft size={16}/> Back to hotel</a></header>
  <section className="profile-page-wrap">
   <div className="profile-page-intro"><span className="profile-page-eyebrow"><UserRound size={14}/> YOUR SUNSET POINT ACCOUNT</span><h1>Your profile<span>.</span></h1><p>Manage your personal details and keep your stay information up to date.</p></div>
   {loading?<div className="profile-page-card profile-loading">Loading your account…</div>:signedOut||!token?<div className="profile-page-card profile-empty"><div className="profile-page-icon"><UserRound/></div><h2>{signedOut?"You’re signed out.":"Sign in to view your profile."}</h2><p>Your profile and saved details are available after you sign in to your customer account.</p><a className="profile-primary" href={home}>Return to Sunset Point Hotel</a></div>:<>
    {error&&<p className="profile-page-alert error">{error}</p>}{notice&&<p className="profile-page-alert success"><Check size={15}/>{notice}</p>}
    <section className="profile-page-card"><div className="profile-card-heading"><div className="profile-page-icon"><UserRound/></div><div><h2>Personal information</h2><p>These details help us manage your reservations.</p></div></div>
     <form className="profile-page-form" onSubmit={saveProfile}>
      <label>Full name<input required maxLength={64} value={profile.name} onChange={e=>setProfile({...profile,name:e.target.value})} placeholder="Your full name"/></label>
      <label>Email address<input required type="email" value={profile.email} onChange={e=>setProfile({...profile,email:e.target.value})} placeholder="you@example.com"/></label>
      <label>Phone number<input required type="tel" value={profile.phone} onChange={e=>setProfile({...profile,phone:e.target.value})} placeholder="Your contact number"/></label>
      <label>City<input value={profile.city} onChange={e=>setProfile({...profile,city:e.target.value})} placeholder="City"/></label>
      <label>Country<input value={profile.country} onChange={e=>setProfile({...profile,country:e.target.value})} placeholder="Country"/></label>
      <label>Postal code<input inputMode="numeric" value={profile.zip_code} onChange={e=>setProfile({...profile,zip_code:e.target.value})} placeholder="Postal code"/></label>
      <button className="profile-primary" disabled={saving}>{saving?"Saving…":"Save changes"} <Check size={16}/></button>
     </form>
    </section>
    <section className="profile-page-card"><div className="profile-card-heading"><div className="profile-page-icon"><LockKeyhole/></div><div><h2>Security</h2><p>Change your password to keep your account protected.</p></div></div>
     <form className="profile-page-form security-form" onSubmit={changePassword}>
      <label>Current password<input required type="password" autoComplete="current-password" value={password.current_password} onChange={e=>setPassword({...password,current_password:e.target.value})}/></label>
      <label>New password<input required minLength={8} type="password" autoComplete="new-password" value={password.new_password} onChange={e=>setPassword({...password,new_password:e.target.value})} placeholder="At least 8 characters"/></label>
      <button className="profile-secondary" disabled={saving}>{saving?"Updating…":"Update password"} <ShieldCheck size={15}/></button>
     </form>
    </section>
    <section className="profile-logout-card"><div><h2>Sign out</h2><p>Finished managing your account? You can sign in again anytime.</p></div><button onClick={logout}><LogOut size={16}/> Log out</button></section>
   </>}
  </section>
  <footer className="profile-page-footer">© {new Date().getFullYear()} Sunset Point Hotel · Thoughtful stays, beautifully remembered.</footer>
 </main>;
}
