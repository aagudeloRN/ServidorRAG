from passlib.context import CryptContext
import sys

# Configuración idéntica a password.py
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

if __name__ == "__main__":
    password = "admin123"
    hashed = get_password_hash(password)
    print(f"PASSWORD: {password}")
    print(f"HASH: {hashed}")
