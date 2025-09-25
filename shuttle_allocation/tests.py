from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import datetime, timedelta
import pandas as pd
import io

from .models import ShuttleRoute, Passenger, ShuttleSchedule, Allocation
from .services import OptimizationService, DataProcessingService

class ShuttleAllocationTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Create test data
        self.route = ShuttleRoute.objects.create(
            name='Test Route',
            origin='Downtown',
            destination='Airport',
            cost_per_trip=25.00,
            capacity=50
        )
        
        self.passenger = Passenger.objects.create(
            name='John Doe',
            email='john@example.com',
            department='IT'
        )
        
        self.schedule = ShuttleSchedule.objects.create(
            route=self.route,
            departure_time=datetime.now() + timedelta(hours=2),
            arrival_time=datetime.now() + timedelta(hours=3),
            available_seats=30
        )

    def test_dashboard_view(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')

    def test_optimization_service(self):
        passengers = [self.passenger]
        schedules = [self.schedule]
        
        allocations, total_cost = OptimizationService.optimize_allocation(
            passengers, schedules
        )
        
        self.assertEqual(len(allocations), 1)
        self.assertEqual(total_cost, 25.00)
        self.assertEqual(allocations[0]['passenger'], self.passenger)

    def test_file_upload(self):
        self.client.login(username='testuser', password='testpass123')
        
        # Create test Excel data
        df = pd.DataFrame({
            'name': ['Jane Smith'],
            'email': ['jane@example.com'],
            'department': ['HR']
        })
        
        excel_buffer = io.BytesIO()
        df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)
        
        uploaded_file = SimpleUploadedFile(
            "passengers.xlsx",
            excel_buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
        response = self.client.post(reverse('upload_file'), {
            'file': uploaded_file,
            'file_type': 'passengers'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect after successful upload

    def test_allocation_creation(self):
        allocation = Allocation.objects.create(
            passenger=self.passenger,
            schedule=self.schedule,
            status='pending'
        )
        
        self.assertEqual(allocation.passenger, self.passenger)
        self.assertEqual(allocation.schedule, self.schedule)
        self.assertEqual(allocation.status, 'pending')

    def test_api_routes_endpoint(self):
        response = self.client.get(reverse('api_routes'))
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['name'], 'Test Route')

    def test_data_processing_service(self):
        # Test passenger data processing
        df = pd.DataFrame({
            'name': ['Test User'],
            'email': ['test@example.com'],
            'department': ['Engineering']
        })
        
        # Create temporary Excel file
        excel_path = '/tmp/test_passengers.xlsx'
        df.to_excel(excel_path, index=False)
        
        result = DataProcessingService.process_excel_file(excel_path, 'passengers')
        self.assertTrue(result)
        
        # Verify passenger was created
        passenger = Passenger.objects.get(email='test@example.com')
        self.assertEqual(passenger.name, 'Test User')

class ModelTestCase(TestCase):
    def test_shuttle_route_str(self):
        route = ShuttleRoute(
            name='Test Route',
            origin='A',
            destination='B'
        )
        self.assertEqual(str(route), 'Test Route (A → B)')

    def test_passenger_str(self):
        passenger = Passenger(name='John Doe')
        self.assertEqual(str(passenger), 'John Doe')

    def test_allocation_unique_constraint(self):
        route = ShuttleRoute.objects.create(
            name='Test Route',
            origin='A',
            destination='B',
            cost_per_trip=10.00,
            capacity=20
        )
        
        passenger = Passenger.objects.create(
            name='John Doe',
            email='john@example.com'
        )
        
        schedule = ShuttleSchedule.objects.create(
            route=route,
            departure_time=datetime.now() + timedelta(hours=1),
            arrival_time=datetime.now() + timedelta(hours=2),
            available_seats=10
        )
        
        # Create first allocation
        Allocation.objects.create(
            passenger=passenger,
            schedule=schedule
        )
        
        # Try to create duplicate allocation
        with self.assertRaises(Exception):
            Allocation.objects.create(
                passenger=passenger,
                schedule=schedule
            )