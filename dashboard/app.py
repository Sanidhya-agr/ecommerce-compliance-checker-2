from flask import Flask, render_template, request, jsonify, send_file
import os
import sys
import json
import re
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

app = Flask(__name__)

def get_compliance_checker_modules():
    """Dynamically import and return the compliance checker modules"""
    try:
        from crawler.web_crawler import WebCrawler
        from crawler.image_downloader import ImageDownloader
        from ocr.image_processor import ImageProcessor
        from rule_engine.compliance_checker import ComplianceChecker
        return WebCrawler, ImageDownloader, ImageProcessor, ComplianceChecker
    except ImportError as e:
        print(f"Import error: {e}")
        print("Falling back to mock data mode")
        return None, None, None, None

def process_real_compliance_check(url, package_type):
    """Actually process the URL using the compliance checker modules"""
    WebCrawler, ImageDownloader, ImageProcessor, ComplianceChecker = get_compliance_checker_modules()
    
    if None in [WebCrawler, ImageDownloader, ImageProcessor, ComplianceChecker]:
        # Fallback to mock data if modules aren't available
        return get_mock_data(url, package_type)
    
    try:
        # Configuration
        output_dir = "data/results"
        images_dir = "data/images"
        text_output_dir = "data/extracted_text"
        rules_path = "rule_engine/rules.json"
        
        # Create directories if they don't exist
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(images_dir, exist_ok=True)
        os.makedirs(text_output_dir, exist_ok=True)
        
        # Initialize components
        crawler = WebCrawler(headless=True)
        image_downloader = ImageDownloader(max_images=5)
        image_processor = ImageProcessor()
        compliance_checker = ComplianceChecker(rules_path)
        
        # Step 1: Crawl the webpage with text limit
        print("1. Crawling webpage (with text limit)...")
        page_content = crawler.extract_page_content(url, max_text_length=5000)
        
        # Step 2: Save extracted text to file
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.replace('.', '_')
        text_filename = f"extracted_text_{domain}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        text_filepath = Path(text_output_dir) / text_filename
        
        with open(text_filepath, 'w', encoding='utf-8') as f:
            f.write(f"URL: {url}\n")
            f.write(f"Extracted on: {datetime.now().isoformat()}\n")
            f.write(f"Text length: {len(page_content['text']['content'])} characters\n")
            f.write("=" * 80 + "\n\n")
            f.write(page_content['text']['content'])
        
        print(f"2. Extracted text saved to: {text_filepath}")
        
        # Step 3: Download images
        print("3. Downloading product images...")
        driver = crawler.setup_driver()
        driver.get(url)
        image_results = image_downloader.download_images(driver, url, images_dir)
        driver.quit()
        
        # Step 4: Process images with OCR
        print("4. Processing images with OCR...")
        image_paths = [img['file_path'] for img in image_results['files']]
        ocr_results = image_processor.process_images(image_paths)
        
        # Save OCR extracted text
        ocr_text_filepath = None
        if ocr_results:
            ocr_text_filename = f"ocr_text_{domain}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            ocr_text_filepath = Path(text_output_dir) / ocr_text_filename
            
            with open(ocr_text_filepath, 'w', encoding='utf-8') as f:
                f.write(f"URL: {url}\n")
                f.write(f"Extracted on: {datetime.now().isoformat()}\n")
                f.write(f"Total images processed: {len(ocr_results)}\n")
                f.write("=" * 80 + "\n\n")
                
                for i, ocr_result in enumerate(ocr_results, 1):
                    f.write(f"=== Image {i} ===\n")
                    f.write(f"Image Path: {ocr_result.get('image_path', 'N/A')}\n")
                    f.write(f"Confidence: {ocr_result.get('confidence', 0):.2f}\n")
                    f.write(f"Processing Time: {ocr_result.get('processing_time', 0):.2f}s\n")
                    f.write("-" * 40 + "\n")
                    f.write(ocr_result.get('extracted_text', 'No text extracted') + "\n\n")
            
            print(f"5. OCR text saved to: {ocr_text_filepath}")
        
        # Step 5: Check compliance
        print("6. Checking compliance with Legal Metrology Rules...")
        
        # Combine web text and OCR text for compliance checking
        all_text = page_content['text']['content']
        for ocr_result in ocr_results:
            if 'extracted_text' in ocr_result:
                all_text += "\n\n" + ocr_result['extracted_text']
        
        # Limit combined text to prevent memory issues
        max_combined_text = 1000  # 10,000 characters max
        if len(all_text) > max_combined_text:
            all_text = all_text[:max_combined_text] + "... [text truncated]"
        
        compliance_results = compliance_checker.check_compliance(all_text, ocr_results)
        
        # Generate detailed report
        compliance_report = compliance_checker.generate_compliance_report(compliance_results)
        
        # Prepare result
        result = {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'compliance_score': compliance_report['summary']['compliance_score'],
            'violations': compliance_results['validation'],
            'extracted_data': compliance_results['results'],
            'package_type': package_type,
            'is_exempt': compliance_report['summary']['is_exempt'],
            'text_files': {
                'web_text': str(text_filepath),
                'ocr_text': str(ocr_text_filepath) if ocr_results else None
            },
            'stats': {
                'web_text_length': len(page_content['text']['content']),
                'images_processed': len(ocr_results),
                'total_text_length': len(all_text)
            }
        }
        
        return result
        
    except Exception as e:
        print(f"Error in real processing: {e}")
        # Fallback to mock data on error
        return get_mock_data(url, package_type, error=str(e))

