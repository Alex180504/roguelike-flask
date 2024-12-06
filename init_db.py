# Rebuild the database (DROPS ALL DATA, CAREFUL!)
import os
from app import init_db

os.makedirs('var', exist_ok=True)
init_db()