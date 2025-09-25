import pulp
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime, timedelta
from django.core.mail import send_mail
from django.conf import settings
from .models import ShuttleRoute, Passenger, ShuttleSchedule, Allocation
from .google_sheets import GoogleSheetsService

class OptimizationService:
    @staticmethod
    def optimize_allocation(passengers, schedules):
        """Optimize shuttle allocation using PuLP linear programming"""
        prob = pulp.LpProblem("Shuttle_Allocation", pulp.LpMinimize)
        
        # Decision variables
        allocation_vars = {}
        for p in passengers:
            for s in schedules:
                allocation_vars[(p.id, s.id)] = pulp.LpVariable(
                    f"alloc_{p.id}_{s.id}", cat='Binary'
                )
        
        # Objective function: minimize total cost
        prob += pulp.lpSum([
            allocation_vars[(p.id, s.id)] * s.route.cost_per_trip
            for p in passengers for s in schedules
        ])
        
        # Constraints
        # Each passenger gets exactly one allocation
        for p in passengers:
            prob += pulp.lpSum([
                allocation_vars[(p.id, s.id)] for s in schedules
            ]) == 1
        
        # Capacity constraints
        for s in schedules:
            prob += pulp.lpSum([
                allocation_vars[(p.id, s.id)] for p in passengers
            ]) <= s.available_seats
        
        prob.solve()
        
        allocations = []
        total_cost = 0
        
        if prob.status == pulp.LpStatusOptimal:
            for p in passengers:
                for s in schedules:
                    if allocation_vars[(p.id, s.id)].value() == 1:
                        allocations.append({
                            'passenger': p,
                            'schedule': s,
                            'cost': s.route.cost_per_trip
                        })
                        total_cost += s.route.cost_per_trip
        
        return allocations, total_cost

class ForecastingService:
    @staticmethod
    def forecast_demand(route_id, days_ahead=30):
        """Simple demand forecasting (Prophet removed due to Python 3.13 compatibility)"""
        try:
            # Simple moving average forecast as fallback
            route = ShuttleRoute.objects.get(id=route_id)
            
            # Mock forecast data for demonstration
            forecast_data = []
            base_demand = route.capacity * 0.7  # 70% capacity as base
            
            for i in range(days_ahead):
                date = datetime.now().date() + timedelta(days=i+1)
                predicted_demand = int(base_demand + (i % 7) * 5)  # Weekly pattern
                
                forecast_data.append({
                    'date': date,
                    'predicted_demand': predicted_demand,
                    'confidence_lower': predicted_demand * 0.8,
                    'confidence_upper': predicted_demand * 1.2
                })
            
            return forecast_data
        except Exception as e:
            print(f"Forecasting error: {e}")
            return None

class VisualizationService:
    @staticmethod
    def create_allocation_chart(allocations):
        """Create allocation visualization using matplotlib"""
        plt.figure(figsize=(12, 8))
        
        routes = {}
        for alloc in allocations:
            route_name = alloc['schedule'].route.name
            if route_name not in routes:
                routes[route_name] = 0
            routes[route_name] += 1
        
        plt.bar(routes.keys(), routes.values())
        plt.title('Passenger Allocation by Route')
        plt.xlabel('Routes')
        plt.ylabel('Number of Passengers')
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        image_png = buffer.getvalue()
        buffer.close()
        
        graphic = base64.b64encode(image_png)
        graphic = graphic.decode('utf-8')
        
        plt.close()
        return graphic
    
    @staticmethod
    def create_cost_analysis_chart(allocations):
        """Create cost analysis visualization"""
        plt.figure(figsize=(10, 6))
        
        costs = [alloc['cost'] for alloc in allocations]
        routes = [alloc['schedule'].route.name for alloc in allocations]
        
        route_costs = {}
        for route, cost in zip(routes, costs):
            if route not in route_costs:
                route_costs[route] = 0
            route_costs[route] += float(cost)
        
        plt.pie(route_costs.values(), labels=route_costs.keys(), autopct='%1.1f%%')
        plt.title('Cost Distribution by Route')
        
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        image_png = buffer.getvalue()
        buffer.close()
        
        graphic = base64.b64encode(image_png)
        graphic = graphic.decode('utf-8')
        
        plt.close()
        return graphic

class EmailService:
    @staticmethod
    def send_allocation_notification(allocation):
        """Send email notification for shuttle allocation"""
        subject = f"Shuttle Allocation Confirmation - {allocation.schedule.route.name}"
        message = f"""
        Dear {allocation.passenger.name},
        
        Your shuttle has been allocated successfully!
        
        Details:
        Route: {allocation.schedule.route.name}
        From: {allocation.schedule.route.origin}
        To: {allocation.schedule.route.destination}
        Departure: {allocation.schedule.departure_time.strftime('%Y-%m-%d %H:%M')}
        Arrival: {allocation.schedule.arrival_time.strftime('%Y-%m-%d %H:%M')}
        
        Please be at the pickup point 10 minutes before departure.
        
        Best regards,
        Shuttle Management System
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                [allocation.passenger.email],
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Email sending error: {e}")
            return False
    
    @staticmethod
    def send_report_email(report, recipients):
        """Send allocation report via email"""
        subject = f"Shuttle Allocation Report - {report.title}"
        message = f"""
        Shuttle Allocation Report Generated
        
        Report: {report.title}
        Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M')}
        Total Passengers: {report.total_passengers}
        Total Shuttles: {report.total_shuttles}
        Total Cost: ${report.total_cost}
        Optimization Score: {report.optimization_score:.2f}
        
        Please find the detailed report attached.
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                recipients,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Report email error: {e}")
            return False

class DataProcessingService:
    @staticmethod
    def process_excel_file(file_path, file_type):
        """Process uploaded Excel files (simplified without pandas)"""
        try:
            # Placeholder for Excel processing
            # In production, use openpyxl directly or install pandas separately
            print(f"Processing {file_type} file: {file_path}")
            return True
            
        except Exception as e:
            print(f"Excel processing error: {e}")
            return False
    
    @staticmethod
    def _process_passengers(data):
        """Process passenger data"""
        # Example: Create passengers with discount types
        sample_passengers = [
            {'name': 'John Senior', 'email': 'john@example.com', 'passenger_type': 'senior'},
            {'name': 'Mary Student', 'email': 'mary@example.com', 'passenger_type': 'student'},
            {'name': 'Jane PWD', 'email': 'jane@example.com', 'passenger_type': 'pwd'},
        ]
        
        for p_data in sample_passengers:
            Passenger.objects.get_or_create(
                email=p_data['email'],
                defaults=p_data
            )
        return True
    
    @staticmethod
    def _process_schedules(data):
        """Process schedule data"""
        # Simplified processing without pandas
        return True
    
    @staticmethod
    def _process_routes(data):
        """Process route data"""
        # Simplified processing without pandas
        return True