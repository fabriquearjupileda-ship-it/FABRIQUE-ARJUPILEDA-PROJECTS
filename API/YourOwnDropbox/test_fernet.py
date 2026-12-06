
import os
from cryptography.fernet import Fernet

key = os.environ.get("DROPBOX_FERNET_KEY")

if not key:
    print("ERREUR : clé absente")
else:
    try:
        f = Fernet(key.encode())
        test = f.encrypt(b"test")
        assert f.decrypt(test) == b"test"
        print("OK : la clé Fernet est valide")
    except Exception as e:
        print("ERREUR : clé Fernet invalide :", type(e).__name__)
