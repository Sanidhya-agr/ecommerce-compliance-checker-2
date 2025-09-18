#!/usr/bin/env python3
"""
Main entry point for the Automated Compliance Checker System
"""
import argparse
import sys
import os
from pathlib import Path

# Add the project root to Python path
sys.path.append(str(Path(__file__).parent))

def run_compliance_check():
    """Run the compliance check on a single URL"""
    from main import main as run_main_check
    run_main_check()

def run_dashboard():
    """Start the web dashboard"""
    from dashboard.app import app
    print("Starting Compliance Checker Dashboard...")
    print("Dashboard available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

def run_batch_processing():
    """Process multiple URLs from a file"""
    from main import main
    import json
    
    parser = argparse.ArgumentParser(description='Batch process URLs from file')
    parser.add_argument('--input', '-i', required=True, help='Input file with URLs (one per line)')
    parser.add_argument('--output', '-o', default='batch_results', help='Output directory')
    args = parser.parse_args()
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Read URLs
    with open(args.input, 'r') as f:
        urls = [line.strip() for line in f if line.strip()]
    
    print(f"Processing {len(urls)} URLs...")
    
    results = []
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] Processing: {url}")
        try:
            # You'll need to modify main() to accept URL parameter
            result = main(url)  # This requires modifying your main function
            results.append(result)
            
            # Save individual result
            result_file = os.path.join(args.output, f"result_{i}.json")
            with open(result_file, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"✓ Result saved to {result_file}")
            
        except Exception as e:
            print(f"✗ Error processing {url}: {e}")
            results.append({'url': url, 'error': str(e)})
    
    # Save batch summary
    summary_file = os.path.join(args.output, 'batch_summary.json')
    with open(summary_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\nBatch summary saved to {summary_file}")

def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(description='Automated Compliance Checker System')
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Single check command
    check_parser = subparsers.add_parser('check', help='Run single compliance check')
    check_parser.add_argument('--url', '-u', help='URL to check')
    
    # Dashboard command
    subparsers.add_parser('dashboard', help='Start web dashboard')
    
    # Batch command
    batch_parser = subparsers.add_parser('batch', help='Batch process URLs')
    batch_parser.add_argument('--input', '-i', required=True, help='Input file with URLs')
    batch_parser.add_argument('--output', '-o', default='batch_results', help='Output directory')
    
    args = parser.parse_args()
    
    if args.command == 'check':
        if args.url:
            # Modify your main.py to accept URL parameter
            from main import main
            main(args.url)
        else:
            run_compliance_check()
    elif args.command == 'dashboard':
        run_dashboard()
    elif args.command == 'batch':
        run_batch_processing()
    else:
        parser.print_help()

if __name__ == '__main__':
    main()