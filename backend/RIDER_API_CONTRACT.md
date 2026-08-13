# HANI — RIDER MODULE API CONTRACT

Owner: Hani
Module: Rider / Delivery
Based on document.md sections 15-20, 34-35.

> IMPORTANT (section 18): Authorization is ALWAYS enforced on the backend.
> The frontend must NOT decide which orders a rider can see.
> The backend determines ownership using the authenticated rider identity
> and the areas/routes assigned to that rider.
> Never trust `area_id`, `rider_id`, or `order_id` sent by the client.

---

## 1. RIDER FIELDS (section 16)

| field | type | required | notes |
|-------|------|----------|-------|
| id | int | auto | PK, indexed |
| user_id | int | yes | FK -> users.id, unique |
| name | str | yes | |
| phone | str | yes | unique, indexed |
| active | bool | yes | default True |
| created_at | datetime | auto | |

A rider must NOT automatically see all orders (section 16).
Order visibility is controlled by area/route assignment.

---

## 2. AREA / ROUTE ASSIGNMENT (section 17)

Admin assigns areas to riders. Orders belonging to those areas become
visible to that rider.

- `delivery_areas.assigned_rider_id` FK -> riders.id
- One rider can have many areas.
- One area belongs to one rider (v1).
- Route assignment (grouping of areas under a rider) is supported later.

---

## 3. ORDER VISIBILITY (section 18)

`GET /rider/orders` must return ONLY:

```
current_rider
   └── assigned areas (delivery_areas.assigned_rider_id == rider.id)
         └── orders in those areas (orders.area_id in assigned areas)
```

Never `GET /orders?area_id=5` trusting the client's area_id.

---

## 4. DELIVERY STATES (section 19)

```
ORDER ACCEPTED
   └── ASSIGNED TO RIDER   (admin does this)
         └── RIDER SEES ORDER  (GET /rider/orders)
               └── PICKED UP   (rider action)
                     └── OUT FOR DELIVERY  (rider action)
                           └── DELIVERED   (requires OTP verification, section 20)
```

Future (not v1): FAILED DELIVERY / CUSTOMER UNAVAILABLE / RETURNED.

---

## 5. DELIVERY VERIFICATION (document.md: OTP flow reversed)

v1: Delivery confirmation via OTP. **Rider generates the OTP.**

```
Rider opens assigned order (OUT_FOR_DELIVERY)
   └── POST /rider/orders/{id}/generate-otp   (rider generates 6-digit OTP)
         └── backend stores HASHED otp + expiry + attempt counter
               └── Customer's "My Order" screen shows the OTP
                     (ONLY shows when the rider generated it)
                           └── Customer shares OTP with Rider
                                 └── Rider enters OTP
                                       └── POST /rider/orders/{id}/deliver
                                             └── backend verifies ─> DELIVERED
```

Verification checks (server-side, in order):
1. Authenticated rider
2. Order is assigned to this rider's area (403 otherwise)
3. Order status is `out_for_delivery`
4. OTP has been generated
5. OTP is valid (hashed compare)
6. OTP not expired (5 minutes)
7. Attempts remaining (max 3, then locked)
8. Verify -> invalidate OTP -> status = DELIVERED

