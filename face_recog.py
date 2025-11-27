# face_recog.py
import face_recognition
import cv2
import numpy as np
import os


def load_known_faces(images_dir="aretex_employees"):
    """
    Loads employee faces from the specified directory.
    Returns: (known_faces, known_names, employee_data_map)
    """
    known_faces = []
    known_names = []
    employee_data_map = {}  # Maps filename to employee data

    if not os.path.exists(images_dir):
        print(f"❌ ERROR: Face directory '{images_dir}' not found.")
        print(f"💡 Please create '{images_dir}' folder and add employee photos")
        return known_faces, known_names, employee_data_map

    print(f"📁 Loading faces from '{images_dir}'...")
    loaded_count = 0
    failed_count = 0

    for filename in sorted(os.listdir(images_dir)):
        if filename.lower().endswith(('.jpg', '.png', '.jpeg')):
            try:
                path = os.path.join(images_dir, filename)
                print(f" Processing: {filename}")
                image = face_recognition.load_image_file(path)

                # Get encoding (using the first face found in the image)
                encodings = face_recognition.face_encodings(image)

                if encodings:
                    known_faces.append(encodings[0])
                    name = os.path.splitext(filename)[0]
                    known_names.append(name)

                    # Store employee data mapping
                    employee_data_map[name] = {
                        'filename': filename,
                        'has_face_data': True
                    }

                    loaded_count += 1
                    print(f" ✅ Loaded: {name}")
                else:
                    print(f" ❌ Skipping {filename}: No face detected in image")
                    failed_count += 1

            except Exception as e:
                print(f" ❌ Error loading {filename}: {e}")
                failed_count += 1

    print(f"🎯 Successfully loaded {loaded_count} employee faces")
    if failed_count > 0:
        print(f"⚠️  Failed to load {failed_count} images")

    return known_faces, known_names, employee_data_map


def recognize_face_from_frame(frame, known_faces, known_names, tolerance=0.5):
    """
    Processes a single OpenCV frame for face recognition.
    Returns:
        result (dict): {
            'name': recognized name or "Unknown",
            'recognized': boolean,
            'alert_message': message for UI or None,
            'confidence': confidence score if recognized
        }
    """
    if frame is None:
        return {
            'name': None,
            'recognized': False,
            'alert_message': None,
            'confidence': 0
        }

    # Resize frame for faster processing
    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    # Detect faces
    face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

    for face_encoding in face_encodings:
        if not known_faces:
            return {
                'name': "No employees loaded",
                'recognized': False,
                'alert_message': "System not ready",
                'confidence': 0
            }

        matches = face_recognition.compare_faces(known_faces, face_encoding, tolerance=tolerance)
        face_distances = face_recognition.face_distance(known_faces, face_encoding)

        if len(face_distances) > 0:
            best_match_index = np.argmin(face_distances)
            confidence = 1 - face_distances[best_match_index]

            if matches[best_match_index]:
                name = known_names[best_match_index]
                print(f"👤 Recognized: {name} (confidence: {confidence:.2%})")
                return {
                    'name': name,
                    'recognized': True,
                    'alert_message': None,
                    'confidence': confidence
                }
            else:
                # Face detected but not recognized as employee
                alert_msg = "Face Not Recognized. Please see HR."
                print(f"🚨 ALERT: {alert_msg}")
                return {
                    'name': "Unknown",
                    'recognized': False,
                    'alert_message': alert_msg,
                    'confidence': confidence
                }

    # No faces detected in the frame
    return {
        'name': "Unknown",
        'recognized': False,
        'alert_message': None,
        'confidence': 0
    }


# Enhanced compatibility function
def recognize_face(frame, known_face_encodings, known_face_names):
    """
    Enhanced version that returns recognition result with alert information
    """
    rgb_frame = frame[:, :, ::-1]
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    name = "Unknown"
    recognized = False
    alert_message = None
    confidence = 0

    for face_encoding in face_encodings:
        if known_face_encodings:
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
            if len(face_distances) > 0:
                best_match_index = np.argmin(face_distances)
                confidence = 1 - face_distances[best_match_index]
                if matches[best_match_index] and face_distances[best_match_index] < 0.6:
                    name = known_face_names[best_match_index]
                    recognized = True
                    break
                else:
                    # Face detected but not recognized
                    alert_message = "Face Not Recognized. Please see HR."
                    print(f"🚨 ALERT: {alert_message}")

    return {
        'name': name,
        'recognized': recognized,
        'alert_message': alert_message,
        'confidence': confidence
    }