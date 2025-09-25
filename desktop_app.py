import sys
import os
import django
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QLabel, QFileDialog, QTextEdit,
                             QTabWidget, QTableWidget, QTableWidgetItem, QComboBox,
                             QSpinBox, QProgressBar, QMessageBox)
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QFont, QPixmap
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shuttle_system.settings')
django.setup()

from shuttle_allocation.models import Passenger, ShuttleRoute, ShuttleSchedule, Allocation
from shuttle_allocation.services import OptimizationService, ForecastingService
from shuttle_allocation.prophet_service import ProphetForecastService, UsageTrendsService

class MatplotlibWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(10, 6))
        self.canvas = FigureCanvas(self.figure)
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)
    
    def plot_trends(self, data, title="Usage Trends"):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.plot(data['labels'], data['values'], marker='o', linewidth=2)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Time Period')
        ax.set_ylabel('Usage Count')
        ax.grid(True, alpha=0.3)
        self.canvas.draw()
    
    def plot_forecast(self, historical, forecast, title="Prophet Forecast"):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        # Historical data
        ax.plot(historical['dates'], historical['values'], 'b-', label='Historical', linewidth=2)
        
        # Forecast data
        ax.plot(forecast['dates'], forecast['predicted'], 'r--', label='Forecast', linewidth=2)
        ax.fill_between(forecast['dates'], forecast['lower'], forecast['upper'], 
                       alpha=0.3, color='red', label='Confidence Interval')
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        self.canvas.draw()

