import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { createAdminClient } from "@/lib/supabase/admin";

export const dynamic = "force-dynamic";

export async function POST(_request: Request, context: { params: Promise<{ id: string }> }) {
  const supabase = await createClient();
  const { data: claims, error: authError } = await supabase.auth.getClaims();
  const guestId = claims?.claims?.sub;
  if (authError || typeof guestId !== "string") return NextResponse.json({ error: "Authentication required." }, { status: 401 });

  const { id } = await context.params;
  if (!/^[0-9a-f-]{36}$/i.test(id)) return NextResponse.json({ error: "Invalid booking ID." }, { status: 400 });

  const admin = createAdminClient();
  const { data: booking, error } = await admin.from("bookings")
    .select("id,guest_id,check_in,status,payment_status")
    .eq("id", id).eq("guest_id", guestId).maybeSingle();
  if (error || !booking) return NextResponse.json({ error: "Booking not found." }, { status: 404 });
  if (!["pending", "confirmed"].includes(booking.status)) return NextResponse.json({ error: "This booking can no longer be cancelled online." }, { status: 409 });

  const cutoff = new Date(`${booking.check_in}T00:00:00.000Z`).getTime() - 24 * 60 * 60 * 1000;
  if (Date.now() >= cutoff) return NextResponse.json({ error: "Online cancellation closes 24 hours before check-in. Please contact the hotel." }, { status: 409 });

  const { data: updated, error: updateError } = await admin.from("bookings")
    .update({ status: "cancelled" })
    .eq("id", id).eq("guest_id", guestId).in("status", ["pending", "confirmed"])
    .select("id,status,payment_status").maybeSingle();
  if (updateError || !updated) return NextResponse.json({ error: "Unable to cancel this booking. Refresh and try again." }, { status: 409 });

  return NextResponse.json({
    booking: updated,
    refundReviewRequired: booking.payment_status === "paid",
    message: booking.payment_status === "paid"
      ? "Booking cancelled. The payment requires a refund review; no automatic refund has been issued."
      : "Booking cancelled.",
  }, { headers: { "Cache-Control": "private, no-store" } });
}
