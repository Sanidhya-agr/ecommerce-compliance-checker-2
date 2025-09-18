# Configuration settings for the compliance checker

# E-commerce platform specific selectors
PLATFORM_SELECTORS = {
    'amazon': {
        'price': '#priceblock_ourprice, .a-price-whole',
        'title': '#productTitle',
        'images': '#imgTagWrapperId img, .a-dynamic-image'
    },
    'flipkart': {
        'price': '._30jeq3',
        'title': '.B_NuCI',
        'images': '.CXW8mj img, ._396cs4'
    }
}

# OCR settings
OCR_SETTINGS = {
    'languages': ['en'],
    'gpu': True,
    'batch_size': 10
}

# Compliance rules path
RULES_PATH = 'rule_engine/rules.json'

# Output directories
OUTPUT_DIRS = {
    'data': 'data',
    'images': 'data/images',
    'results': 'data/results',
    'reports': 'data/reports'
}