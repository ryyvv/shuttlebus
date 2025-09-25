from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_file, name='upload_file'),
    path('optimize/', views.optimize_allocation, name='optimize_allocation'),
    path('forecasting/', views.forecasting, name='forecasting'),
    path('reports/', views.reports, name='reports'),
    path('analytics/', views.analytics, name='analytics'),
    path('allocation/<int:allocation_id>/', views.allocation_detail, name='allocation_detail'),
    path('download-report/<int:report_id>/', views.download_report, name='download_report'),
    path('routes/', views.routes_list, name='routes_list'),
    path('usage-trends/', views.usage_trends, name='usage_trends'),
    path('generate-prophet-forecast/', views.generate_prophet_forecast, name='generate_prophet_forecast'),
    path('matplotlib-chart/<str:chart_type>/', views.matplotlib_chart, name='matplotlib_chart'),
]