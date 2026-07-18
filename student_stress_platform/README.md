# 🧠 MindMetrics AI — Student Lifestyle & Stress Prediction Platform

An AI-powered platform that predicts student stress, burnout risk, and overall
wellness from lifestyle data, explains *why* using SHAP, and offers a Gemini-powered
AI assistant, PDF reporting, analytics dashboards, and an admin panel.

## ✨ What's included

| Area | Details |
|---|---|
| **Auth** | Signup / login / logout, bcrypt password hashing, mock OTP password reset, role-based access (Student / Faculty / Admin) |
| **ML** | 5 real classifiers (Random Forest, XGBoost, LightGBM, CatBoost, Gradient Boosting) trained on an engineered synthetic dataset, auto-compared, best model deployed |
| **Explainability** | Live SHAP feature attributions per prediction |
| **Predictions** | Stress Level, Burnout Risk, Wellness/Productivity/Lifestyle/Health Scores, Depression & Anxiety Risk, Sleep Quality |
| **AI Assistant** | Google Gemini-powered chat + personalized recommendation generator (gracefully degrades without an API key) |
| **Analytics** | Personal trend charts, correlation heatmap, model leaderboard, confusion matrix |
| **Reports** | Professional PDF export (ReportLab, with embedded charts), CSV/Excel export |
| **Admin Panel** | User management, platform analytics, wellness leaderboard, full DB export |
| **Wellness Toolkit** | Mood tracker + journal (persisted), BMI calculator, to-do list, Pomodoro timer |
| **Database** | SQLite via SQLAlchemy: users, login history, predictions, journal entries |

### Scope note
This is a large spec. The above is fully implemented and working end-to-end.
A few "nice-to-have" items from a broader wishlist (voice input/speech output,
QR-coded reports, multi-language UI, Docker packaging, habit-streak/achievement
badges, calendar view, offline mode) were intentionally left out of this first
version so that everything shipped is real and functional rather than a stub.
They can be added incrementally — the `JournalEntry`/tools pattern in
`views/tools_page.py` is a good template for new trackers.

---

## 🚀 Getting started

### 1. Install dependencies
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
```
Edit `.env` and set:
- `GEMINI_API_KEY` — get one free at https://aistudio.google.com/apikey (optional; the app runs fine without it, just without live AI chat/recommendations)
- `APP_SECRET_KEY` — any long random string
- `DEFAULT_ADMIN_EMAIL` / `DEFAULT_ADMIN_PASSWORD` — seeded automatically on first run

### 3. Run the app
```bash
streamlit run app.py
```
The first run will:
- create the SQLite database and tables
- seed a default admin account
- generate the synthetic training dataset and train/compare all 5 models (~10-30 seconds)

Log in with the seeded admin account, or sign up as a new Student/Faculty user.

---

## 📁 Project structure
```
app.py                    # Entry point, routing, auth gate, sidebar nav
config.py                 # Central configuration & constants
requirements.txt
.env.example

database/
  db.py                   # SQLAlchemy models (User, Prediction, LoginHistory, JournalEntry)

utils/
  auth.py                 # Signup/login/password reset, bcrypt hashing
  ml_pipeline.py           # Synthetic data gen, multi-model training, inference
  explainability.py        # SHAP-based explanations
  gemini_assistant.py      # Google Gemini chat + recommendations
  report_generator.py      # PDF report builder (ReportLab)
  session.py               # Streamlit session-state helpers
  logger.py                # Rotating file + console logging

components/
  ui_helpers.py             # Global CSS (glassmorphism/gradients), cards, badges

views/                      # Page renderers (named `views` to avoid clashing
                             # with Streamlit's automatic `pages/` multipage feature)
  auth_page.py
  dashboard_page.py
  prediction_page.py
  analytics_page.py
  assistant_page.py
  reports_page.py
  admin_page.py
  tools_page.py

models/     # trained model artifacts (.joblib) — generated on first run
database/   # sqlite file — generated on first run
reports/    # generated PDF reports
logs/       # rotating app.log
```

---

## 🔒 Security notes
- Passwords are hashed with bcrypt (never stored in plaintext).
- `.env` holds all secrets; `.env` itself is git-ignored — only `.env.example` is committed.
- Database exports strip password hashes.
- Inputs are validated (email format, password strength) before hitting the database.
- SQL access goes through SQLAlchemy's parameterized ORM queries — no raw string-built SQL.

## 🧪 About the training data
No public, license-friendly dataset covers this exact combination of 25+ lifestyle
features with a stress label, so `utils/ml_pipeline.py` generates a synthetic dataset
from a hand-crafted causal formula (poor sleep + high academic pressure + low
support + high screen time → higher stress, moderated by exercise/diet/meditation,
plus random noise). This keeps the ML **honest**: the trained models' accuracy,
F1, and confusion matrices are real measurements against a genuinely learnable
(not fabricated 99%-accuracy) signal. Swapping in a real dataset later only
requires replacing `generate_synthetic_dataset()` — the rest of the pipeline
(preprocessing, training, comparison, SHAP, inference) is dataset-agnostic.

## 📝 License
For educational/portfolio use. Replace the synthetic dataset and add
proper informed-consent handling before using with real student data.
