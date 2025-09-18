import re

def to_lowercase(text):
    """Converts text to lowercase."""
    return text.lower()

def remove_special_characters(text):
    """Removes unwanted special characters, keeping essentials."""
    pattern = r'[^a-z0-9\s\.,/:₹]'
    return re.sub(pattern, '', text)

def standardize_terms(text):
    """Standardizes common variations of key terms."""
    corrections = {
        r'm\.?r\.?p\.?': 'mrp',
        r'max retail price': 'mrp',
        r'net\s*wt\.?' : 'net wt',
        r'net\s*quantity' : 'net wt',
        r'pkd\.?' : 'mfg date',
        r'mfg\.?' : 'mfg date',
        r'mfd\.?' : 'mfg date',
        r'made\s+in': 'country of origin'
    }
    
    for pattern, replacement in corrections.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
    return text

def preprocess_text(text):
    """
    The main pre-processing pipeline that applies all cleaning steps.
    """
    # Step 1: Convert to lowercase
    text = to_lowercase(text)
    
    # Step 2: Standardize key terms
    text = standardize_terms(text)
    
    # Step 3: Remove any remaining non-essential special characters
    text = remove_special_characters(text)
    
    return text