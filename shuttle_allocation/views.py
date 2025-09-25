from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Sum, Count
from datetime import datetime, timedelta
import json

from .models import (
    ShuttleRoute, Passenger, ShuttleSchedule, Allocation,
    UploadedFile, AllocationReport, ForecastData
)
from .services import (
    OptimizationService, ForecastingService, VisualizationService,
    EmailService, DataProcessingService
)
from .forms import FileUploadForm, AllocationForm

def dashboard(request):
    """Main dashboard view"""
    context = {
        'total_passengers': Passenger.objects.count(),
        'total_routes': ShuttleRoute.objects.filter(is_active=True).count(),
        'total_schedules': ShuttleSchedule.objects.filter(is_active=True).count(),
        'pending_allocations': Allocation.objects.filter(status='pending').count(),
        'recent_allocations': Allocation.objects.select_related('passenger', 'schedule__route').order_by('-allocation_date')[:10]
    }
    return render(request, 'shuttle_allocation/dashboard.html', context)

@login_required
def upload_file(request):
    """Handle file uploads"""
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.save(commit=False)
            uploaded_file.uploaded_by = request.user
            uploaded_file.save()
            
            # Process the file
            success = DataProcessingService.process_excel_file(
                uploaded_file.file.path,
                uploaded_file.file_type
            )
            
            if success:
                uploaded_file.processed = True
                uploaded_file.save()
                messages.success(request, 'File uploaded and processed successfully!')
            else:
                messages.error(request, 'Error processing file. Please check the format.')
            
            return redirect('upload_file')
    else:
        form = FileUploadForm()
    
    recent_uploads = UploadedFile.objects.filter(uploaded_by=request.user).order_by('-uploaded_at')[:10]
    return render(request, 'shuttle_allocation/upload.html', {
        'form': form,
        'recent_uploads': recent_uploads
    })

@login_required
def optimize_allocation(request):
    """Optimize shuttle allocation"""
    # Get current status data
    unallocated_passengers = Passenger.objects.exclude(
        allocation__status__in=['confirmed', 'pending']
    ).count()
    total_passengers = Passenger.objects.count()
    
    available_schedules = ShuttleSchedule.objects.filter(
        is_active=True,
        departure_time__gte=datetime.now(),
        available_seats__gt=0
    ).count()
    total_schedules = ShuttleSchedule.objects.filter(is_active=True).count()
    
    total_capacity = ShuttleSchedule.objects.filter(
        is_active=True,
        departure_time__gte=datetime.now()
    ).aggregate(total=Sum('available_seats'))['total'] or 0
    max_capacity = ShuttleRoute.objects.filter(is_active=True).aggregate(
        total=Sum('capacity')
    )['total'] or 1
    
    # Calculate percentages
    unallocated_percentage = (unallocated_passengers / max(total_passengers, 1)) * 100 if total_passengers > 0 else 0
    available_percentage = (available_schedules / max(total_schedules, 1)) * 100 if total_schedules > 0 else 0
    capacity_percentage = (total_capacity / max_capacity) * 100 if max_capacity > 0 else 0
    
    if request.method == 'POST':
        # Get unallocated passengers and available schedules
        passengers = Passenger.objects.exclude(
            allocation__status__in=['confirmed', 'pending']
        )
        schedules = ShuttleSchedule.objects.filter(
            is_active=True,
            departure_time__gte=datetime.now(),
            available_seats__gt=0
        )
        
        if not passengers.exists() or not schedules.exists():
            messages.warning(request, 'No passengers or schedules available for optimization.')
            return redirect('optimize_allocation')
        
        # Run optimization
        allocations, total_cost = OptimizationService.optimize_allocation(
            list(passengers), list(schedules)
        )
        
        # Save allocations
        allocation_objects = []
        for alloc_data in allocations:
            allocation = Allocation.objects.create(
                passenger=alloc_data['passenger'],
                schedule=alloc_data['schedule'],
                status='pending'
            )
            allocation_objects.append(allocation)
            
            # Send notification email
            EmailService.send_allocation_notification(allocation)
        
        # Create visualization
        chart_data = VisualizationService.create_allocation_chart(allocations)
        cost_chart = VisualizationService.create_cost_analysis_chart(allocations)
        
        messages.success(request, f'Optimization completed! {len(allocations)} passengers allocated. Total cost: ${total_cost}')
        
        return render(request, 'shuttle_allocation/optimization_result.html', {
            'allocations': allocation_objects,
            'total_cost': total_cost,
            'chart_data': chart_data,
            'cost_chart': cost_chart
        })
    
    context = {
        'unallocated_passengers': unallocated_passengers,
        'unallocated_percentage': unallocated_percentage,
        'available_schedules': available_schedules,
        'available_percentage': available_percentage,
        'total_capacity': total_capacity,
        'capacity_percentage': capacity_percentage
    }
    return render(request, 'shuttle_allocation/optimize.html', context)

