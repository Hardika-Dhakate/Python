"""
Utility functions for tracking user activities and data management
"""

from .models import UserActivity, UploadedCSV, DataAnalysis, ForecastModel
from django.contrib.auth.models import User
from django.utils import timezone


def log_user_activity(user, activity_type, description, request=None):
    """
    Log user activity for admin tracking
    """
    try:
        ip_address = None
        user_agent = ""
        
        if request:
            # Get IP address
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # Get user agent
            user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        UserActivity.objects.create(
            user=user,
            activity_type=activity_type,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent
        )
    except Exception as e:
        # Log error but don't break the main functionality
        print(f"Error logging user activity: {e}")


def save_uploaded_csv(user, file, original_filename, file_size):
    """
    Save uploaded CSV with user association
    """
    try:
        csv_record = UploadedCSV.objects.create(
            user=user,
            file=file,
            original_filename=original_filename,
            file_size=file_size
        )
        
        # Log the upload activity
        log_user_activity(
            user, 
            'upload', 
            f"Uploaded CSV file: {original_filename} ({file_size} bytes)"
        )
        
        return csv_record
    except Exception as e:
        print(f"Error saving uploaded CSV: {e}")
        return None


def save_data_analysis(user, csv_file, analysis_type, parameters=None, results_summary=""):
    """
    Save data analysis results
    """
    try:
        analysis = DataAnalysis.objects.create(
            user=user,
            csv_file=csv_file,
            analysis_type=analysis_type,
            parameters=parameters or {},
            results_summary=results_summary
        )
        
        # Log the analysis activity
        log_user_activity(
            user,
            'analysis',
            f"Performed {analysis_type} on {csv_file.original_filename}"
        )
        
        return analysis
    except Exception as e:
        print(f"Error saving data analysis: {e}")
        return None


def save_forecast_model(user, csv_file, model_type, date_column, value_column, 
                       forecast_periods, accuracy_score=None, plot_path=""):
    """
    Save forecasting model results
    """
    try:
        forecast = ForecastModel.objects.create(
            user=user,
            csv_file=csv_file,
            model_type=model_type,
            date_column=date_column,
            value_column=value_column,
            forecast_periods=forecast_periods,
            accuracy_score=accuracy_score,
            plot_path=plot_path
        )
        
        # Log the forecasting activity
        log_user_activity(
            user,
            'forecast',
            f"Created {model_type} forecast for {csv_file.original_filename}"
        )
        
        return forecast
    except Exception as e:
        print(f"Error saving forecast model: {e}")
        return None


def get_user_statistics(user, show_more=5):
    """
    Get user statistics for admin panel, with paginated recent activity
    """
    try:
        all_activities = UserActivity.objects.filter(user=user).order_by('-created_at')
        stats = {
            'total_uploads': UploadedCSV.objects.filter(user=user).count(),
            'total_analyses': DataAnalysis.objects.filter(user=user).count(),
            'total_forecasts': ForecastModel.objects.filter(user=user).count(),
            'recent_activity': all_activities[:show_more],
            'has_more_activity': all_activities.count() > show_more,
            'last_login': user.last_login,
            'date_joined': user.date_joined,
        }
        uploads = UploadedCSV.objects.filter(user=user)
        total_size = sum(upload.file_size for upload in uploads if upload.file_size)
        stats['total_file_size'] = total_size
        return stats
    except Exception as e:
        print(f"Error getting user statistics: {e}")
        return {}


def cleanup_old_data(days=30):
    """
    Clean up old data to prevent database bloat
    """
    try:
        cutoff_date = timezone.now() - timezone.timedelta(days=days)
        
        # Clean up old activities
        old_activities = UserActivity.objects.filter(created_at__lt=cutoff_date)
        activity_count = old_activities.count()
        old_activities.delete()
        
        # Clean up inactive CSV files
        old_csvs = UploadedCSV.objects.filter(
            uploaded_at__lt=cutoff_date,
            is_active=False
        )
        csv_count = old_csvs.count()
        old_csvs.delete()
        
        return {
            'activities_deleted': activity_count,
            'csvs_deleted': csv_count
        }
    except Exception as e:
        print(f"Error cleaning up old data: {e}")
        return {} 