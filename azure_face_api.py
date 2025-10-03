import requests
import os

# --- THAY THẾ BẰNG THÔNG TIN CỦA BẠN ---
AZURE_FACE_ENDPOINT = "YOUR_AZURE_FACE_ENDPOINT"  # Thay bằng Endpoint của bạn
AZURE_FACE_KEY = "YOUR_AZURE_FACE_KEY"            # Thay bằng Key của bạn
# -----------------------------------------

PERSON_GROUP_ID = "mycompany_employees"

# Headers cho các request API
headers = {
    'Ocp-Apim-Subscription-Key': AZURE_FACE_KEY,
    'Content-Type': 'application/octet-stream'
}
json_headers = {
    'Ocp-Apim-Subscription-Key': AZURE_FACE_KEY,
    'Content-Type': 'application/json'
}

def create_person_group_if_not_exists():
    """Kiểm tra và tạo PersonGroup nếu chưa tồn tại."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/persongroups/{PERSON_GROUP_ID}"
    response = requests.get(url, headers={'Ocp-Apim-Subscription-Key': AZURE_FACE_KEY})
    if response.status_code == 404:
        print(f"PersonGroup '{PERSON_GROUP_ID}' không tồn tại. Đang tạo mới...")
        body = {
            "name": "My Company Employees",
            "recognitionModel": "recognition_04"
        }
        create_response = requests.put(url, json=body, headers=json_headers)
        if create_response.status_code == 200:
            print(f"Tạo PersonGroup '{PERSON_GROUP_ID}' thành công.")
            return True
        else:
            print(f"Lỗi khi tạo PersonGroup: {create_response.json()}")
            return False
    elif response.status_code == 200:
        print(f"PersonGroup '{PERSON_GROUP_ID}' đã tồn tại.")
        return True
    else:
        print(f"Lỗi khi kiểm tra PersonGroup: {response.json()}")
        return False

def create_person(username):
    """Tạo một Person mới trong PersonGroup."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/persongroups/{PERSON_GROUP_ID}/persons"
    body = {"name": username}
    response = requests.post(url, json=body, headers=json_headers)
    if response.status_code == 200:
        person_id = response.json()['personId']
        print(f"Tạo person '{username}' thành công với ID: {person_id}")
        return person_id
    else:
        print(f"Lỗi khi tạo person: {response.json()}")
        return None

def add_face_to_person(person_id, image_path):
    """Thêm một khuôn mặt vào Person đã tạo."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/persongroups/{PERSON_GROUP_ID}/persons/{person_id}/persistedFaces"
    with open(image_path, 'rb') as image_data:
        response = requests.post(url, data=image_data, headers=headers)
    if response.status_code == 200:
        persisted_face_id = response.json()['persistedFaceId']
        print(f"Thêm khuôn mặt thành công với ID: {persisted_face_id}")
        return persisted_face_id
    else:
        print(f"Lỗi khi thêm khuôn mặt: {response.json()}")
        return None

def train_person_group():
    """Huấn luyện PersonGroup để nhận diện các khuôn mặt mới."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/persongroups/{PERSON_GROUP_ID}/train"
    response = requests.post(url, headers={'Ocp-Apim-Subscription-Key': AZURE_FACE_KEY})
    if response.status_code == 202:
        print("Yêu cầu huấn luyện PersonGroup đã được gửi. Quá trình này cần vài giây.")
        return True
    else:
        print(f"Lỗi khi huấn luyện PersonGroup: {response.json()}")
        return False

def detect_face(image_path):
    """Phát hiện khuôn mặt trong ảnh và trả về faceId."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/detect"
    params = {
        'returnFaceId': 'true',
        'recognitionModel': 'recognition_04',
        'detectionModel': 'detection_03'
    }
    with open(image_path, 'rb') as image_data:
        response = requests.post(url, params=params, data=image_data, headers=headers)

    if response.status_code == 200 and response.json():
        face_id = response.json()[0]['faceId']
        print(f"Phát hiện khuôn mặt với faceId: {face_id}")
        return face_id
    else:
        print(f"Không phát hiện được khuôn mặt hoặc có lỗi: {response.text}")
        return None

def identify_face(face_id, user_database):
    """Xác định khuôn mặt thuộc về ai trong PersonGroup."""
    url = f"{AZURE_FACE_ENDPOINT}/face/v1.0/identify"
    body = {
        "faceIds": [face_id],
        "personGroupId": PERSON_GROUP_ID,
        "maxNumOfCandidatesReturned": 1,
        "confidenceThreshold": 0.5
    }
    response = requests.post(url, json=body, headers=json_headers)
    if response.status_code == 200 and response.json()[0]['candidates']:
        person_id = response.json()[0]['candidates'][0]['personId']
        confidence = response.json()[0]['candidates'][0]['confidence']
        print(f"Nhận diện được personId: {person_id} với độ tin cậy: {confidence}")

        # Tìm username từ personId trong database giả lập
        for username, data in user_database.items():
            if data['person_id'] == person_id:
                return username, confidence
    else:
        print(f"Không thể nhận diện khuôn mặt hoặc lỗi: {response.json()}")
        return None, 0