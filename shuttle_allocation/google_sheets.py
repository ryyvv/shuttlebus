import os
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
from django.conf import settings

class GoogleSheetsService:
    def __init__(self):
        self.SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
        self.service = self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            if settings.GOOGLE_SHEETS_CREDENTIALS_FILE and os.path.exists(settings.GOOGLE_SHEETS_CREDENTIALS_FILE):
                credentials = Credentials.from_service_account_file(
                    settings.GOOGLE_SHEETS_CREDENTIALS_FILE, 
                    scopes=self.SCOPES
                )
                return build('sheets', 'v4', credentials=credentials)
        except Exception as e:
            print(f"Google Sheets authentication error: {e}")
        return None
    
    def get_historical_data(self, route_id):
        """Get historical demand data for forecasting"""
        if not self.service or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
            return []
        
        try:
            range_name = f'HistoricalData!A:C'  # Assuming columns: Date, RouteID, Demand
            result = self.service.spreadsheets().values().get(
                spreadsheetId=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            if not values:
                return []
            
            # Filter data for specific route
            filtered_data = []
            for row in values[1:]:  # Skip header
                if len(row) >= 3 and str(row[1]) == str(route_id):
                    filtered_data.append({
                        'date': row[0],
                        'route_id': row[1],
                        'demand': int(row[2])
                    })
            
            return filtered_data
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return []
    
    def get_admin_config(self):
        """Get admin configuration from Google Sheets"""
        if not self.service or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
            return {}
        
        try:
            range_name = 'AdminConfig!A:B'  # Assuming columns: Setting, Value
            result = self.service.spreadsheets().values().get(
                spreadsheetId=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            config = {}
            
            for row in values[1:]:  # Skip header
                if len(row) >= 2:
                    config[row[0]] = row[1]
            
            return config
        except Exception as e:
            print(f"Error fetching admin config: {e}")
            return {}
    
    def update_shuttle_costs(self, cost_updates):
        """Update shuttle costs in Google Sheets"""
        if not self.service or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
            return False
        
        try:
            # Prepare data for batch update
            values = [['Route', 'Cost']]
            for route_name, cost in cost_updates.items():
                values.append([route_name, cost])
            
            body = {'values': values}
            
            result = self.service.spreadsheets().values().update(
                spreadsheetId=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                range='ShuttleCosts!A:B',
                valueInputOption='RAW',
                body=body
            ).execute()
            
            return True
        except Exception as e:
            print(f"Error updating shuttle costs: {e}")
            return False
    
    def get_email_recipients(self):
        """Get email recipients list from Google Sheets"""
        if not self.service or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
            return []
        
        try:
            range_name = 'EmailRecipients!A:A'
            result = self.service.spreadsheets().values().get(
                spreadsheetId=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            recipients = []
            
            for row in values[1:]:  # Skip header
                if row and row[0]:
                    recipients.append(row[0])
            
            return recipients
        except Exception as e:
            print(f"Error fetching email recipients: {e}")
            return []
    
    def update_email_template(self, template_data):
        """Update email template in Google Sheets"""
        if not self.service or not settings.GOOGLE_SHEETS_SPREADSHEET_ID:
            return False
        
        try:
            values = [
                ['Template Type', 'Subject', 'Body'],
                [template_data['type'], template_data['subject'], template_data['body']]
            ]
            
            body = {'values': values}
            
            result = self.service.spreadsheets().values().update(
                spreadsheetId=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                range='EmailTemplates!A:C',
                valueInputOption='RAW',
                body=body
            ).execute()
            
            return True
        except Exception as e:
            print(f"Error updating email template: {e}")
            return False