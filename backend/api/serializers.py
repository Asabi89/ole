from rest_framework import serializers
from .models import Profile, Wallet, WalletAddress, WalletBalance, Transaction, CryptoAsset, FavoriteAsset
from django.contrib.auth.models import User

class CryptoAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = CryptoAsset
        fields = '__all__'

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = '__all__'

class WalletAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletAddress
        fields = '__all__'

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'

class WalletBalanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletBalance
        fields = '__all__'

class WalletSerializer(serializers.ModelSerializer):
    addresses = WalletAddressSerializer(many=True, read_only=True)
    transactions = TransactionSerializer(many=True, read_only=True)
    balances = WalletBalanceSerializer(many=True, read_only=True)

    class Meta:
        model = Wallet
        fields = '__all__'
        read_only_fields = ['profile']

class FavoriteAssetSerializer(serializers.ModelSerializer):
    asset = CryptoAssetSerializer(read_only=True)
    
    class Meta:
        model = FavoriteAsset
        fields = '__all__'
        read_only_fields = ['profile']
