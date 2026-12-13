# Smart Civic Issue Reporting and Tracking System (CivicPulse India)

A full-stack web application built with **Python, Flask, Flask-SQLAlchemy, Flask-Login, SQLite, Bootstrap 5, Geoapify Geocoding API, Leaflet.js (OpenStreetMap), and Chart.js** that enables citizens across India to report local infrastructure and sanitation issues and allows municipal administrators to track, prioritize, map, and resolve them transparently.

---

## Key Features

- **Role-Based Authentication (`Citizen` & `Administrator`)**
  - Secure password hashing via Werkzeug (`generate_password_hash` / `check_password_hash`)
  - Separate login portals for Citizens (`/login`) and Administrators (`/admin/login`)
  - CSRF protection (`Flask-WTF`), strict route authorization, and private complaint isolation
  - Secure CLI administrator setup script (`create_admin.py`) with no hardcoded passwords
- **India-Wide Location Autocomplete (Geoapify API)**
  - Real-time debounced search proxied securely through Flask (`/api/locations/autocomplete`) so your API key is never exposed in frontend code
  - Restricted strictly to India (`countrycode:in`), supporting cities, localities, colonies, roads, and streets (e.g., *MP Nagar, Arera Colony, Kolar Road, Bhopal, Indore, New Delhi, Mumbai, Bengaluru*)
  - Saves verified formatted address, latitude, and longitude; automatically clears coordinates if edited and blocks unverified manual addresses
- **Citizen Portal**
  - Personal dashboard with complaint KPIs and recent reports
  - Issue submission with category, description, verified location preview map, and photo upload (`.png`, `.jpg`, `.jpeg`, `.webp`, max 5 MB, magic-byte & extension validation)
  - Auto-generated unique tracking ID (`CIV-YYYY-XXXXXX`)
  - Complaint Tracking page with timestamped `StatusHistory` timeline
- **Administrator Command Center**
  - Dedicated sidebar dashboard with real-time SQLite KPIs
  - 4 live **Chart.js** analytics charts (by category, by status, 6-month trend, resolved vs. pending)
  - Searchable/filterable complaint table (by tracking ID, title, category, status, priority)
  - Status workflow (`Pending` → `In Progress` → `Resolved` → `Closed`) and priority assignment (`Low`, `Medium`, `High`, `Critical`) with audit trail remarks
  - Interactive **Leaflet.js + OpenStreetMap** map showing all plotted complaint pins across India

---

## Project Structure

```text
Smart_Civic_Issue_Reporting/
├── app.py                        # Flask app factory, extensions, and error handlers
├── config.py                     # Environment-based configuration & domain constants
├── create_admin.py               # Secure CLI script to create an administrator account
├── requirements.txt              # Python dependencies
├── .env.example                  # Sample environment variables template
├── .gitignore
├── README.md
├── database/
│   ├── __init__.py
│   ├── db.py                     # SQLAlchemy, Migrate, LoginManager, CSRFProtect
│   └── models.py                 # User, Complaint, StatusHistory ORM models
├── migrations/                   # Flask-Migrate / Alembic database migrations
├── routes/
│   ├── __init__.py               # Role decorators (citizen_required, admin_required)
│   ├── auth.py                   # Home, register, citizen/admin login, logout
│   ├── citizen.py                # Citizen dashboard, my complaints, personal map
│   ├── complaints.py             # Report issue, Geoapify proxy API, complaint details
│   ├── tracking.py               # Track complaint by unique tracking ID
│   └── admin.py                  # Admin dashboard, analytics API, management, map
├── services/
│   ├── __init__.py
│   ├── location_service.py       # Geoapify India-wide autocomplete integration
│   ├── complaint_service.py      # Image validation, tracking IDs, status updates
│   └── analytics_service.py      # Real SQLite aggregations for Chart.js
├── templates/                    # Jinja2 HTML5 + Bootstrap 5 templates
├── static/
│   ├── css/style.css
│   ├── js/
│   │   ├── main.js
│   │   ├── location.js
│   │   └── map.js
│   ├── images/logo.svg
│   └── uploads/                  # Uploaded citizen evidence images
└── instance/
    └── civic.db                  # SQLite database (auto-created/migrated)
```

---

## Windows Installation & Setup (PowerShell / VS Code)

### 1. Prerequisites
- **Python 3.10+** installed (verified with Python 3.14)
- **VS Code** (recommended)
- A free **Geoapify API Key** from [https://www.geoapify.com/](https://www.geoapify.com/)

### 2. Open Project & Create Virtual Environment
Open the `Smart_Civic_Issue_Reporting` folder in VS Code, open a **PowerShell** terminal, and run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
> If PowerShell blocks script execution, run once:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
> or activate using: `venv\Scripts\activate`

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Configure Environment Variables (`.env` & Geoapify API Key)
Create a `.env` file from `.env.example`:

```powershell
Copy-Item .env.example .env
```

Open `.env` and update:
```ini
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=replace-with-a-long-random-secret-key
GEOAPIFY_API_KEY=your_actual_geoapify_api_key_here
```

**How to obtain your Geoapify API Key:**
1. Sign up for a free account at [https://www.geoapify.com/](https://www.geoapify.com/).
2. Create a new project in the Geoapify Dashboard and copy the generated **API Key**.
3. Paste it as `GEOAPIFY_API_KEY=...` inside `.env`.
4. Restart the Flask server after updating `.env`.
*(If `GEOAPIFY_API_KEY` is missing or left as the placeholder, the app continues running safely and displays a clear configuration message in the location dropdown.)*

### 5. Initialize / Upgrade the SQLite Database
Alembic migrations are already configured under `migrations/`. Apply the schema to `instance/civic.db`:

```powershell
flask --app app db upgrade
```

*(Whenever you modify models in `database/models.py` in the future, generate and apply non-destructive migrations with:)*
```powershell
flask --app app db migrate -m "Describe schema change"
flask --app app db upgrade
```

### 6. Create an Administrator Account
Run the secure CLI setup script and follow the prompts:

```powershell
python create_admin.py
```

### 7. Start the Application
```powershell
python app.py
```

Open your browser and visit:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## Testing the Complete Workflow

1. **Register & Sign In as Citizen:**
   - Visit `http://127.0.0.1:5000/register`, create a citizen account, and sign in at `/login`.
2. **Verify Location Autocomplete & Submit Complaint:**
   - Click **Report New Issue** (`/complaints/report`).
   - Type `MP Nagar` or `Bhopal` or `Indore` in the Location box and pick a suggestion from the dropdown.
   - Confirm that the green **Pinned Coordinates** badge and preview map appear.
   - Try editing the text box to verify old coordinates are cleared automatically until a new suggestion is picked.
   - Upload a PNG/JPG/WEBP image (<= 5 MB) and submit.
   - Note the generated Tracking ID (e.g., `CIV-2026-XXXXXX`).
3. **Verify Privacy Isolation:**
   - Register a second citizen and verify they receive `Access Denied (403)` when trying to open or track the first citizen's complaint.
4. **Admin Review & Status Update:**
   - Sign in at `/admin/login` using the administrator credentials created via `create_admin.py`.
   - Inspect charts on `/admin/dashboard`, view the pin on `/admin/map`, open the complaint under `/admin/complaints`, change Priority to `High`, update Status (`Pending` → `In Progress` → `Resolved`), and add remarks.
5. **Verify Citizen Tracking:**
   - Sign back in as the original citizen, visit `/track`, enter the Tracking ID, and confirm the updated status and full timeline are displayed.
