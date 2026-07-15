#!/usr/bin/env python
"""
Quick test to verify cart API response structure
Run: python test_cart_api.py
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Try SQLite first for testing
try:
    django.setup()
except Exception as e:
    print(f"⚠️  Django setup failed (expected if no PostgreSQL): {e}")
    print("Configure a PostgreSQL database in .env to test the API")
    sys.exit(1)

from rest_framework.test import APIClient
from products.models import Product
import json

print("=" * 60)
print("Testing Cart API Response Structure")
print("=" * 60)

client = APIClient()

# Register
r = client.post('/api/accounts/register/', {
    'username': 'testcart',
    'email': 'testcart@test.com',
    'password': 'TestPass123!',
    'password2': 'TestPass123!'
}, format='json')
print(f"✓ Register: {r.status_code}")

# Login
r = client.post('/api/accounts/login/', {
    'username': 'testcart',
    'password': 'TestPass123!'
}, format='json')
token = r.json()['access']
client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
print(f"✓ Login: {r.status_code}")

# Get a product
p = Product.objects.first()
if not p:
    print("❌ No products found. Run: python manage.py seed_products")
    sys.exit(1)
print(f"✓ Product found: {p.name} (price: ₹{p.price})")

# Add to cart
r = client.post('/api/cart/add/', {
    'product_id': p.id,
    'quantity': 2
}, format='json')
print(f"✓ Add to cart: {r.status_code}")

# Load cart
r = client.get('/api/cart/')
print(f"✓ Get cart: {r.status_code}")

data = r.json()
print("\n📋 Cart Response Structure:")
print(json.dumps(data, indent=2, default=str))

print("\n✅ Expected fields for cart.js:")
expected = ['items', 'saved_items', 'coupon_code', 'subtotal', 'tax', 'shipping', 'discount', 'grand_total', 'item_count']
for field in expected:
    if field in data:
        val = data[field]
        if isinstance(val, list):
            print(f"  ✓ {field}: {len(val)} items")
        else:
            print(f"  ✓ {field}: {val}")
    else:
        print(f"  ❌ {field}: MISSING")

if data['items']:
    print("\n📦 First cart item structure:")
    item = data['items'][0]
    print(json.dumps(item, indent=2, default=str))
