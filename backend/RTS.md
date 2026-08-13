🍛 TIFFIN DELIVERY PLATFORM
Backend Development Plan — FastAPI +
PostgreSQL
Team
Zeel → Customer Module
Hani → Rider / Delivery Module
Misbah → Admin / Owner Module
Main Branch / Architecture →
Authentication, Middleware, Database
standards, shared infrastructure,
integration
───
PROJECT GOAL
Build a simple, reliable food-ordering and
local delivery backend for a tiffin/biryani
business.
Expected workload:
Up to ~200 orders/day
Local delivery only
Multiple delivery riders
Customers order from website
Owner manages orders, routes,
customers and riders
Riders see only their assigned delivery
work
Online payment through Razorpay
1.
COD controlled by customer trust/history
Future AI recommendation system
Core principle
«Build the business logic first. UI comes
later.»
Every module must expose clean APIs that
React can consume.
───
TECHNOLOGY
Backend
2.
FastAPI
Python
Pydantic
SQLAlchemy 2.x
Alembic
PostgreSQL
Git / GitHub
Database
REQUIRED
Use:
PostgreSQL
Do NOT switch to MongoDB.
Do NOT create application logic assuming
MySQL-specific behaviour.
PostgreSQL gives us:
Strong relational integrity
Transactions
Foreign Keys
Excellent indexing
JSON/JSONB when needed
Excellent reporting/query capabilities
Future geographic features
Future "pgvector" support for AI
recommendations
Future
We may add:
PostgreSQL
+
pgvector
↓
AI recommendations
Do not implement vector/AI functionality in
v1.
───
DATABASE RULES
Every important relationship must use
Foreign Keys.
Example:
3.
orders.customer_id
↓
customers.id
orders.rider_id
↓
riders.id
customers.area_id
↓
delivery_areas.id
Do NOT store relationships only as random
IDs without FK constraints.
───
INDEXING RULE
Every field frequently used for:
WHERE
JOIN
ORDER BY
Lookup
Authentication
Filtering
must be considered for indexing.
Examples:
users.email
users.phone
4.
orders.customer_id
orders.rider_id
orders.status
orders.created_at
orders.area_id
delivery_areas.name
delivery_areas.pincode
Do not blindly index every column.
Indexes must support real queries.
───
ENVIRONMENT CONFIGURATION
NOTHING IMPORTANT SHOULD BE
HARDCODED.
5.
Use ".env".
Example:
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://...
JWT_SECRET_KEY=...
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
RAZORPAY_KEY_ID=...
RAZORPAY_KEY_SECRET=...
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
MAX_LOGIN_ATTEMPTS=5
COD_MIN_COMPLETED_ORDERS=3
WALLET_EXPIRY_DAYS=90
DELIVERY_RADIUS_KM=...
OTP_EXPIRY_SECONDS=...
RATE_LIMIT_REQUESTS=...
RATE_LIMIT_WINDOW_SECONDS=...
Never commit ".env".
Commit:
.env.example
───
DATABASE MIGRATIONS
Use Alembic.
Workflow:
Change SQLAlchemy Model
↓
Create Alembic Migration
↓
Review Migration
↓
Run Migration
↓
Test
6.
↓
Commit
Never manually modify production database
tables.
Never delete/change an existing migration
that has already been deployed.
───
SHARED DATA MODEL
The final schema will be approximately:
┌──────────────┐
│ USERS │
└──────┬───────┘
7.
│
┌────────────┼────────────┐
│ │ │
▼ ▼ ▼
CUSTOMER ADMIN RIDER
│ │
▼ │
ADDRESSES │
│ │
▼ │
DELIVERY AREA
◄─────────────────┘
│
▼
ORDERS
│
┌──────┼─────────┐
▼ ▼ ▼
ITEMS PAYMENT DELIVERY
STATUS
───
ZEEL — CUSTOMER MODULE
Responsibility
Zeel owns everything related to:
Customer registration
Customer profile
Customer address
Serviceability checking
Customer ordering
Customer order history
Customer wallet interface
8.
───
8.1 Customer Registration
V1
Keep authentication SIMPLE.
Use:
Email / Phone
+
Password
Do NOT implement Google login initially.
Google authentication can be added later.
But the architecture must not make Google
login impossible later.
Example:
User
├── id
├── email
├── phone
├── password_hash
├── auth_provider
└── provider_id
Do not hardcode:
auth_provider = "local"
Use configuration/constants.
───
CUSTOMER SIGNUP WIZARD
After registration:
STEP 1
Name
Phone
Alternate Phone (optional)
↓
STEP 2
State
City
↓
9.
STEP 3
Delivery Area
↓
STEP 4
Address
↓
STEP 5
Save
───
IMPORTANT — DELIVERY AREA10.
Customers must NOT type arbitrary delivery
areas.
The backend provides available areas.
Example:
GET /delivery-areas
Response:
Ahmedabad
├── Maninagar
├── Satellite
├── Vastrapur
└── Navrangpura
Frontend displays these as dropdowns.
Customer chooses:
Area:
[ Satellite ▼ ]
Backend checks:
delivery_area.serviceable == true
If yes:
Delivery available in your area.
If no:
We will soon start delivery in your area.
The backend MUST perform this check.
Never trust only the frontend.
───
ADDRESS
Customer address should contain:
customer_id FK
area_id FK
address_line
landmark
pincode
latitude (nullable)
longitude (nullable)
is_default
Latitude/longitude can remain optional
11.
initially.
Maps can be added later.
───
CUSTOMER ORDER
Customer should be able to:
Browse Menu
↓
Add Items
↓
Cart
↓
Select Address
↓
12.
Check Serviceability
↓
Choose Payment
↓
Create Order
Order must NEVER be created for a non-
serviceable area.
───
CUSTOMER ORDER HISTORY
Customer can see:
Current Orders
Past Orders
Cancelled Orders
13.
Delivered Orders
But the customer must only see their own
orders.
Example:
WHERE order.customer_id == current_user.id
Never accept arbitrary customer IDs from the
frontend as authorization.
───
CUSTOMER WALLET — FUTURE
Cancelled paid orders may generate wallet
credit.
14.
Example:
Wallet Credit:
₹250
Expires:
90 days
Wallet transactions:
CREDIT
DEBIT
EXPIRY
REFUND
Do NOT simply update:
wallet_balance = wallet_balance + 250
without a transaction record.
We need an immutable wallet ledger.
───
HANI — RIDER MODULE
Responsibility
Hani owns:
Rider authentication
Rider profile
Rider assignment
Rider routes/areas
15.
Rider order list
Delivery status
Delivery completion
───
RIDER MODEL
Example:
rider
├── id
├── user_id FK
├── name
├── phone
├── active
└── created_at
16.
Rider should NOT automatically see all orders.
───
DELIVERY AREAS → RIDERS
Admin assigns areas/roads to riders.
Example:
Rider: Hani
Assigned Areas:
Maninagar
Kankaria
Isanpur
17.
Another rider:
Rider: Zeel
Assigned Areas:
Satellite
Vastrapur
Orders belonging to those areas become
visible to that rider.
───
IMPORTANT AUTHORIZATION RULE18.
This is critical.
The frontend must NOT decide what orders a
rider can see.
Backend must enforce:
current_rider
↓
assigned areas
↓
orders in those areas
A rider requesting:
GET /rider/orders
must receive only authorized orders.
Never:
GET /orders?area_id=5
and blindly trust the supplied "area_id".
───
RIDER ORDER FLOW
ORDER ACCEPTED
↓
ASSIGNED TO RIDER
↓
RIDER SEES ORDER
↓
PICKED UP
↓
19.
OUT FOR DELIVERY
↓
DELIVERED
Future:
FAILED DELIVERY
CUSTOMER UNAVAILABLE
RETURNED
───
DELIVERY VERIFICATION
For v1, support delivery confirmation.
Possible future mechanism:
20.
Customer Delivery OTP
↓
Rider enters OTP
↓
Backend verifies
↓
Order = DELIVERED
OTP rules must be server-side.
Never trust:
status = "DELIVERED"
directly from the frontend.
───
MISBAH — ADMIN / OWNER MODULE
Responsibility
Misbah owns:
Owner login
Dashboard
Customers
Riders
Areas
Routes
Orders
Menu
Expenses
Financial reporting
Operational controls
21.
───
ADMIN DASHBOARD
Admin needs:
TODAY
New Orders
Preparing
Ready
Out for Delivery
Delivered
Cancelled
Admin should also see:
22.
Total Sales
Online Payments
COD
Expenses
Estimated Profit
───
DELIVERY AREA MANAGEMENT
Admin can create:
Area Name
City
State
Pincode
Serviceable
Assigned Rider
23.
Example:
Area:
Maninagar
Pincode:
380008
Serviceable:
YES
Assigned Rider:
Rider A
Admin can later disable:
Serviceable = NO
Customer signup/order automatically reflects
this.
───
ROADS / ROUTES
The system should support both:
AREA
and
ROAD / ROUTE
Example:
Route A
24.
Areas:
Maninagar
Kankaria
Roads:
Main Road
Station Road
Temple Road
Assigned Rider:
Rider A
Do NOT hardcode roads in Python.
These are database records controlled by
Admin.
───
RIDER ASSIGNMENT
Admin can:
Select Rider
↓
Select Area / Route
↓
Assign
Orders automatically become available to the
appropriate rider.
Future:
25.
GPS
Maps
Route Optimization
Nearest Rider
───
ORDER OWNERSHIP
Order should contain:
customer_id FK
address_id FK
area_id FK
rider_id FK nullable
This makes reporting and filtering
26.
straightforward.
Example:
Orders for Rider A
Orders for Area B
Orders for Customer C
───
MAIN ARCHITECTURE — SHARED
The main branch owns:
Authentication
JWT
27.
Password hashing
Access token
Refresh token
User roles
Authorization dependencies
Roles:
CUSTOMER
ADMIN
RIDER
───
MIDDLEWARE
Add after core functionality works.
28.
Required:
Request ID
Request logging
Error handling
CORS
Security headers
Trusted proxy configuration
Rate limiting
IP-based protection
Authentication middleware/dependencies
Do not build complicated security
middleware before the core APIs work.
───
RATE LIMITING
Examples:
Login:
5 attempts / 15 minutes / IP
Order creation:
reasonable per-user/IP limit
OTP:
limited requests
Payment endpoints:
29.
strict protection
All limits must come from:
.env
NOT:
MAX_ATTEMPTS = 5
───
API DESIGN RULE
Every endpoint must define:
Who can call it?
30.
What can they send?
What can they receive?
What happens if they don't have permission?
Example:
GET /rider/orders
Allowed:
RIDER
Returns:
only this rider's assigned orders
───
IMPORTANT — NEVER TRUST FRONTEND
Frontend sends:
rider_id
customer_id
area_id
order_id
These values are NOT proof of permission.
Backend must determine ownership using
authenticated user identity.
───
31.
TEAM GIT WORKFLOW
Each student works on a feature branch.
main
│
├── feature/customer
│
├── feature/rider
│
└── feature/admin
Before merge:
Pull latest main
↓
Resolve conflicts
↓
32.
Run tests
↓
Run migrations
↓
Create Pull Request
↓
Review
↓
Merge
───
DATABASE MIGRATION RULE FOR TEAM
Because everyone is using Alembic:
DO NOT create random conflicting migrations
at the same time.
33.
Recommended:
Student changes model
↓
Creates migration
↓
Pushes branch
↓
Migration reviewed
↓
Merge
If two branches modify the same database
structure:
STOP
↓
Resolve migration order manually
↓
Create correct final migration
Never blindly merge two migration histories.
───
API CONTRACT BEFORE CODING
Before implementing a feature, the owner of
that feature must write:
Endpoint
Method
Authentication
Request
Response
Errors
34.
Database tables involved
Example:
POST /auth/login
Auth:
Public
Request:
{
email,
password
}
Response:
{
access_token,
refresh_token,
user
}
Errors:
401 Invalid credentials
429 Too many attempts
This prevents frontend/backend confusion.
───
WHAT EACH STUDENT MUST
DOCUMENT
ZEEL
Before coding:
35.
Customer fields required
Optional fields
Signup flow
Address requirements
Serviceability rules
Customer order permissions
Cancellation rules
Wallet requirements
───
HANI
Before coding:
Rider fields
Rider permissions
Area assignment rules
Route assignment rules
Order visibility
Delivery states
Delivery OTP requirements
Failed delivery behaviour
───
MISBAH
Before coding:
Admin fields
Admin permissions
Area management
Route management
Rider assignment
Order management
Menu management
Expense management
Financial requirements
───
SHARED BUSINESS RULES DOCUMENT
Before implementation, the three students
MUST agree on:
Customer
What information is mandatory?
What can be edited?
When can an order be cancelled?
36.
Admin
What can owner change?
What can owner delete?
What can owner refund?
Rider
What can rider see?
What can rider change?
When can rider mark delivered?
Payment
What happens after successful payment?
What happens after failed payment?
What happens if Razorpay succeeds but
frontend fails?
COD
Who gets COD?
After how many successful orders?
What happens after failed delivery?
Wallet
When is credit created?
When does it expire?
Can wallet be refunded?
Can wallet + Razorpay be combined?
───
BUILD ORDER37.
Do NOT build everything simultaneously.
STEP 1
Shared:
PostgreSQL
SQLAlchemy
Alembic
Base models
User model
Authentication
Roles
↓
STEP 2
Zeel:
Customer
Address
Delivery Area lookup
Serviceability
↓
STEP 3
Misbah:
Admin
Areas
Routes
Riders
Menu
↓
STEP 4
Zeel:
Cart
Order creation
↓
STEP 5
Misbah:
Order management
↓
STEP 6
Hani:
Rider assignment
Rider order list
Delivery lifecycle
↓
STEP 7
Payment:
Razorpay
Webhooks
Payment status
↓
STEP 8
Wallet:
Ledger
Credit
Debit
Expiry
↓
STEP 9
Financials:
Revenue
Expenses
Gateway fees
Profit/Loss
↓
STEP 10
Security:
Rate limits
Logging
Security headers
IP protection
Hardening
↓
STEP 11
Testing
↓
STEP 12
Deployment
───
FIRST MVP TARGET
The first complete backend milestone is:
CUSTOMER
↓
REGISTER
↓
SELECT SERVICEABLE AREA
↓
CREATE ORDER
↓
PAY
↓
ADMIN RECEIVES ORDER
↓
38.
ADMIN ASSIGNS RIDER
↓
RIDER SEES ORDER
↓
RIDER PICKS UP
↓
RIDER DELIVERS
↓
ORDER COMPLETED
If this entire flow works reliably:
WE HAVE AN MVP.
Everything else is an improvement.
───
FUTURE — AI
Do not build this now.
Later:
PostgreSQL
+
pgvector
↓
Customer preferences
↓
Order history
↓
Food preferences
↓
Indian taste patterns
↓
39.
Weather/context
↓
Recommendation Engine
The database architecture should leave room
for this, but nobody should block v1 waiting
for AI.
───
GOLDEN RULES
Rule 1
No hardcoded business configuration.
Rule 2
40.
No frontend-only authorization.
Rule 3
Every important relationship gets a Foreign
Key.
Rule 4
Frequently queried fields must be considered
for indexes.
Rule 5
Use Alembic for schema changes.
Rule 6
Keep API contracts documented.
Rule 7
Keep business logic in services, not inside
route functions.
Rule 8
Never trust client-supplied IDs for
authorization.
Rule 9
Payment operations must be idempotent.
Rule 10
Wallet operations must use a transaction
ledger.
Rule 11
Configuration belongs in ".env".
Rule 12
Build the simplest working version first.
───
FINAL ARCHITECTURE
┌───────────────────┐
│ FRONTEND │
└─────────┬─────────┘
│
▼
┌───────────────────┐
│ FASTAPI │
└─────────┬─────────┘
│
┌────────────────────┼──────
──────────────┐
│ │ │
▼ ▼ ▼
┌───────────┐ ┌───────────┐
┌───────────┐
│ CUSTOMER │ │ ADMIN │ │ RIDER │
│ ZEEL │ │ MISBAH │ │ HANI │
└─────┬─────┘ └─────┬─────┘
└─────┬─────┘
│ │ │
└────────────────────┼──────
──────────────┘
▼
┌───────────────────┐
│ BUSINESS SERVICES │
└─────────┬─────────┘
│
▼
┌───────────────────┐
│ SQLALCHEMY 2 │
└─────────┬─────────┘
│
▼
┌───────────────────┐
│ POSTGRESQL │
│ │
│ FK + INDEXES │
│ JSONB │
│ Future pgvector │
└───────────────────┘
┌───────────────────────────
───────────────────────┐
│ SHARED INFRASTRUCTURE │
│ Auth • Middleware • Rate Limit • Logging •
Config │
│ Alembic • Errors • Security • Tests │
└───────────────────────────
───────────────────────┘
FIRST TASK FOR EVERYONE
Before writing implementation code:
Each student must write their module's:
Database models
Required fields
Foreign keys
Indexes
API endpoints
Request/response schemas
1.
2.
3.
4.
5.
6.
Permissions
Error cases
Business rules
What information they need from the
other modules
Then we review those contracts together
before merging code.
That is the point where the project becomes
a team project instead of three people
independently writing three backends.And
one strong call from me: make PostgreSQL
the team's decision now. They already know
Git and Alembic, so the PostgreSQL learning
curve is manageable. More importantly, the
data model they're building—orders,
payments, wallets, riders, routes, financials—
7.
8.
9.
10.
is exactly where relational integrity matters.
The future pgvector path is a bonus, not the
reason to choose it.
Generally what the AI will do ?
The AI quietly says:
"It's raining in Himatnagar. This customer
usually orders spicy chicken on rainy Fridays.
Recommend Chicken Dum Biryani with Gulab
Jamun."
Acumulation of How customers ordered in
previous sessions
It will learn and Give a prediction
Which will help the admin or owner to cook
and ready.