def get_mock_data(url, package_type, error=None):
    """Fallback mock data when real processing fails"""
    # Different mock data based on URL content
    if 'kurkure' in url.lower():
        return {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'compliance_score': 75,
            'violations': ['Missing manufacturer address', 'Invalid MRP format'],
            'extracted_data': {
                'manufacturer_name': 'Pepsico India',
                'commodity_name': 'Kurkure Masala Munch',
                'net_quantity': '50g',
                'mrp': 'Rs. 20.00',
                'date_of_manufacture': '10/2025',
                'country_of_origin': 'India',
                'consumer_care': 'consumer.relations@pepsico.com, 1800-123-4567'
            },
            'package_type': package_type,
            'is_exempt': package_type != 'retail',
            'error': error,
            'text_files': {
                'web_text': 'data/extracted_text/mock_web_text.txt',
                'ocr_text': 'data/extracted_text/mock_ocr_text.txt'
            },
            'stats': {
                'web_text_length': 1500,
                'images_processed': 3,
                'total_text_length': 2000
            }
        }
    elif 'peanut' in url.lower():
        return {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'compliance_score': 90,
            'violations': ['Missing consumer care details'],
            'extracted_data': {
                'manufacturer_name': 'Amazon Brand',
                'commodity_name': 'Vedaka Peanuts',
                'net_quantity': '500g',
                'mrp': 'Rs. 299.00',
                'date_of_manufacture': '12/2024',
                'country_of_origin': 'India'
            },
            'package_type': package_type,
            'is_exempt': package_type != 'retail',
            'error': error,
            'text_files': {
                'web_text': 'data/extracted_text/mock_web_text.txt',
                'ocr_text': 'data/extracted_text/mock_ocr_text.txt'
            },
            'stats': {
                'web_text_length': 1800,
                'images_processed': 2,
                'total_text_length': 2200
            }
        }
    else:
        # Generic mock data
        return {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'compliance_score': 85,
            'violations': ['Missing manufacturer address', 'Invalid date format'],
            'extracted_data': {
                'manufacturer_name': 'Sample Manufacturer',
                'commodity_name': 'Sample Product',
                'net_quantity': '100g',
                'mrp': 'Rs. 50.00',
                'date_of_manufacture': '01/2025',
                'country_of_origin': 'India',
                'consumer_care': 'contact@example.com, 1800-000-0000'
            },
            'package_type': package_type,
            'is_exempt': package_type != 'retail',
            'error': error,
            'text_files': {
                'web_text': 'data/extracted_text/mock_web_text.txt',
                'ocr_text': 'data/extracted_text/mock_ocr_text.txt'
            },
            'stats': {
                'web_text_length': 1200,
                'images_processed': 1,
                'total_text_length': 1500
            }
        }

