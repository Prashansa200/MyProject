import pyotp, qrcode, io, base64
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import authenticate, get_user_model
from rest_framework import generics, status
from rest_framework.response import Response
from .models import CustomUser
from .serializers import SignupSerializer, LoginSerializer, OTPVerifySerializer
from django.urls import reverse
User = get_user_model()

# ------------------ SIGNUP ------------------
class SignupView(generics.GenericAPIView):
    serializer_class = SignupSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({"message": "Signup successful"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ------------------ LOGIN ------------------
class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']

            user = authenticate(username=username, password=password)
            if not user:
                return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

            if user.is_2fa_enabled:
                # Generate secret if missing
                secret = user.generate_otp_secret()

                # Generate QR code URL with user ID dynamically
                qr_url = request.build_absolute_uri(f"/qr/{user.id}/")
                verify_url = request.build_absolute_uri("/verify-otp/")
                return Response({
                    "message": "Scan your QR code with Google Authenticator",
                    "user_id": user.id,
                    "qr_code_url": qr_url,
                   "note": f"After getting OTP you have to go to {verify_url} for OTP verification"
                }, status=status.HTTP_200_OK)

            return Response({
                "message": "Login successful (2FA not enabled)",
                "user_id": user.id
            }, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# ------------------ VERIFY OTP ------------------
class VerifyOTPView(generics.GenericAPIView):
    serializer_class = OTPVerifySerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            otp = serializer.validated_data['otp']
            
            try:
                user = CustomUser.objects.get(username=username)
            except CustomUser.DoesNotExist:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

            if user.verify_otp(otp):
                # Generate dynamic profile URL
                profile_url = request.build_absolute_uri(
                    reverse('profile', kwargs={'username': user.username})
                )
                return Response({
                    "message": "OTP verified. You can access your profile now.",
                    "note": f"If you want to see your profile then go to {profile_url}"
                }, status=status.HTTP_200_OK)

            return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# ------------------ PROFILE ------------------
class ProfileView(generics.RetrieveAPIView):
    queryset = CustomUser.objects.all()
    serializer_class = SignupSerializer
    lookup_field = "username"


# ------------------ DIRECT QR VIEW ------------------
def generate_qr(request, user_id):
    """Return QR code as image directly"""
    user = User.objects.get(id=user_id)
    secret = user.generate_otp_secret()

    otp_auth_url = pyotp.TOTP(secret).provisioning_uri(
        name=user.email or user.username,
        issuer_name="MyApp"
    )

    img = qrcode.make(otp_auth_url)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return HttpResponse(buffer.getvalue(), content_type="image/png")


def verify_otp_direct(request, user_id):
    """Verify OTP via direct URL (for quick test)"""
    user = User.objects.get(id=user_id)
    otp = request.GET.get("otp")

    if not otp:
        return JsonResponse({"error": "OTP missing"})

    if user.verify_otp(otp):
        return JsonResponse({"message": "✅ OTP Verified"})
    else:
        return JsonResponse({"message": "❌ Invalid OTP"})