The OTP is hashed before storage. Never returned in the generate-otp response
(it is shown only on the customer's own "My Order" screen).
Never accept `status = "DELIVERED"` directly from the frontend.
A frontend request to mark delivered WITHOUT a valid OTP must be rejected (403).

---

## 6. ENDPOINTS

### 6.1 `POST /api/rider/auth/login`
- Auth: Public
- Request: `{ "email": "...", "password": "..." }`
- Response: `{ "access_token": "...", "token_type": "bearer", "rider": { ... } }`
- Errors:
  - 401 Invalid credentials
  - 403 Rider account inactive
  - 429 Too many attempts

### 6.2 `GET /api/rider/me`
- Auth: RIDER
- Request: none
- Response: rider profile `{ id, name, phone, active, assigned_areas: [...] }`
- Errors: 401 Unauthorized

### 6.3 `GET /api/rider/orders`
- Auth: RIDER
- Request: optional query `?status=picked_up`
- Response: list of orders in this rider's assigned areas only
- Errors: 401 Unauthorized

### 6.4 `GET /api/rider/orders/{order_id}`
- Auth: RIDER
- Request: none
- Response: single order, ONLY if order belongs to this rider's assigned areas
- Errors:
  - 403 Order not in your assigned area (not authorized)
  - 404 Order not found

### 6.5 `PATCH /api/rider/orders/{order_id}/status`
- Auth: RIDER
- Request: `{ "status": "picked_up" | "out_for_delivery" }`
- Response: updated order
- Errors:
  - 403 Not authorized for this order
  - 422 Invalid status transition
  - 404 Order not found

### 6.6 `POST /api/rider/orders/{order_id}/generate-otp`
- Auth: RIDER
- Request: none
- Response: `{ "message", "order_id", "generated_at", "expires_at" }`
  (the OTP itself is NOT returned here; customer sees it on "My Order")
- Errors:
  - 403 Not authorized for this order
  - 422 Order not in `out_for_delivery` state
  - 404 Order not found

### 6.7 `POST /api/rider/orders/{order_id}/deliver`
- Auth: RIDER
- Request: `{ "otp": "123456" }`
- Response: order with `status = DELIVERED`
- Errors:
  - 403 Not authorized / wrong OTP / expired / too many attempts
  - 404 Order not found
  - 422 Order not in out_for_delivery state

### 6.8 `POST /api/rider/orders/{order_id}/cash-received`
- Auth: RIDER
- Request: `{ "amount": 300.0 }`
- Response: `{ "message", "order_id", "amount", "collected_at" }`
- Rules: COD orders only, order must be DELIVERED, one entry per order
- Errors:
  - 403 Not authorized for this order
  - 422 Not COD / order not delivered / cash already collected
  - 404 Order not found

### 6.9 `GET /api/rider/collection`
- Auth: RIDER
- Request: none
- Response: `{ "total_collected", "total_settled", "total_pending", "entries": [...] }`
- Errors: 401 Unauthorized

---

## 7. DATABASE TABLES INVOLVED

| table | used for |
|-------|----------|
| users | rider authentication identity |
| riders | rider profile |
| delivery_areas | area + assigned_rider_id FK |
| orders | order + rider_id FK (nullable) + status + delivery_otp (hashed) + expiry/attempts/used_at |
| rider_cash_entries | COD cash collection ledger (rider_id, order_id, amount, status COLLECTED/SETTLED) |
| settings | delivery charge config (free_delivery_distance_km, delivery_charge, origin_lat/lon) |

All important relationships must be Foreign Keys (section 3).
Indexes on: riders.phone, riders.user_id, delivery_areas.assigned_rider_id,
orders.area_id, orders.rider_id, orders.status (section 4),
rider_cash_entries.rider_id, rider_cash_entries.order_id (unique).

---

## 8. PERMISSIONS (section 35)

| action | allowed for | who decides |
|--------|-------------|-------------|
| login | public | backend |
| see own profile | RIDER | backend |
| see order list | RIDER (assigned areas only) | backend |
| see single order | RIDER (assigned area only) | backend |
| update status (picked_up, out_for_delivery) | RIDER (assigned area only) | backend |
| generate delivery OTP | RIDER (assigned area only) | backend |
| mark DELIVERED | RIDER (assigned area + valid OTP) | backend |
| mark cash received (COD) | RIDER (assigned area + delivered order) | backend |
| see own collection | RIDER | backend |

---

## 9. BUSINESS RULES

- Rider sees ONLY orders in assigned areas. (section 18)
- Delivery OTP is required before order can become DELIVERED. (document.md OTP flow)
- OTP is generated by the RIDER, shown to the CUSTOMER on their screen, then entered by the rider to verify.
- OTP is stored hashed with expiry (5 min) and attempt counter (max 3).
- Status transitions are validated server-side:
  - assigned/picked_up -> out_for_delivery
  - out_for_delivery -> DELIVERED (only via OTP)
- A rider cannot skip states (e.g. cannot mark DELIVERED directly from ASSIGNED).
- COD cash is recorded via rider_cash_entries (COLLECTED -> SETTLED by admin).
- Failed delivery behaviour: deferred to v2.

---

## 10. WHAT HANI NEEDS FROM OTHER MODULES

- From Main branch: JWT auth + roles (CUSTOMER/ADMIN/RIDER), User model.
- From Misbah (Admin): order assignment to rider, area assignment to rider,
  delivery_areas table, orders table (rider_id, status fields),
  cash settlement (COLLECTED -> SETTLED), settings table CRUD.
- From Zeel (Customer): order creation sets area_id and delivery_charge
  (uses compute_delivery_charge), customer "My Order" shows the OTP when
  delivery_otp_generated_at is set.

---

## 11. API CONTRACT EXAMPLE (section 34 format)

```
GET /api/rider/orders
Auth: RIDER (Bearer token)
Request: -
Response: { "orders": [ { "id": 5, "area_id": 2, "customer_name": "Ankit",
           "items": [...], "status": "assigned", "delivery_address": "..." } ] }
Errors:
  401 Unauthorized - missing/invalid token
```
