from django.urls import path
from . import views

app_name = 'verification'

urlpatterns = [
    path('', views.verify_search, name='verify_search'),
    path('logs/', views.verification_logs, name='verification_logs'),
    path('revoke/<int:pk>/', views.revoke_verification, name='revoke_verification'),
    path('<uuid:verification_id>/', views.verify_document, name='verify_document'),
    path('scan/', views.qr_scanner, name='qr_scanner'),
    path("certificate/download/<uuid:verification_id>/",views.download_certificate,name="download_certificate"),
   
]
