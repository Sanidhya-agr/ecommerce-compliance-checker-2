import json

def load_rules(rules_path):
    """
    Loads parsing rules from a JSON file.
    """
    try:
        with open(rules_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: The rules file was not found at {rules_path}")
        return None