import secrets
import string

def generate_session_id(length: int = 25) -> str:
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))