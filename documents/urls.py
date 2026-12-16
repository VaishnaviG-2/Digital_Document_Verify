from django.urls import path
from . import views

from .api_views import DocumentListCreateAPI

urlpatterns = [
    path('upload/', views.upload_document, name='upload_document'),
    path('my/', views.my_documents, name='my_documents'),
    path('<int:pk>/', views.document_detail, name='document_detail'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('review/<int:pk>/', views.review_document, name='review_document'),
    path('api/documents/', DocumentListCreateAPI.as_view()),
    path('download-qr/<int:pk>/', views.download_qr, name='download_qr'),
    path('admin-dashboard-data/<str:data_type>/', views.admin_dashboard_data, name='admin_dashboard_data'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/documents/', views.admin_documents, name='admin_documents'),
    path('admin/verifications/', views.admin_verifications, name='admin_verifications'),

]

