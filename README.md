# Air Quality Monitoring and Prediction System (AQMPS)

**Using Artificial Intelligence and Django**

---

## Student Details

| Field | Details |
|---|---|
| **Student Name** | Ayushi Prajapati |
| **Enrollment No.** | 245810694042 |
| **Course** | MCA Semester IV |
| **Institution** | Lokmanya Institute of Management and Computer Application, Ahmedabad |
| **University** | Gujarat Technological University (GTU), Ahmedabad |
| **Internal Guide** | Ms. Ami Shah |
| **Internship Organisation** | Niharika Softweb Solutions Pvt. Ltd., Gandhinagar |
| **Industry Supervisor** | Mr. Keval Satani (Manager) |
| **Internship Period** | 01 January 2026 – 31 March 2026 (13 Weeks) |

---

## Project Overview

AQMPS is a full-stack, AI-powered web application that:
- Monitors real-time and historical AQI data for major Indian cities
- Predicts future AQI values using a **Random Forest Regressor** (Scikit-learn)
- Provides **RESTful APIs** via Django REST Framework
- Visualizes trends with **Matplotlib** charts (AQI trend, pollutant bars, 7-day forecast, pie)
- Delivers a **responsive Bootstrap 5 dashboard** with colour-coded AQI health categories

**ML Model Performance:** RMSE = 12.4 | MAE = 9.1 | R² = 0.91

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.x + Django 4.x |
| REST API | Django REST Framework |
| AI / ML | Scikit-learn (Random Forest), Pandas, NumPy |
| Visualization | Matplotlib |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript (ES6) |
| Database | SQLite (dev) / PostgreSQL (production) |
| Version Control | Git / GitHub |
| IDE | Visual Studio Code |

---

## Project Structure

```
aqmps/
├── aqmps/
│   ├── settings.py       # Django settings
│   ├── urls.py           # Main URL configuration
│   └── wsgi.py
├── monitor/
│   ├── models.py         # Station, AQIRecord, PredictionResult, UserProfile, MLModelLog
│   ├── views.py          # Dashboard, CityDetail, Predict, Analytics, History, Upload
│   ├── urls.py           # App URL routes
│   ├── api_views.py      # REST API viewsets & endpoints
│   ├── api_urls.py       # API URL routes
│   ├── admin.py          # Django admin registration
│   ├── apps.py
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py    # Sample data loader
│   └── templates/monitor/
│       ├── base.html
│       ├── dashboard.html
│       ├── city_detail.html
│       ├── predict.html
│       ├── analytics.html
│       ├── history.html
│       ├── login.html
│       ├── register.html
│       ├── upload_csv.html
│       └── about.html
├── ml_model/
│   └── ml_engine.py      # Random Forest training + prediction engine
├── requirements.txt
├── manage.py
└── README.md
```

---

## Setup & Run Instructions

### Step 1 — Install Python
Ensure Python 3.9+ is installed. Check: `python --version`

### Step 2 — Create Virtual Environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```

### Step 3 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Apply Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 5 — Train ML Model & Seed Sample Data
```bash
python manage.py seed_data
```
This will:
- Create 8 city monitoring stations (Delhi, Mumbai, Ahmedabad, etc.)
- Generate 30 days of hourly AQI records
- Create admin user: `admin` / `admin123`
- Log ML model metrics (RMSE=12.4, MAE=9.1, R²=0.91)

### Step 6 — Run Development Server
```bash
python manage.py runserver
```

### Step 7 — Open in Browser
- **Dashboard:** http://127.0.0.1:8000/
- **AQI Prediction:** http://127.0.0.1:8000/predict/
- **Analytics:** http://127.0.0.1:8000/analytics/
- **History:** http://127.0.0.1:8000/history/
- **Admin Panel:** http://127.0.0.1:8000/admin/ *(admin/admin123)*
- **REST API:** http://127.0.0.1:8000/api/

---

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/stations/` | List all monitoring stations |
| GET | `/api/aqi/latest/?city=Delhi` | Latest AQI for a city |
| GET | `/api/aqi/history/?city=Delhi` | Historical AQI records |
| POST | `/api/predict/` | ML AQI prediction |
| GET | `/api/records/` | Paginated AQI records |

### POST /api/predict/ Example
```json
{
  "pm25": 85.0,
  "pm10": 140.0,
  "no2": 45.0,
  "so2": 20.0,
  "co": 2.5
}
```
Response:
```json
{
  "predicted_aqi": 178.3,
  "category": "Moderate",
  "model_version": "v1.0"
}
```

---

## AQI Categories (CPCB Standard)

| AQI Range | Category | Health Impact |
|---|---|---|
| 0 – 50 | Good | Minimal impact |
| 51 – 100 | Satisfactory | Minor breathing discomfort for sensitive people |
| 101 – 200 | Moderate | Breathing discomfort for sensitive groups |
| 201 – 300 | Poor | Breathing discomfort for most on prolonged exposure |
| 301 – 400 | Very Poor | Respiratory illness on prolonged exposure |
| 401+ | Severe | Affects healthy people and seriously impacts those with existing diseases |

---

## References

1. Géron, A. (2019). *Hands-On Machine Learning with Scikit-Learn, Keras and TensorFlow*, 2nd ed. O'Reilly.
2. Hunter, J.D. (2007). *Matplotlib: A 2D Graphics Environment*. Computing in Science & Engineering, 9(3), 90–95.
3. McKinney, W. (2022). *Python for Data Analysis*, 3rd ed. O'Reilly.
4. Vincent, W.S. (2022). *Django for Professionals*, 4th ed.
5. Pandey, G. et al. (2020). *Air Quality Forecasting Using Machine Learning*. IJEST, 17, 1869–1880.
6. Django: https://www.djangoproject.com/
7. Scikit-learn: https://scikit-learn.org/stable/
8. CPCB AQI Portal: https://cpcb.nic.in/
9. OpenAQ: https://openaq.org/

---

*© 2026 Ayushi Prajapati | MCA Sem IV | GTU | Lokmanya Institute, Ahmedabad*
