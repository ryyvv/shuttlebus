from django.urls import path
from . import views

urlpatterns = [
    path('routes/', views.api_routes, name='api_routes'),
    path('schedules/', views.api_schedules, name='api_schedules'),
    path('forecast/<int:route_id>/', views.api_forecast_data, name='api_forecast_data'),
]