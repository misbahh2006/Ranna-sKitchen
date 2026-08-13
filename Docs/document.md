TIFFIN DELIVERY PLATFORM Backend Development Plan — FastAPI + PostgreSQL Team Zeel → Customer Module Hani → Rider / Delivery Module Misbah → Admin / Owner Module Main Branch / Architecture → Authentication, Middleware, Database standards, shared infrastructure, integration ───1. PROJECT GOAL Build a simple, reliable food-ordering and local delivery backend for a tiffin/biryani business. Expected workload: Up to ~200 orders/day Local delivery only Multiple delivery riders Customers order from website Owner manages orders, routes, customers and riders Riders see only their assigned delivery work Online payment through RazorpayCOD controlled by customer trust/history Future AI recommendation system Core principle «Build the business logic first. UI comes later.» Every module must expose clean APIs that React can consume. ─── 2. TECHNOLOGY BackendFastAPI Python Pydantic SQLAlchemy 2.x Alembic PostgreSQL Git / GitHub Database REQUIRED Use: PostgreSQL Do NOT switch to MongoDB.Do NOT create application logic assuming MySQL-specific behaviour. PostgreSQL gives us: Strong relational integrity Transactions Foreign Keys Excellent indexing JSON/JSONB when needed Excellent reporting/query capabilities Future geographic features Future "pgvector" support for AI recommendations Future We may add:PostgreSQL + pgvector ↓ AI recommendations Do not implement vector/AI functionality in v1. ─── 3. DATABASE RULES Every important relationship must use Foreign Keys. Example:orders.customer_id ↓ customers.id orders.rider_id ↓ riders.id customers.area_id ↓ delivery_areas.id Do NOT store relationships only as random IDs without FK constraints. ───4. INDEXING RULE Every field frequently used for: WHERE JOIN ORDER BY Lookup Authentication Filtering must be considered for indexing. Examples: users.email users.phoneorders.customer_id orders.rider_id orders.status orders.created_at orders.area_id delivery_areas.name delivery_areas.pincode Do not blindly index every column. Indexes must support real queries. ─── 5. ENVIRONMENT CONFIGURATION NOTHING IMPORTANT SHOULD BE HARDCODED.Use ".env". Example: APP_ENV=development DATABASE_URL=postgresql+asyncpg://... JWT_SECRET_KEY=... JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30 RAZORPAY_KEY_ID=... RAZORPAY_KEY_SECRET=... GOOGLE_CLIENT_ID=... GOOGLE_CLIENT_SECRET=...MAX_LOGIN_ATTEMPTS=5 COD_MIN_COMPLETED_ORDERS=3 WALLET_EXPIRY_DAYS=90 DELIVERY_RADIUS_KM=... OTP_EXPIRY_SECONDS=... RATE_LIMIT_REQUESTS=... RATE_LIMIT_WINDOW_SECONDS=... Never commit ".env". Commit: .env.example─── 6. DATABASE MIGRATIONS Use Alembic. Workflow: Change SQLAlchemy Model ↓ Create Alembic Migration ↓ Review Migration ↓ Run Migration ↓ Test↓ Commit Never manually modify production database tables. Never delete/change an existing migration that has already been deployed. ─── 7. SHARED DATA MODEL The final schema will be approximately: ┌──────────────┐ │ USERS │ └──────┬───────┘│ ┌────────────┼────────────┐ │ │ │ ▼ ▼ ▼ CUSTOMER ADMIN RIDER │ │ ▼ │ ADDRESSES │ │ │ ▼ │ DELIVERY AREA ◄─────────────────┘ │ ▼ ORDERS │ ┌──────┼─────────┐ ▼ ▼ ▼ ITEMS PAYMENT DELIVERYSTATUS ─── 8. ZEEL — CUSTOMER MODULE Responsibility Zeel owns everything related to: Customer registration Customer profile Customer address Serviceability checking Customer ordering Customer order history Customer wallet interface─── 8.1 Customer Registration V1 Keep authentication SIMPLE. Use: Email / Phone + Password Do NOT implement Google login initially. Google authentication can be added later.But the architecture must not make Google login impossible later. Example: User ├── id ├── email ├── phone ├── password_hash ├── auth_provider └── provider_id Do not hardcode: auth_provider = "local" Use configuration/constants.─── 9. CUSTOMER SIGNUP WIZARD After registration: STEP 1 Name Phone Alternate Phone (optional) ↓ STEP 2 State City ↓STEP 3 Delivery Area ↓ STEP 4 Address ↓ STEP 5 Save ─── 10. IMPORTANT — DELIVERY AREACustomers must NOT type arbitrary delivery areas. The backend provides available areas. Example: GET /delivery-areas Response: Ahmedabad ├── Maninagar ├── Satellite ├── Vastrapur └── Navrangpura Frontend displays these as dropdowns.Customer chooses: Area: [ Satellite ▼ ] Backend checks: delivery_area.serviceable == true If yes: Delivery available in your area. If no: We will soon start delivery in your area. The backend MUST perform this check.Never trust only the frontend. ─── 11. ADDRESS Customer address should contain: customer_id FK area_id FK address_line landmark pincode latitude (nullable) longitude (nullable) is_default Latitude/longitude can remain optional initially. Maps can be added later. ─── 12. CUSTOMER ORDER Customer should be able to: Browse Menu ↓ Add Items ↓ Cart ↓ Select Address ↓Check Serviceability ↓ Choose Payment ↓ Create Order Order must NEVER be created for a nonserviceable area. ─── 13. CUSTOMER ORDER HISTORY Customer can see: Current Orders Past Orders Cancelled OrdersDelivered Orders But the customer must only see their own orders. Example: WHERE order.customer_id == current_user.id Never accept arbitrary customer IDs from the frontend as authorization. ─── 14. CUSTOMER WALLET — FUTURE Cancelled paid orders may generate wallet credit.Example: Wallet Credit: ₹250 Expires: 90 days Wallet transactions: CREDIT DEBIT EXPIRY REFUND Do NOT simply update: wallet_balance = wallet_balance + 250without a transaction record. We need an immutable wallet ledger. ─── 15. HANI — RIDER MODULE Responsibility Hani owns: Rider authentication Rider profile Rider assignment Rider routes/areasRider order list Delivery status Delivery completion ─── 16. RIDER MODEL Example: rider ├── id ├── user_id FK ├── name ├── phone ├── active └── created_atRider should NOT automatically see all orders. ─── 17. DELIVERY AREAS → RIDERS Admin assigns areas/roads to riders. Example: Rider: Hani Assigned Areas: Maninagar Kankaria IsanpurAnother rider: Rider: Zeel Assigned Areas: Satellite Vastrapur Orders belonging to those areas become visible to that rider. ─── 18. IMPORTANT AUTHORIZATION RULEThis is critical. The frontend must NOT decide what orders a rider can see. Backend must enforce: current_rider ↓ assigned areas ↓ orders in those areas A rider requesting: GET /rider/orders must receive only authorized orders.Never: GET /orders?area_id=5 and blindly trust the supplied "area_id". ─── 19. RIDER ORDER FLOW ORDER ACCEPTED ↓ ASSIGNED TO RIDER ↓ RIDER SEES ORDER ↓ PICKED UP ↓OUT FOR DELIVERY ↓ DELIVERED Future: FAILED DELIVERY CUSTOMER UNAVAILABLE RETURNED ─── 20. DELIVERY VERIFICATION For v1, support delivery confirmation. Possible future mechanism:Customer Delivery OTP ↓ Rider enters OTP ↓ Backend verifies ↓ Order = DELIVERED OTP rules must be server-side. Never trust: status = "DELIVERED" directly from the frontend. ───21. MISBAH — ADMIN / OWNER MODULE Responsibility Misbah owns: Owner login Dashboard Customers Riders Areas Routes Orders Menu Expenses Financial reporting Operational controls─── 22. ADMIN DASHBOARD Admin needs: TODAY New Orders Preparing Ready Out for Delivery Delivered Cancelled Admin should also see:Total Sales Online Payments COD Expenses Estimated Profit ─── 23. DELIVERY AREA MANAGEMENT Admin can create: Area Name City State Pincode Serviceable Assigned RiderExample: Area: Maninagar Pincode: 380008 Serviceable: YES Assigned Rider: Rider A Admin can later disable: Serviceable = NOCustomer signup/order automatically reflects this. ─── 24. ROADS / ROUTES The system should support both: AREA and ROAD / ROUTE Example: Route AAreas: Maninagar Kankaria Roads: Main Road Station Road Temple Road Assigned Rider: Rider A Do NOT hardcode roads in Python. These are database records controlled by Admin. ─── 25. RIDER ASSIGNMENT Admin can: Select Rider ↓ Select Area / Route ↓ Assign Orders automatically become available to the appropriate rider. Future:GPS Maps Route Optimization Nearest Rider ─── 26. ORDER OWNERSHIP Order should contain: customer_id FK address_id FK area_id FK rider_id FK nullable This makes reporting and filtering straightforward. Example: Orders for Rider A Orders for Area B Orders for Customer C ─── 27. MAIN ARCHITECTURE — SHARED The main branch owns: Authentication JWT Password hashing Access token Refresh token User roles Authorization dependencies Roles: CUSTOMER ADMIN RIDER ─── 28. MIDDLEWARE Add after core functionality works.Required: Request ID Request logging Error handling CORS Security headers Trusted proxy configuration Rate limiting IP-based protection Authentication middleware/dependencies Do not build complicated security middleware before the core APIs work. ───29. RATE LIMITING Examples: Login: 5 attempts / 15 minutes / IP Order creation: reasonable per-user/IP limit OTP: limited requests Payment endpoints:strict protection All limits must come from: .env NOT: MAX_ATTEMPTS = 5 ─── 30. API DESIGN RULE Every endpoint must define: Who can call it?What can they send? What can they receive? What happens if they don't have permission? Example: GET /rider/orders Allowed: RIDER Returns: only this rider's assigned orders ───31. IMPORTANT — NEVER TRUST FRONTEND Frontend sends: rider_id customer_id area_id order_id These values are NOT proof of permission. Backend must determine ownership using authenticated user identity. ───32. TEAM GIT WORKFLOW Each student works on a feature branch. main │ ├── feature/customer │ ├── feature/rider │ └── feature/admin Before merge: Pull latest main ↓ Resolve conflicts ↓Run tests ↓ Run migrations ↓ Create Pull Request ↓ Review ↓ Merge ─── 33. DATABASE MIGRATION RULE FOR TEAM Because everyone is using Alembic: DO NOT create random conflicting migrations at the same time.Recommended: Student changes model ↓ Creates migration ↓ Pushes branch ↓ Migration reviewed ↓ Merge If two branches modify the same database structure: STOP ↓ Resolve migration order manually↓ Create correct final migration Never blindly merge two migration histories. ─── 34. API CONTRACT BEFORE CODING Before implementing a feature, the owner of that feature must write: Endpoint Method Authentication Request Response ErrorsDatabase tables involved Example: POST /auth/login Auth: Public Request: { email, password } Response: { access_token, refresh_token,user } Errors: 401 Invalid credentials 429 Too many attempts This prevents frontend/backend confusion. ─── 35. WHAT EACH STUDENT MUST DOCUMENT ZEEL Before coding:Customer fields required Optional fields Signup flow Address requirements Serviceability rules Customer order permissions Cancellation rules Wallet requirements ─── HANI Before coding: Rider fields Rider permissionsArea assignment rules Route assignment rules Order visibility Delivery states Delivery OTP requirements Failed delivery behaviour ─── MISBAH Before coding: Admin fields Admin permissions Area management Route management Rider assignmentOrder management Menu management Expense management Financial requirements ─── 36. SHARED BUSINESS RULES DOCUMENT Before implementation, the three students MUST agree on: Customer What information is mandatory? What can be edited? When can an order be cancelled?Admin What can owner change? What can owner delete? What can owner refund? Rider What can rider see? What can rider change? When can rider mark delivered? Payment What happens after successful payment? What happens after failed payment? What happens if Razorpay succeeds but frontend fails?COD Who gets COD? After how many successful orders? What happens after failed delivery? Wallet When is credit created? When does it expire? Can wallet be refunded? Can wallet + Razorpay be combined? ─── 37. BUILD ORDERDo NOT build everything simultaneously. STEP 1 Shared: ↓ PostgreSQL SQLAlchemy Alembic Base models User model Authentication Roles STEP 2
Zeel: ↓ Customer Address Delivery Area lookup Serviceability STEP 3 Misbah: Admin Areas Routes Riders↓ Menu STEP 4 Zeel: ↓ Cart Order creation STEP 5 Misbah:↓ Order management STEP 6 Hani: ↓ Rider assignment Rider order list Delivery lifecycle STEP 7 Payment:↓ Razorpay Webhooks Payment status STEP 8 Wallet: Ledger Credit Debit Expiry↓ STEP 9 Financials: ↓ Revenue Expenses Gateway fees Profit/Loss STEP 10 Security:↓ Rate limits Logging Security headers IP protection Hardening STEP 11 Testing ↓ STEP 12 Deployment─── 38. FIRST MVP TARGET The first complete backend milestone is: CUSTOMER ↓ REGISTER ↓ SELECT SERVICEABLE AREA ↓ CREATE ORDER ↓ PAY ↓ ADMIN RECEIVES ORDER ↓ADMIN ASSIGNS RIDER ↓ RIDER SEES ORDER ↓ RIDER PICKS UP ↓ RIDER DELIVERS ↓ ORDER COMPLETED If this entire flow works reliably: WE HAVE AN MVP. Everything else is an improvement. ───39. FUTURE — AI Do not build this now. Later: PostgreSQL + pgvector ↓ Customer preferences ↓ Order history ↓ Food preferences ↓ Indian taste patterns ↓Weather/context ↓ Recommendation Engine The database architecture should leave room for this, but nobody should block v1 waiting for AI. ─── 40. GOLDEN RULES Rule 1 No hardcoded business configuration. Rule 2No frontend-only authorization. Rule 3 Every important relationship gets a Foreign Key. Rule 4 Frequently queried fields must be considered for indexes. Rule 5 Use Alembic for schema changes. Rule 6 Keep API contracts documented.Rule 7 Keep business logic in services, not inside route functions. Rule 8 Never trust client-supplied IDs for authorization. Rule 9 Payment operations must be idempotent. Rule 10 Wallet operations must use a transaction ledger.Rule 11 Configuration belongs in ".env". Rule 12 Build the simplest working version first. ─── FINAL ARCHITECTURE ┌───────────────────┐ │ FRONTEND │ └─────────┬─────────┘ │ ▼ ┌───────────────────┐│ FASTAPI │ └─────────┬─────────┘ │ ┌────────────────────┼────── ──────────────┐ │ │ │ ▼ ▼ ▼ ┌───────────┐ ┌───────────┐ ┌───────────┐ │ CUSTOMER │ │ ADMIN │ │ RIDER │ │ ZEEL │ │ MISBAH │ │ HANI │ └─────┬─────┘ └─────┬─────┘ └─────┬─────┘ │ │ │ └────────────────────┼────── ──────────────┘ ▼ ┌───────────────────┐ │ BUSINESS SERVICES │└─────────┬─────────┘ │ ▼ ┌───────────────────┐ │ SQLALCHEMY 2 │ └─────────┬─────────┘ │ ▼ ┌───────────────────┐ │ POSTGRESQL │ │ │ │ FK + INDEXES │ │ JSONB │ │ Future pgvector │ └───────────────────┘ ┌─────────────────────────── ───────────────────────┐ │ SHARED INFRASTRUCTURE ││ Auth • Middleware • Rate Limit • Logging • Config │ │ Alembic • Errors • Security • Tests │ └─────────────────────────── ───────────────────────┘ FIRST TASK FOR EVERYONE Before writing implementation code: Each student must write their module's: 1. 2. 3. 4. 5. 6. Database models Required fields Foreign keys Indexes API endpoints Request/response schemas7. 8. 9. 10. Permissions Error cases Business rules What information they need from the other modules Then we review those contracts together before merging code. That is the point where the project becomes a team project instead of three people independently writing three backends.And one strong call from me: make PostgreSQL the team's decision now. They already know Git and Alembic, so the PostgreSQL learning curve is manageable. More importantly, the data model they're building—orders, payments, wallets, riders, routes, financials—is exactly where relational integrity matters. The future pgvector path is a bonus, not the reason to choose it. Generally what the AI will do ? The AI quietly says: "It's raining in Himatnagar. This customer usually orders spicy chicken on rainy Fridays. Recommend Chicken Dum Biryani with Gulab Jamun." Acumulation of How customers ordered in previous sessions It will learn and Give a prediction Which will help the admin or owner to cook and ready.




