from django import forms
from .models import Case


class CaseForm(forms.ModelForm):
    class Meta:
        model = Case
        fields = [
            "case_number", "title", "description", "crime_type", "location_type",
            "area", "time_of_day", "day_of_week", "weapon_used",
            "date_reported", "date_occurred", "status", "assigned_officer",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "date_reported": forms.DateInput(attrs={"type": "date"}),
            "date_occurred": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            existing = field.widget.attrs.get("class", "")
            if isinstance(field.widget, (forms.Select,)):
                field.widget.attrs["class"] = (existing + " form-select").strip()
            else:
                field.widget.attrs["class"] = (existing + " form-control").strip()
