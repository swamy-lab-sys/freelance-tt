# 🚀 QUICK START GUIDE
## Get FreelanceFlow Running in 15 Minutes

---

## STEP 1: Prerequisites (5 minutes)

Install these if you don't have them:

```bash
# Check Python version (need 3.11+)
python --version

# Check PostgreSQL
psql --version

# If not installed:
# Mac: brew install python@3.11 postgresql
# Ubuntu: sudo apt install python3.11 postgresql
# Windows: Download from python.org and postgresql.org
```

Get API keys (free tiers available):
1. **Stripe:** https://dashboard.stripe.com/register
2. **Claude API:** https://console.anthropic.com
   - OR OpenAI: https://platform.openai.com

---

## STEP 2: Database Setup (2 minutes)

```bash
# Start PostgreSQL (if not running)
# Mac: brew services start postgresql
# Ubuntu: sudo service postgresql start
# Windows: Start from Services

# Create database
createdb freelanceflow

# Verify it exists
psql -l | grep freelanceflow
```

---

## STEP 3: Backend Setup (5 minutes)

```bash
# Navigate to backend
cd /home/venkat/TT/freelancer-time-tracker/backend

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env file (use nano, vim, or your editor)
nano .env

# Update these critical values:
DATABASE_URL=postgresql://venkat:password@localhost:5432/freelanceflow
SECRET_KEY=run-this-command-to-generate: openssl rand -hex 32
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
STRIPE_SECRET_KEY=sk_test_your-test-key
STRIPE_WEBHOOK_SECRET=whsec_your-webhook-secret

# Save and exit (Ctrl+X, then Y, then Enter in nano)

# Initialize database
python -c "from app.core.database import init_db; init_db()"

# Start server
python run.py

# You should see:
# 🚀 Starting FreelanceFlow API
# ✨ Ready to accept requests!
# Server running at http://localhost:8000
```

---

## STEP 4: Test Backend (1 minute)

Open new terminal:

```bash
# Test health endpoint
curl http://localhost:8000/health

# Should return:
# {"status":"healthy","environment":"development","database":"connected"}

# Open API docs in browser
# Visit: http://localhost:8000/docs
# You should see interactive API documentation
```

✅ **Backend is working!**

---

## STEP 5: Extension Setup (2 minutes)

```bash
# Open Chrome
# Go to: chrome://extensions/

# Enable "Developer mode" (toggle in top right)

# Click "Load unpacked"

# Select folder: /home/venkat/TT/freelancer-time-tracker/chrome-extension

# Extension should appear in your toolbar!
```

---

## STEP 6: Test Full Flow (5 minutes)

1. **Click the extension icon**

2. **Create account:**
   - Enter your email
   - Choose a password
   - Click "Create Account"
   - Should auto-login

3. **Create a project:**
   - Go to extension options (click ⚙️)
   - Click "Projects" tab
   - Click "+ New Project"
   - Name: "Test Project"
   - Hourly Rate: 500
   - Click "Save"

4. **Track time:**
   - Visit any website (e.g., github.com)
   - Extension should auto-track
   - Or manually start tracking from popup

5. **Generate AI report:**
   - Click "✨ Generate AI Report"
   - Wait 5-10 seconds
   - See your AI-generated work summary!

✅ **Everything working? You're ready to launch!**

---

## TROUBLESHOOTING

### Backend won't start:

**Error: Database connection failed**
```bash
# Check PostgreSQL is running
pg_isready

# If not running, start it:
brew services start postgresql  # Mac
sudo service postgresql start   # Linux
```

**Error: ModuleNotFoundError**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Extension not loading:

**Error: Manifest file is missing or unreadable**
- Make sure you selected the chrome-extension folder, not the parent folder

**Error: Service worker registration failed**
- Check Chrome console (right-click extension > "Inspect popup")
- Look for error messages

### Extension can't connect to backend:

**Check API URL:**
```bash
# Open: chrome-extension/lib/api-client.js
# Make sure it says:
const API_BASE_URL = 'http://localhost:8000';
```

**Check CORS:**
```bash
# Open: backend/app/main.py
# Make sure allow_origins includes localhost or "*" for development
```

### AI report generation fails:

**Check API key:**
```bash
# Open: backend/.env
# Verify ANTHROPIC_API_KEY or OPENAI_API_KEY is correct
```

**Check API credits:**
- Visit https://console.anthropic.com (or OpenAI dashboard)
- Ensure you have credits available

### Stripe payment testing:

**Test card numbers:**
- Success: 4242 4242 4242 4242
- Decline: 4000 0000 0000 0002
- Any future date, any CVC

