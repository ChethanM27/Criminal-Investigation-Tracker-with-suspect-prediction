from django.urls import path
from . import views

app_name = "predictions"

urlpatterns = [
    path('run/<int:case_id>/', views.run_prediction, name='run'),
]
