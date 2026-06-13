from django.urls import path
from . import views

urlpatterns = [
    path('', views.api_root, name='api-root'),
    path('api/patients/add/', views.AddPatientView.as_view(), name='add-patient'),
    path('api/queue/call-next/', views.CallNextView.as_view(), name='call-next'),
    path('api/queue/status/', views.QueueStatusView.as_view(), name='queue-status'),
    path('api/settings/update/', views.UpdateSettingsView.as_view(), name='update-settings'),
    path('api/patients/', views.PatientListView.as_view(), name='patient-list'),
]
