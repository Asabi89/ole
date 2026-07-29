from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (ProfileViewSet, WalletViewSet, WalletAddressViewSet, 
                    TransactionViewSet, CryptoAssetViewSet, FavoriteAssetViewSet, device_login)

router = DefaultRouter()
router.register(r'profiles', ProfileViewSet, basename='profile')
router.register(r'wallets', WalletViewSet, basename='wallet')
router.register(r'wallet-addresses', WalletAddressViewSet, basename='wallet-address')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'assets', CryptoAssetViewSet, basename='cryptoasset')
router.register(r'favorites', FavoriteAssetViewSet, basename='favoriteasset')

urlpatterns = [
    path('auth/device/', device_login, name='device_login'),
    path('', include(router.urls)),
]
