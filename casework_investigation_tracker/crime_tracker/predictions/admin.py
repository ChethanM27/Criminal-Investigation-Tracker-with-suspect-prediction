from django.contrib import admin
from .models import PredictionRun, SuspectPrediction


class SuspectPredictionInline(admin.TabularInline):
    model = SuspectPrediction
    extra = 0


@admin.register(PredictionRun)
class PredictionRunAdmin(admin.ModelAdmin):
    list_display = ("case", "run_at", "model_version")
    inlines = [SuspectPredictionInline]
