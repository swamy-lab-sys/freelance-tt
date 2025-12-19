# FreelanceFlow Deployment Guide
## From Code to Cash - Complete Production Deployment

## PHASE 1: Backend Deployment (Day 1-2)

### Option A: Railway.app (Recommended - Easiest)
**Cost: $5/month**, automatic PostgreSQL, zero DevOps

```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Initialize project
cd backend
railway init

# 4. Add PostgreSQL
railway add postgresql

# 5. Set environment variables
railway variables set SECRET_KEY=your_secret_key_here
railway variables set STRIPE_SECRET_KEY=sk_live_...
railway variables set ANTHROPIC_API_KEY=sk-ant-...
# ... copy all from .env.example

# 6. Deploy
railway up

# 7. Get your production URL
railway domain
# Example: freelanceflow-production.up.railway.app
```

### Option B: DigitalOcean App Platform
**Cost: $12/month**, includes database

```bash
# 1. Push code to GitHub
git init
git add .
git commit -m "Initial commit"
git remote add origin your-github-repo
git push -u origin main

# 2. Create App on DigitalOcean
# - Connect GitHub repo
# - Select backend folder
# - Add PostgreSQL database ($7/mo)
# - Set environment variables
# - Deploy

# Takes 5-10 minutes
```

### Option C: Self-Hosted (Advanced)
**Cost: $5-10/month VPS**

```bash
# On your VPS (Ubuntu 22.04)
# 1. Install dependencies
sudo apt update
sudo apt install python3.11 python3-pip postgresql nginx

# 2. Setup PostgreSQL
sudo -u postgres createdb freelanceflow
sudo -u postgres createuser -P freelanceflow_user

# 3. Clone and setup
git clone your-repo
cd backend
pip install -r requirements.txt

# 4. Setup environment
cp .env.example .env
# Edit .env with production values

# 5. Run migrations
alembic upgrade head

# 6. Setup systemd service
sudo nano /etc/systemd/system/freelanceflow.service
```

**freelanceflow.service:**
```ini
[Unit]
Description=FreelanceFlow API
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/freelanceflow/backend
Environment="PATH=/var/www/freelanceflow/backend/venv/bin"
ExecStart=/var/www/freelanceflow/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

[Install]
WantedBy=multi-user.target
```

```bash
# 7. Start service
sudo systemctl enable freelanceflow
sudo systemctl start freelanceflow

# 8. Setup Nginx reverse proxy
sudo nano /etc/nginx/sites-available/freelanceflow
```

**nginx config:**
```nginx
server {
    listen 80;
    server_name api.freelanceflow.app;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
# 9. Enable site and get SSL
sudo ln -s /etc/nginx/sites-available/freelanceflow /etc/nginx/sites-enabled/
sudo certbot --nginx -d api.freelanceflow.app
sudo systemctl restart nginx
```

---

## PHASE 2: Database Setup (Day 2)

```bash
# Connect to your production database
# Update DATABASE_URL in .env

# Run migrations
cd backend
python -m alembic upgrade head

# Verify tables created
psql $DATABASE_URL
\dt  # Should show: users, subscriptions, projects, time_entries, reports
```

---

## PHASE 3: Stripe Setup (Day 2-3)

### 1. Create Stripe Account
- Go to https://dashboard.stripe.com/register
- Complete verification (takes 1-2 days for India)
- Add bank account

### 2. Create Products & Prices
```bash
# In Stripe Dashboard > Products > Add Product

Product 1: FreelanceFlow Pro Monthly
Price: ₹299 INR / month
Copy Price ID: price_xxxxxxxxxxxxx

Product 2: FreelanceFlow Pro Lifetime
Price: ₹2,999 INR (one-time)
Copy Price ID: price_xxxxxxxxxxxxx

# Update .env
STRIPE_PRICE_MONTHLY=price_monthly_id_here
STRIPE_PRICE_LIFETIME=price_lifetime_id_here
```

### 3. Setup Webhook
```bash
# In Stripe Dashboard > Developers > Webhooks > Add endpoint

Endpoint URL: https://api.freelanceflow.app/api/v1/payments/webhook

Select events:
- checkout.session.completed
- customer.subscription.created
- customer.subscription.updated
- customer.subscription.deleted
- invoice.payment_succeeded
- invoice.payment_failed

Copy webhook secret: whsec_xxxxx
# Add to .env: STRIPE_WEBHOOK_SECRET=whsec_xxxxx
```

### 4. Test Payment Flow
```bash
# Use test mode first
# Test card: 4242 4242 4242 4242
# Any future date, any CVC

# Test subscription flow:
1. Create user in extension
2. Click upgrade
3. Complete test payment
4. Verify subscription activated in database
```

---

## PHASE 4: Chrome Extension Publishing (Day 3-4)

### 1. Prepare Extension Package
```bash
cd chrome-extension

# Update API URL to production
# In lib/api-client.js, change:
const API_BASE_URL = 'https://api.freelanceflow.app';

# Create icons (required sizes: 16, 32, 48, 128px)
# Use Canva or Figma to create professional icons

# Test locally first
# Load extension in Chrome > Extensions > Developer Mode > Load Unpacked

# Create zip file
zip -r freelanceflow-v1.0.0.zip . -x "*.git*" -x "node_modules/*"
```