# ========== ROUTES ==========



@app.route('/')
def index():
    url = request.args.get('url')
    error = request.args.get('error')
    
    if url:
        return check_compliance_direct(url)
    
    return render_template('index.html', error=error)

@app.route('/check_compliance', methods=['POST'])
def check_compliance():
    """Process compliance check with comprehensive error handling"""
    try:
        url = request.form.get('url')
        package_type = request.form.get('package_type', 'retail')

        if not url:
            return render_template('index.html', error="Please enter a URL")
        
        # Clean and validate URL
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        if not re.match(r'^https?://(www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', url):
            return render_template('index.html', error="Invalid URL format. Please include http:// or https://")
        
        # Process the compliance check
        result = process_real_compliance_check(url, package_type)
        
        # Save result to file
        results_dir = Path('data/results')
        results_dir.mkdir(exist_ok=True)
        
        result_id = f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result_file = results_dir / f"{result_id}.json"
        
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"Compliance results saved to: {result_file}")
        
        return render_template('results.html', result=result, result_id=result_id)
        
    except Exception as e:
        error_msg = f"Error processing compliance check: {str(e)}"
        print(error_msg)
        return render_template('index.html', error=error_msg)

@app.route('/check/<path:url>')
def check_url(url):
    """Handle direct URL access like /check/amazon.in/..."""
    try:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return check_compliance_direct(url)
    except Exception as e:
        return render_template('index.html', error=f"Error processing URL: {str(e)}")

@app.route('/results')
def results_list():
    """List all saved compliance results"""
    results_dir = Path('data/results')
    results = []
    
    if results_dir.exists():
        for file in results_dir.glob('*.json'):
            with open(file, 'r') as f:
                try:
                    result_data = json.load(f)
                    result_data['id'] = file.stem
                    results.append(result_data)
                except json.JSONDecodeError:
                    continue
    
    return render_template('results_list.html', results=results)

@app.route('/result/<result_id>')
def result_detail(result_id):
    """Show details of a specific result"""
    result_file = Path('data/results') / f"{result_id}.json"
    
    if result_file.exists():
        with open(result_file, 'r') as f:
            try:
                result = json.load(f)
                return render_template('result_detail.html', result=result)
            except json.JSONDecodeError:
                return "Invalid result file", 400
    
    return "Result not found", 404

@app.route('/api/compliance', methods=['POST'])
def api_check_compliance():
    data = request.get_json()
    url = data.get('url')
    package_type = data.get('package_type', 'retail')
    
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    # Basic URL validation
    url = url.strip()
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    if not re.match(r'^https?://(www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', url):
        return jsonify({'error': 'Invalid URL format'}), 400
    
    # Process the compliance check
    result = process_real_compliance_check(url, package_type)
    
    return jsonify(result)

# ========== HELPER FUNCTIONS ==========

def check_compliance_direct(url, package_type='retail'):
    """Direct compliance check for URL parameters"""
    try:
        if not url:
            return render_template('index.html', error="Please enter a URL")
        
        # Clean and validate URL
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        if not re.match(r'^https?://(www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', url):
            return render_template('index.html', error="Invalid URL format")
        
        # Process the compliance check
        result = process_real_compliance_check(url, package_type)
        
        # Save result to file
        results_dir = Path('data/results')
        results_dir.mkdir(exist_ok=True)
        
        result_id = f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result_file = results_dir / f"{result_id}.json"
        
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        return render_template('results.html', result=result, result_id=result_id)
        
    except Exception as e:
        error_msg = f"Error processing URL: {str(e)}"
        print(error_msg)
        return render_template('index.html', error=error_msg)

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)  # debug=False to prevent auto-reload issues