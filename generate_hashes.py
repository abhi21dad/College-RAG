
from werkzeug.security import generate_password_hash


users = {
    "student1": "std123",
    "prof_smith": "prof123",
    "admin": "adm123"
}

print("--- Generating Secure Password Hashes ---")
print("Copy the dictionary below and paste it into the USER_STORE in your auth.py file:\n")


output_string = "USER_STORE = {\n"

for username, password in users.items():
    hashed_password = generate_password_hash(password)
    
    
    output_string += f'    "{username}": {{\n'
    output_string += f'        "password_hash": "{hashed_password}",\n'
    
    if username == "student1":
        output_string += '        "roles": ["public", "student"]\n'
    elif username == "prof_smith":
        output_string += '        "roles": ["public", "student", "faculty"]\n'
    elif username == "admin":
        output_string += '        "roles": ["public", "student", "faculty", "admin"]\n'
    output_string += '    },\n'

output_string += "}"

print(output_string)





