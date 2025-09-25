from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Allocation, ForecastData, ShuttleRoute
from .services import ForecastingService, EmailService
from .google_sheets import GoogleSheetsService

@shared_task
def send_allocation_email(allocation_id):
    """Send allocation confirmation email"""
    try:
        allocation = Allocation.objects.get(id=allocation_id)
        return EmailService.send_allocation_notification(allocation)
    except Allocation.DoesNotExist:
        return False

@shared_task
def generate_daily_forecasts():
    """Generate daily demand forecasts for all active routes"""
    routes = ShuttleRoute.objects.filter(is_active=True)
    results = []
    
    for route in routes:
        forecast = ForecastingService.forecast_demand(route.id, days_ahead=7)
        if forecast is not None:
            results.append(f"Forecast generated for {route.name}")
        else:
            results.append(f"Failed to generate forecast for {route.name}")
    
    return results

@shared_task
def sync_google_sheets_config():
    """Sync configuration from Google Sheets"""
    try:
        sheets_service = GoogleSheetsService()
        config = sheets_service.get_admin_config()
        
        # Update shuttle costs if provided
        if 'shuttle_costs' in config:
            cost_updates = eval(config['shuttle_costs'])  # Assuming JSON string
            sheets_service.update_shuttle_costs(cost_updates)
        
        return "Configuration synced successfully"
    except Exception as e:
        return f"Sync failed: {str(e)}"

@shared_task
def send_daily_report():
    """Send daily allocation report to administrators"""
    try:
        # Get today's allocations
        from datetime import date
        today_allocations = Allocation.objects.filter(
            allocation_date__date=date.today()
        ).count()
        
        # Get email recipients from Google Sheets
        sheets_service = GoogleSheetsService()
        recipients = sheets_service.get_email_recipients()
        
        if not recipients:
            return "No email recipients configured"
        
        subject = f"Daily Shuttle Allocation Report - {date.today()}"
        message = f"""
        Daily Shuttle Allocation Summary
        
        Date: {date.today()}
        Total Allocations Today: {today_allocations}
        
        Please check the admin panel for detailed information.
        """
        
        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            recipients,
            fail_silently=False,
        )
        
        return f"Daily report sent to {len(recipients)} recipients"
    except Exception as e:
        return f"Failed to send daily report: {str(e)}"

@shared_task
def cleanup_old_forecasts():
    """Clean up old forecast data"""
    from datetime import date, timedelta
    
    cutoff_date = date.today() - timedelta(days=90)
    deleted_count = ForecastData.objects.filter(date__lt=cutoff_date).delete()[0]
    
    return f"Cleaned up {deleted_count} old forecast records"