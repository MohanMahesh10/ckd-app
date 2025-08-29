from flask import Flask, render_template, request, flash, redirect, jsonify
import pickle
import numpy as np
from PIL import Image
from tensorflow.keras.models import load_model
import os
import base64
import json
import secrets
from werkzeug.utils import secure_filename
from datetime import datetime
import threading

# Crypto imports for password-based encryption of diagnosis
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet



app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
try:
    from flask_cors import CORS
    CORS(app)
except Exception:
    pass

# Global cache for image model
image_model = None
records = []  # in-memory list of encrypted tokens
records_lock = threading.Lock()
RECORDS_PATH = os.path.join('models', 'records.json')

def load_records():
    global records
    try:
        if os.path.exists(RECORDS_PATH):
            with open(RECORDS_PATH, 'r', encoding='utf-8') as f:
                records = json.load(f)
    except Exception:
        records = []

def save_records():
    try:
        os.makedirs(os.path.dirname(RECORDS_PATH), exist_ok=True)
        with open(RECORDS_PATH, 'w', encoding='utf-8') as f:
            json.dump(records, f)
    except Exception:
        pass


def _safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def demo_image_score(arr: np.ndarray, age: str = None, pain_days: str = None) -> float:
    """Compute a lightweight heuristic score in [0,1] using image intensity/contrast
    and optional metadata. This is a built‑in demo model to keep the app working
    without a heavy ML model.
    """
    # arr shape: (1, 224, 224, 3) in [0,1]
    img = arr[0]
    gray = np.mean(img, axis=2)  # (224,224)
    mean_intensity = float(np.clip(np.mean(gray), 0.0, 1.0))
    contrast = float(np.clip(np.std(gray) * 4.0, 0.0, 1.0))  # scale std into ~[0,1]
    age_n = np.clip(_safe_float(age) / 80.0, 0.0, 1.0)
    pain_n = np.clip(_safe_float(pain_days) / 30.0, 0.0, 1.0)
    meta = max(age_n, pain_n)
    # darker images + higher contrast + symptoms => higher risk
    score = (0.55 * (1.0 - mean_intensity)) + (0.30 * contrast) + (0.15 * meta)
    return float(np.clip(score, 0.0, 1.0))


def as_bool(v):
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    s = str(v).strip().lower()
    return s in ['1','true','yes','y']


def rule_based_decision(age: str, pain_days: str, swelling, drowsiness, chest_pain, fatigue):
    """Return (decision, explanation)
    decision: 1 => Disease, 0 => No disease, None => Inconclusive
    """
    reasons = []
    age_f = _safe_float(age)
    pain_f = _safe_float(pain_days)
    sw = as_bool(swelling)
    dr = as_bool(drowsiness)
    cp = as_bool(chest_pain)
    ft = as_bool(fatigue)
    yes_count = sum([1 if sw else 0, 1 if dr else 0, 1 if cp else 0, 1 if ft else 0])

    if cp and sw:
        reasons.append('chest pain + swelling')
        return 1, ', '.join(reasons)
    if yes_count >= 3:
        reasons.append('>=3 symptoms positive')
        return 1, ', '.join(reasons)
    if yes_count >= 2 and (age_f >= 50 or pain_f >= 7):
        reasons.append('>=2 symptoms with high risk age/pain days')
        return 1, ', '.join(reasons)
    if yes_count == 0 and age_f < 40 and pain_f < 3:
        reasons.append('no symptoms and low age/pain days')
        return 0, ', '.join(reasons)
    return None, ''