@login_required
def forecasting(request):
    """Demand forecasting view"""
    routes = ShuttleRoute.objects.filter(is_active=True)
    forecasts = []
    
    if request.method == 'POST':
        route_id = request.POST.get('route_id')
        days_ahead = int(request.POST.get('days_ahead', 30))
        
        if route_id:
            forecast_data = ForecastingService.forecast_demand(route_id, days_ahead)
            if forecast_data is not None:
                # Create forecast objects from the returned data
                route = ShuttleRoute.objects.get(id=route_id)
                for item in forecast_data:
                    ForecastData.objects.update_or_create(
                        date=item['date'],
                        route=route,
                        defaults={
                            'predicted_demand': item['predicted_demand'],
                            'confidence_interval_lower': item['confidence_lower'],
                            'confidence_interval_upper': item['confidence_upper']
                        }
                    )
                
                forecasts = ForecastData.objects.filter(
                    route_id=route_id,
                    date__gte=datetime.now().date()
                ).select_related('route').order_by('date')[:days_ahead]
                messages.success(request, 'Forecast generated successfully!')
            else:
                messages.error(request, 'Error generating forecast. Check historical data.')
    
    return render(request, 'shuttle_allocation/forecasting.html', {
        'routes': routes,
        'forecasts': forecasts
    })

@login_required
def reports(request):
    """Generate and view reports"""
    if request.method == 'POST':
        title = request.POST.get('title', f'Report {datetime.now().strftime("%Y-%m-%d")}')
        
        # Generate report data
        total_passengers = Allocation.objects.filter(status='confirmed').count()
        total_shuttles = ShuttleSchedule.objects.filter(is_active=True).count()
        total_cost = Allocation.objects.filter(status='confirmed').aggregate(
            total=Sum('schedule__route__cost_per_trip')
        )['total'] or 0
        
        # Calculate optimization score (simplified)
        optimization_score = min(100, (total_passengers / max(total_shuttles, 1)) * 100)
        
        report = AllocationReport.objects.create(
            title=title,
            generated_by=request.user,
            total_passengers=total_passengers,
            total_shuttles=total_shuttles,
            total_cost=total_cost,
            optimization_score=optimization_score
        )
        
        messages.success(request, 'Report generated successfully!')
        return redirect('reports')
    
    reports_list = AllocationReport.objects.order_by('-generated_at')
    paginator = Paginator(reports_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'shuttle_allocation/reports.html', {
        'page_obj': page_obj
    })

def analytics(request):
    """Analytics dashboard"""
    # Route utilization
    route_stats = ShuttleRoute.objects.annotate(
        total_allocations=Count('shuttleschedule__allocation'),
        total_cost=Sum('shuttleschedule__allocation__schedule__route__cost_per_trip')
    ).filter(is_active=True)
    
    # Monthly trends
    monthly_data = Allocation.objects.filter(
        allocation_date__gte=datetime.now() - timedelta(days=365)
    ).extra(
        select={'month': "strftime('%%Y-%%m', allocation_date)"}
    ).values('month').annotate(
        count=Count('id'),
        cost=Sum('schedule__route__cost_per_trip')
    ).order_by('month')
    
    # Convert to JSON serializable format
    monthly_data_json = [{
        'month': item['month'],
        'count': item['count'],
        'cost': float(item['cost']) if item['cost'] else 0
    } for item in monthly_data]
    
    context = {
        'route_stats': route_stats,
        'monthly_data': monthly_data_json
    }
    
    return render(request, 'shuttle_allocation/analytics.html', context)