### 2. Chrome Web Store Developer Account
- Go to https://chrome.google.com/webstore/devconsole
- Pay $5 one-time registration fee
- Verify email

### 3. Submit Extension
- Click "New Item"
- Upload zip file
- Fill out store listing (see MARKETING.md)
- Submit for review

**Review Time: 1-5 days**

### 4. During Review Period
- Test thoroughly
- Fix any bugs
- Prepare marketing materials
- Build landing page

---

## PHASE 5: Landing Page (Day 4-5)

### Quick Option: Carrd.co
**Cost: $19/year**

```
1. Go to https://carrd.co
2. Choose "Landing Page" template
3. Customize with your copy (see MARKETING.md)
4. Add Stripe payment links
5. Connect custom domain
6. Publish

Total time: 2-3 hours
```

### Better Option: Next.js + Vercel
**Cost: Free**

```bash
npx create-next-app@latest freelanceflow-landing
cd freelanceflow-landing

# Build landing page with:
- Hero section
- Features
- Pricing
- FAQ
- CTA to Chrome Web Store

# Deploy to Vercel
vercel deploy --prod
```

---

## PHASE 6: Go-To-Market (Day 6-7)

### Day 6: Soft Launch
```
1. Post on Twitter
   - Share screenshot
   - 3-tweet thread about problem you're solving
   - Link to Chrome Web Store

2. Reddit (carefully - no spam)
   - r/SideProject
   - r/EntrepreneurRideAlong
   - r/freelance
   - Provide value first, link second

3. IndieHackers
   - Post your launch story
   - Share revenue goals
   - Be transparent

4. ProductHunt (optional)
   - Schedule launch for Tuesday-Thursday
   - Prepare assets
   - Engage with comments
```

### Day 7: Optimize & Scale
```
1. Monitor Analytics
   - Extension installs
   - Conversion rate
   - Stripe dashboard

2. Fix Issues Fast
   - Check reviews
   - Fix bugs immediately
   - Update listing if needed

3. Start Content Marketing
   - "How I built..." blog post
   - Tweet thread about revenue
   - YouTube demo video
```

---

## CRITICAL SECURITY CHECKLIST

### Before Going Live:
- [ ] Change all SECRET_KEYs
- [ ] Use production Stripe keys (not test)
- [ ] Enable HTTPS only
- [ ] Set proper CORS origins (no wildcards)
- [ ] Disable FastAPI docs in production
- [ ] Add rate limiting (uvicorn --limit-concurrency)
- [ ] Setup database backups
- [ ] Add error monitoring (Sentry)
- [ ] Test payment webhook thoroughly
- [ ] Verify token expiration works
- [ ] Check SQL injection vulnerabilities
- [ ] Test CORS from extension
- [ ] Verify password hashing

### Monitoring Setup:
```bash
# Add Sentry for error tracking
pip install sentry-sdk

# In main.py
import sentry_sdk
sentry_sdk.init(dsn="your-sentry-dsn")

# Add uptime monitoring
# Use: uptimerobot.com (free)
# Monitor: https://api.freelanceflow.app/health
```

---

## REVENUE TRACKING

### Metrics to Track Daily:
1. Extension installs
2. New signups
3. Free → Pro conversion rate
4. MRR (Monthly Recurring Revenue)
5. Churn rate
6. Customer acquisition cost

### Tools:
- Stripe Dashboard: Revenue, subscriptions
- Chrome Web Store: Install analytics
- Google Analytics: Landing page traffic
- Mixpanel (optional): User behavior

---

## TROUBLESHOOTING

### Extension can't connect to API
```bash
# Check CORS settings
# In backend/app/main.py
allow_origins = ["chrome-extension://YOUR_EXTENSION_ID"]

# Get extension ID from Chrome Web Store after publishing
```

### Stripe webhook not working
```bash
# Test webhook locally
stripe listen --forward-to localhost:8000/api/v1/payments/webhook

# Verify webhook secret matches
echo $STRIPE_WEBHOOK_SECRET
```

### Database connection issues
```bash
# Check DATABASE_URL format
postgresql://user:password@host:5432/database?sslmode=require

# Test connection
psql $DATABASE_URL
```

---

## COST BREAKDOWN (Monthly)

**Minimum viable setup:**
- Backend hosting: $5 (Railway)
- Domain: $1 (Namecheap)
- **Total: $6/month**

**Professional setup:**
- Backend hosting: $12 (DigitalOcean)
- Database: $7 (managed PostgreSQL)
- Domain + SSL: $1
- Email service: $0 (Gmail SMTP)
- **Total: $20/month**

**Break-even:** 1 paying customer (₹299/month)

---

## NEXT STEPS

After successful deployment:
1. Get 10 paying customers (validation)
2. Add features based on feedback
3. Scale marketing
4. Optimize conversion rate
5. Build API access for Pro users
6. Consider agency/team plans (₹999/month for 5 users)

**Goal: ₹50k MRR = 167 Pro monthly customers**
**That's ~6 customers per day for 30 days**

---

**YOU'RE READY TO LAUNCH. STOP PERFECTING, START SHIPPING.**
