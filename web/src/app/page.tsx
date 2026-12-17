import Link from "next/link";
import { createClient } from "@/lib/supabase/server";

type Room = {
  id: string;
  room_number: string;
  floor: number | null;
  room_type: { name: string; description: string | null; max_guests: number; base_nightly_rate: number; currency: string } | null;
  hotel: { name: string; city: string; country: string } | null;
};

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let rooms: Room[] = [];
  let error = "";
  try {
    const supabase = await createClient();
    const result = await supabase.from("rooms")
      .select("id,room_number,floor,room_type:room_types(name,description,max_guests,base_nightly_rate,currency),hotel:hotels(name,city,country)")
      .eq("is_active", true).limit(12);
    if (result.error) error = "Hotel inventory is not configured yet. Apply the database schema to get started.";
    else rooms = (result.data ?? []) as unknown as Room[];
  } catch {
    error = "Connect your Supabase project to load hotel inventory.";
  }

  return (
    <>
      <nav className="nav"><Link className="brand" href="/">STAYWISE</Link><div className="navlinks"><Link href="/login">Sign in</Link><Link href="/my-bookings">My bookings</Link><Link href="/travel">Voyage AI</Link></div></nav>
      <main className="shell">
        <section className="hero"><div className="eyebrow">Stay better. Travel smarter.</div><h1>Your next stay should feel like the start of something.</h1><p className="muted">Discover comfortable rooms, book with confidence and let Voyage AI help shape the trip around them.</p><div className="row"><Link className="button" href="#rooms">Explore rooms</Link><Link className="button" href="/travel" style={{background:"#e5f1f5",color:"#104b64"}}>Plan with Voyage AI</Link></div></section>
        <section id="rooms"><div className="row" style={{justifyContent:"space-between",alignItems:"end",marginBottom:16}}><div><div className="eyebrow">The collection</div><h2>Rooms worth checking into</h2></div><span className="muted small">Live inventory from Supabase</span></div>
          {error ? <div className="panel notice">{error}</div> : rooms.length === 0 ? <div className="panel">No rooms have been published yet. Add your first hotel and rooms in Supabase to see them here.</div> :
            <div className="grid">{rooms.map((room) => <article className="panel room" key={room.id}><div className="notice small">{room.hotel?.city ?? "Hotel"} · {room.room_type?.name ?? "Guest room"}</div><h3>Room {room.room_number}</h3><p className="muted small">{room.hotel?.name ?? "Staywise property"} · Up to {room.room_type?.max_guests ?? 2} guests</p><div className="price">{room.room_type?.currency ?? "INR"} {Number(room.room_type?.base_nightly_rate ?? 0).toLocaleString("en-IN")} <span className="muted small">/ night</span></div><Link className="button" href="/login">Sign in to book</Link></article>)}</div>}
        </section>
      </main>
      <footer className="footer">Staywise · Hotel management, made more human.</footer>
    </>
  );
}