class OptimizationThread(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def run(self):
        try:
            self.progress.emit(20)
            result = OptimizationService.optimize_allocations()
            self.progress.emit(100)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

class ShuttleAllocationApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shuttle Allocation System - Desktop")
        self.setGeometry(100, 100, 1200, 800)
        self.setup_ui()
        
    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create tab widget
        self.tabs = QTabWidget()
        central_widget_layout = QVBoxLayout(central_widget)
        central_widget_layout.addWidget(self.tabs)
        
        # Add tabs
        self.setup_upload_tab()
        self.setup_optimization_tab()
        self.setup_forecasting_tab()
        self.setup_analytics_tab()
        self.setup_reports_tab()
    
    def setup_upload_tab(self):
        upload_widget = QWidget()
        layout = QVBoxLayout(upload_widget)
        
        # Title
        title = QLabel("Data Upload")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Upload buttons
        btn_layout = QHBoxLayout()
        
        self.upload_passengers_btn = QPushButton("Upload Passengers Excel")
        self.upload_passengers_btn.clicked.connect(self.upload_passengers)
        btn_layout.addWidget(self.upload_passengers_btn)
        
        self.upload_routes_btn = QPushButton("Upload Routes Excel")
        self.upload_routes_btn.clicked.connect(self.upload_routes)
        btn_layout.addWidget(self.upload_routes_btn)
        
        self.upload_schedules_btn = QPushButton("Upload Schedules Excel")
        self.upload_schedules_btn.clicked.connect(self.upload_schedules)
        btn_layout.addWidget(self.upload_schedules_btn)
        
        layout.addLayout(btn_layout)
        
        # Status text
        self.upload_status = QTextEdit()
        self.upload_status.setMaximumHeight(200)
        layout.addWidget(self.upload_status)
        
        self.tabs.addTab(upload_widget, "Upload Data")
    
    def setup_optimization_tab(self):
        opt_widget = QWidget()
        layout = QVBoxLayout(opt_widget)
        
        # Title
        title = QLabel("Shuttle Allocation Optimization")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Optimize button
        self.optimize_btn = QPushButton("Start Optimization")
        self.optimize_btn.clicked.connect(self.start_optimization)
        layout.addWidget(self.optimize_btn)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        layout.addWidget(self.progress_bar)
        
        # Results table
        self.results_table = QTableWidget()
        layout.addWidget(self.results_table)
        
        self.tabs.addTab(opt_widget, "Optimization")
    
    def setup_forecasting_tab(self):
        forecast_widget = QWidget()
        layout = QVBoxLayout(forecast_widget)
        
        # Title
        title = QLabel("Demand Forecasting")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("Route:"))
        self.route_combo = QComboBox()
        self.load_routes()
        controls_layout.addWidget(self.route_combo)
        
        controls_layout.addWidget(QLabel("Days:"))
        self.days_spin = QSpinBox()
        self.days_spin.setRange(1, 365)
        self.days_spin.setValue(30)
        controls_layout.addWidget(self.days_spin)
        
        self.forecast_btn = QPushButton("Generate Forecast")
        self.forecast_btn.clicked.connect(self.generate_forecast)
        controls_layout.addWidget(self.forecast_btn)
        
        layout.addLayout(controls_layout)
        
        # Matplotlib chart
        self.forecast_chart = MatplotlibWidget()
        layout.addWidget(self.forecast_chart)
        
        self.tabs.addTab(forecast_widget, "Forecasting")
    
    def setup_analytics_tab(self):
        analytics_widget = QWidget()
        layout = QVBoxLayout(analytics_widget)
        
        # Title
        title = QLabel("Usage Trends Analytics")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("Trend Type:"))
        self.trend_combo = QComboBox()
        self.trend_combo.addItems(["Hourly Patterns", "Daily Trends", "Route Performance"])
        controls_layout.addWidget(self.trend_combo)
        
        controls_layout.addWidget(QLabel("Period (days):"))
        self.period_spin = QSpinBox()
        self.period_spin.setRange(7, 365)
        self.period_spin.setValue(30)
        controls_layout.addWidget(self.period_spin)
        
        self.analytics_btn = QPushButton("Generate Analytics")
        self.analytics_btn.clicked.connect(self.generate_analytics)
        controls_layout.addWidget(self.analytics_btn)
        
        layout.addLayout(controls_layout)
        
        # Matplotlib chart
        self.analytics_chart = MatplotlibWidget()
        layout.addWidget(self.analytics_chart)
        
        self.tabs.addTab(analytics_widget, "Analytics")
    
    def setup_reports_tab(self):
        reports_widget = QWidget()
        layout = QVBoxLayout(reports_widget)
        
        # Title
        title = QLabel("Reports & Email")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Generate report button
        self.generate_report_btn = QPushButton("Generate Report")
        self.generate_report_btn.clicked.connect(self.generate_report)
        layout.addWidget(self.generate_report_btn)
        
        # Email report button
        self.email_report_btn = QPushButton("Email Report")
        self.email_report_btn.clicked.connect(self.email_report)
        layout.addWidget(self.email_report_btn)
        
        # Report preview
        self.report_preview = QTextEdit()
        layout.addWidget(self.report_preview)
        
        self.tabs.addTab(reports_widget, "Reports")
    
    def load_routes(self):
        routes = ShuttleRoute.objects.filter(is_active=True)
        self.route_combo.clear()
        for route in routes:
            self.route_combo.addItem(route.name, route.id)
    
    def upload_passengers(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Passengers Excel", "", "Excel Files (*.xlsx *.xls)")
        if file_path:
            try:
                df = pd.read_excel(file_path)
                count = 0
                for _, row in df.iterrows():
                    Passenger.objects.get_or_create(
                        email=row['email'],
                        defaults={
                            'name': row['name'],
                            'phone': row.get('phone', ''),
                            'department': row.get('department', ''),
                            'passenger_type': row.get('passenger_type', 'regular')
                        }
                    )
                    count += 1
                self.upload_status.append(f"✅ Uploaded {count} passengers successfully")
            except Exception as e:
                self.upload_status.append(f"❌ Error uploading passengers: {str(e)}")
    
    def upload_routes(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Routes Excel", "", "Excel Files (*.xlsx *.xls)")
        if file_path:
            try:
                df = pd.read_excel(file_path)
                count = 0
                for _, row in df.iterrows():
                    ShuttleRoute.objects.get_or_create(
                        name=row['name'],
                        defaults={
                            'origin': row['origin'],
                            'destination': row['destination'],
                            'cost_per_trip': row['cost_per_trip'],
                            'capacity': row['capacity'],
                            'distance_km': row.get('distance_km', 10),
                            'base_rate_per_km': row.get('base_rate_per_km', 2.50)
                        }
                    )
                    count += 1
                self.upload_status.append(f"✅ Uploaded {count} routes successfully")
                self.load_routes()  # Refresh route combo
            except Exception as e:
                self.upload_status.append(f"❌ Error uploading routes: {str(e)}")
    
    def upload_schedules(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Schedules Excel", "", "Excel Files (*.xlsx *.xls)")
        if file_path:
            try:
                df = pd.read_excel(file_path)
                count = 0
                for _, row in df.iterrows():
                    route = ShuttleRoute.objects.filter(name=row['route_name']).first()
                    if route:
                        ShuttleSchedule.objects.get_or_create(
                            route=route,
                            departure_time=pd.to_datetime(row['departure_time']),
                            defaults={
                                'arrival_time': pd.to_datetime(row['arrival_time']),
                                'available_seats': row['available_seats']
                            }
                        )
                        count += 1
                self.upload_status.append(f"✅ Uploaded {count} schedules successfully")
            except Exception as e:
                self.upload_status.append(f"❌ Error uploading schedules: {str(e)}")
    
    def start_optimization(self):
        self.optimize_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        
        self.optimization_thread = OptimizationThread()
        self.optimization_thread.progress.connect(self.progress_bar.setValue)
        self.optimization_thread.finished.connect(self.optimization_finished)
        self.optimization_thread.error.connect(self.optimization_error)
        self.optimization_thread.start()
    
    def optimization_finished(self, result):
        self.optimize_btn.setEnabled(True)
        self.progress_bar.setValue(100)
        
        # Display results in table
        if result and 'allocations' in result:
            allocations = result['allocations']
            self.results_table.setRowCount(len(allocations))
            self.results_table.setColumnCount(4)
            self.results_table.setHorizontalHeaderLabels(['Passenger', 'Route', 'Schedule', 'Cost'])
            
            for i, allocation in enumerate(allocations):
                self.results_table.setItem(i, 0, QTableWidgetItem(allocation.passenger.name))
                self.results_table.setItem(i, 1, QTableWidgetItem(allocation.schedule.route.name))
                self.results_table.setItem(i, 2, QTableWidgetItem(str(allocation.schedule.departure_time)))
                self.results_table.setItem(i, 3, QTableWidgetItem(f"₱{allocation.discounted_fare or 0:.2f}"))
        
        QMessageBox.information(self, "Success", "Optimization completed successfully!")
    
    def optimization_error(self, error):
        self.optimize_btn.setEnabled(True)
        QMessageBox.critical(self, "Error", f"Optimization failed: {error}")
    
    def generate_forecast(self):
        route_id = self.route_combo.currentData()
        days = self.days_spin.value()
        
        if route_id:
            forecast_result = ProphetForecastService.generate_usage_forecast(route_id, days)
            
            if forecast_result:
                # Prepare data for matplotlib
                historical = {
                    'dates': [item['date'] for item in forecast_result['historical_data']],
                    'values': [item['usage'] for item in forecast_result['historical_data']]
                }
                
                forecast = {
                    'dates': [item['date'] for item in forecast_result['forecast_data']],
                    'predicted': [item['predicted_usage'] for item in forecast_result['forecast_data']],
                    'lower': [item['lower_bound'] for item in forecast_result['forecast_data']],
                    'upper': [item['upper_bound'] for item in forecast_result['forecast_data']]
                }
                
                self.forecast_chart.plot_forecast(historical, forecast, "Prophet Demand Forecast")
                QMessageBox.information(self, "Success", "Forecast generated successfully!")
            else:
                QMessageBox.warning(self, "Warning", "Unable to generate forecast. Need more data or Prophet not installed.")
    
    def generate_analytics(self):
        trend_type = self.trend_combo.currentText()
        period = self.period_spin.value()
        
        if trend_type == "Hourly Patterns":
            data = UsageTrendsService.get_hourly_patterns(None, period)
            self.analytics_chart.plot_trends(data, "Hourly Usage Patterns")
        elif trend_type == "Daily Trends":
            data = UsageTrendsService.get_daily_trends(None, period)
            self.analytics_chart.plot_trends(data, "Daily Usage Trends")
        else:  # Route Performance
            stats = UsageTrendsService.get_route_performance(period)
            if stats:
                data = {
                    'labels': [stat['route_name'] for stat in stats[:10]],  # Top 10
                    'values': [stat['total_usage'] for stat in stats[:10]]
                }
                self.analytics_chart.plot_trends(data, "Route Performance")
        
        QMessageBox.information(self, "Success", "Analytics generated successfully!")
    
    def generate_report(self):
        # Generate simple text report
        report = "SHUTTLE ALLOCATION REPORT\n"
        report += "=" * 50 + "\n\n"
        
        # Basic statistics
        total_passengers = Passenger.objects.count()
        total_routes = ShuttleRoute.objects.filter(is_active=True).count()
        total_allocations = Allocation.objects.count()
        
        report += f"Total Passengers: {total_passengers}\n"
        report += f"Active Routes: {total_routes}\n"
        report += f"Total Allocations: {total_allocations}\n\n"
        
        # Recent allocations
        recent_allocations = Allocation.objects.select_related('passenger', 'schedule__route').order_by('-allocation_date')[:10]
        report += "RECENT ALLOCATIONS:\n"
        report += "-" * 30 + "\n"
        
        for allocation in recent_allocations:
            report += f"{allocation.passenger.name} -> {allocation.schedule.route.name} "
            report += f"(₱{float(allocation.discounted_fare or 0):,.2f})\n"
        
        self.report_preview.setText(report)
    
    def email_report(self):
        # Simple email functionality
        QMessageBox.information(self, "Email", "Report email functionality would be implemented here using SMTP.")

def main():
    app = QApplication(sys.argv)
    window = ShuttleAllocationApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()