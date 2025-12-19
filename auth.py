

from werkzeug.security import check_password_hash




USER_STORE = {
    "student1": {
        "password_hash": "scrypt:32768:8:1$fTK4ZeqA73RptA8R$d7f84213c5f655017250bdf393a7d3a8fa48f18a2e9561216b2ac55555fc5f4e09333d1acd91bf954773206417af345d68598d4b457bbd9ff0169e4b2ea00a5f",
        "roles": ["public", "student"]
    },
    "prof_smith": {
        "password_hash": "scrypt:32768:8:1$SYJEAXcyeuvxvOu7$aad5c318d916c0648498ef34883d6b7ff1eac13492ab56c212228c8a5dae7e3f60928438bc69f2061793e419a1fdf607cecaced3eab2376fe3a5148f3492b5d8",
        "roles": ["public", "student", "faculty"]
    },
    "admin": {
        "password_hash": "scrypt:32768:8:1$0PWGG5R2syuePVij$84cd5f9a3ac9be24dc82f59cdf676eedfd38922f3149c3d1bd3e37a29aeea99633ce513a8856224aa70afc34b9462192cf34a132c68d562f9b6ab9c04d025ac4",
        "roles": ["public", "student", "faculty", "admin"]
    },
}

def check_login(username, password):
    """
    Verifies a user's credentials against the USER_STORE.
    Returns the user's data dictionary if successful, otherwise None.
    """
    user_data = USER_STORE.get(username)
    if user_data and check_password_hash(user_data["password_hash"], password):
        # Return a copy of the user data without the hash for security
        return {"username": username, "roles": user_data["roles"]}
    return None




