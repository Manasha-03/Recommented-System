# SMARTSHOP AI — IMPLEMENTATION PLAN

## 1. Project Title
AI-Based Smart Shopping Recommendation System

## 2. Purpose
Build an intelligent shopping application that personalizes product recommendations using:
- Browsing history
- Search behavior
- Purchase patterns
- Ratings
- Product content
- Recent user behavior

The application also includes an AI shopping chatbot.

## 3. PPT REQUIREMENT → IMPLEMENTATION

### Phase 1 — Data Collection
Collect:
- Product views
- Product searches
- Cart actions
- Purchases
- Ratings

Implementation:
- `backend/app/models.py` stores users, products and events.
- `POST /api/events` records new behavior.
- Frontend automatically records views and searches.

### Phase 2 — Hybrid AI Model
Combine:
1. Content-based filtering
2. Collaborative filtering
3. Real-time behavior analysis
4. Rating/popularity signal

Implementation:
- `backend/app/recommender.py`
- TF-IDF creates product-content representations.
- User interaction history creates a personalized content profile.
- Similar interaction patterns across users provide collaborative scoring.
- Recent activity creates a behavior boost.
- Signals are combined into a hybrid ranking.

Current scoring design:
- Content similarity: 45%
- Collaborative signal: 30%
- Recent behavior: 20%
- Popularity/rating: 5%
- Small category preference adjustment

### Phase 3 — Real-Time Processing
Every new event is saved immediately.

Examples:
- User opens a product → `view`
- User searches → `search`
- User adds product → `cart`
- User buys product → `purchase`
- User rates product → `rating`

The recommendation endpoint reads the latest interaction data, so subsequent recommendations adapt to the new behavior.

### Phase 4 — Personalized Output
The frontend displays:
- Picked for You
- Complete Your Setup / Cross-Sell
- Upgrade Picks / Upsell
- Product discovery
- AI recommendation explanation

Main endpoint:
`GET /api/recommendations/{user_id}`

### Phase 5 — Chatbot
The integrated shopping assistant supports:
- Personalized recommendations
- Category searches
- Budget searches
- Cross-sell requests
- Upsell/upgrade requests

Endpoint:
`POST /api/chat`

The chatbot uses the same recommendation engine and product database.

## 4. FRONTEND MODULES

### Home
- AI-powered hero section
- Personalized products
- Cross-sell products
- Upsell products

### Explore Products
- Product search
- Category/content matching
- Search event tracking

### Recommendations
- Personalized hybrid recommendations
- Model signal explanation

### Activity
- User behavior timeline
- Views
- Searches
- Cart actions
- Purchases
- Ratings

### AI Assistant
- Chat interface
- Recommendation-aware product cards
- Budget/category queries
- Cross-sell and upsell requests

## 5. BACKEND MODULES

### API
FastAPI application in:
`backend/app/main.py`

### Database
SQLAlchemy models:
- User
- Product
- Event

Default database:
SQLite

### Recommendation Engine
`backend/app/recommender.py`

### Chatbot
`backend/app/chatbot.py`

### Demo Dataset
`backend/app/seed.py`

## 6. APPLICATION FLOW

User
  ↓
Frontend
  ↓
Product browsing/search/cart
  ↓
Behavior Event API
  ↓
Database
  ↓
Hybrid Recommendation Engine
  ├── Content-Based TF-IDF
  ├── Collaborative Signal
  ├── Recent Behavior
  └── Rating/Popularity
  ↓
Personalized Ranking
  ↓
Frontend Recommendation Cards

Chatbot:
User message
  ↓
Chat API
  ↓
Intent detection
  ↓
Recommendation/Product search
  ↓
Personalized product response

## 7. INSTALLATION PLAN

### Backend

Windows PowerShell:

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Backend:
`http://localhost:8000`

API documentation:
`http://localhost:8000/docs`

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend:
`http://localhost:5173`

## 8. DEMO DATA

The seed script creates:
- 3 demo users
- 12 products
- Browsing events
- Cart events
- Purchase events
- Rating events

This makes the AI recommendation engine demonstrate meaningful results immediately.

## 9. TESTING PLAN

### Backend
Test:
- `/api/health`
- `/api/users`
- `/api/products`
- `/api/recommendations/1`
- `/api/recommendations/1/cross-sell`
- `/api/recommendations/1/upsell`
- `/api/users/1/activity`
- `/api/chat`

### Frontend
Test:
- Home page loads
- Products search works
- Product view records behavior
- Cart action records behavior
- Recommendations change based on activity
- Activity timeline updates
- Chatbot returns products
- Cross-sell and upsell sections work

## 10. EXPECTED RESULT

The completed system provides a complete intelligent shopping journey:

Data Collection
→ Hybrid AI
→ Real-Time Behavior Analysis
→ Personalized Recommendations
→ Cross-Sell / Upsell
→ AI Shopping Chatbot

This directly implements the proposed solution described in the project PPT.
