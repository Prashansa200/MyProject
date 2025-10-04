from django.urls import path
from .views import SignupView, LoginView, VerifyOTPView, ProfileView, generate_qr, verify_otp_direct

urlpatterns = [
    path("", SignupView.as_view(), name="signup"),
    path("login/", LoginView.as_view(), name="login"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify_otp"),
    path("profile/<str:username>/", ProfileView.as_view(), name="profile"),

    # Direct QR + OTP routes
    path("qr/<int:user_id>/", generate_qr, name="generate_qr"),
    path("verify-otp-direct/<int:user_id>/", verify_otp_direct, name="verify_otp_direct"),
]