@login_required
def allocation_detail(request, allocation_id):
    """View allocation details"""
    allocation = get_object_or_404(Allocation, id=allocation_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'confirm':
            allocation.status = 'confirmed'
            allocation.save()
            messages.success(request, 'Allocation confirmed!')
        elif action == 'cancel':
            allocation.status = 'cancelled'
            allocation.save()
            messages.success(request, 'Allocation cancelled!')
    
    return render(request, 'shuttle_allocation/allocation_detail.html', {
        'allocation': allocation
    })

def api_routes(request):
    """API endpoint for routes"""
    routes = ShuttleRoute.objects.filter(is_active=True).values(
        'id', 'name', 'origin', 'destination', 'cost_per_trip', 'capacity'
    )
    return JsonResponse(list(routes), safe=False)

def api_schedules(request):
    """API endpoint for schedules"""
    route_id = request.GET.get('route_id')
    schedules = ShuttleSchedule.objects.filter(is_active=True)
    
    if route_id:
        schedules = schedules.filter(route_id=route_id)
    
    schedules_data = schedules.values(
        'id', 'route__name', 'departure_time', 'arrival_time', 'available_seats'
    )
    
    return JsonResponse(list(schedules_data), safe=False)

def api_forecast_data(request, route_id):
    """API endpoint for forecast data"""
    forecasts = ForecastData.objects.filter(
        route_id=route_id,
        date__gte=datetime.now().date()
    ).order_by('date')[:30]
    
    forecast_data = [{
        'date': f.date.isoformat(),
        'predicted_demand': f.predicted_demand,
        'confidence_lower': f.confidence_interval_lower,
        'confidence_upper': f.confidence_interval_upper
    } for f in forecasts]
    
    return JsonResponse(forecast_data, safe=False)

@login_required
def download_report(request, report_id):
    """Download allocation report"""
    report = get_object_or_404(AllocationReport, id=report_id)
    
    # Generate CSV content
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report.title}.csv"'
    
    import csv
    writer = csv.writer(response)
    
    # Write header
    writer.writerow(['Report Title', 'Generated Date', 'Total Passengers', 'Total Shuttles', 'Total Cost', 'Optimization Score'])
    writer.writerow([report.title, report.generated_at.strftime('%Y-%m-%d %H:%M'), report.total_passengers, report.total_shuttles, f'₱{report.total_cost:,.2f}', report.optimization_score])
    
    writer.writerow([])  # Empty row
    writer.writerow(['Allocation Details'])
    writer.writerow(['Passenger', 'Route', 'Departure', 'Status', 'Cost'])
    
    # Get allocations for this report period
    allocations = Allocation.objects.filter(
        allocation_date__date=report.generated_at.date()
    ).select_related('passenger', 'schedule__route')
    
    for allocation in allocations:
        writer.writerow([
            allocation.passenger.name,
            allocation.schedule.route.name,
            allocation.schedule.departure_time.strftime('%Y-%m-%d %H:%M'),
            allocation.get_status_display(),
            f'₱{float(allocation.schedule.route.cost_per_trip):,.2f}'
        ])
    
    return response

@login_required
def routes_list(request):
    """Display all shuttle routes with map"""
    routes = ShuttleRoute.objects.filter(is_active=True).order_by('name')
    
    context = {
        'routes': routes
    }
    return render(request, 'shuttle_allocation/routes.html', context)

@login_required
def usage_trends(request):
    """Display shuttle usage trends with Prophet forecasting"""
    from .prophet_service import UsageTrendsService, ProphetForecastService
    
    routes = ShuttleRoute.objects.filter(is_active=True)
    context = {'routes': routes}
    
    if request.method == 'POST':
        trend_type = request.POST.get('trend_type', 'daily')
        period = int(request.POST.get('period', 30))
        route_id = request.POST.get('route_id') or None
        
        # Generate trend data based on type
        if trend_type == 'hourly':
            trend_data = UsageTrendsService.get_hourly_patterns(route_id, period)
        elif trend_type == 'daily':
            trend_data = UsageTrendsService.get_daily_trends(route_id, period)
        elif trend_type == 'route':
            trend_data = {'labels': [], 'values': []}
            context['usage_stats'] = UsageTrendsService.get_route_performance(period)
        else:  # capacity
            trend_data = UsageTrendsService.get_daily_trends(route_id, period)
            
        context.update({
            'trend_data': trend_data,
            'trend_insights': UsageTrendsService.get_trend_insights(route_id, period)
        })
    
    # Get usage statistics
    if 'usage_stats' not in context:
        context['usage_stats'] = UsageTrendsService.get_route_performance(30)
    
    return render(request, 'shuttle_allocation/usage_trends.html', context)

@login_required
def matplotlib_chart(request, chart_type):
    """Generate matplotlib charts for web display"""
    from .matplotlib_service import MatplotlibChartService
    
    period = int(request.GET.get('period', 30))
    route_id = request.GET.get('route_id')
    
    if chart_type == 'trends':
        trend_type = request.GET.get('trend_type', 'daily')
        chart_base64 = MatplotlibChartService.generate_usage_trends_chart(trend_type, period, route_id)
    elif chart_type == 'capacity':
        chart_base64 = MatplotlibChartService.generate_capacity_utilization_chart(period)
    else:
        chart_base64 = None
    
    if chart_base64:
        from django.http import HttpResponse
        import base64
        image_data = base64.b64decode(chart_base64)
        return HttpResponse(image_data, content_type='image/png')
    
    return HttpResponse('Chart not found', status=404)

@login_required
def generate_prophet_forecast(request):
    """Generate Prophet forecast for specific route"""
    from .prophet_service import ProphetForecastService
    
    if request.method == 'POST':
        route_id = request.POST.get('route_id')
        forecast_days = int(request.POST.get('forecast_days', 30))
        
        if route_id:
            forecast_result = ProphetForecastService.generate_usage_forecast(route_id, forecast_days)
            
            if forecast_result:
                # Store forecast in session for display
                request.session['prophet_forecast'] = forecast_result
                from .prophet_service import PROPHET_AVAILABLE
                if PROPHET_AVAILABLE:
                    messages.success(request, f'Prophet forecast generated for {forecast_days} days!')
                else:
                    messages.success(request, f'Simple forecast generated for {forecast_days} days! (Prophet not available)')
            else:
                messages.error(request, 'Unable to generate forecast. Need more historical data.')
        else:
            messages.error(request, 'Please select a route for forecasting.')
    
    return redirect('usage_trends')