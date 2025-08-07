

from django.shortcuts import render, redirect
from django.core.files.storage import FileSystemStorage
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required

import os
import time
import uuid
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.metrics import r2_score, mean_squared_error, accuracy_score

from .models import UploadedCSV, DataAnalysis, ForecastModel
from .utils import (
    log_user_activity,
    save_uploaded_csv,
    save_data_analysis,
    save_forecast_model,
    get_user_statistics
)
from ml_models.forecasting_models import train_model

# -------------------- Helper Functions --------------------

def cleanup_media_folder(age_seconds=7200):
    """Delete files older than `age_seconds` from /media folder."""
    media_path = os.path.join(os.getcwd(), 'media')
    now = time.time()
    for filename in os.listdir(media_path):
        file_path = os.path.join(media_path, filename)
        if os.path.isfile(file_path) and (now - os.path.getmtime(file_path) > age_seconds):
            os.remove(file_path)

def load_csv(filename):
    """Load CSV into DataFrame from media folder."""
    fs = FileSystemStorage()
    return pd.read_csv(fs.path(filename))

def calculate_metrics(y_true, y_pred, target_type):
    """Return evaluation metrics based on target type."""
    if target_type == 'numeric':
        mse = mean_squared_error(y_true, y_pred)
        return {
            'r2_score': round(r2_score(y_true, y_pred), 4),
            'mse': round(mse, 4),
            'rmse': round(mse ** 0.5, 4)
        }
    else:
        return {'accuracy': round(accuracy_score(y_true.astype(str), [str(p) for p in y_pred]), 4)}

# -------------------- Views --------------------

def home(request):
    if request.user.is_authenticated:
        log_user_activity(request.user, 'login', "Visited homepage", request)
    return render(request, 'analyzer/home.html')

@login_required
def workspace(request):
    """Show all uploaded files, analyses, and forecasts for user."""
    uploaded_files = UploadedCSV.objects.filter(user=request.user, is_active=True).order_by('-uploaded_at')
    analyses = DataAnalysis.objects.filter(user=request.user).select_related('csv_file').order_by('-created_at')
    forecasts = ForecastModel.objects.filter(user=request.user).select_related('csv_file').order_by('-created_at')

    # Group by file
    analyses_by_file = {}
    for a in analyses:
        analyses_by_file.setdefault(a.csv_file.id, []).append(a)

    forecasts_by_file = {}
    for f in forecasts:
        forecasts_by_file.setdefault(f.csv_file.id, []).append(f)

    show_analyses_count = {
        file.id: int(request.GET.get(f'show_analyses_{file.id}', 3))
        for file in uploaded_files
    }

    context = {
        'uploaded_files': uploaded_files,
        'analyses_by_file': analyses_by_file,
        'forecasts_by_file': forecasts_by_file,
        'show_analyses_count': show_analyses_count,
        'total_files': uploaded_files.count(),
        'total_analyses': analyses.count(),
        'total_forecasts': forecasts.count(),
    }
    log_user_activity(request.user, 'login', "Accessed workspace", request)
    return render(request, 'analyzer/workspace.html', context)

@login_required
def upload_csv(request):
    cleanup_media_folder()
    context = {}
    filename = request.GET.get('file')
    if filename:
        context['filename'] = filename

    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        fs = FileSystemStorage()
        saved_name = fs.save(csv_file.name, csv_file)
        
        csv_record = save_uploaded_csv(
            request.user, saved_name, csv_file.name, csv_file.size
        )
        context['filename'] = saved_name
        context['csv_record'] = csv_record
        log_user_activity(request.user, 'upload', f"Uploaded {csv_file.name}", request)

    return render(request, 'analyzer/upload.html', context)

