import re
from datetime import datetime
from .rule_loader import load_rules
from .data_parser import parse_declarations

class ComplianceChecker:
    def __init__(self, rules_path):
        self.rules = load_rules(rules_path)
    
    def check_compliance(self, text_data, image_data=None, package_type="retail"):
        """
        Perform comprehensive compliance check based on Legal Metrology Rules
        """
        # Parse text data
        text_compliance = self._check_text_compliance(text_data)
        
        # Parse image data if available
        image_compliance = {}
        if image_data:
            image_compliance = self._check_image_compliance(image_data)
        
        # Merge results (prioritize image data as it's from product labels)
        combined_results = {**text_compliance, **image_compliance}
        
        # Check if package is exempt from certain requirements
        is_exempt = self._check_exemptions(text_data)
        
        # Perform validation based on package type
        validation_results = self._validate_compliance(combined_results, package_type, is_exempt)
        
        return {
            'results': combined_results,
            'validation': validation_results,
            'score': self._calculate_compliance_score(validation_results),
            'is_exempt': is_exempt,
            'package_type': package_type
        }
    
    def _check_text_compliance(self, text_data):
        """Check compliance in text content"""
        return parse_declarations(text_data, self.rules)
    
    def _check_image_compliance(self, image_data):
        """Check compliance in OCR-extracted text from images"""
        results = {}
        for image_result in image_data:
            if 'cleaned_text' in image_result:
                parsed = parse_declarations(image_result['cleaned_text'], self.rules)
                # Only add if we found something and it's not already in results
                for key, value in parsed.items():
                    if value and key not in results:
                        results[key] = value
        return results
    
    def _check_exemptions(self, text_data):
        """Check if the package is exempt from certain requirements"""
        text_lower = text_data.lower()
        exemptions = self.rules.get('exemptions', [])
        
        for exemption_pattern in exemptions:
            if re.search(exemption_pattern, text_lower):
                return True
        return False
    
    def _validate_compliance(self, compliance_data, package_type, is_exempt):
        """
        Validate compliance against Legal Metrology Rules 2011
        """
        violations = []
        
        # Check if package is exempt (e.g., industrial use, bulk packages)
        if is_exempt:
            violations.append("Package is exempt from certain retail package requirements")
            return violations
        
        # Required fields for retail packages
        required_fields = [
            'manufacturer_name', 'manufacturer_address', 'commodity_name',
            'net_quantity', 'mrp', 'date_of_manufacture', 'country_of_origin',
            'consumer_care'
        ]
        
        # Check for required fields
        for field in required_fields:
            rule = next((r for r in self.rules['declarations'] if r['key'] == field), None)
            if rule and rule.get('required', False):
                if field not in compliance_data or not compliance_data[field]:
                    violations.append(f"Missing required field: {field.replace('_', ' ').title()}")
        
        # Validate field formats
        if 'mrp' in compliance_data and compliance_data['mrp']:
            if not re.match(r'^[rR][sS]\.?\s*[\d,]+(\.\d{1,2})?$', compliance_data['mrp']):
                violations.append(f"Invalid MRP format: {compliance_data['mrp']}. Should be in format 'Rs. X.XX'")
        
        if 'net_quantity' in compliance_data and compliance_data['net_quantity']:
            if not re.match(r'^[\d,]+(\.\d+)?\s*(g|kg|ml|l|litre|litres)$', compliance_data['net_quantity'], re.IGNORECASE):
                violations.append(f"Invalid net quantity format: {compliance_data['net_quantity']}. Should include units (g, kg, ml, l)")
        
        # Validate date formats
        date_fields = ['date_of_manufacture', 'date_of_packing', 'date_of_import']
        for date_field in date_fields:
            if date_field in compliance_data and compliance_data[date_field]:
                if not self._is_valid_date(compliance_data[date_field]):
                    violations.append(f"Invalid date format for {date_field.replace('_', ' ').title()}: {compliance_data[date_field]}")
        
        # Check for price alteration stickers (not allowed except for price reduction)
        if 'mrp' in compliance_data and compliance_data['mrp']:
            if re.search(r'(sticker|overprint|alteration)', compliance_data['mrp'], re.IGNORECASE):
                violations.append("Price alteration using stickers is not permitted (except for price reduction)")
        
        # Check if package weight exceeds 25kg/25L limit for retail packages
        if 'net_quantity' in compliance_data and compliance_data['net_quantity']:
            quantity_match = re.match(r'([\d.]+)\s*(kg|litre|l)', compliance_data['net_quantity'], re.IGNORECASE)
            if quantity_match:
                quantity = float(quantity_match.group(1))
                unit = quantity_match.group(2).lower()
                
                if (unit in ['kg', 'litre', 'l'] and quantity > 25) or (unit == 'g' and quantity > 25000):
                    violations.append(f"Package quantity ({compliance_data['net_quantity']}) exceeds retail package limits (25kg/25L)")
        
        return violations
    
    def _is_valid_date(self, date_str):
        """Check if date string is in a valid format"""
        date_patterns = [
            r'\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}',  # DD/MM/YYYY or DD-MM-YYYY
            r'\d{1,2}[/\-\.]\d{2,4}',                # MM/YYYY or MM-YYYY
            r'\d{4}[/\-\.]\d{1,2}[/\-\.]\d{1,2}',    # YYYY/MM/DD or YYYY-MM-DD
        ]
        
        for pattern in date_patterns:
            if re.match(pattern, date_str):
                return True
        return False
    
    def _calculate_compliance_score(self, violations):
        """
        Calculate compliance score based on violations
        Critical violations have higher penalties
        """
        base_score = 100
        
        # Penalty weights for different violation types
        penalties = {
            'missing': 15,        # Missing required field
            'format': 10,         # Invalid format
            'quantity': 20,       # Exceeds quantity limits
            'sticker': 25,        # Illegal price alteration
            'exempt': 5           # Exemption notice
        }
        
        total_penalty = 0
        
        for violation in violations:
            if 'missing' in violation.lower():
                total_penalty += penalties['missing']
            elif 'format' in violation.lower():
                total_penalty += penalties['format']
            elif 'exceeds' in violation.lower() or 'quantity' in violation.lower():
                total_penalty += penalties['quantity']
            elif 'sticker' in violation.lower():
                total_penalty += penalties['sticker']
            elif 'exempt' in violation.lower():
                total_penalty += penalties['exempt']
            else:
                total_penalty += 10  # Default penalty
        
        return max(0, base_score - total_penalty)
    
    def generate_compliance_report(self, compliance_results):
        """Generate a detailed compliance report"""
        report = {
            'summary': {
                'compliance_score': compliance_results['score'],
                'total_violations': len(compliance_results['validation']),
                'is_compliant': compliance_results['score'] >= 80,
                'is_exempt': compliance_results.get('is_exempt', False),
                'package_type': compliance_results.get('package_type', 'retail')
            },
            'extracted_data': compliance_results['results'],
            'violations': compliance_results['validation'],
            'recommendations': self._generate_recommendations(compliance_results)
        }
        
        return report
    
    def _generate_recommendations(self, compliance_results):
        """Generate recommendations based on violations"""
        recommendations = []
        violations = compliance_results['validation']
        
        if not violations:
            recommendations.append("Package appears to be fully compliant with Legal Metrology Rules 2011")
            return recommendations
        
        for violation in violations:
            if 'missing' in violation:
                field = violation.replace('Missing required field: ', '').lower()
                recommendations.append(f"Add missing declaration: {field}")
            
            elif 'Invalid MRP format' in violation:
                recommendations.append("Format MRP as 'Rs. X.XX' (inclusive of all taxes)")
            
            elif 'Invalid net quantity format' in violation:
                recommendations.append("Specify net quantity with proper units (g, kg, ml, l, litre)")
            
            elif 'exceeds retail package limits' in violation:
                recommendations.append("Ensure package quantity does not exceed 25kg/25L for retail packages")
            
            elif 'Price alteration using stickers' in violation:
                recommendations.append("Remove price alteration stickers (only allowed for price reduction)")
        
        return recommendations