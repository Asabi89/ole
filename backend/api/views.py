from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from .models import Profile, Wallet, WalletAddress, WalletBalance, Transaction, CryptoAsset, FavoriteAsset
from .serializers import (ProfileSerializer, WalletSerializer, WalletAddressSerializer, 
                          TransactionSerializer, CryptoAssetSerializer, FavoriteAssetSerializer)
import uuid
import re

def validate_address(address, token_symbol):
    if token_symbol == 'BTC':
        return re.match(r'^(1|3|bc1)[a-zA-Z0-9]{25,59}$', address) is not None
    elif token_symbol in ['ETH', 'BNB']:
        return re.match(r'^0x[a-fA-F0-9]{40}$', address) is not None
    elif token_symbol == 'SOL':
        return re.match(r'^[1-9A-HJ-NP-Za-km-z]{32,44}$', address) is not None
    return True

@api_view(['POST'])
@permission_classes([AllowAny])
def device_login(request):
    """
    Login or register a user based on their unique device ID.
    Returns an auth token.
    """
    device_id = request.data.get('device_id')
    if not device_id:
        return Response({'error': 'device_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        profile = Profile.objects.get(device_id=device_id)
        user = profile.user
    except Profile.DoesNotExist:
        # Create a new user for this device
        username = f"device_{uuid.uuid4().hex[:10]}"
        user = User.objects.create_user(username=username, password=uuid.uuid4().hex)
        profile = Profile.objects.create(user=user, device_id=device_id)
        
    token, _ = Token.objects.get_or_create(user=user)
    
    return Response({
        'token': token.key,
        'profile': ProfileSerializer(profile).data
    })

class ProfileViewSet(viewsets.ModelViewSet):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user)

class WalletViewSet(viewsets.ModelViewSet):
    serializer_class = WalletSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Wallet.objects.filter(profile__user=self.request.user)

    def generate_address(self, token_symbol):
        import hashlib
        import random
        import time
        seed = f"{token_symbol}{time.time()}{random.random()}".encode('utf-8')
        hash_val = hashlib.sha256(seed).hexdigest()
        
        if token_symbol == 'BTC':
            return f"bc1q{hash_val[:38]}"
        elif token_symbol in ['ETH', 'BNB', 'KEN']:
            return f"0x{hash_val[:40]}"
        elif token_symbol == 'SOL':
            chars = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
            return ''.join(random.choice(chars) for _ in range(44))
        elif token_symbol == 'TRX':
            return f"T{hash_val[:33]}"
        return f"0x{hash_val[:40]}"

    def perform_create(self, serializer):
        wallet = serializer.save(profile=self.request.user.profile)
        WalletBalance.objects.create(wallet=wallet, token_symbol='KEN', amount=700.0)
        WalletBalance.objects.create(wallet=wallet, token_symbol='BTC', amount=0.0)
        WalletBalance.objects.create(wallet=wallet, token_symbol='ETH', amount=0.0)
        WalletBalance.objects.create(wallet=wallet, token_symbol='SOL', amount=0.0)
        WalletBalance.objects.create(wallet=wallet, token_symbol='BNB', amount=0.0)
        WalletBalance.objects.create(wallet=wallet, token_symbol='TRX', amount=20.0)

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        wallet = self.get_object()
        token_symbol = request.data.get('token_symbol')
        amount = float(request.data.get('amount', 0))
        fiat_value = float(request.data.get('fiat_value', 0))
        to_address = request.data.get('to_address')
        
        if amount <= 0:
            return Response({'error': 'Amount must be greater than 0'}, status=status.HTTP_400_BAD_REQUEST)
            
        if not validate_address(to_address, token_symbol):
            return Response({'error': f'Invalid {token_symbol} address format'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            balance = WalletBalance.objects.get(wallet=wallet, token_symbol=token_symbol)
        except WalletBalance.DoesNotExist:
            return Response({'error': f'No balance for {token_symbol}'}, status=status.HTTP_400_BAD_REQUEST)
            
        NETWORK_FEE = 19.0
        
        try:
            trx_balance = WalletBalance.objects.get(wallet=wallet, token_symbol='TRX')
            if trx_balance.amount < NETWORK_FEE:
                return Response({'error': f'Insufficient TRX for network fee. Need {NETWORK_FEE} TRX.'}, status=status.HTTP_400_BAD_REQUEST)
                
            if token_symbol == 'TRX':
                # If they are sending TRX, they need amount + fee
                total_deduction = amount + NETWORK_FEE
                if trx_balance.amount < total_deduction:
                    return Response({'error': f'Insufficient TRX. Need {total_deduction} TRX (including fee)'}, status=status.HTTP_400_BAD_REQUEST)
                trx_balance.amount -= total_deduction
                trx_balance.save()
            else:
                if balance.amount < amount:
                    return Response({'error': f'Insufficient {token_symbol} funds.'}, status=status.HTTP_400_BAD_REQUEST)
                
                trx_balance.amount -= NETWORK_FEE
                trx_balance.save()
                
                balance.amount -= amount
                balance.save()
                
        except WalletBalance.DoesNotExist:
            return Response({'error': f'TRX balance not found for network fee.'}, status=status.HTTP_400_BAD_REQUEST)

        is_internal = False
        target_wallet = None
        try:
            target_addr = WalletAddress.objects.get(address=to_address, token_symbol=token_symbol)
            target_wallet = target_addr.wallet
            is_internal = True
        except WalletAddress.DoesNotExist:
            pass
        
        if is_internal:
            target_balance, _ = WalletBalance.objects.get_or_create(wallet=target_wallet, token_symbol=token_symbol)
            target_balance.amount += amount
            target_balance.save()
            
            Transaction.objects.create(
                wallet=target_wallet,
                type='RECEIVE',
                token_symbol=token_symbol,
                amount=amount,
                fiat_value=fiat_value,
                from_address=str(wallet.id),
                status='Completed'
            )
        
        tx = Transaction.objects.create(
            wallet=wallet,
            type='SEND',
            token_symbol=token_symbol,
            amount=amount,
            fiat_value=fiat_value,
            to_address=to_address,
            status='Completed'
        )
        return Response({'status': 'success', 'transaction': TransactionSerializer(tx).data})

    @action(detail=True, methods=['post'])
    def transfer(self, request, pk=None):
        wallet = self.get_object()
        to_wallet_id = request.data.get('to_wallet_id')
        token_symbol = request.data.get('token_symbol')
        amount = float(request.data.get('amount', 0))
        fiat_value = float(request.data.get('fiat_value', 0))
        
        if amount <= 0:
            return Response({'error': 'Amount must be greater than 0'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            to_wallet = Wallet.objects.get(id=to_wallet_id, profile__user=self.request.user)
        except Wallet.DoesNotExist:
            return Response({'error': 'Target wallet not found'}, status=status.HTTP_404_NOT_FOUND)
            
        try:
            from_balance = WalletBalance.objects.get(wallet=wallet, token_symbol=token_symbol)
        except WalletBalance.DoesNotExist:
            return Response({'error': f'No balance for {token_symbol}'}, status=status.HTTP_400_BAD_REQUEST)
            
        if from_balance.amount < amount:
            return Response({'error': 'Insufficient funds'}, status=status.HTTP_400_BAD_REQUEST)
            
        to_balance, _ = WalletBalance.objects.get_or_create(wallet=to_wallet, token_symbol=token_symbol)
        
        from_balance.amount -= amount
        from_balance.save()
        
        to_balance.amount += amount
        to_balance.save()
        
        tx_out = Transaction.objects.create(
            wallet=wallet,
            type='TRANSFER',
            token_symbol=token_symbol,
            amount=amount,
            fiat_value=fiat_value,
            to_address=str(to_wallet.id),
            status='Completed'
        )
        
        tx_in = Transaction.objects.create(
            wallet=to_wallet,
            type='RECEIVE',
            token_symbol=token_symbol,
            amount=amount,
            fiat_value=fiat_value,
            from_address=str(wallet.id),
            status='Completed'
        )
        
        return Response({'status': 'success', 'transaction': TransactionSerializer(tx_out).data})

class WalletAddressViewSet(viewsets.ModelViewSet):
    serializer_class = WalletAddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WalletAddress.objects.filter(wallet__profile__user=self.request.user)

class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(wallet__profile__user=self.request.user)

class CryptoAssetViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CryptoAsset.objects.all()
    serializer_class = CryptoAssetSerializer
    permission_classes = [IsAuthenticated]

class FavoriteAssetViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteAssetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FavoriteAsset.objects.filter(profile__user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(profile=self.request.user.profile)
