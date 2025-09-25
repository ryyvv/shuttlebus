# Shuttle Allocation System

A comprehensive Django-based shuttle allocation system with optimization, forecasting, and analytics capabilities.

## Features

### Core Functionality
- **Excel File Upload**: Upload passenger data, shuttle schedules, and route information via Excel files
- **Optimization Engine**: Uses PuLP linear programming to minimize costs while respecting capacity constraints
- **Demand Forecasting**: Prophet-based time-series forecasting for passenger demand prediction
- **Real-time Analytics**: Interactive dashboards with matplotlib visualizations
- **Email Notifications**: Automated SMTP-based notifications for allocations and reports
- **Google Sheets Integration**: Live configuration management and historical data storage

### Technologies Used
- **Backend**: Django 4.2, Python 3.8+
- **Optimization**: PuLP (Linear Programming)
- **Forecasting**: Facebook Prophet
- **Visualization**: Matplotlib, Chart.js
- **Task Queue**: Celery with Redis
- **Database**: SQLite (default), PostgreSQL support
- **Frontend**: Bootstrap 5, JavaScript
- **APIs**: Google Sheets API, Django REST Framework

## Installation

### Prerequisites
- Python 3.8+
- Redis server
- Google Sheets API credentials (optional)

### Setup Steps

1. **Clone and Setup Environment**
```bash
git clone <repository-url>
cd djangoMCPLLM
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Environment Configuration**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Database Setup**
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```
**Sample admin user creation:**
- Username: `admin`
- Email: `admin@shuttlesystem.com`
- Password: `shuttle123` (change in production)

4. **Start Services**
```bash
# Terminal 1: Django server
python manage.py runserver

# Terminal 2: Celery worker
celery -A celery_app worker --loglevel=info

# Terminal 3: Celery beat (for scheduled tasks)
celery -A celery_app beat --loglevel=info
```

## Usage

### 1. Data Upload
- Navigate to `/upload/`
- Upload Excel files with passenger, schedule, or route data
- System automatically processes and validates data

### 2. Optimization
- Go to `/optimize/`
- Click "Start Optimization" to run allocation algorithm
- View results with cost analysis and visualizations

### 3. Forecasting
- Access `/forecasting/`
- Select route and forecast period
- Generate Prophet-based demand predictions

### 4. Analytics & Reports
- Dashboard: Real-time metrics and recent allocations
- Analytics: Route utilization and trend analysis
- Reports: Generate and email detailed allocation reports

## File Formats

### Passengers Excel Format
| name | email | phone | department |
|------|-------|-------|------------|
| John Doe | john@example.com | 123-456-7890 | IT |

### Schedules Excel Format
| route_name | departure_time | arrival_time | available_seats |
|------------|----------------|--------------|-----------------|
| Route A | 2024-01-15 08:00 | 2024-01-15 09:00 | 50 |

### Routes Excel Format
| name | origin | destination | cost_per_trip | capacity |
|------|--------|-------------|---------------|----------|
| Route A | Downtown | Airport | 25.00 | 50 |

## Google Sheets Integration

### Setup

**Step 1: Create Google Cloud Project**
- Go to [console.cloud.google.com](https://console.cloud.google.com)
- Click "New Project" → Enter project name → Create

**Step 2: Enable Sheets API**
- Go to "APIs & Services" → "Library"
- Search "Google Sheets API" → Click → Enable

**Step 3: Create Service Account**
- Go to "IAM & Admin" → "Service Accounts"
- Click "Create Service Account"
- Name: `shuttle-system` → Create
- Role: "Editor" → Continue → Done
- Click on created account → "Keys" tab
- "Add Key" → "Create New Key" → JSON → Download

**Step 4: Create & Share Spreadsheet**
- Create new Google Spreadsheet
- Copy spreadsheet ID from URL: `docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`
- Share spreadsheet with service account email (from JSON file)
- Give "Editor" permissions

**Step 5: Configure Environment**
```bash
# In .env file
GOOGLE_SHEETS_CREDENTIALS_FILE=/path/to/downloaded-credentials.json
GOOGLE_SHEETS_SPREADSHEET_ID=your_spreadsheet_id_here
```

### Sheet Structure
- **HistoricalData**: Date, RouteID, Demand
- **AdminConfig**: Setting, Value
- **ShuttleCosts**: Route, Cost
- **EmailRecipients**: Email addresses
- **EmailTemplates**: Template Type, Subject, Body

## API Endpoints

- `GET /api/routes/` - List all active routes
- `GET /api/schedules/` - List schedules (filter by route_id)
- `GET /api/forecast/{route_id}/` - Get forecast data for route

## Background Tasks

### Scheduled Tasks
- **Daily Forecasts**: Generate forecasts at 6 AM
- **Config Sync**: Sync Google Sheets config every 30 minutes
- **Daily Reports**: Send reports at 6 PM
- **Cleanup**: Remove old forecasts weekly

### Manual Tasks
- Email notifications for allocations
- Report generation and distribution

## Architecture

```
├── shuttle_system/          # Django project settings
├── shuttle_allocation/      # Main application
│   ├── models.py           # Database models
│   ├── views.py            # Web views
│   ├── services.py         # Business logic
│   ├── tasks.py            # Celery tasks
│   └── google_sheets.py    # Google Sheets integration
├── templates/              # HTML templates
├── static/                 # CSS, JS, images
└── media/                  # Uploaded files
```

## Optimization Algorithm

The system uses PuLP linear programming with:
- **Objective**: Minimize total transportation cost
- **Constraints**: 
  - Each passenger gets exactly one allocation
  - Shuttle capacity limits respected
  - Schedule availability considered

## Forecasting Model

Prophet time-series forecasting with:
- Historical demand data from Google Sheets
- Seasonal patterns detection
- Confidence intervals
- 30-day default forecast horizon

## Security Considerations

- CSRF protection enabled
- File upload validation
- User authentication required
- Environment variable configuration
- SQL injection protection via Django ORM

## Monitoring & Logging

- Django admin interface for data management
- Celery task monitoring
- Email notification status tracking
- File processing status indicators

## Deployment

### Production Settings
- Set `DEBUG=False`
- Configure proper database (PostgreSQL recommended)
- Use environment variables for secrets
- Set up proper email backend
- Configure static file serving
- Use process manager (systemd, supervisor)

### Docker Deployment (Optional)
```dockerfile
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Check Django documentation
- Review Celery documentation
- Consult Prophet forecasting guide
- Check Google Sheets API documentation