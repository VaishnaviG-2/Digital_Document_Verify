# Create your views here.
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from .forms import UserRegisterForm, EditProfileForm
from django.contrib.auth.decorators import login_required
from .models import CustomUser
from .otp_utils import generate_otp
from django.core.mail import send_mail
from django.contrib import messages
def register_view(request):

    if request.method == 'POST':

        form = UserRegisterForm(request.POST, request.FILES)

        if form.is_valid():

            user = form.save(commit=False)

            # Use password1 instead of password
            password = form.cleaned_data.get("password1")
            user.set_password(password)

            otp = generate_otp()
            user.otp = otp
            user.is_active = False   # prevent login before verification

            user.save()

            send_mail(
                "Account Verification OTP",
                f"Your OTP is: {otp}",
                "noreply@secureverify.com",
                [user.email],
                fail_silently=False,
            )

            messages.success(request, "Registration successful! Please verify OTP.")
            return redirect(f'/accounts/verify-otp/{user.id}/')

        else:
            messages.error(request, "Registration failed. Please check the form.")

    else:
        form = UserRegisterForm()

    return render(request, 'accounts/register.html', {'form': form})
def login_view(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")
    
        user = authenticate(request, username=username, password=password)

        if user:

            login(request, user)

            # Check if admin
            if user.is_staff:
                return redirect("admin_dashboard")

            # Normal user
            return redirect("dashboard")

        else:
            return render(request, "accounts/login.html", {
                "error": "Invalid username or password"
            })

    return render(request, "accounts/login.html")

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def dashboard_view(request):
    return render(request, 'accounts/dashboard.html')

def verify_otp(request, user_id):

    user = CustomUser.objects.get(id=user_id)

    if request.method == 'POST':
        entered_otp = request.POST.get('otp')

        if user.otp == entered_otp:

            user.is_verified = True
            user.is_active = True
            user.otp = None
            user.save()
            messages.success(request, "Account verified successfully. Please login.")
            return redirect('login')

        else:
            messages.error(request, "Invalid OTP")
            return render(request, 'accounts/verify_otp.html', {
                'error': 'Invalid OTP',
                'user_id': user.id
            })

    return render(request, 'accounts/verify_otp.html', {'user_id': user.id})

@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html')

@login_required
def edit_profile(request):

    user = request.user

    if request.method == "POST":

        email = request.POST.get("email")

        user.email = email

        if request.FILES.get("profile_photo"):
            user.profile_photo = request.FILES.get("profile_photo")

        user.save()

        messages.success(request, "Profile updated successfully")

        return redirect("profile")

    return render(request, "accounts/edit_profile.html")

def verify_email_otp(request):

    if request.method == "POST":

        user_otp = request.POST.get("otp")

        session_otp = request.session.get("email_otp")

        if str(user_otp) == str(session_otp):

            new_email = request.session.get("new_email")

            user = request.user
            user.email = new_email
            user.save()

            messages.success(request, "Email updated successfully.")

            return redirect("profile")

        else:
            messages.error(request, "Invalid OTP")

    return render(request, "accounts/verify_email_otp.html")