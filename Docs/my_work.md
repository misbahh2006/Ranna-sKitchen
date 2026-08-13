✅ Ho gaya (Backend)
1. Rider login/auth — POST /api/rider/auth/login, GET /api/rider/me ✓
2. Order list sirf assigned areas ka — GET /api/rider/orders (area filter + status filter) ✓
3. Area enforcement (403 rule) — get_visible_order checks order.area_id assigned areas mein hai ya nahi, nahi to 403 ✓ (contract rule #2 implemented)
4. Single order view — GET /api/rider/orders/{id} with 403 ✓
5. Status transitions — PATCH .../status (picked_up / out_for_delivery, VALID_TRANSITIONS) ✓
6. DB models — Rider, DeliveryArea.assigned_rider_id, Order.rider_id + OTP columns, RiderCashEntry, Setting tables ban gaye ✓
7. Frontend contract check — routes ka skeleton ban gaya ✓


⚠️ Baki hai / Toota hua (zaroori)
1. generate_delivery_otp — route exists but service function missing → /generate-otp 500 error dega. (main ne confirm kiya: function defined nahi hai)
2. OTP hash + expiry + attempts — contract kehta hai hashed OTP (5 min expiry, max 3 attempts, generated_by check) — code mein OTP plaintext store hota hai, expiry check nahi, attempts check nahi, rider match check nahi
3. Customer "My Order" OTP screen — customer route mein koi endpoint nahi jo OTP dikhaye (contract section 6.6 ke hisaab se OTP sirf customer ke screen pe aana chahiye)
4. mark_cash_received — function missing → /cash-received 500 dega
5. get_rider_collection — function missing → /collection 500 dega
6. Cash settlement trail (COLLECTED → SETTLED) — admin settlement ka koi code nahi (sirf model table bana hai)
7. Delivery charge by distance — compute_delivery_charge kahi nahi hai (≤1km FREE, >1km ₹30, cart mein show) — no origin_lat/lon, no distance logic
8. Admin settings — Setting table bana hai par settings CRUD route nahi (admin delivery charge increase/decrease karne ke liye)


❌ Bilkul shuru nahi
1. Rider frontend UI — frontend/rannas/src/App.jsx abhi default Vite template hai, koi rider screen nahi
2. Admin module (order→rider assign, area→rider assign, settlement) — koi admin_routes.py hi nahi hai
Khaas note: 3 functions (generate_delivery_otp, mark_cash_received, get_rider_collection) routes mein call hote hain par service mein defined nahi — isliye woh 3 endpoints abhi tootenge. Delivery charge wala poora feature (distance logic + cart + admin setting) bhi baaki hai