@login_required
def data_summary(request):
    filename = request.GET.get('file')
    context = {'filename': filename}

    try:
        df = load_csv(filename)
        context.update({
            'columns': df.columns.tolist(),
            'head': df.head().to_html(classes='table table-striped'),
            'missing': df.isnull().sum().to_frame('Missing Values').to_html(classes='table table-warning'),
            'missing_total': int(df.isnull().sum().sum()),
            'dtypes': df.dtypes.to_frame('Data Type').to_html(classes='table table-info'),
            'num_rows': len(df)
        })

        csv_record = UploadedCSV.objects.filter(file=filename).first()
        if csv_record:
            save_data_analysis(
                request.user, csv_record, 'data_summary',
                {'columns': len(df.columns), 'rows': len(df)},
                f"Analyzed {len(df)} rows, {len(df.columns)} columns."
            )

    except Exception as e:
        context['error'] = f'Error reading CSV: {e}'
    
    return render(request, 'analyzer/data_summary.html', context)

@login_required
def data_cleaning(request):
    filename = request.GET.get('file')
    context = {'filename': filename}
    try:
        df = load_csv(filename)
        cleaned_df = df.copy()
        cleaning_actions = []

        if request.method == 'POST':
            if request.POST.get('remove_duplicates') == 'on':
                cleaned_df.drop_duplicates(inplace=True)
                cleaning_actions.append("Removed duplicates")

            if request.POST.get('remove_missing') == 'on':
                cleaned_df.dropna(inplace=True)
                cleaning_actions.append("Removed missing values")

            if 'download' in request.POST:
                response = HttpResponse(content_type='text/csv')
                response['Content-Disposition'] = f'attachment; filename="cleaned_{filename}"'
                cleaned_df.to_csv(response, index=False)
                log_user_activity(request.user, 'download', f"Downloaded cleaned CSV: {filename}", request)
                return response

        context.update({
            'columns': df.columns.tolist(),
            'dtypes': df.dtypes.astype(str).to_dict(),
            'missing': df.isnull().sum().to_dict(),
            'num_duplicates': df.duplicated().sum(),
            'missing_cols': {col: int(df[col].isnull().sum()) for col in df.columns if df[col].isnull().sum() > 0},
            'cleaned_preview': cleaned_df.head().to_html(classes='table table-striped'),
            'cleaning_actions': cleaning_actions
        })

        if cleaning_actions:
            csv_record = UploadedCSV.objects.filter(file=filename).first()
            if csv_record:
                save_data_analysis(
                    request.user, csv_record, 'data_cleaning',
                    {'actions': cleaning_actions},
                    f"Applied cleaning: {', '.join(cleaning_actions)}"
                )

    except Exception as e:
        context['error'] = f"Error processing file: {str(e)}"

    return render(request, 'analyzer/data_cleaning.html', context)

@login_required
def graph_summary(request):
    filename = request.GET.get('file')
    context = {'filename': filename}

    try:
        df = load_csv(filename)
        context['columns'] = df.columns.tolist()
        context['dtypes'] = df.dtypes.astype(str).to_dict()

        if request.method == 'POST':
            selected_columns = request.POST.getlist('columns')
            graph_type = request.POST.get('graph_type')

            if not selected_columns or not graph_type:
                context['error'] = 'Please select at least one column and a graph type.'
            else:
                try:
                    plt.figure(figsize=(10, 6))
                    img_name = f'custom_graph_{uuid.uuid4().hex}_{filename}.png'
                    img_path = os.path.join('media', img_name)

                    if graph_type == 'Histogram':
                        df[selected_columns[0]].hist(bins=20, alpha=0.7)
                    elif graph_type == 'Boxplot':
                        plt.boxplot([df[col].dropna() for col in selected_columns], labels=selected_columns)
                    elif graph_type == 'Bar':
                        plt.bar(df[selected_columns[0]], df[selected_columns[1]], alpha=0.7)
                    elif graph_type == 'Line':
                        plt.plot(df[selected_columns[0]], df[selected_columns[1]], linewidth=2)
                    elif graph_type == 'Pie':
                        counts = df[selected_columns[0]].value_counts()
                        plt.pie(counts, labels=counts.index, autopct='%1.1f%%')
                    elif graph_type == 'Scatter':
                        plt.scatter(df[selected_columns[0]], df[selected_columns[1]], alpha=0.6)

                    plt.tight_layout()
                    plt.savefig(img_path, dpi=300)
                    plt.close()

                    context['custom_plot_url'] = '/' + img_path
                    context['custom_plot_name'] = img_name
                except Exception as e:
                    context['error'] = f'Error generating graph: {e}'

    except Exception as e:
        context['error'] = f'Error reading CSV: {e}'

    return render(request, 'analyzer/graph_summary.html', context)

