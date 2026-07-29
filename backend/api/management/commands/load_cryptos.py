import json
import os
from django.core.management.base import BaseCommand
from api.models import CryptoAsset
from django.conf import settings

class Command(BaseCommand):
    help = 'Loads initial cryptos into the database'

    def handle(self, *args, **kwargs):
        base_dir = settings.BASE_DIR
        # path is ../mobile/src/data/cryptos.json
        file_path = os.path.join(base_dir.parent, 'mobile', 'src', 'data', 'cryptos.json')
        
        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f"File not found: {file_path}"))
            return

        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        count = 0
        for item in data:
            obj, created = CryptoAsset.objects.update_or_create(
                coingecko_id=item['id'],
                defaults={
                    'name': item['name'],
                    'symbol': item['symbol'],
                    'current_price': item.get('current_price') or 0.0,
                    'price_change_percentage_24h': item.get('price_change_percentage_24h') or 0.0,
                    'image_url': item.get('image') or '',
                }
            )
            if created:
                count += 1
                
        self.stdout.write(self.style.SUCCESS(f"Successfully loaded {count} cryptos into the database!"))
