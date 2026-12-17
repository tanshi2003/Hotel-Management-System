"use client";

import { useEffect, useMemo, useState } from "react";
import {
  ArrowRight, CalendarDays, Check, ChevronDown, Compass, Heart, Hotel,
  MapPin, Menu, Search, ShieldCheck, Sparkles, Star, Users, Wifi, Wind,
  Tv, Waves, X,
} from "lucide-react";

type Room = {
  id: number;
  hotel: string;
  room_number: string;
  style: string;
  style_key: string;
  price_per_night: number;
  amenities: string[];
  image_url: string;
};

const filters = [
  { label: "All stays", value: "all" },
  { label: "Deluxe", value: "delux" },
  { label: "Standard", value: "standard" },
  { label: "Family suite", value: "family" },
  { label: "Business", value: "business" },
];

const money = (amount: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(amount);

export default function Home() {
  const [rooms, setRooms] = useState<Room[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [activeFilter, setActiveFilter] = useState("all");
  const [checkIn, setCheckIn] = useState("");
  const [checkOut, setCheckOut] = useState("");
  const [guests, setGuests] = useState("2 guests");
  const [favorites, setFavorites] = useState<number[]>([]);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [notice, setNotice] = useState("");

  async function loadRooms(params?: { q?: string; style?: string; check_in?: string; check_out?: string }) {
    setLoading(true);
    setError("");
    const search = new URLSearchParams();
    if (params?.q) search.set("q", params.q);
    if (params?.style) search.set("style", params.style);
    if (params?.check_in) search.set("check_in", params.check_in);
    if (params?.check_out) search.set("check_out", params.check_out);
    try {
      const response = await fetch(`/api/catalog?${search.toString()}`, { cache: "no-store" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not load rooms.");
      setRooms(data.rooms || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
      setRooms([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void loadRooms(); }, []);

  const visibleRooms = useMemo(
    () => rooms.filter((room) => activeFilter === "all" || room.style_key === activeFilter),
    [rooms, activeFilter],
  );

  function searchStays(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if ((checkIn && !checkOut) || (!checkIn && checkOut)) {
      setNotice("Choose both check-in and check-out dates to check availability.");
      return;
    }
    if (checkIn && checkOut && checkOut <= checkIn) {
      setNotice("Check-out must be after check-in.");
      return;
    }
    setNotice("");
    void loadRooms({ q: query, style: activeFilter === "all" ? undefined : activeFilter, check_in: checkIn, check_out: checkOut });
  }

  function toggleFavorite(id: number) {
    setFavorites((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
  }

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="#" aria-label="Haven home">
          <span className="brand-mark"><Hotel size={19} strokeWidth={1.8} /></span>
          <span>haven<span className="brand-dot">.</span></span>
        </a>
        <button className="mobile-toggle" onClick={() => setMobileMenu(!mobileMenu)} aria-label="Toggle navigation">
          {mobileMenu ? <X /> : <Menu />}
        </button>
        <nav className={mobileMenu ? "nav-links nav-open" : "nav-links"}>
          <a className="nav-active" href="#stays" onClick={() => setMobileMenu(false)}>Find a stay</a>
          <a href="#experience" onClick={() => setMobileMenu(false)}>Experiences</a>
          <a href="#voyage" onClick={() => setMobileMenu(false)}>Voyage AI</a>
        </nav>
        <div className="top-actions">
          <a className="text-link" href="#manage">Manage booking</a>
          <a className="sign-in" href="#manage">Sign in <ArrowRight size={15} /></a>
        </div>
      </header>

      <section className="hero">
        <div className="hero-image" />
        <div className="hero-shade" />
        <div className="hero-content">
          <div className="eyebrow light"><span /> STAYS THAT STAY WITH YOU</div>
          <h1>Find your place<br /><em>in the world.</em></h1>
          <p>Thoughtful stays. Unforgettable journeys. Every detail, a little more considered.</p>
          <a href="#stays" className="hero-link">Explore stays <ArrowRight size={16} /></a>
        </div>
        <div className="hero-note"><span>01 / 03</span><i /> Curated stays, considered travel</div>
      </section>

      <section className="search-wrap" id="stays">
        <form className="search-panel" onSubmit={searchStays}>
          <label className="search-field destination-field">
            <span>DESTINATION OR PROPERTY</span>
            <div><MapPin size={18} /><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Where would you like to go?" /></div>
          </label>
          <label className="search-field">
            <span>CHECK IN</span>
            <div><CalendarDays size={17} /><input type="date" value={checkIn} onChange={(e) => setCheckIn(e.target.value)} /></div>
          </label>
          <label className="search-field">
            <span>CHECK OUT</span>
            <div><CalendarDays size={17} /><input type="date" value={checkOut} onChange={(e) => setCheckOut(e.target.value)} /></div>
          </label>
          <label className="search-field guest-field">
            <span>GUESTS</span>
            <div><Users size={17} /><select value={guests} onChange={(e) => setGuests(e.target.value)}><option>1 guest</option><option>2 guests</option><option>3 guests</option><option>4 guests</option><option>5+ guests</option></select><ChevronDown size={14} /></div>
          </label>
          <button className="search-button" type="submit"><Search size={18} /><span>Search stays</span></button>
        </form>
        {notice && <p className="inline-notice">{notice}</p>}
      </section>

      <section className="section collection-section">
        <div className="section-heading">
          <div><div className="eyebrow"><span /> THE HAVEN COLLECTION</div><h2>Stay somewhere <em>special.</em></h2></div>
          <p>Spaces with character, comfort with intention, and room to make the trip your own.</p>
        </div>
        <div className="collection-toolbar">
          <div className="filter-list" role="group" aria-label="Filter rooms">
            {filters.map((filter) => (
              <button key={filter.value} className={activeFilter === filter.value ? "filter-chip selected" : "filter-chip"} onClick={() => {
                setActiveFilter(filter.value);
                void loadRooms({ q: query, style: filter.value === "all" ? undefined : filter.value, check_in: checkIn, check_out: checkOut });
              }}>{filter.label}</button>
            ))}
          </div>
          <span className="result-count">{loading ? "Finding stays…" : `${visibleRooms.length} spaces to explore`}</span>
        </div>

        {error ? (
          <div className="state-panel error-panel"><div className="state-icon"><ShieldCheck /></div><h3>We couldn't reach the room catalogue.</h3><p>{error}</p><button className="outline-button" onClick={() => void loadRooms()}>Try again <ArrowRight size={15} /></button></div>
        ) : loading ? (
          <div className="room-grid">{[1, 2, 3].map((n) => <div className="skeleton-card" key={n}><div /><span /><i /></div>)}</div>
        ) : visibleRooms.length ? (
          <div className="room-grid">
            {visibleRooms.map((room, index) => (
              <article className="room-card" key={room.id}>
                <div className="room-image-wrap">
                  <img src={room.image_url} alt={`${room.style} room at ${room.hotel}`} />
                  <span className="room-tag">{room.style}</span>
                  <button className={favorites.includes(room.id) ? "favorite-button favorited" : "favorite-button"} onClick={() => toggleFavorite(room.id)} aria-label="Save room">
                    <Heart size={18} fill={favorites.includes(room.id) ? "currentColor" : "none"} />
                  </button>
                  <span className="image-index">0{index + 1} / 0{visibleRooms.length}</span>
                </div>
                <div className="room-info">
                  <div className="room-meta"><span><MapPin size={13} /> {room.hotel}</span><span className="rating"><Star size={13} fill="currentColor" /> Curated</span></div>
                  <h3>{room.style} room <span>· {room.room_number}</span></h3>
                  <div className="amenities">{room.amenities.slice(0, 3).map((amenity) => <span key={amenity}>{amenity}</span>)}</div>
                  <div className="room-footer"><div><strong>{money(room.price_per_night)}</strong><small> / night</small></div><button onClick={() => setNotice(`Room ${room.room_number} is in your shortlist. Booking checkout is the next feature being connected.`)}>View stay <ArrowRight size={15} /></button></div>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="state-panel"><div className="state-icon"><Compass /></div><h3>No stays match just yet.</h3><p>Try another search, or add sample inventory to your local database to see the collection come alive.</p><button className="outline-button" onClick={() => { setQuery(""); setActiveFilter("all"); setCheckIn(""); setCheckOut(""); void loadRooms(); }}>Clear filters <X size={15} /></button></div>
        )}
      </section>

      <section className="voyage-band" id="voyage">
        <div className="voyage-orbit"><div className="orbit-ring ring-one" /><div className="orbit-ring ring-two" /><div className="orbit-core"><Sparkles size={27} /></div><span className="orbit-star star-a">✦</span><span className="orbit-star star-b">✧</span></div>
        <div className="voyage-copy"><div className="eyebrow light"><span /> YOUR PERSONAL TRAVEL CONCIERGE</div><h2>Meet <em>Voyage AI.</em></h2><p>Big trip energy, minus the planning spiral. Your intelligent travel companion is being connected to real hotel inventory and trusted travel data.</p><a href="mailto:hello@haven.example" className="voyage-link">Discover the experience <ArrowRight size={16} /></a></div>
        <div className="voyage-side-note"><Sparkles size={16} /> PERSONALIZED TRAVEL, COMING INTO FOCUS</div>
      </section>

      <section className="experience-strip" id="experience">
        <div><span className="strip-number">01</span><ShieldCheck /><h3>Considered comfort</h3><p>Every stay selected for the details that make a difference.</p></div>
        <div><span className="strip-number">02</span><Waves /><h3>Local by nature</h3><p>Find the feeling of a place, not just an address.</p></div>
        <div><span className="strip-number">03</span><Sparkles /><h3>Travel, made personal</h3><p>A more thoughtful way to plan the moments in between.</p></div>
      </section>

      <footer className="footer" id="manage">
        <a className="brand footer-brand" href="#"><span className="brand-mark"><Hotel size={18} /></span><span>haven<span className="brand-dot">.</span></span></a>
        <span>Stay curious. Go somewhere.</span>
        <span>© {new Date().getFullYear()} Haven Hospitality</span>
      </footer>
      <div className="build-note">Live room catalogue · Powered by your Django database</div>
    </main>
  );
}
