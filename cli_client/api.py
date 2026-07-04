import requests

SERVER_IP="13.216.17.159"
BASE_URL = f"http:://13.216.17.159:8000"

def execute_login(username, password):
    res = requests.post(
        f"{BASE_URL}/login", 
        data={"username": username, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    return res

def execute_register(username, password):
    return requests.post(
        f"{BASE_URL}/register", 
        data={"username": username, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )


def initiate_transfer(token, target_user, filename, filesize, message):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/x-www-form-urlencoded" # 🌟 Tell backend to expect Forms
    }
    
    # 🌟 Match your backend parameter variable names exactly!
    # Backend expects: username, filename, filesize, Note
    form_data = {
        "username": target_user,
        "filename": filename,
        "filesize": float(filesize), # Cast to float to match backend Annotated[float, Form()]
        "Note": message
    }
    
    return requests.post(
        f"{BASE_URL}/make-transfer", 
        data=form_data, 
        headers=headers
    )

def stream_to_s3(upload_url, file_path):
    with open(file_path, "rb") as f:
        return requests.put(upload_url, data=f, headers={"Content-Type": "application/octet-stream"})
    
def stream_download_from_cloud(download_url):
    """Sends a direct streaming request to download the raw cloud file payload"""
    return requests.get(download_url, stream=True)

def get_inbox(token):
    headers = {"Authorization": f"Bearer {token}"}
    return requests.get(f"{BASE_URL}/transfers-inbox", headers=headers)

def get_outbox(token):
    headers = {"Authorization": f"Bearer {token}"}
    return requests.get(f"{BASE_URL}/transfers-outbox", headers=headers)


def complete_transfer(token, transfer_id):
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    return requests.patch(
        f"{BASE_URL}/transfercomplete", 
        json=str(transfer_id), 
        headers=headers
    )