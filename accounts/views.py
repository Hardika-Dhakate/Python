from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from analyzer.utils import log_user_activity


def signup(request):
    """Custom signup view with modern UI"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully! Welcome to DataInsight.')
            
            # Log signup activity
            log_user_activity(
                user, 
                'login', 
                f"New user account created: {user.username}", 
                request
            )
            
            return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserCreationForm()
    
    return render(request, 'accounts/signup.html', {'form': form})


def user_login(request):
    """Custom login view with modern UI"""
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            
            # Log login activity
            log_user_activity(
                user, 
                'login', 
                f"User logged in: {username}", 
                request
            )
            
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'accounts/login.html')


@login_required
def user_logout(request):
    """Custom logout view"""
    username = request.user.username
    
    # Log logout activity before logging out
    log_user_activity(
        request.user, 
        'login', 
        f"User logged out: {username}", 
        request
    )
    
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('home')


@login_required
def profile(request):
    """User profile page"""
    from analyzer.utils import get_user_statistics
    
    # Get how many activities to show
    show_more = request.GET.get('show_more')
    try:
        show_more = int(show_more)
    except (TypeError, ValueError):
        show_more = 5
    
    # Get user statistics
    stats = get_user_statistics(request.user, show_more=show_more)
    
    context = {
        'user': request.user,
        'stats': stats,
        'show_more': show_more
    }
    
    return render(request, 'accounts/profile.html', context)
