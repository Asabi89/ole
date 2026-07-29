from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    device_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    currency = models.CharField(max_length=10, default='USD')
    language = models.CharField(max_length=50, default='English')
    theme = models.CharField(max_length=20, default='Dark')
    
    # Notification Settings
    notify_transactions = models.BooleanField(default=True)
    notify_price_alerts = models.BooleanField(default=False)
    notify_marketing = models.BooleanField(default=False)
    
    # Security Settings
    face_id_enabled = models.BooleanField(default=True)
    app_lock_timer = models.CharField(max_length=50, default='Immediately')

    def __str__(self):
        return self.user.username

class Wallet(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='wallets')
    name = models.CharField(max_length=100)
    encrypted_seed = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.profile.user.username})"

class WalletAddress(models.Model):
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='addresses')
    token_symbol = models.CharField(max_length=20)
    address = models.CharField(max_length=255)

    class Meta:
        unique_together = ('wallet', 'token_symbol')

    def __str__(self):
        return f"{self.token_symbol}: {self.address}"

class WalletBalance(models.Model):
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='balances')
    token_symbol = models.CharField(max_length=20)
    amount = models.FloatField(default=0.0)

    class Meta:
        unique_together = ('wallet', 'token_symbol')

    def __str__(self):
        return f"{self.amount} {self.token_symbol}"

class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('SEND', 'Send'),
        ('RECEIVE', 'Receive'),
        ('TRANSFER', 'Transfer'),
    )
    STATUS_CHOICES = (
        ('Completed', 'Completed'),
        ('Pending', 'Pending'),
        ('Failed', 'Failed'),
    )

    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    token_symbol = models.CharField(max_length=20)
    amount = models.FloatField()
    fiat_value = models.FloatField()
    to_address = models.CharField(max_length=255, null=True, blank=True)
    from_address = models.CharField(max_length=255, null=True, blank=True)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Completed')

    def __str__(self):
        return f"{self.type} {self.amount} {self.token_symbol}"

class CryptoAsset(models.Model):
    coingecko_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=100)
    symbol = models.CharField(max_length=20)
    current_price = models.FloatField()
    price_change_percentage_24h = models.FloatField()
    image_url = models.URLField(max_length=500, null=True, blank=True)

    def __str__(self):
        return self.name

class FavoriteAsset(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='favorites')
    asset = models.ForeignKey(CryptoAsset, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('profile', 'asset')
