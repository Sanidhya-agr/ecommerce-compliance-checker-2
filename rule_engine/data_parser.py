import re

def parse_declarations(text, rules_config):
    """
    Parses a block of text using dynamically loaded rules from the config.
    """
    if not rules_config:
        return {}

    declarations = {}
    
    for rule in rules_config['declarations']:
        key = rule['key']
        declarations[key] = None

        for pattern in rule['patterns']:
            match = re.search(pattern, text, re.IGNORECASE)
            
            if match:
                value = match.group(1).strip()
                declarations[key] = value
                break
    
    return declarations