import Link from "next/link";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";

export const dynamic = "force-dynamic";

export default async function MyBookingsPage() {
  const supabase = await createClient();
  const { data: claims } = await supabase.auth.getClaims();
  if (!claims?.claims?.sub) redirect("/login");
  const { data: bookings, error } = await supabase.from("bookings")
    .select("id,booking_code,check_in,check_out,guests,total_amount,currency,status,payment_status,room:rooms(room_number,room_type:room_types(name),hotel:hotels(name,city))")
    .order("created_at", { ascending: false }).limit(50);

  return <main className="shell"><Link className="brand" href="/">STAYWISE</Link><div className="hero"><div className="eyebrow">Your account</div><h1>My bookings</h1><p className="muted">Your reservations, all in one place.</p></div>{error?<div className="panel notice error">Unable to load bookings. Check the database schema and RLS policies.</div>:!bookings?.length?<div className="panel">No reservations yet. <Link href="/">Explore rooms</Link>.</div>:<div className="grid">{bookings.map((booking:any)=><article className="panel room" key={booking.id}><div className="eyebrow">{booking.booking_code}</div><h3>{booking.room?.hotel?.name ?? "Hotel"} · Room {booking.room?.room_number ?? "—"}</h3><p className="muted small">{booking.room?.room_type?.name ?? "Room"} · {booking.check_in} to {booking.check_out}</p><strong>{booking.currency} {Number(booking.total_amount).toLocaleString("en-IN")}</strong><div className="notice small">Reservation: {booking.status} · Payment: {booking.payment_status}</div></article>)}</div>}</main>;
}
