import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { createAdminClient } from "@/lib/supabase/admin";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const supabase = await createClient();
  const params = request.nextUrl.searchParams;
  const checkIn = params.get("checkIn");
  const checkOut = params.get("checkOut");
  const guests = Number(params.get("guests") ?? "1");

  if (!Number.isInteger(guests) || guests < 1 || guests > 12) {
    return NextResponse.json({ error: "Guests must be between 1 and 12." }, { status: 400 });
  }
  if ((checkIn || checkOut) && (!checkIn || !checkOut || !/^\d{4}-\d{2}-\d{2}$/.test(checkIn) || !/^\d{4}-\d{2}-\d{2}$/.test(checkOut) || checkOut <= checkIn)) {
    return NextResponse.json({ error: "Provide a valid check-in and check-out date range." }, { status: 400 });
  }

  // Public catalogue reads use the caller-scoped client and published-hotel RLS.
  const { data: rooms, error } = await supabase.from("rooms")
    .select("id,room_number,floor,room_type:room_types(id,name,description,max_guests,base_nightly_rate,currency,amenities),hotel:hotels(id,name,city,country)")
    .eq("is_active", true).limit(100);

  if (error) return NextResponse.json({ error: "Unable to load room inventory." }, { status: 500 });
  let available = (rooms ?? []) as Array<{id:string;room_type:{max_guests:number}|null}>;
  available = available.filter(room => (room.room_type?.max_guests ?? 0) >= guests);

  if (checkIn && checkOut && available.length) {
    // Booking visibility is private to each guest. This server-only read is used
    // solely to compute public availability and never returns booking data.
    const admin = createAdminClient();
    const ids = available.map(room => room.id);
    const now = new Date().toISOString();
    const { data: occupied, error: bookingError } = await admin.from("bookings")
      .select("room_id")
      .in("room_id", ids)
      .lt("check_in", checkOut)
      .gt("check_out", checkIn)
      .or(`status.in.(confirmed,checked_in),and(status.eq.pending,hold_expires_at.gt.${now})`);
    if (bookingError) return NextResponse.json({ error: "Unable to verify room availability." }, { status: 500 });
    const occupiedIds = new Set((occupied ?? []).map(item => item.room_id));
    available = available.filter(room => !occupiedIds.has(room.id));
  }

  return NextResponse.json({ rooms: available }, { headers: { "Cache-Control": "private, no-store" } });
}
