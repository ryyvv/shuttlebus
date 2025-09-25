from django.contrib import admin
from .models import (
    ShuttleRoute, Passenger, ShuttleSchedule, Allocation,
    UploadedFile, AllocationReport, EmailNotification, ForecastData
)

@admin.register(ShuttleRoute)
class ShuttleRouteAdmin(admin.ModelAdmin):
    list_display = ['name', 'origin', 'destination', 'cost_per_trip', 'capacity', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'origin', 'destination']

@admin.register(Passenger)
class PassengerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'department', 'created_at']
    search_fields = ['name', 'email', 'department']

@admin.register(ShuttleSchedule)
class ShuttleScheduleAdmin(admin.ModelAdmin):
    list_display = ['route', 'departure_time', 'arrival_time', 'available_seats', 'is_active']
    list_filter = ['is_active', 'departure_time', 'route']
    date_hierarchy = 'departure_time'

@admin.register(Allocation)
class AllocationAdmin(admin.ModelAdmin):
    list_display = ['passenger', 'schedule', 'status', 'priority_score', 'allocation_date']
    list_filter = ['status', 'allocation_date']
    search_fields = ['passenger__name', 'schedule__route__name']

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['file', 'file_type', 'uploaded_by', 'uploaded_at', 'processed']
    list_filter = ['file_type', 'processed', 'uploaded_at']

@admin.register(AllocationReport)
class AllocationReportAdmin(admin.ModelAdmin):
    list_display = ['title', 'generated_by', 'generated_at', 'total_passengers', 'total_cost']
    list_filter = ['generated_at']
    readonly_fields = ['generated_at']

@admin.register(EmailNotification)
class EmailNotificationAdmin(admin.ModelAdmin):
    list_display = ['subject', 'recipient_email', 'sent_at', 'is_sent']
    list_filter = ['is_sent', 'sent_at']

@admin.register(ForecastData)
class ForecastDataAdmin(admin.ModelAdmin):
    list_display = ['route', 'date', 'predicted_demand', 'actual_demand', 'created_at']
    list_filter = ['date', 'route', 'created_at']
    date_hierarchy = 'date'