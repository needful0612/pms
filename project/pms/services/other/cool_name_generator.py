from coolname import generate_slug
import random

def get_cool_name():
    name = generate_slug(2) 

    num = random.randint(10, 999)
    final_name = f"{name.replace('-', '_')}_{num}"
    return final_name