**Can't see Stripe webhook:**
- You need to use Stripe CLI for local testing:
```bash
stripe listen --forward-to localhost:8000/api/v1/payments/webhook
```

---

## NEXT STEPS

### For Development:
1. Read full README: `README.md`
2. Review deployment guide: `docs/DEPLOYMENT_GUIDE.md`
3. Customize branding (icons, colors, name)
4. Add features you want
5. Test thoroughly

### For Production:
1. Deploy backend to Railway/Heroku/DigitalOcean
2. Update extension with production API URL
3. Create production Stripe products
4. Submit extension to Chrome Web Store
5. Follow 7-day launch plan

### For Revenue:
1. Read monetization strategy: `docs/MONETIZATION_STRATEGY.md`
2. Set up marketing channels (Twitter, Reddit, etc)
3. Create landing page
4. Launch and iterate
5. Track metrics daily

---

## USEFUL COMMANDS

**Backend:**
```bash
# Start server
python run.py

# Run in background
nohup python run.py > server.log 2>&1 &

# View logs
tail -f server.log

# Stop server
pkill -f "python run.py"

# Run tests (if you add them)
pytest

# Database migrations (when you modify models)
alembic revision --autogenerate -m "description"
alembic upgrade head
```

**Extension:**
```bash
# Package for distribution
cd chrome-extension
zip -r ../freelanceflow-v1.0.0.zip . -x "*.git*" -x ".DS_Store"

# Test manifest
# Visit: chrome://extensions/ and reload extension
```

**Database:**
```bash
# Connect to database
psql freelanceflow

# Useful queries:
SELECT COUNT(*) FROM users;
SELECT * FROM subscriptions WHERE plan != 'free';
SELECT COUNT(*) FROM time_entries WHERE created_at > NOW() - INTERVAL '1 day';

# Backup database
pg_dump freelanceflow > backup.sql

# Restore database
psql freelanceflow < backup.sql
```

**Stripe CLI:**
```bash
# Install: https://stripe.com/docs/stripe-cli

# Login
stripe login

# Listen for webhooks (local testing)
stripe listen --forward-to localhost:8000/api/v1/payments/webhook

# Trigger test events
stripe trigger payment_intent.succeeded
```

---

## VERIFICATION CHECKLIST

Before considering yourself "done with setup":

- [ ] Backend starts without errors
- [ ] Can access http://localhost:8000/docs
- [ ] Database has all tables (users, projects, time_entries, etc)
- [ ] Extension loads in Chrome without errors
- [ ] Can create account through extension
- [ ] Can create a project
- [ ] Time tracking starts automatically
- [ ] Can generate AI report (requires API key + credits)
- [ ] CSV export works
- [ ] Settings save properly
- [ ] Can view time history
- [ ] Stats display correctly in dashboard

---

## PRODUCTION READINESS CHECKLIST

Before deploying:

**Security:**
- [ ] Changed SECRET_KEY from default
- [ ] Using production Stripe keys
- [ ] Updated CORS to specific domains
- [ ] Disabled API docs in production (.env: ENVIRONMENT=production)
- [ ] HTTPS enabled
- [ ] Database backups configured

**Extension:**
- [ ] Updated API_BASE_URL to production
- [ ] Created all required icons (16, 32, 48, 128px)
- [ ] Took 5 screenshots for store listing
- [ ] Tested in incognito mode
- [ ] No console errors

**Backend:**
- [ ] Environment variables set correctly
- [ ] Database migrations run
- [ ] Stripe webhook configured and tested
- [ ] Error monitoring setup (Sentry)
- [ ] Health check endpoint working
- [ ] Rate limiting enabled

**Business:**
- [ ] Privacy policy page created
- [ ] Terms of service page created
- [ ] Support email configured
- [ ] Stripe products created with correct prices
- [ ] Payment flow tested end-to-end
- [ ] Analytics tracking setup

---

## GETTING HELP

**If stuck for more than 30 minutes:**

1. Check error logs:
   - Backend: Terminal where you ran `python run.py`
   - Extension: Right-click extension icon > "Inspect" > Console tab

2. Search the error message on:
   - StackOverflow
   - GitHub Issues
   - FastAPI documentation
   - Chrome Extension docs

3. Open an issue with:
   - Exact error message
   - What you were trying to do
   - What you've already tried
   - Screenshots if applicable

---

## SUCCESS! 🎉

If you've made it here and everything works, **you're ready to launch a real business.**

**Next:** Read `docs/7_DAY_MVP_ROADMAP.md` and start your launch countdown!

Remember: **Shipped is better than perfect.**

You can iterate after launch. You can't iterate without users.

**Go make your first ₹299!** 💰
