import os
import json
from datetime import datetime

def ensure_directory_exists(path):
    """Ensure a directory exists, create if it doesn't"""
    os.makedirs(path, exist_ok=True)
    return path

def save_json(data, filepath):
    """Save data as JSON to file"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_json(filepath):
    """Load JSON data from file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_timestamp():
    """Get current timestamp in a formatted string"""
    return datetime.now().strftime('%Y%m%d_%H%M%S')

def format_compliance_score(score):
    """Format compliance score with color coding"""
    if score >= 80:
        return f"🟢 {score}%"
    elif score >= 60:
        return f"🟡 {score}%"
    else:
        return f"🔴 {score}%"

def save_extracted_text(text, url, output_dir="data/extracted_text"):
    """Save extracted text to a file with timestamp"""
    ensure_directory_exists(output_dir)
    
    from urllib.parse import urlparse
    from datetime import datetime
    
    domain = urlparse(url).netloc.replace('.', '_')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"extracted_text_{domain}_{timestamp}.txt"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"URL: {url}\n")
        f.write(f"Extracted on: {datetime.now().isoformat()}\n")
        f.write("=" * 80 + "\n\n")
        f.write(text)
    
    return filepath