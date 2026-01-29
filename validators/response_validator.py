"""
Response Validator: Validates API response data, status codes, and structure
"""
import json
import re
from typing import Dict, List, Optional, Any
from datetime import datetime


class ResponseValidator:
    """Validates API responses against expected criteria"""
    
    def __init__(self):
        self.validation_results = []
    
    def validate_status_code(self, actual_code: int, expected_code: int, context: str = "") -> Dict:
        """
        Validate HTTP status code
        
        Args:
            actual_code: Actual HTTP status code received
            expected_code: Expected HTTP status code
            context: Additional context for the validation
            
        Returns:
            Validation result dictionary
        """
        is_valid = actual_code == expected_code
        
        # Check if status code is in appropriate range
        # Allow 200 and 204 to be interchangeable for DELETE (both are valid success codes)
        if expected_code == 204 and actual_code == 200:
            is_valid = True
        elif expected_code == 200 and actual_code == 204:
            is_valid = True
        
        status_category = self._get_status_category(actual_code)
        category_valid = self._is_status_category_appropriate(actual_code, expected_code)
        
        result = {
            "validation_type": "status_code",
            "passed": is_valid and category_valid,
            "actual_code": actual_code,
            "expected_code": expected_code,
            "status_category": status_category,
            "message": self._get_status_code_message(actual_code, expected_code, is_valid, category_valid),
            "context": context
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_response_structure(self, response_body: Any, expected_structure: Optional[Dict] = None) -> Dict:
        """
        Validate response body structure
        
        Args:
            response_body: Response body (dict, list, or string)
            expected_structure: Expected structure definition
            
        Returns:
            Validation result dictionary
        """
        if expected_structure is None:
            # Basic structure validation
            is_valid = isinstance(response_body, (dict, list, str))
            result = {
                "validation_type": "response_structure",
                "passed": is_valid,
                "message": "Basic structure check passed" if is_valid else "Invalid response structure",
                "data_type": type(response_body).__name__
            }
        else:
            # Detailed structure validation
            result = self._validate_against_structure(response_body, expected_structure)
        
        self.validation_results.append(result)
        return result
    
    def validate_data_types(self, response_body: Any, field_validations: Optional[Dict] = None) -> List[Dict]:
        """
        Validate data types of response fields
        
        Args:
            response_body: Response body
            field_validations: Dictionary mapping field paths to expected types
            
        Returns:
            List of validation results
        """
        results = []
        
        if isinstance(response_body, dict):
            for key, value in response_body.items():
                if field_validations and key in field_validations:
                    expected_type = field_validations[key]
                    actual_type = type(value).__name__
                    is_valid = self._check_type_match(value, expected_type)
                    
                    result = {
                        "validation_type": "data_type",
                        "field": key,
                        "passed": is_valid,
                        "expected_type": expected_type,
                        "actual_type": actual_type,
                        "value": str(value)[:100]  # Limit value length
                    }
                    results.append(result)
                    self.validation_results.append(result)
        
        return results
    
    def validate_required_fields(self, response_body: Dict, required_fields: List[str]) -> Dict:
        """
        Validate that all required fields are present
        
        Args:
            response_body: Response body dictionary
            required_fields: List of required field names
            
        Returns:
            Validation result dictionary
        """
        if not isinstance(response_body, dict):
            result = {
                "validation_type": "required_fields",
                "passed": False,
                "message": "Response body is not a dictionary",
                "missing_fields": required_fields
            }
            self.validation_results.append(result)
            return result
        
        missing_fields = [field for field in required_fields if field not in response_body]
        is_valid = len(missing_fields) == 0
        
        result = {
            "validation_type": "required_fields",
            "passed": is_valid,
            "required_fields": required_fields,
            "missing_fields": missing_fields,
            "message": f"All required fields present" if is_valid else f"Missing fields: {', '.join(missing_fields)}"
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_value_ranges(self, response_body: Dict, range_validations: Dict) -> List[Dict]:
        """
        Validate value ranges for numeric fields
        
        Args:
            response_body: Response body dictionary
            range_validations: Dictionary mapping field names to range constraints
                Example: {"age": {"min": 0, "max": 120}, "price": {"min": 0}}
            
        Returns:
            List of validation results
        """
        results = []
        
        if not isinstance(response_body, dict):
            return results
        
        for field, constraints in range_validations.items():
            if field not in response_body:
                continue
            
            value = response_body[field]
            if not isinstance(value, (int, float)):
                continue
            
            passed = True
            issues = []
            
            if "min" in constraints and value < constraints["min"]:
                passed = False
                issues.append(f"Value {value} is below minimum {constraints['min']}")
            
            if "max" in constraints and value > constraints["max"]:
                passed = False
                issues.append(f"Value {value} is above maximum {constraints['max']}")
            
            result = {
                "validation_type": "value_range",
                "field": field,
                "passed": passed,
                "value": value,
                "constraints": constraints,
                "issues": issues
            }
            results.append(result)
            self.validation_results.append(result)
        
        return results
    
    def validate_response_format(self, response_body: Any, expected_format: str = "json") -> Dict:
        """
        Validate response format (JSON, XML, etc.)
        
        Args:
            response_body: Response body
            expected_format: Expected format (json, xml, text)
            
        Returns:
            Validation result dictionary
        """
        if expected_format.lower() == "json":
            is_valid = isinstance(response_body, (dict, list))
            message = "Valid JSON structure" if is_valid else "Invalid JSON structure"
        elif expected_format.lower() == "xml":
            # Basic XML validation would require parsing
            is_valid = isinstance(response_body, str) and response_body.strip().startswith("<")
            message = "Appears to be XML" if is_valid else "Not valid XML"
        else:
            is_valid = isinstance(response_body, str)
            message = "Text format" if is_valid else "Invalid format"
        
        result = {
            "validation_type": "response_format",
            "passed": is_valid,
            "expected_format": expected_format,
            "message": message
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_error_response_format(self, response_body: Any, status_code: int) -> Dict:
        """
        Validate error response follows consistent format: {"error": "Description", "field": "field_name"}
        
        Args:
            response_body: Response body
            status_code: HTTP status code
            
        Returns:
            Validation result dictionary
        """
        # Only validate error format for error status codes (4xx, 5xx)
        if status_code < 400:
            result = {
                "validation_type": "error_response_format",
                "passed": True,
                "message": "Not an error response, skipping format validation"
            }
            self.validation_results.append(result)
            return result
        
        # Check if response is a dictionary
        if not isinstance(response_body, dict):
            result = {
                "validation_type": "error_response_format",
                "passed": False,
                "message": f"Error response should be JSON object, got {type(response_body).__name__}",
                "expected_format": {"error": "string", "field": "string (optional)"}
            }
            self.validation_results.append(result)
            return result
        
        # Check for required "error" field
        has_error_field = "error" in response_body
        error_field_type = isinstance(response_body.get("error"), str) if has_error_field else False
        
        # Check for optional "field" field
        has_field = "field" in response_body
        field_field_type = isinstance(response_body.get("field"), str) if has_field else True
        
        # Validate error message is not empty
        error_message_valid = bool(response_body.get("error", "").strip()) if has_error_field else False
        
        is_valid = has_error_field and error_field_type and error_message_valid
        
        result = {
            "validation_type": "error_response_format",
            "passed": is_valid,
            "has_error_field": has_error_field,
            "error_field_type_valid": error_field_type,
            "error_message_not_empty": error_message_valid,
            "has_field_field": has_field,
            "field_field_type_valid": field_field_type,
            "actual_response": response_body,
            "expected_format": {"error": "Description of the problem", "field": "field_name_if_applicable"},
            "message": self._get_error_format_message(is_valid, has_error_field, error_field_type, error_message_valid, has_field)
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_error_message(self, response_body: Any, should_have_error: bool = False) -> Dict:
        """
        Validate error message presence and quality
        
        Args:
            response_body: Response body
            should_have_error: Whether an error message is expected
            
        Returns:
            Validation result dictionary
        """
        error_indicators = ["error", "message", "detail", "description"]
        has_error_field = False
        error_message = None
        
        if isinstance(response_body, dict):
            for key in error_indicators:
                if key in response_body:
                    has_error_field = True
                    error_message = str(response_body[key])
                    break
        
        # Check if error message is informative (not empty, not too generic)
        is_informative = False
        if error_message:
            generic_errors = ["error", "failed", "invalid", "bad request"]
            is_informative = len(error_message) > 10 and not any(
                error_message.lower() == gen for gen in generic_errors
            )
        
        # Check for sensitive information leaks
        sensitive_patterns = [
            r"password['\"]?\s*[:=]\s*['\"]?[^'\"]+",
            r"token['\"]?\s*[:=]\s*['\"]?[^'\"]+",
            r"api[_-]?key['\"]?\s*[:=]\s*['\"]?[^'\"]+",
            r"secret['\"]?\s*[:=]\s*['\"]?[^'\"]+"
        ]
        has_sensitive_data = False
        if error_message:
            for pattern in sensitive_patterns:
                if re.search(pattern, error_message, re.IGNORECASE):
                    has_sensitive_data = True
                    break
        
        passed = True
        if should_have_error and not has_error_field:
            passed = False
        if has_error_field and not is_informative:
            passed = False
        if has_sensitive_data:
            passed = False
        
        result = {
            "validation_type": "error_message",
            "passed": passed,
            "has_error_field": has_error_field,
            "is_informative": is_informative,
            "has_sensitive_data": has_sensitive_data,
            "message": "Error message validation passed" if passed else "Error message validation failed"
        }
        
        self.validation_results.append(result)
        return result
    
    def _get_status_category(self, status_code: int) -> str:
        """Get HTTP status code category"""
        if 200 <= status_code < 300:
            return "2xx Success"
        elif 300 <= status_code < 400:
            return "3xx Redirection"
        elif 400 <= status_code < 500:
            return "4xx Client Error"
        elif 500 <= status_code < 600:
            return "5xx Server Error"
        else:
            return "Unknown"
    
    def _is_status_category_appropriate(self, actual_code: int, expected_code: int) -> bool:
        """Check if status code category is appropriate"""
        actual_category = actual_code // 100
        expected_category = expected_code // 100
        
        # Allow some flexibility (e.g., 201 vs 200 both success)
        if actual_category == 2 and expected_category == 2:
            return True
        if actual_category == 4 and expected_category == 4:
            return True
        if actual_category == 5 and expected_category == 5:
            return True
        
        return actual_category == expected_category
    
    def _get_status_code_message(self, actual: int, expected: int, is_exact_match: bool, category_valid: bool) -> str:
        """Generate status code validation message"""
        if is_exact_match:
            return f"Status code {actual} matches expected {expected}"
        elif category_valid:
            return f"Status code {actual} is in correct category (expected {expected})"
        else:
            return f"Status code {actual} does not match expected {expected}"
    
    def _validate_against_structure(self, response_body: Any, expected_structure: Dict) -> Dict:
        """Validate response against expected structure"""
        # This is a simplified version - can be enhanced with JSON Schema
        passed = True
        issues = []
        
        if isinstance(expected_structure, dict) and isinstance(response_body, dict):
            for key, expected_type in expected_structure.items():
                if key not in response_body:
                    passed = False
                    issues.append(f"Missing field: {key}")
                else:
                    actual_type = type(response_body[key]).__name__
                    if not self._check_type_match(response_body[key], expected_type):
                        passed = False
                        issues.append(f"Field {key}: expected {expected_type}, got {actual_type}")
        
        return {
            "validation_type": "response_structure",
            "passed": passed,
            "issues": issues,
            "message": "Structure validation passed" if passed else f"Issues: {', '.join(issues)}"
        }
    
    def _check_type_match(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected type"""
        type_mapping = {
            "string": str,
            "int": int,
            "float": float,
            "bool": bool,
            "dict": dict,
            "list": list,
            "array": list
        }
        
        expected_python_type = type_mapping.get(expected_type.lower(), None)
        if expected_python_type:
            return isinstance(value, expected_python_type)
        
        return True  # Unknown type, assume valid
    
    def _get_error_format_message(self, is_valid: bool, has_error_field: bool, error_field_type: bool, 
                                   error_message_valid: bool, has_field: bool) -> str:
        """Generate error format validation message"""
        if is_valid:
            return "Error response follows consistent format: {'error': 'Description', 'field': 'field_name'}"
        
        issues = []
        if not has_error_field:
            issues.append("missing 'error' field")
        elif not error_field_type:
            issues.append("'error' field must be a string")
        elif not error_message_valid:
            issues.append("'error' field cannot be empty")
        
        if has_field and not isinstance(None, str):  # This check is handled in field_field_type
            pass  # Field is optional, so we don't fail if it's missing
        
        return f"Error response format invalid: {', '.join(issues)}. Expected: {{'error': 'Description', 'field': 'field_name_if_applicable'}}"
    
    def get_all_results(self) -> List[Dict]:
        """Get all validation results"""
        return self.validation_results
    
    def clear_results(self):
        """Clear validation results"""
        self.validation_results = []