@login_required
def prediction_tool(request):
    selected_file = request.GET.get('file')
    selected_csv_id = None

    if selected_file:
        csv_record = UploadedCSV.objects.filter(user=request.user, file=selected_file).first()
        if csv_record:
            selected_csv_id = csv_record.id

    context = {
        'csv_files': UploadedCSV.objects.filter(user=request.user),
        'selected_file': selected_file,
        'selected_csv_id': selected_csv_id
    }

    if request.method == 'POST':
        try:
            csv_file_id = request.POST.get('csv_file')
            dependent_column = request.POST.get('dependent_column')
            independent_columns = request.POST.getlist('independent_columns')
            dependent_type = request.POST.get('dependent_type')
            model_type = request.POST.get('model_type')

            if not all([csv_file_id, dependent_column, independent_columns, dependent_type, model_type]):
                messages.error(request, 'Please fill all fields.')
                return render(request, 'analyzer/prediction_tool.html', context)

            csv_file = UploadedCSV.objects.get(id=csv_file_id, user=request.user)
            df = load_csv(csv_file.file.name)

            X = df[independent_columns].fillna(0)
            y = df[dependent_column].fillna(0)

            model = train_model(X, y, model_type, dependent_type)
            predictions = model.predict(X)

            context['metrics'] = calculate_metrics(y, predictions, dependent_type)

            ForecastModel.objects.create(
                user=request.user,
                csv_file=csv_file,
                model_type=model_type,
                date_column=', '.join(independent_columns),
                value_column=dependent_column,
                forecast_periods=0,
                accuracy_score=context['metrics'].get('accuracy') or context['metrics'].get('r2_score')
            )

            context['results'] = {
                'model_type': model_type,
                'dependent_column': dependent_column,
                'independent_columns': independent_columns,
                'dependent_type': dependent_type,
                'total_samples': len(y)
            }

            context['predictions_table'] = pd.DataFrame({
                'Actual': y,
                'Predicted': predictions
            }).head(20).to_html(classes='table table-striped', index=False)

            messages.success(request, 'Model trained successfully!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return render(request, 'analyzer/prediction_tool.html', context)

@login_required
def get_csv_columns(request):
    csv_file_id = request.GET.get('csv_file_id')
    if not csv_file_id:
        return JsonResponse({'error': 'File ID required'}, status=400)

    try:
        csv_file = UploadedCSV.objects.get(id=csv_file_id, user=request.user)
        df = load_csv(csv_file.file.name)

        columns = df.columns.tolist()
        column_types = {
            col: 'numeric' if df[col].dtype in ['int64', 'float64'] else 'categorical'
            for col in columns
        }
        return JsonResponse({'columns': columns, 'column_types': column_types})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
@login_required
def delete_file(request, file_id):
    """Delete a file from workspace"""
    try:
        # Ensure file belongs to the current user
        file_obj = UploadedCSV.objects.get(id=file_id, user=request.user)

        if request.method == 'POST':
            filename = file_obj.file.name
            file_obj.delete()

            # Remove the actual file from storage
            fs = FileSystemStorage()
            if fs.exists(filename):
                fs.delete(filename)

            messages.success(request, f'File "{file_obj.original_filename}" has been deleted.')
            return redirect('workspace')

        return render(request, 'analyzer/delete_confirmation.html', {'file': file_obj})

    except UploadedCSV.DoesNotExist:
        messages.error(request, 'File not found or you do not have permission to delete it.')
    except Exception as e:
        messages.error(request, f'Error deleting file: {str(e)}')

    return redirect('workspace')
def tutorial(request):
    """Tutorial page with step-by-step guide"""
    return render(request, 'analyzer/tutorial.html')

def features(request):
    """Features page showcasing all capabilities of CSV Insight Lab"""
    return render(request, 'analyzer/features.html')

def glossary(request):
    """Glossary page explaining technical terms in simple language"""
    return render(request, 'analyzer/glossary.html')

def summary_select(request):
    filename = request.GET.get('file')
    return render(request, 'analyzer/upload.html', {'filename': filename})
