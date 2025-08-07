from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.

class UploadedCSV(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    file = models.FileField(upload_to='uploads/')
    original_filename = models.CharField(max_length=255, default='unknown')
    file_size = models.IntegerField(help_text="File size in bytes", null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.original_filename} - {self.user.username if self.user else 'Anonymous'}"
    
    class Meta:
        verbose_name = "Uploaded CSV"
        verbose_name_plural = "Uploaded CSVs"
        ordering = ['-uploaded_at']


class DataAnalysis(models.Model):
    ANALYSIS_TYPES = [
        ('data_summary', 'Data Summary'),
        ('graph_summary', 'Graph Summary'),
        ('data_cleaning', 'Data Cleaning'),
        ('forecasting', 'Time Series Forecasting'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    csv_file = models.ForeignKey(UploadedCSV, on_delete=models.CASCADE)
    analysis_type = models.CharField(max_length=20, choices=ANALYSIS_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    parameters = models.JSONField(default=dict, help_text="Analysis parameters used")
    results_summary = models.TextField(blank=True, help_text="Brief summary of results")
    
    def __str__(self):
        return f"{self.get_analysis_type_display()} - {self.csv_file.original_filename}"
    
    class Meta:
        verbose_name = "Data Analysis"
        verbose_name_plural = "Data Analyses"
        ordering = ['-created_at']


class ForecastModel(models.Model):
    MODEL_TYPES = [
        ('linear', 'Linear Regression'),
        ('polynomial', 'Polynomial Regression'),
        ('multiple', 'Multiple Regression'),
        ('knn', 'K-Nearest Neighbors'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    csv_file = models.ForeignKey(UploadedCSV, on_delete=models.CASCADE)
    model_type = models.CharField(max_length=20, choices=MODEL_TYPES)
    date_column = models.CharField(max_length=100)
    value_column = models.CharField(max_length=100)
    forecast_periods = models.IntegerField()
    accuracy_score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    plot_path = models.CharField(max_length=255, blank=True)
    
    def __str__(self):
        return f"{self.get_model_type_display()} Forecast - {self.csv_file.original_filename}"
    
    class Meta:
        verbose_name = "Forecast Model"
        verbose_name_plural = "Forecast Models"
        ordering = ['-created_at']


class UserActivity(models.Model):
    ACTIVITY_TYPES = [
        ('login', 'User Login'),
        ('upload', 'File Upload'),
        ('analysis', 'Data Analysis'),
        ('forecast', 'Forecasting'),
        ('download', 'File Download'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username if self.user else 'Anonymous'} - {self.get_activity_type_display()}"
    
    class Meta:
        verbose_name = "User Activity"
        verbose_name_plural = "User Activities"
        ordering = ['-created_at']
