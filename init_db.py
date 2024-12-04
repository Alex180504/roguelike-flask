# init_db.py
import os
from app import init_db

# Ensure var directory exists
os.makedirs('var', exist_ok=True)
init_db()