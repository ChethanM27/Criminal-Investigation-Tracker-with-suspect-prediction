from django.urls import path
from . import views

app_name = "suspects"

urlpatterns = [
    path('', views.suspect_list, name='list'),
    path('<int:pk>/', views.suspect_detail, name='detail'),
]
