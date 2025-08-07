from django.urls import path
from analyzer import views

urlpatterns = [
    path('', views.home, name='home'),
    path('analyze/', views.upload_csv, name='upload_csv'),
    path('workspace/', views.workspace, name='workspace'),
    path('workspace/delete/<int:file_id>/', views.delete_file, name='delete_file'),
    path('analyze/data/', views.data_summary, name='data_summary'),
    path('analyze/graph/', views.graph_summary, name='graph_summary'),
    path('analyze/clean/', views.data_cleaning, name='data_cleaning'),
    path('tutorial/', views.tutorial, name='tutorial'),
    path('features/', views.features, name='features'),
    path('glossary/', views.glossary, name='glossary'),
    path('analyze/forecast/', views.prediction_tool, name='forecasting'),
    path('api/get-csv-columns/', views.get_csv_columns, name='get_csv_columns'),
] 