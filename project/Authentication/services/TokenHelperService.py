import json
import jwt
import time
import datetime
from django.urls import reverse
from django.conf import settings
from django.utils import timezone

# 1. interact with request 
# 2. crossroad of token and user

SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

#------token decode/encode
def decode_token(token):
    return jwt.decode(
            token, 
            SECRET_KEY, 
            algorithms=ALGORITHM
        )

def encode_token(payload):
    return jwt.encode(
            payload, 
            SECRET_KEY, 
            algorithm=ALGORITHM
        )

#------get max_age for cookie
def extract_token_exp(token):
    payload = decode_token(token)
    return payload['exp']

def calculate_max_age(exp_timestamp):
    expiration_time = datetime.datetime.fromtimestamp(exp_timestamp, tz=datetime.timezone.utc)
    current_time = datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc)
    max_age = (expiration_time - current_time).total_seconds()

    return max_age

def get_cookie_max_age(token):
    exp_time = extract_token_exp(token)
    max_age = calculate_max_age(exp_time)
    return max_age