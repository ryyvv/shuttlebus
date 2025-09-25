from django.db import models
from django.contrib.auth.models import User
from datetime import datetime

class ShuttleRoute(models.Model):
    name = models.CharField(max_length=100)
    origin = models.CharField(max_length=200)
    destination = models.CharField(max_length=200)
    cost_per_trip = models.DecimalField(max_digits=10, decimal_places=2)
    distance_km = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    base_rate_per_km = models.DecimalField(max_digits=6, decimal_places=2, default=2.50)
    capacity = models.IntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def calculate_base_fare(self):
        return float(self.distance_km) * float(self.base_rate_per_km)

    def __str__(self):
        return f"{self.name} ({self.origin} → {self.destination})"

class Passenger(models.Model):
    PASSENGER_TYPE_CHOICES = [
        ('regular', 'Regular'),
        ('senior', 'Senior Citizen'),
        ('pwd', 'Person with Disability'),
        ('pregnant', 'Pregnant'),
        ('student', 'Student'),
    ]
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, blank=True)
    passenger_type = models.CharField(max_length=20, choices=PASSENGER_TYPE_CHOICES, default='regular')
    created_at = models.DateTimeField(auto_now_add=True)

    def get_discount_rate(self):
        discount_rates = {
            'senior': 0.20,  # 20% discount
            'pwd': 0.20,     # 20% discount
            'pregnant': 0.15, # 15% discount
            'student': 0.10,  # 10% discount
            'regular': 0.00   # No discount
        }
        return discount_rates.get(self.passenger_type, 0.00)
    
    def calculate_fare(self, base_fare):
        discount = self.get_discount_rate()
        return float(base_fare) * (1 - discount)

    def __str__(self):
        return self.name

class ShuttleSchedule(models.Model):
    route = models.ForeignKey(ShuttleRoute, on_delete=models.CASCADE)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()
    available_seats = models.IntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.route.name} - {self.departure_time.strftime('%Y-%m-%d %H:%M')}"

class Allocation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ]
    
    passenger = models.ForeignKey(Passenger, on_delete=models.CASCADE)
    schedule = models.ForeignKey(ShuttleSchedule, on_delete=models.CASCADE)
    allocation_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority_score = models.FloatField(default=0.0)
    discounted_fare = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    class Meta:
        unique_together = ['passenger', 'schedule']
    
    def calculate_fare(self):
        base_fare = self.schedule.route.calculate_base_fare()
        return float(self.passenger.calculate_fare(base_fare))
    
    def save(self, *args, **kwargs):
        if not self.discounted_fare:
            self.discounted_fare = self.calculate_fare()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.passenger.name} - {self.schedule}"

class UploadedFile(models.Model):
    FILE_TYPE_CHOICES = [
        ('passengers', 'Passengers'),
        ('schedules', 'Schedules'),
        ('routes', 'Routes'),
    ]
    
    file = models.FileField(upload_to='uploads/')
    file_type = models.CharField(max_length=20, choices=FILE_TYPE_CHOICES)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.file_type} - {self.file.name}"

class AllocationReport(models.Model):
    title = models.CharField(max_length=200)
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    generated_at = models.DateTimeField(auto_now_add=True)
    total_passengers = models.IntegerField()
    total_shuttles = models.IntegerField()
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    optimization_score = models.FloatField()
    report_file = models.FileField(upload_to='reports/', blank=True)
    
    def __str__(self):
        return f"{self.title} - {self.generated_at.strftime('%Y-%m-%d')}"

class EmailNotification(models.Model):
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    is_sent = models.BooleanField(default=False)
    allocation = models.ForeignKey(Allocation, on_delete=models.CASCADE, null=True, blank=True)
    
    def __str__(self):
        return f"{self.subject} - {self.recipient_email}"

class ForecastData(models.Model):
    date = models.DateField()
    route = models.ForeignKey(ShuttleRoute, on_delete=models.CASCADE)
    predicted_demand = models.IntegerField()
    actual_demand = models.IntegerField(null=True, blank=True)
    confidence_interval_lower = models.FloatField()
    confidence_interval_upper = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['date', 'route']
    
    def __str__(self):
        return f"{self.route.name} - {self.date} (Predicted: {self.predicted_demand})"