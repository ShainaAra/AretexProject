import face_recognition
import cv2
import os


def test_single_face(image_path):
    """Test if a single image can detect a face"""
    print(f"\nTesting: {image_path}")

    if not os.path.exists(image_path):
        print(f" File not found: {image_path}")
        return False

    image = face_recognition.load_image_file(image_path)
    face_locations = face_recognition.face_locations(image)
    face_encodings = face_recognition.face_encodings(image, face_locations)

    if face_encodings:
        print(f" Face detected and encoded successfully")
        return True
    else:
        print(f" No face detected in {image_path}")
        return False


# Test all employee images
employees = ["Jamie Jodelle.jpeg", "Jenella Yvonne.jpeg", "Adrian Nash.jpeg", "Shaina Ara" ]
folder = "aretex_employees"

for emp_file in employees:
    test_single_face(os.path.join(folder, emp_file))