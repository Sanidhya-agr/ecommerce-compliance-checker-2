#!/usr/bin/env python3
"""
Main command-line interface for Automated Compliance Checker
"""
import argparse
import sys
import os
import json
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

def run_compliance_check(url=None):
    """Run compliance check on a URL"""
    try:
        from crawler.web_crawler import WebCrawler
        from crawler.image_downloader import ImageDownloader
        from ocr.image_processor import ImageProcessor
        from rule_engine.compliance_checker import ComplianceChecker
        
        # Configuration
        if not url:
            url = "https://www.amazon.in/Amazon-Brand-Vedaka-Peanuts-Pink/dp/B07KXGFGSS"
        
        output_dir = "data/results"
        images_dir = "data/images"
        rules_path = "rule_engine/rules.json"
        
        # Create directories if they don't exist
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(images_dir, exist_ok=True)
        
        # Initialize components
        crawler = WebCrawler(headless=True)
        image_downloader = ImageDownloader(max_images=5)
        image_processor = ImageProcessor()
        compliance_checker = ComplianceChecker(rules_path)
        
        print("=== E-COMMERCE COMPLIANCE CHECKER ===")
        print("Checking compliance with Legal Metrology (Packaged Commodities) Rules, 2011")
        print(f"URL: {url}")
        print("-" * 60)
        
        # Step 1: Crawl the webpage
        print("1. Crawling webpage...")
        page_content = crawler.extract_page_content(url)
        
        # Step 2: Download images
        print("2. Downloading product images...")
        driver = crawler.setup_driver()
        driver.get(url)
        image_results = image_downloader.download_images(driver, url, images_dir)
        driver.quit()
        
        # Step 3: Process images with OCR
        print("3. Processing images with OCR...")
        image_paths = [img['file_path'] for img in image_results['files']]
        ocr_results = image_processor.process_images(image_paths)
        
        # Step 4: Check compliance
        print("4. Checking compliance with Legal Metrology Rules...")
        compliance_results = compliance_checker.check_compliance(
            page_content['text']['content'], 
            ocr_results
        )
        
        # Generate detailed report
        compliance_report = compliance_checker.generate_compliance_report(compliance_results)
        
        # Step 5: Save results
        result = {
            'url': url,
            'timestamp': datetime.now().isoformat(),
            'page_content': page_content,
            'image_results': image_results,
            'ocr_results': ocr_results,
            'compliance_results': compliance_results,
            'compliance_report': compliance_report
        }
        
        # Create filename-safe URL for saving
        from urllib.parse import urlparse
        domain = urlparse(url).netloc.replace('.', '_')
        result_file = os.path.join(output_dir, f"compliance_{domain}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"\n5. Results saved to: {result_file}")
        
        # Print comprehensive summary
        print("\n" + "="*80)
        print("COMPLIANCE CHECK SUMMARY")
        print("="*80)
        
        print(f"URL: {url}")
        print(f"Compliance Score: {compliance_report['summary']['compliance_score']}%")
        print(f"Status: {'COMPLIANT' if compliance_report['summary']['is_compliant'] else 'NON-COMPLIANT'}")
        
        if compliance_report['summary']['is_exempt']:
            print("Package Type: EXEMPT (Industrial/Institutional/Bulk)")
        else:
            print("Package Type: RETAIL")
        
        print(f"\nViolations Found: {compliance_report['summary']['total_violations']}")
        
        if compliance_results['validation']:
            print("\nVIOLATIONS:")
            for i, violation in enumerate(compliance_results['validation'], 1):
                print(f"  {i}. {violation}")
        
        print("\nEXTRACTED DATA:")
        for key, value in compliance_results['results'].items():
            if value:  # Only show fields that have values
                print(f"  {key.replace('_', ' ').title()}: {value}")
        
        print("\nRECOMMENDATIONS:")
        for i, recommendation in enumerate(compliance_report['recommendations'], 1):
            print(f"  {i}. {recommendation}")
        
        print("\n" + "="*80)
        
        return result
        
    except ImportError as e:
        print(f"Error: Required modules not found. {e}")
        print("Please install all requirements: pip install -r requirements.txt")
        return None
    except Exception as e:
        print(f"Error during compliance check: {e}")
        return {'url': url, 'error': str(e), 'timestamp': datetime.now().isoformat()}

def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(description='Automated Compliance Checker System')
    parser.add_argument('--url', '-u', help='URL to check for compliance')
    parser.add_argument('--output', '-o', help='Output directory for results')
    
    args = parser.parse_args()
    
    if args.url:
        result = run_compliance_check(args.url)
    else:
        result = run_compliance_check()
    
    if result and 'error' in result:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()