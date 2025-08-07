from django.contrib import admin
from .models import UploadedCSV, DataAnalysis, ForecastModel, UserActivity

@admin.register(UploadedCSV)
class UploadedCSVAdmin(admin.ModelAdmin):
    list_display = ('original_filename', 'user', 'file_size', 'uploaded_at', 'is_active')
    list_filter = ('uploaded_at', 'is_active', 'user')
    search_fields = ('original_filename', 'user__username')
    readonly_fields = ('uploaded_at', 'file_size')
    list_per_page = 20
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
    
    def file_size_display(self, obj):
        if obj.file_size:
            return f"{obj.file_size / 1024:.1f} KB"
        return "N/A"
    file_size_display.short_description = "File Size"


@admin.register(DataAnalysis)
class DataAnalysisAdmin(admin.ModelAdmin):
    list_display = ('analysis_type', 'user', 'csv_file', 'created_at')
    list_filter = ('analysis_type', 'created_at', 'user')
    search_fields = ('csv_file__original_filename', 'user__username')
    readonly_fields = ('created_at',)
    list_per_page = 20
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'csv_file')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'csv_file', 'analysis_type', 'created_at')
        }),
        ('Analysis Details', {
            'fields': ('parameters', 'results_summary'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ForecastModel)
class ForecastModelAdmin(admin.ModelAdmin):
    list_display = ('model_type', 'user', 'csv_file', 'date_column', 'value_column', 'accuracy_score', 'created_at')
    list_filter = ('model_type', 'created_at', 'user')
    search_fields = ('csv_file__original_filename', 'user__username', 'date_column', 'value_column')
    readonly_fields = ('created_at',)
    list_per_page = 20
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'csv_file')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'csv_file', 'model_type', 'created_at')
        }),
        ('Forecast Parameters', {
            'fields': ('date_column', 'value_column', 'forecast_periods')
        }),
        ('Results', {
            'fields': ('accuracy_score', 'plot_path'),
            'classes': ('collapse',)
        }),
    )


@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ('user', 'activity_type', 'description', 'ip_address', 'created_at')
    list_filter = ('activity_type', 'created_at', 'user')
    search_fields = ('user__username', 'description', 'ip_address')
    readonly_fields = ('created_at', 'ip_address', 'user_agent')
    list_per_page = 50
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
    
    fieldsets = (
        ('Activity Information', {
            'fields': ('user', 'activity_type', 'description', 'created_at')
        }),
        ('Technical Details', {
            'fields': ('ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        return False  # Activities should only be created by the system


# Custom admin site configuration
admin.site.site_header = "DataInsight Admin Panel"
admin.site.site_title = "DataInsight Admin"
admin.site.index_title = "Welcome to DataInsight Administration"
