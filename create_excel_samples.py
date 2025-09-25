import openpyxl
from openpyxl import Workbook

# Create Passengers Excel
wb_passengers = Workbook()
ws = wb_passengers.active
ws.title = "Passengers"

# Headers
ws.append(["name", "email", "phone", "department"])

# Data
passengers_data = [
    ["John Smith", "john.smith@company.com", "555-0101", "IT"],
    ["Sarah Johnson", "sarah.johnson@company.com", "555-0102", "HR"],
    ["Michael Brown", "michael.brown@company.com", "555-0103", "Finance"],
    ["Emily Davis", "emily.davis@company.com", "555-0104", "Marketing"],
    ["David Wilson", "david.wilson@company.com", "555-0105", "Operations"],
    ["Lisa Anderson", "lisa.anderson@company.com", "555-0106", "IT"],
    ["Robert Taylor", "robert.taylor@company.com", "555-0107", "Sales"],
    ["Jennifer Martinez", "jennifer.martinez@company.com", "555-0108", "HR"],
    ["Christopher Lee", "christopher.lee@company.com", "555-0109", "Engineering"],
    ["Amanda White", "amanda.white@company.com", "555-0110", "Finance"],
    ["James Garcia", "james.garcia@company.com", "555-0111", "Marketing"],
    ["Michelle Rodriguez", "michelle.rodriguez@company.com", "555-0112", "Operations"],
    ["Kevin Thompson", "kevin.thompson@company.com", "555-0113", "IT"],
    ["Rachel Clark", "rachel.clark@company.com", "555-0114", "Sales"],
    ["Daniel Lewis", "daniel.lewis@company.com", "555-0115", "Engineering"],
    ["Nicole Walker", "nicole.walker@company.com", "555-0116", "HR"],
    ["Mark Hall", "mark.hall@company.com", "555-0117", "Finance"],
    ["Stephanie Young", "stephanie.young@company.com", "555-0118", "Marketing"],
    ["Andrew King", "andrew.king@company.com", "555-0119", "Operations"],
    ["Jessica Wright", "jessica.wright@company.com", "555-0120", "IT"]
]

for row in passengers_data:
    ws.append(row)

wb_passengers.save("sample_data/passengers.xlsx")

# Create Routes Excel
wb_routes = Workbook()
ws = wb_routes.active
ws.title = "Routes"

ws.append(["name", "origin", "destination", "cost_per_trip", "capacity"])

routes_data = [
    ["Downtown Express", "Downtown Plaza", "Business District", 15.50, 45],
    ["Airport Shuttle", "City Center", "International Airport", 28.00, 60],
    ["University Route", "Main Campus", "Research Park", 12.75, 35],
    ["Hospital Connect", "Medical Center", "General Hospital", 18.25, 40],
    ["Tech Hub Line", "Innovation Center", "Tech Park", 22.00, 50],
    ["Shopping Mall", "Retail Plaza", "Grand Mall", 14.00, 55],
    ["Residential Loop", "Suburb Heights", "City Center", 16.75, 42],
    ["Industrial Zone", "Factory District", "Warehouse Area", 20.50, 38],
    ["Beach Express", "Coastal Road", "Beach Resort", 35.00, 30],
    ["Mountain View", "Valley Station", "Mountain Lodge", 42.50, 25],
    ["Sports Complex", "Athletic Center", "Stadium Plaza", 19.75, 48],
    ["Government Hub", "City Hall", "Federal Building", 13.25, 52],
    ["Entertainment District", "Theater Row", "Concert Hall", 17.50, 44],
    ["Financial Center", "Bank Plaza", "Stock Exchange", 24.75, 36],
    ["Education Corridor", "School District", "University Campus", 11.50, 58],
    ["Healthcare Route", "Clinic Center", "Specialty Hospital", 21.25, 41],
    ["Retail Circuit", "Shopping Center", "Outlet Mall", 15.75, 46],
    ["Corporate Shuttle", "Office Park", "Business Tower", 26.50, 33],
    ["Tourist Line", "Hotel District", "Tourist Attractions", 31.00, 28],
    ["Commuter Express", "Residential Area", "Commercial District", 18.75, 47]
]

for row in routes_data:
    ws.append(row)

wb_routes.save("sample_data/routes.xlsx")

# Create Schedules Excel
wb_schedules = Workbook()
ws = wb_schedules.active
ws.title = "Schedules"

ws.append(["route_name", "departure_time", "arrival_time", "available_seats"])

schedules_data = [
    ["Downtown Express", "2024-01-15 08:00", "2024-01-15 08:30", 40],
    ["Airport Shuttle", "2024-01-15 09:00", "2024-01-15 10:15", 55],
    ["University Route", "2024-01-15 07:30", "2024-01-15 08:00", 30],
    ["Hospital Connect", "2024-01-15 08:15", "2024-01-15 08:45", 35],
    ["Tech Hub Line", "2024-01-15 09:30", "2024-01-15 10:00", 45],
    ["Shopping Mall", "2024-01-15 10:00", "2024-01-15 10:25", 50],
    ["Residential Loop", "2024-01-15 07:45", "2024-01-15 08:20", 38],
    ["Industrial Zone", "2024-01-15 08:30", "2024-01-15 09:00", 33],
    ["Beach Express", "2024-01-15 11:00", "2024-01-15 12:00", 25],
    ["Mountain View", "2024-01-15 12:30", "2024-01-15 13:45", 20],
    ["Sports Complex", "2024-01-15 14:00", "2024-01-15 14:30", 42],
    ["Government Hub", "2024-01-15 08:45", "2024-01-15 09:10", 48],
    ["Entertainment District", "2024-01-15 19:00", "2024-01-15 19:25", 40],
    ["Financial Center", "2024-01-15 08:00", "2024-01-15 08:35", 32],
    ["Education Corridor", "2024-01-15 07:15", "2024-01-15 07:45", 52],
    ["Healthcare Route", "2024-01-15 09:15", "2024-01-15 09:50", 36],
    ["Retail Circuit", "2024-01-15 10:30", "2024-01-15 11:00", 41],
    ["Corporate Shuttle", "2024-01-15 08:30", "2024-01-15 09:15", 28],
    ["Tourist Line", "2024-01-15 13:00", "2024-01-15 14:00", 24],
    ["Commuter Express", "2024-01-15 17:30", "2024-01-15 18:10", 43]
]

for row in schedules_data:
    ws.append(row)

wb_schedules.save("sample_data/schedules.xlsx")

print("Excel files created successfully:")
print("- sample_data/passengers.xlsx")
print("- sample_data/routes.xlsx") 
print("- sample_data/schedules.xlsx")