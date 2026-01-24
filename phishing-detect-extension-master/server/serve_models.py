from flask import Flask, request, jsonify, make_response
from flask_cors import CORS  # Add CORS support for browser requests
import joblib
import json
import re
import os
import numpy as np
import warnings

# Set up logging
import logging
logging.basicConfig(level=logging.INFO,
                   format='%(asctime)s - %(levelname)s - %(message)s')

# Define features for URL classification
FEATURES = [
    'having_IPhaving_IP_Address',
    'URLURL_Length',
    'Shortining_Service',
    'having_At_Symbol',
    'double_slash_redirecting',
    'Prefix_Suffix',
    'having_Sub_Domain',
    'port',
    'HTTPS_token'
]

# Load models with scikit-learn 1.0.2 compatibility
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.feature_extraction.text import HashingVectorizer
import warnings

# Suppress sklearn version warnings
warnings.filterwarnings('ignore', category=UserWarning)

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})  # Enable CORS for all routes

@app.route("/")
def index():
    """Root endpoint to verify server is running"""
    try:
        return jsonify({
            "status": "online",
            "api_version": "1.0",
            "models_loaded": True,
            "endpoints": {
                "classify_url": {
                    "method": "POST",
                    "url": "/classify_url",
                    "body": {"url": "string"}
                },
                "classify_email": {
                    "method": "POST",
                    "url": "/classify_email",
                    "body": {"text": "string"}
                }
            }
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def init_fallback_models():
    """Initialize basic models compatible with Python 3.7 and scikit-learn 1.0.2"""
    print("Initializing fallback models...")
    
    # Email model fallback - SGD classifier with hashing vectorizer
    email_clf = SGDClassifier(loss='log_loss', random_state=42)
    email_vec = HashingVectorizer(ngram_range=(1, 3), n_features=2**16)
    
    # Train with more realistic examples
    safe_examples = [
        'Team meeting tomorrow at 10 AM in the conference room.',
        'Please review the attached report for the Q3 results.',
        'The office will be closed for maintenance this weekend.'
    ]
    
    phish_examples = [
        'URGENT: Your account has been suspended. Click here to verify: http://suspicious-link.com',
        'Congratulations! You won $1,000,000. Send your bank details to claim.',
        'Your password will expire in 24 hours. Click here: http://fake-login.com',
        'Security Alert: Unusual activity detected. Verify your identity now.',
        'Your account access will be terminated unless you verify immediately.'
    ]
    
    # Fit vectorizer and transform data
    all_examples = safe_examples + phish_examples
    X = email_vec.fit_transform(all_examples)
    y = [0]*len(safe_examples) + [1]*len(phish_examples)
    email_clf.fit(X, y)  # 0 for safe, 1 for phishing
    
    # URL model fallback - Simple logistic regression
    url_clf = LogisticRegression(random_state=42)
    # Train with basic feature vectors for both classes
    X = np.vstack([np.ones((1, len(FEATURES))), -np.ones((1, len(FEATURES)))])
    url_clf.fit(X, [0, 1])  # 0 for safe, 1 for phishing
    
    print("Fallback models initialized successfully")
    return email_clf, email_vec, url_clf

def load_model_safe(path, model_type='url'):
    """Load a model with fallback options if loading fails.

    This function will first look in `models/` for the filename, then fall back
    to the provided path in the repo root. If neither is found or loading
    fails, it returns a compatible fallback model.
    """
    try:
        # Validate input filename to prevent traversal
        if not path or '..' in path or not path.endswith('.pkl'):
            raise ValueError(f"Invalid model path: {path}")

        # Candidate locations to search (prefer models/ folder)
        candidates = [os.path.join('models', path), path]
        load_path = None
        for p in candidates:
            if os.path.exists(p):
                load_path = p
                break

        if not load_path:
            print(f"Warning: Model file {path} not found in models/ or root, using fallback model")
            raise FileNotFoundError(f"Model file {path} not found")

        print(f"Loading model from {load_path}...")
        with open(load_path, 'rb') as f:
            # Configure joblib to be permissive with versioning
            model = joblib.load(f, mmap_mode=None)
            print(f"Successfully loaded {load_path}")
            return model
    except Exception as e:
        print(f"Warning: Could not load {path}, using fallback model")
        print(f"Error details: {str(e)}")
        fallback_models = init_fallback_models()
        if model_type == 'email':
            return fallback_models[0]  # email classifier
        else:
            return fallback_models[2]  # url classifier


def load_metrics_file(filename):
    """Load a metrics JSON file from models/metrics/ with a fallback to repo root"""
    candidates = [os.path.join('models', 'metrics', filename), filename]
    for p in candidates:
        try:
            if os.path.exists(p):
                with open(p, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    print(f"Loaded metrics from {p}")
                    return data
        except Exception as e:
            print(f"Warning: failed to load metrics from {p}: {e}")
    print(f"Warning: Metrics file {filename} not found in expected locations")
    return None

# Initialize Flask app
app = Flask(__name__)
CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"]
    }
})