Hani : Updates as per Client

Distance ≤ 1 km
      ↓
FREE

Distance > 1 km
      ↓
₹30 delivery

So Charges must Show in Cart it self

One more thing Added we must add in /admin settings that he can increase or decrease this as wanted...


Payment Options : Razorpay 
&
Cod



Rider A
  ↓
Assigned Areas
  ↓
Only orders belonging to those areas


The backend must enforce it.
If Rider A somehow calls:
GET /orders/12345
the backend checks whether that order belongs to an area/route assigned to Rider A.
If not:
403.

And your cash accounting is where this gets interesting.
Don't just have:
Order = ₹300
Payment = COD
You need a delivery settlement trail.
For example:
ORDER
₹300 COD
   ↓
Rider receives order
   ↓
Customer pays ₹300
   ↓
Rider marks:
"Cash Received ₹300"
   ↓
Rider's Cash Collected
₹300
   ↓
Admin settlement
₹300 received from Rider
   ↓
Settlement completed



ORDER = OUT_FOR_DELIVERY
        ↓
Customer opens "My Order"
        ↓
[ Generate Delivery OTP ]
        ↓
Backend generates random 6-digit OTP
        ↓
OTP stored securely with:
- order_id
- customer_id
- expiry
- attempt counter
- used_at
        ↓