def derive_key_from_password(password: str, salt: bytes) -> bytes:
    """Derive a Fernet-compatible key from the provided password and salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=390000,
        backend=default_backend()
    )
    key = kdf.derive(password.encode('utf-8'))
    return base64.urlsafe_b64encode(key)


def encrypt_diagnosis_text(diagnosis_text: str, password: str) -> str:
    """Encrypt diagnosis text using password-derived key; returns a compact token."""
    salt = secrets.token_bytes(16)
    key = derive_key_from_password(password, salt)
    f = Fernet(key)
    token = f.encrypt(diagnosis_text.encode('utf-8'))
    payload = {
        'salt': base64.urlsafe_b64encode(salt).decode('utf-8'),
        'token': token.decode('utf-8')
    }
    return base64.urlsafe_b64encode(json.dumps(payload).encode('utf-8')).decode('utf-8')


def decrypt_diagnosis_text(compact_token: str, password: str) -> str:
    """Decrypt diagnosis text from the compact token using the provided password."""
    try:
        decoded = base64.urlsafe_b64decode(compact_token.encode('utf-8'))
        payload = json.loads(decoded.decode('utf-8'))
        salt = base64.urlsafe_b64decode(payload['salt'])
        token = payload['token'].encode('utf-8')
        key = derive_key_from_password(password, salt)
        f = Fernet(key)
        plaintext = f.decrypt(token)
        return plaintext.decode('utf-8')
    except Exception:
        return None


def load_image_model():
    global image_model
    if image_model is not None:
        return image_model

    # Allow overriding via env var
    env_path = os.environ.get('IMAGE_MODEL_PATH')
    candidates = []
    if env_path:
        candidates.append(env_path)
    candidates.extend([
        os.path.join('models', 'kidney_image_model.h5'),
        os.path.join('models', 'kidney_image_model.keras'),
        os.path.join('models', 'kidney_image_model'),  # SavedModel directory
    ])

    for path in candidates:
        try:
            if os.path.isdir(path) and os.path.exists(os.path.join(path, 'saved_model.pb')):
                image_model = load_model(path)
                break
            if os.path.isfile(path):
                image_model = load_model(path)
                break
        except Exception:
            continue

    return image_model

def predict(values, dic):
    model = pickle.load(open('models/kidney.pkl','rb'))
    values = np.asarray(values)
    return model.predict(values.reshape(1, -1))[0]

@app.route("/")
def home():
    return render_template('home.html')

@app.route("/kidney", methods=['GET', 'POST'])
def kidneyPage():
    return render_template('kidney.html')

@app.route("/predict", methods = ['POST', 'GET'])
def predictPage():
    try:
        if request.method == 'POST':
            to_predict_dict = request.form.to_dict()
            to_predict_list = list(map(float, list(to_predict_dict.values())))
            pred = predict(to_predict_list, to_predict_dict)
            print(pred)
    except:
        message = "Please enter valid Data"
        return render_template("home.html", message = message)

    return render_template('predict.html', pred = pred)


# JSON API endpoints (for Svelte frontend)
@app.route('/api/predict_tabular', methods=['POST'])
def api_predict_tabular():
    try:
        data = request.get_json(force=True)
        # Expect values to be a list of floats in order
        values = data.get('values', [])
        values = list(map(float, values))
        pred = predict(values, {})
        return jsonify({ 'ok': True, 'prediction': int(pred) })
    except Exception as e:
        return jsonify({ 'ok': False, 'error': 'Invalid input' }), 400


@app.route('/api/predict_image', methods=['POST'])
def api_predict_image():
    try:
        # Accept multipart form or base64 JSON
        if 'image' in request.files:
            file = request.files['image']
            img = Image.open(file.stream).convert('RGB')
            age = request.form.get('age')
            pain_days = request.form.get('painDays')
            swelling = request.form.get('swelling')
            drowsiness = request.form.get('drowsiness')
            chest_pain = request.form.get('chestPain')
            fatigue = request.form.get('fatigue')
        else:
            body = request.get_json(force=True)
            b64 = body.get('image_base64')
            age = body.get('age')
            pain_days = body.get('painDays')
            swelling = body.get('swelling')
            drowsiness = body.get('drowsiness')
            chest_pain = body.get('chestPain')
            fatigue = body.get('fatigue')
            if not b64:
                return jsonify({ 'ok': False, 'error': 'image or image_base64 required' }), 400
            import io, base64 as _b
            img = Image.open(io.BytesIO(_b.b64decode(b64))).convert('RGB')

        img = img.resize((224, 224))
        arr = np.array(img, dtype=np.float32) / 255.0
        arr = np.expand_dims(arr, axis=0)
        model = load_image_model()
        if model is None:
            score = demo_image_score(arr, age, pain_days)
        else:
            y = model.predict(arr)
            score = float(y[0][0]) if hasattr(y, '__len__') else float(y)

        # Rule-based decision
        rule_label, rule_reason = rule_based_decision(age, pain_days, swelling, drowsiness, chest_pain, fatigue)
        if rule_label is not None:
            label = rule_label
        else:
            label = 1 if score >= 0.5 else 0

        return jsonify({
            'ok': True,
            'prediction': label,
            'score': score,
            'age': age,
            'painDays': pain_days,
            'ruleReason': rule_reason,
            'symptoms': {
                'swelling': as_bool(swelling),
                'drowsiness': as_bool(drowsiness),
                'chestPain': as_bool(chest_pain),
                'fatigue': as_bool(fatigue),
            },
            'demo': model is None
        })
    except Exception:
        return jsonify({ 'ok': False, 'error': 'failed to process image' }), 400


@app.route('/api/encrypt', methods=['POST'])
def api_encrypt():
    body = request.get_json(force=True)
    diagnosis = body.get('diagnosis')
    password = body.get('password')
    age = body.get('age')
    pain_days = body.get('painDays')
    if not diagnosis or not password:
        return jsonify({ 'ok': False, 'error': 'diagnosis and password required' }), 400
    token = encrypt_diagnosis_text(diagnosis, password)
    with records_lock:
        records.append({
            'token': token,
            'createdAt': datetime.utcnow().isoformat() + 'Z',
            'age': age,
            'painDays': pain_days
        })
        save_records()
    return jsonify({ 'ok': True, 'token': token })


@app.route('/api/decrypt', methods=['POST'])
def api_decrypt():
    body = request.get_json(force=True)
    token = body.get('token')
    password = body.get('password')
    if not token or not password:
        return jsonify({ 'ok': False, 'error': 'token and password required' }), 400
    plaintext = decrypt_diagnosis_text(token, password)
    if plaintext is None:
        return jsonify({ 'ok': False, 'error': 'invalid password or token' }), 400
    return jsonify({ 'ok': True, 'diagnosis': plaintext })


@app.route('/api/records', methods=['GET'])
def api_records():
    with records_lock:
        items = records[-100:][::-1]
    return jsonify({ 'ok': True, 'records': items })


@app.route("/kidney-image", methods=['GET'])
def kidney_image():
    return render_template('kidney_image.html')


@app.route("/predict_image", methods=['POST'])
def predict_image():
    file = request.files.get('image')
    if file is None or file.filename == '':
        message = "Please upload an image file (PNG/JPG)."
        return render_template('kidney_image.html', message=message)

    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ['.png', '.jpg', '.jpeg']:
        message = "Unsupported file type. Please upload PNG or JPG image."
        return render_template('kidney_image.html', message=message)

    try:
        img = Image.open(file.stream).convert('RGB')
        img = img.resize((224, 224))
        arr = np.array(img, dtype=np.float32) / 255.0
        arr = np.expand_dims(arr, axis=0)

        model = load_image_model()
        if model is None:
            score = demo_image_score(arr)
            label = 1 if score >= 0.5 else 0
            prediction_text = "Kidney Disease Detected" if label == 1 else "No Kidney Disease"
        else:
            y = model.predict(arr)
            score = float(y[0][0]) if hasattr(y, '__len__') else float(y)
            label = 1 if score >= 0.5 else 0
            prediction_text = "Kidney Disease Detected" if label == 1 else "No Kidney Disease"

        return render_template('kidney_image.html', prediction=prediction_text)
    except Exception as e:
        message = "Failed to process image. Please try another image."
        return render_template('kidney_image.html', message=message)


@app.route("/encrypt_diagnosis", methods=['POST'])
def encrypt_diagnosis_route():
    diagnosis_text = request.form.get('diagnosis')
    password = request.form.get('password')
    if not diagnosis_text or not password:
        message = "Diagnosis and password are required to encrypt."
        return render_template('kidney_image.html', message=message, prediction=diagnosis_text)

    token = encrypt_diagnosis_text(diagnosis_text, password)
    return render_template('kidney_image.html', prediction=diagnosis_text, encrypted_token=token)


@app.route("/decrypt_diagnosis", methods=['POST'])
def decrypt_diagnosis_route():
    token = request.form.get('token')
    password = request.form.get('password')
    if not token or not password:
        message = "Encrypted text and password are required to decrypt."
        return render_template('kidney_image.html', message=message)

    plaintext = decrypt_diagnosis_text(token, password)
    if plaintext is None:
        message = "Invalid password or corrupted data."
        return render_template('kidney_image.html', message=message)

    return render_template('kidney_image.html', decrypted=plaintext)

# Health endpoint for readiness/liveness checks
@app.route('/api/health', methods=['GET'])
def api_health():
    return jsonify({'ok': True, 'service': 'ckd-backend'})

if __name__ == '__main__':
	load_records()
	app.run(debug = True)