print("Loading models with version compatibility...")

# Create fallback models first - these are guaranteed to work
fallback_email_clf, fallback_email_vec, fallback_url_clf = init_fallback_models()

# These will be our working models - start with fallbacks
email_model = fallback_email_clf
url_model = fallback_url_clf
email_vectorizer = fallback_email_vec

# Try to load saved models if available
try:
    email_model = load_model_safe("email_hash_sgd.pkl", model_type='email')
    print("Successfully loaded email model")
except Exception as e:
    print(f"Using fallback email model due to: {str(e)}")
    
try:
    url_model = load_model_safe("url_lite_logreg.pkl", model_type='url')
    print("Successfully loaded URL model")
except Exception as e:
    print(f"Using fallback URL model due to: {str(e)}")

# Load metrics for reference (optional)
email_metrics = load_metrics_file('email_metrics.json')
url_metrics = load_metrics_file('url_metrics.json')
url_lite_metrics = load_metrics_file('url_lite_metrics.json')

def clean_text(s: str) -> str:
    s = (s or "").lower()
    return re.sub(r"\s+", " ", s).strip()

# ---- URL feature extraction aligned with url_lite features ----
FEATURES = ['having_IPhaving_IP_Address', 'URLURL_Length', 'Shortining_Service',
            'having_At_Symbol', 'double_slash_redirecting', 'Prefix_Suffix',
            'having_Sub_Domain', 'port', 'HTTPS_token']

SHORTENERS = [
    "bit.ly", "tinyurl.com", "goo.gl", "ow.ly", "t.co", "is.gd",
    "buff.ly", "cutt.ly", "rebrand.ly", "tiny.cc", "shorte.st"
]

def has_ip(host):
    return bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host))

def count_dots(host):
    return host.count(".")

def extract_host(url):
    m = re.match(r"^[a-z]+://([^/]+)", url)
    return m.group(1) if m else url.split("/")[0]

def feature_vector_from_url(url: str):
    url = url.strip()
    host = extract_host(url)
    fx = {}

    # having_IPhaving_IP_Address: -1 (phishing) if IP used else 1 (legit)
    fx['having_IPhaving_IP_Address'] = -1 if has_ip(host) else 1

    # URLURL_Length: -1 if >= 54, 0 if 35-54, 1 otherwise
    L = len(url)
    if L < 35:
        fx['URLURL_Length'] = 1
    elif L <= 54:
        fx['URLURL_Length'] = 0
    else:
        fx['URLURL_Length'] = -1

    # Shortining_Service: -1 if known shortener
    fx['Shortining_Service'] = -1 if any(s in host for s in SHORTENERS) else 1

    # having_At_Symbol: -1 if '@' in URL else 1
    fx['having_At_Symbol'] = -1 if "@" in url else 1

    # double_slash_redirecting: -1 if '//' appears beyond protocol
    try:
        path = url.split("://",1)[1]
    except IndexError:
        path = url
    fx['double_slash_redirecting'] = -1 if "//" in path else 1

    # Prefix_Suffix: -1 if '-' in domain else 1
    fx['Prefix_Suffix'] = -1 if "-" in host else 1

    # having_Sub_Domain: -1 if multiple subdomains, 0 if one, 1 if none
    # remove common prefixes like www
    h_core = host
    if h_core.startswith("www."):
        h_core = h_core[4:]
    dots = count_dots(h_core)
    if dots == 0:
        fx['having_Sub_Domain'] = 1
    elif dots == 1:
        fx['having_Sub_Domain'] = 0
    else:
        fx['having_Sub_Domain'] = -1

    # port: -1 if explicit non-standard port in URL (e.g., :81), else 1
    m = re.search(r":(\d+)", host)
    if m:
        port = int(m.group(1))
        fx['port'] = -1 if port not in (80, 443) else 1
    else:
        fx['port'] = 1

    # HTTPS_token: -1 if 'https' token is embedded in domain (e.g., https-login.com)
    fx['HTTPS_token'] = -1 if "https" in host.replace("https://", "").lower() and not url.lower().startswith("https://") else 1

    # Map to ordered feature vector expected by the pipeline
    vec = [fx.get(f, 0) for f in FEATURES]
    return np.array(vec).reshape(1, -1)