Customer shows/tells OTP to rider
        ↓
Rider enters OTP
        ↓
Backend verifies:
  ✓ correct order
  ✓ correct rider
  ✓ not expired
  ✓ not already used
  ✓ attempts remaining
        ↓
DELIVERED




Delivery OTP : bit Change 
Rider will be able to generate the Customer upon Login See it on Hos Screen Under The Order 

Most impt only shows when rider generated it

Then Upon sharing and rider confirms 👍  same correct system shows rider Deliver it msg

With order details 
Items etc


RIDER
  ↓
Open assigned order
  ↓
Generate Delivery OTP
  ↓
Backend generates + stores hashed OTP
  ↓
Customer's "My Order" screen
shows OTP
  ↓
Customer shares OTP with Rider
  ↓
Rider enters OTP
  ↓
Backend verifies
  ↓
✓ DELIVERY VERIFIED
  ↓
Order = DELIVERED


Authenticated rider
        ↓
Is this order assigned to this rider?
        ↓
Is order OUT_FOR_DELIVERY?
        ↓
Has OTP been generated?
        ↓
Is OTP valid?
        ↓
Not expired?
        ↓
Attempts remaining?
        ↓
Verify
        ↓
Invalidate OTP
        ↓
DELIVERED




Okay Now Misbah : Financials , History, Menu, Expenses, : We will Pick Logics form restroqt 
which are actually tested well...

Zeel : 
orders ,cart, we will pick from restroqt

Hani : 
Orders, Collection, Delivery (bit) with OTP we will pick from restroqt



