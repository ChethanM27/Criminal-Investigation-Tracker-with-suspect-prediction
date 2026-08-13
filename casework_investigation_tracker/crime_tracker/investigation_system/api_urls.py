from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from cases.api_views import CaseListCreateView, CaseDetailView
from suspects.api_views import SuspectListView, SuspectDetailView
from dashboard.api_views import dashboard_stats
from predictions.api_views import wizard_questions, wizard_narrow, wizard_confirm, model_evaluation
from accountability.api_views import AuditingTokenObtainPairView, me, case_activity

urlpatterns = [
    path('auth/token/', AuditingTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('me/', me, name='api_me'),

    path('cases/', CaseListCreateView.as_view(), name='api_case_list'),
    path('cases/<int:pk>/', CaseDetailView.as_view(), name='api_case_detail'),
    path('cases/<int:case_id>/activity/', case_activity, name='api_case_activity'),

    path('suspects/', SuspectListView.as_view(), name='api_suspect_list'),
    path('suspects/<int:pk>/', SuspectDetailView.as_view(), name='api_suspect_detail'),

    path('dashboard/stats/', dashboard_stats, name='api_dashboard_stats'),

    path('wizard/questions/', wizard_questions, name='api_wizard_questions'),
    path('wizard/narrow/', wizard_narrow, name='api_wizard_narrow'),
    path('wizard/confirm/', wizard_confirm, name='api_wizard_confirm'),

    path('ml/evaluation/', model_evaluation, name='api_model_evaluation'),
]
