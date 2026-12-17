import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { createAdminClient } from "@/lib/supabase/admin";

export const dynamic = "force-dynamic";

export async function GET() {
  const supabase = await createClient();
  const { data: claimsData, error: claimsError } = await supabase.auth.getClaims();
  const userId = claimsData?.claims?.sub;
  if (claimsError || typeof userId !== "string") return NextResponse.json({ error: "Authentication required." }, { status: 401 });

  const { data, error } = await supabase.from("bookings")
    .select("id,booking_code,check_in,check_out,guests,total_amount,currency,status,payment_status,created_at,room:rooms(room_number,room_type:room_types(name),hotel:hotels(name,city))")
    .order("created_at", { ascending: false }).limit(50);
  if (error) return NextResponse.json({ error: "Unable to load your bookings." }, { status: 500 });
  return NextResponse.json({ bookings: data }, { headers: { "Cache-Control": "private, no-store" } });
}

export async function POST(request: NextRequest) {
  const supabase = await createClient();
  const { data: claimsData, error: claimsError } = await supabase.auth.getClaims();
  const guestId = claimsData?.claims?.sub;
  if (claimsError || typeof guestId !== "string") return NextResponse.json({ error: "Authentication required." }, { status: 401 });

  let body: unknown;
  try { body = await request.json(); } catch { return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 }); }
  if (!body || typeof body !== "object") return NextResponse.json({ error: "Invalid booking details." }, { status: 400 });
  const input = body as Record<string, unknown>;
  const roomId = input.roomId;
  const checkIn = input.checkIn;
  const checkOut = input.checkOut;
  const guests = input.guests;
  if (typeof roomId !== "string" || !/^[0-9a-f-]{36}$/i.test(roomId) ||
      typeof checkIn !== "string" || typeof checkOut !== "string" ||
      !/^\d{4}-\d{2}-\d{2}$/.test(checkIn) || !/^\d{4}-\d{2}-\d{2}$/.test(checkOut) ||
      !Number.isInteger(guests) || Number(guests) < 1 || Number(guests) > 12) {
    return NextResponse.json({ error: "Provide a room, valid dates and a guest count between 1 and 12." }, { status: 400 });
  }
  const start = new Date(`${checkIn}T00:00:00Z`);
  const end = new Date(`${checkOut}T00:00:00Z`);
  const today = new Date(); today.setUTCHours(0,0,0,0);
  const nights = Math.round((end.getTime() - start.getTime()) / 86400000);
  if (!Number.isFinite(nights) || nights < 1 || nights > 30 || start < today) {
    return NextResponse.json({ error: "Stay must be 1 to 30 nights and cannot start in the past." }, { status: 400 });
  }

  const admin = createAdminClient();
  const { data: room, error: roomError } = await admin.from("rooms")
    .select("id,is_active,room_type:room_types(max_guests,base_nightly_rate,currency),hotel:hotels(is_published)")
    .eq("id", roomId).eq("is_active", true).maybeSingle();
  if (roomError || !room) return NextResponse.json({ error: "This room is not available for booking." }, { status: 404 });
  const roomType = room.room_type as unknown as { max_guests: number; base_nightly_rate: number; currency: string } | null;
  const hotel = room.hotel as unknown as { is_published: boolean } | null;
  if (!hotel?.is_published) return NextResponse.json({ error: "This hotel is not accepting reservations." }, { status: 404 });
  if (!roomType || Number(guests) > roomType.max_guests) return NextResponse.json({ error: "Guest count exceeds this room's capacity." }, { status: 400 });

  // Expired holds no longer block the room. The exclusion constraint remains the
  // final race-safe guard if two guests attempt the same room concurrently.
  await admin.from("bookings").update({ status: "expired" })
    .eq("room_id", roomId).eq("status", "pending").lt("hold_expires_at", new Date().toISOString())
    .lt("check_in", checkOut).gt("check_out", checkIn);

  const nightlyRate = Number(roomType.base_nightly_rate);
  const totalAmount = Math.round(nightlyRate * nights * 100) / 100;
  const bookingCode = `STY-${crypto.randomUUID().replaceAll("-", "").slice(0, 10).toUpperCase()}`;
  const { data: booking, error: bookingError } = await admin.from("bookings").insert({
    booking_code: bookingCode,
    guest_id: guestId,
    room_id: roomId,
    check_in: checkIn,
    check_out: checkOut,
    guests: Number(guests),
    nightly_rate_snapshot: nightlyRate,
    total_amount: totalAmount,
    currency: roomType.currency,
    status: "pending",
    payment_status: "unpaid",
    hold_expires_at: new Date(Date.now() + 15 * 60 * 1000).toISOString(),
  }).select("id,booking_code,total_amount,currency,status,hold_expires_at").single();

  if (bookingError?.code === "23P01" || bookingError?.code === "23505") {
    return NextResponse.json({ error: "This room was just reserved by someone else. Please choose another room or date." }, { status: 409 });
  }
  if (bookingError || !booking) return NextResponse.json({ error: "We couldn't create your reservation. Please try again." }, { status: 500 });
  return NextResponse.json({ booking }, { status: 201, headers: { "Cache-Control": "private, no-store" } });
}
