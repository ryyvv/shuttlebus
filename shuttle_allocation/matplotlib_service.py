import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import io
import base64
from datetime import datetime, timedelta
from django.db.models import Count, Sum
from .models import Allocation, ShuttleRoute
from .prophet_service import UsageTrendsService

class MatplotlibChartService:
    
    @staticmethod
    def generate_usage_trends_chart(trend_type='daily', period=30, route_id=None):
        """Generate matplotlib charts for usage trends"""
        plt.style.use('seaborn-v0_8')
        fig, ax = plt.subplots(figsize=(12, 6))
        
        if trend_type == 'hourly':
            data = UsageTrendsService.get_hourly_patterns(route_id, period)
            ax.bar(range(24), data['values'], color='skyblue', alpha=0.7)
            ax.set_xlabel('Hour of Day')
            ax.set_ylabel('Usage Count')
            ax.set_title(f'Hourly Usage Patterns (Last {period} days)')
            ax.set_xticks(range(0, 24, 2))
            ax.set_xticklabels([f'{h:02d}:00' for h in range(0, 24, 2)])
            
        elif trend_type == 'daily':
            data = UsageTrendsService.get_daily_trends(route_id, period)
            dates = [datetime.now().date() - timedelta(days=period-i-1) for i in range(len(data['values']))]
            ax.plot(dates, data['values'], marker='o', linewidth=2, markersize=4)
            ax.set_xlabel('Date')
            ax.set_ylabel('Usage Count')
            ax.set_title(f'Daily Usage Trends (Last {period} days)')
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
            ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, period//10)))
            plt.xticks(rotation=45)
            
        elif trend_type == 'route':
            stats = UsageTrendsService.get_route_performance(period)[:10]  # Top 10
            route_names = [stat['route_name'] for stat in stats]
            usage_counts = [stat['total_usage'] for stat in stats]
            
            bars = ax.bar(route_names, usage_counts, color='lightcoral', alpha=0.7)
            ax.set_xlabel('Routes')
            ax.set_ylabel('Total Usage')
            ax.set_title(f'Route Performance (Last {period} days)')
            plt.xticks(rotation=45, ha='right')
            
            # Add value labels on bars
            for bar, count in zip(bars, usage_counts):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                       f'{count}', ha='center', va='bottom')
        
        plt.tight_layout()
        return MatplotlibChartService._fig_to_base64(fig)
    
    @staticmethod
    def generate_forecast_chart(historical_data, forecast_data, route_name):
        """Generate Prophet forecast chart with matplotlib"""
        plt.style.use('seaborn-v0_8')
        fig, ax = plt.subplots(figsize=(14, 8))
        
        # Historical data
        hist_dates = [datetime.strptime(item['date'], '%Y-%m-%d').date() for item in historical_data]
        hist_values = [item['usage'] for item in historical_data]
        
        # Forecast data
        forecast_dates = [datetime.strptime(item['date'], '%Y-%m-%d').date() for item in forecast_data]
        forecast_values = [item['predicted_usage'] for item in forecast_data]
        forecast_lower = [item['lower_bound'] for item in forecast_data]
        forecast_upper = [item['upper_bound'] for item in forecast_data]
        
        # Plot historical data
        ax.plot(hist_dates, hist_values, 'b-', linewidth=2, label='Historical Data', marker='o', markersize=3)
        
        # Plot forecast
        ax.plot(forecast_dates, forecast_values, 'r--', linewidth=2, label='Forecast', marker='s', markersize=3)
        
        # Confidence interval
        ax.fill_between(forecast_dates, forecast_lower, forecast_upper, 
                       alpha=0.3, color='red', label='Confidence Interval')
        
        ax.set_xlabel('Date')
        ax.set_ylabel('Passenger Demand')
        ax.set_title(f'Prophet Demand Forecast - {route_name}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(forecast_dates)//10)))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        return MatplotlibChartService._fig_to_base64(fig)
    
    @staticmethod
    def generate_optimization_chart(allocations):
        """Generate optimization results chart"""
        plt.style.use('seaborn-v0_8')
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
        
        # Route allocation distribution
        route_counts = {}
        route_costs = {}
        
        for allocation in allocations:
            route_name = allocation.schedule.route.name
            route_counts[route_name] = route_counts.get(route_name, 0) + 1
            route_costs[route_name] = route_costs.get(route_name, 0) + float(allocation.discounted_fare or 0)
        
        # Chart 1: Allocation distribution
        routes = list(route_counts.keys())
        counts = list(route_counts.values())
        
        ax1.pie(counts, labels=routes, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Allocation Distribution by Route')
        
        # Chart 2: Cost by route
        costs = [route_costs[route] for route in routes]
        bars = ax2.bar(routes, costs, color='lightgreen', alpha=0.7)
        ax2.set_xlabel('Routes')
        ax2.set_ylabel('Total Cost (₱)')
        ax2.set_title('Total Cost by Route')
        plt.setp(ax2.get_xticklabels(), rotation=45, ha='right')
        
        # Add value labels
        for bar, cost in zip(bars, costs):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                    f'₱{cost:.0f}', ha='center', va='bottom')
        
        plt.tight_layout()
        return MatplotlibChartService._fig_to_base64(fig)
    
    @staticmethod
    def generate_capacity_utilization_chart(period=30):
        """Generate capacity utilization chart"""
        plt.style.use('seaborn-v0_8')
        fig, ax = plt.subplots(figsize=(12, 6))
        
        routes = ShuttleRoute.objects.filter(is_active=True)
        route_names = []
        utilization_rates = []
        
        for route in routes:
            # Calculate utilization (simplified)
            total_allocations = Allocation.objects.filter(
                schedule__route=route,
                allocation_date__gte=datetime.now() - timedelta(days=period)
            ).count()
            
            # Estimate capacity (route capacity * days)
            estimated_capacity = route.capacity * period
            utilization = (total_allocations / estimated_capacity * 100) if estimated_capacity > 0 else 0
            
            route_names.append(route.name)
            utilization_rates.append(min(utilization, 100))  # Cap at 100%
        
        # Create horizontal bar chart
        bars = ax.barh(route_names, utilization_rates, color='orange', alpha=0.7)
        ax.set_xlabel('Utilization Rate (%)')
        ax.set_title(f'Route Capacity Utilization (Last {period} days)')
        ax.set_xlim(0, 100)
        
        # Add percentage labels
        for bar, rate in zip(bars, utilization_rates):
            width = bar.get_width()
            ax.text(width + 1, bar.get_y() + bar.get_height()/2,
                   f'{rate:.1f}%', ha='left', va='center')
        
        # Add reference lines
        ax.axvline(x=80, color='red', linestyle='--', alpha=0.5, label='80% Target')
        ax.axvline(x=100, color='red', linestyle='-', alpha=0.5, label='Full Capacity')
        ax.legend()
        
        plt.tight_layout()
        return MatplotlibChartService._fig_to_base64(fig)
    
    @staticmethod
    def _fig_to_base64(fig):
        """Convert matplotlib figure to base64 string for web display"""
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        plt.close(fig)  # Free memory
        return image_base64
    
    @staticmethod
    def save_chart_to_file(chart_base64, filename):
        """Save base64 chart to file"""
        image_data = base64.b64decode(chart_base64)
        with open(filename, 'wb') as f:
            f.write(image_data)
        return filename