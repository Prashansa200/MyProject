from django.contrib.auth.models import AbstractUser
from django.db import models
import pyotp

class CustomUser(AbstractUser):
    is_2fa_enabled = models.BooleanField(default=True)
    secret_key = models.CharField(max_length=32, blank=True, null=True)

    def generate_otp_secret(self):
        """Generate and save a secret key if not exists"""
        if not self.secret_key:
            self.secret_key = pyotp.random_base32()
            self.save()
        return self.secret_key

    def verify_otp(self, otp):
        """Verify OTP using saved secret"""
        if not self.secret_key:
            return False
        totp = pyotp.TOTP(self.secret_key)
        return totp.verify(otp)
