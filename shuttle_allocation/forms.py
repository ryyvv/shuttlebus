from django import forms
from .models import UploadedFile, Allocation, Passenger, ShuttleSchedule

class FileUploadForm(forms.ModelForm):
    class Meta:
        model = UploadedFile
        fields = ['file', 'file_type']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.xlsx,.xls'
            }),
            'file_type': forms.Select(attrs={
                'class': 'form-control'
            })
        }

class AllocationForm(forms.ModelForm):
    class Meta:
        model = Allocation
        fields = ['passenger', 'schedule', 'status']
        widgets = {
            'passenger': forms.Select(attrs={'class': 'form-control'}),
            'schedule': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'})
        }

class PassengerForm(forms.ModelForm):
    class Meta:
        model = Passenger
        fields = ['name', 'email', 'phone', 'department']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'})
        }

class ForecastForm(forms.Form):
    route = forms.ModelChoiceField(
        queryset=None,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    days_ahead = forms.IntegerField(
        initial=30,
        min_value=1,
        max_value=365,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import ShuttleRoute
        self.fields['route'].queryset = ShuttleRoute.objects.filter(is_active=True)