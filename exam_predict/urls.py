from django.urls import path
from . import views
app_name = 'exam_predict'

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('log-performance/', views.log_performance, name='log_performance'),
    path('delete-log/<int:pk>/', views.delete_log, name='delete_log'),
    path('ai-plan/', views.ai_plan, name='generate_ai_plan'),
    path('api/chart-data/', views.chart_data_api, name='chart_data_api'),
]
