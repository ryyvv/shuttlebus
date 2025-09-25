import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from django.db.models import Count, Q
from .models import Allocation, ShuttleRoute
import json

try:
    from prophet import Prophet
    import warnings
    warnings.filterwarnings('ignore')
    PROPHET_AVAILABLE = True
except ImportError:
    try:
        from fbprophet import Prophet
        import warnings
        warnings.filterwarnings('ignore')
        PROPHET_AVAILABLE = True
    except ImportError:
        PROPHET_AVAILABLE = False

class ProphetForecastService:
    
    @staticmethod
    def generate_usage_forecast(route_id, forecast_days=30):
        """Generate Prophet forecast for shuttle usage"""
        if not PROPHET_AVAILABLE:
            return ProphetForecastService._generate_simple_forecast(route_id, forecast_days)
            
        try:
            # Get historical data
            historical_data = ProphetForecastService._get_historical_data(route_id)
            
            if len(historical_data) < 10:  # Need minimum data points
                return None
                
            # Prepare data for Prophet
            df = pd.DataFrame(historical_data)
            df['ds'] = pd.to_datetime(df['date'])
            df['y'] = df['usage']
            df = df[['ds', 'y']]
            
            # Create and fit Prophet model
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=True,
                changepoint_prior_scale=0.05
            )
            model.fit(df)
            
            # Generate future dates
            future = model.make_future_dataframe(periods=forecast_days)
            forecast = model.predict(future)
            
            # Prepare results
            result = {
                'historical_data': historical_data,
                'forecast_data': ProphetForecastService._format_forecast(forecast, forecast_days),
                'chart_data': ProphetForecastService._prepare_chart_data(df, forecast, forecast_days),
                'start_date': datetime.now().date().strftime('%Y-%m-%d'),
                'end_date': (datetime.now() + timedelta(days=forecast_days)).date().strftime('%Y-%m-%d'),
                'growth_rate': ProphetForecastService._calculate_growth_rate(forecast, forecast_days)
            }
            
            return result
            
        except Exception as e:
            print(f"Prophet forecast error: {e}")
            return ProphetForecastService._generate_simple_forecast(route_id, forecast_days)
    
    @staticmethod
    def _generate_simple_forecast(route_id, forecast_days=30):
        """Generate simple linear forecast when Prophet fails"""
        try:
            # Get historical data
            historical_data = ProphetForecastService._get_historical_data(route_id)
            
            if len(historical_data) < 3:
                return None
            
            # Calculate simple trend
            recent_values = [item['usage'] for item in historical_data[-7:]]
            avg_usage = sum(recent_values) / len(recent_values)
            
            # Simple linear trend
            if len(recent_values) >= 2:
                trend = (recent_values[-1] - recent_values[0]) / len(recent_values)
            else:
                trend = 0
            
            # Generate forecast
            forecast_data = []
            start_date = datetime.now().date()
            
            for i in range(forecast_days):
                date = start_date + timedelta(days=i)
                predicted = max(0, int(avg_usage + (trend * i)))
                lower = max(0, int(predicted * 0.8))
                upper = int(predicted * 1.2)
                
                forecast_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'predicted_usage': predicted,
                    'lower_bound': lower,
                    'upper_bound': upper
                })
            
            # Prepare chart data
            chart_data = {
                'dates': [item['date'] for item in historical_data] + [item['date'] for item in forecast_data],
                'historical': [item['usage'] for item in historical_data] + [None] * len(forecast_data),
                'forecast': [None] * len(historical_data) + [item['predicted_usage'] for item in forecast_data],
                'upper': [None] * len(historical_data) + [item['upper_bound'] for item in forecast_data],
                'lower': [None] * len(historical_data) + [item['lower_bound'] for item in forecast_data]
            }
            
            return {
                'historical_data': historical_data,
                'forecast_data': forecast_data,
                'chart_data': chart_data,
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': (start_date + timedelta(days=forecast_days)).strftime('%Y-%m-%d'),
                'growth_rate': trend * 7  # Weekly growth rate
            }
            
        except Exception as e:
            print(f"Simple forecast error: {e}")
            return None
    
    @staticmethod
    def _get_historical_data(route_id, days_back=90):
        """Get historical usage data for the route"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        # Get daily usage counts
        daily_usage = Allocation.objects.filter(
            schedule__route_id=route_id,
            allocation_date__date__gte=start_date,
            allocation_date__date__lte=end_date,
            status__in=['confirmed', 'pending']
        ).extra(
            select={'date': "DATE(allocation_date)"}
        ).values('date').annotate(
            usage=Count('id')
        ).order_by('date')
        
        # Fill missing dates with 0
        data = []
        current_date = start_date
        usage_dict = {item['date']: item['usage'] for item in daily_usage}
        
        while current_date <= end_date:
            data.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'usage': usage_dict.get(current_date, 0)
            })
            current_date += timedelta(days=1)
            
        return data
    
    @staticmethod
    def _format_forecast(forecast, forecast_days):
        """Format forecast data for display"""
        forecast_data = []
        start_idx = len(forecast) - forecast_days
        
        for i in range(start_idx, len(forecast)):
            row = forecast.iloc[i]
            forecast_data.append({
                'date': row['ds'].strftime('%Y-%m-%d'),
                'predicted_usage': max(0, int(row['yhat'])),
                'lower_bound': max(0, int(row['yhat_lower'])),
                'upper_bound': max(0, int(row['yhat_upper']))
            })
            
        return forecast_data
    
    @staticmethod
    def _prepare_chart_data(historical_df, forecast, forecast_days):
        """Prepare data for Chart.js"""
        # Historical data
        historical_dates = historical_df['ds'].dt.strftime('%Y-%m-%d').tolist()
        historical_values = historical_df['y'].tolist()
        
        # Forecast data
        forecast_start = len(forecast) - forecast_days
        forecast_dates = forecast['ds'].iloc[forecast_start:].dt.strftime('%Y-%m-%d').tolist()
        forecast_values = forecast['yhat'].iloc[forecast_start:].apply(lambda x: max(0, int(x))).tolist()
        upper_values = forecast['yhat_upper'].iloc[forecast_start:].apply(lambda x: max(0, int(x))).tolist()
        lower_values = forecast['yhat_lower'].iloc[forecast_start:].apply(lambda x: max(0, int(x))).tolist()
        
        # Combine dates
        all_dates = historical_dates + forecast_dates
        
        # Prepare datasets
        historical_extended = historical_values + [None] * len(forecast_dates)
        forecast_extended = [None] * len(historical_dates) + forecast_values
        upper_extended = [None] * len(historical_dates) + upper_values
        lower_extended = [None] * len(historical_dates) + lower_values
        
        return {
            'dates': all_dates,
            'historical': historical_extended,
            'forecast': forecast_extended,
            'upper': upper_extended,
            'lower': lower_extended
        }
    
    @staticmethod
    def _calculate_growth_rate(forecast, forecast_days):
        """Calculate predicted growth rate"""
        if len(forecast) < forecast_days + 7:
            return 0
            
        recent_avg = forecast['yhat'].iloc[-forecast_days-7:-forecast_days].mean()
        forecast_avg = forecast['yhat'].iloc[-forecast_days:].mean()
        
        if recent_avg > 0:
            growth_rate = ((forecast_avg - recent_avg) / recent_avg) * 100
            return round(growth_rate, 1)
        
        return 0

class UsageTrendsService:
    
    @staticmethod
    def get_hourly_patterns(route_id=None, days=30):
        """Get hourly usage patterns"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        query = Allocation.objects.filter(
            allocation_date__gte=start_date,
            status__in=['confirmed', 'pending']
        )
        
        if route_id:
            query = query.filter(schedule__route_id=route_id)
            
        hourly_data = query.extra(
            select={'hour': "strftime('%%H', allocation_date)"}
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('hour')
        
        # Format for chart with AM/PM
        labels = []
        for hour in range(24):
            if hour == 0:
                labels.append("12:00 AM")
            elif hour < 12:
                labels.append(f"{hour}:00 AM")
            elif hour == 12:
                labels.append("12:00 PM")
            else:
                labels.append(f"{hour-12}:00 PM")
        
        values = [0] * 24
        
        for item in hourly_data:
            hour = int(item['hour'])
            values[hour] = item['count']
        
        # Format peak hour with AM/PM
        peak_hour_24 = values.index(max(values)) if values else 0
        if peak_hour_24 == 0:
            peak_hour_formatted = "12:00 AM"
        elif peak_hour_24 < 12:
            peak_hour_formatted = f"{peak_hour_24}:00 AM"
        elif peak_hour_24 == 12:
            peak_hour_formatted = "12:00 PM"
        else:
            peak_hour_formatted = f"{peak_hour_24-12}:00 PM"
            
        return {
            'labels': labels,
            'values': values,
            'peak_hour': peak_hour_formatted if values else "N/A"
        }
    
    @staticmethod
    def get_daily_trends(route_id=None, days=30):
        """Get daily usage trends"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        query = Allocation.objects.filter(
            allocation_date__date__gte=start_date,
            allocation_date__date__lte=end_date,
            status__in=['confirmed', 'pending']
        )
        
        if route_id:
            query = query.filter(schedule__route_id=route_id)
            
        daily_data = query.extra(
            select={'date': "DATE(allocation_date)"}
        ).values('date').annotate(
            count=Count('id')
        ).order_by('date')
        
        # Fill missing dates
        labels = []
        values = []
        current_date = start_date
        data_dict = {item['date']: item['count'] for item in daily_data}
        
        while current_date <= end_date:
            labels.append(current_date.strftime('%m-%d'))
            values.append(data_dict.get(current_date, 0))
            current_date += timedelta(days=1)
            
        return {
            'labels': labels,
            'values': values,
            'avg_daily': sum(values) / len(values) if values else 0
        }
    
    @staticmethod
    def get_route_performance(days=30):
        """Get route performance statistics"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        routes = ShuttleRoute.objects.filter(is_active=True)
        stats = []
        
        for route in routes:
            allocations = Allocation.objects.filter(
                schedule__route=route,
                allocation_date__date__gte=start_date,
                status__in=['confirmed', 'pending']
            )
            
            total_usage = allocations.count()
            avg_daily = total_usage / days if days > 0 else 0
            
            # Get peak hour
            hourly = allocations.extra(
                select={'hour': "strftime('%%H', allocation_date)"}
            ).values('hour').annotate(count=Count('id')).order_by('-count').first()
            
            if hourly:
                hour_24 = int(hourly['hour'])
                if hour_24 == 0:
                    peak_hour = "12:00 AM"
                elif hour_24 < 12:
                    peak_hour = f"{hour_24}:00 AM"
                elif hour_24 == 12:
                    peak_hour = "12:00 PM"
                else:
                    peak_hour = f"{hour_24-12}:00 PM"
            else:
                peak_hour = "N/A"
            
            # Calculate utilization (assuming average capacity)
            total_capacity = route.capacity * days  # Simplified calculation
            utilization = (total_usage / total_capacity * 100) if total_capacity > 0 else 0
            
            # Simple trend calculation (last week vs previous week)
            mid_date = start_date + timedelta(days=days//2)
            recent_usage = allocations.filter(allocation_date__date__gte=mid_date).count()
            previous_usage = allocations.filter(allocation_date__date__lt=mid_date).count()
            
            trend = 0
            if previous_usage > 0:
                trend = ((recent_usage - previous_usage) / previous_usage) * 100
            
            stats.append({
                'route_name': route.name,
                'total_usage': total_usage,
                'avg_daily': avg_daily,
                'peak_hour': peak_hour,
                'utilization': min(utilization, 100),  # Cap at 100%
                'trend': trend
            })
            
        return sorted(stats, key=lambda x: x['total_usage'], reverse=True)
    
    @staticmethod
    def get_trend_insights(route_id=None, days=30):
        """Get trend insights and statistics"""
        daily_data = UsageTrendsService.get_daily_trends(route_id, days)
        hourly_data = UsageTrendsService.get_hourly_patterns(route_id, days)
        
        # Calculate growth trend
        values = daily_data['values']
        if len(values) >= 14:
            recent_avg = sum(values[-7:]) / 7
            previous_avg = sum(values[-14:-7]) / 7
            growth = ((recent_avg - previous_avg) / previous_avg * 100) if previous_avg > 0 else 0
        else:
            growth = 0
            
        # Calculate capacity utilization (simplified)
        total_usage = sum(values)
        estimated_capacity = 50 * days  # Assuming average 50 seats per day
        utilization = (total_usage / estimated_capacity * 100) if estimated_capacity > 0 else 0
        
        return {
            'peak_time': hourly_data['peak_hour'],
            'avg_daily': daily_data['avg_daily'],
            'growth': growth,
            'utilization': min(utilization, 100)
        }