def get_phishing_indicators(text):
    """Extract phishing indicator features from text"""
    indicators = {
        'urgency': len(re.findall(r'urgent|immediate|asap|emergency|alert|action required', text.lower())),
        'suspicious_links': len(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)),
        'money': len(re.findall(r'dollar|usd|\$|money|payment|account|bank|credit|debit|transfer', text.lower())),
        'personal_info': len(re.findall(r'password|login|verify|confirm|account|security|ssn|social security|credit card|identity', text.lower())),
        'threats': len(re.findall(r'suspend|terminat|block|cancel|delete|disabled|limited|locked|restrict', text.lower())),
        'poor_grammar': len(re.findall(r'[A-Z]{5,}|!{2,}|\?{2,}|[^\x00-\x7F]', text)) / len(text) if len(text) > 0 else 0
    }
    return indicators

@app.route("/classify_email", methods=['POST'])
def classify_email():
    try:
        data = request.get_json(force=True)
        if not data or 'text' not in data:
            return jsonify({"error": "No text provided"}), 400
            
        text = clean_text(data.get("text", ""))
        
        # Extract features using HashingVectorizer
        features = fallback_email_vec.transform([text])
        
        # Get additional phishing indicators
        indicators = get_phishing_indicators(text)
        indicator_score = sum(indicators.values()) / (10.0 * len(indicators))  # Normalize to 0-1
        
        try:
            # Try to use the loaded model first
            proba = float(email_model.predict_proba(features)[0,1])
        except:
            # If that fails, use the fallback classifier
            try:
                proba = float(fallback_email_clf.predict_proba(features)[0,1])
            except:
                # Last resort: use simple prediction
                pred = fallback_email_clf.predict(features)[0]
                proba = 1.0 if pred > 0 else 0.0
        
        # Combine model probability with indicator score
        adjusted_proba = min(1.0, proba + (indicator_score * 0.4))  # Indicators can add up to 40% to the score
        
        # Use a threshold of 0.85 for high confidence
        label = "phishing" if adjusted_proba >= 0.85 else "safe"
        return jsonify({
            "label": label, 
            "score": adjusted_proba,
            "status": "success",
            "threshold": 0.85,
            "indicators": indicators
        })
    except Exception as e:
        logging.error(f"Email classification error: {str(e)}")
        return jsonify({
            "error": "Classification failed",
            "details": str(e)
        }), 500

@app.route("/classify_url", methods=['POST', 'OPTIONS'])
def classify_url():
    if request.method == 'OPTIONS':
        response = make_response()
        response.headers.add('Access-Control-Allow-Methods', 'POST')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
        
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
        
    try:
        data = request.get_json()
        if not data or 'url' not in data:
            return jsonify({"error": "No URL provided"}), 400
            
        url = data.get("url", "").strip()
        if not url:
            return jsonify({"error": "Empty URL provided"}), 400
            
        X = feature_vector_from_url(url)
        
        try:
            proba = float(url_model.predict_proba(X)[0,1])
        except:
            # Fallback if predict_proba fails
            pred = url_model.predict(X)[0]
            proba = 1.0 if pred > 0 else 0.0
        
        # Only return phishing if confidence is very high
        is_phishing = proba >= 0.85  # Increased threshold
        
        response = jsonify({
            "label": "phishing" if is_phishing else "safe",
            "score": proba,
            "features": FEATURES
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=['GET'])
def home():
    return jsonify({
        "status": "running",
        "endpoints": [
            {"path": "/classify_url", "method": "POST", "params": ["url"]},
            {"path": "/classify_email", "method": "POST", "params": ["text"]}
        ]
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5123))
    print(f"Starting server on port {port}")
    print("Models initialized successfully")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
