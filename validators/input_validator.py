"""
Input Validator: Validates API inputs, boundary conditions, and edge cases
"""
import re
from typing import Dict, List, Optional, Any, Union


class InputValidator:
    """Validates API inputs for various scenarios"""
    
    def __init__(self):
        self.validation_results = []
    
    def generate_boundary_test_cases(self, field_name: str, field_type: str, constraints: Optional[Dict] = None) -> List[Dict]:
        """
        Generate boundary test cases for a field
        
        Args:
            field_name: Name of the field
            field_type: Type of the field (int, string, float, etc.)
            constraints: Optional constraints (min, max, length, pattern, etc.)
            
        Returns:
            List of test case dictionaries
        """
        test_cases = []
        
        if field_type.lower() in ["int", "integer", "number"]:
            test_cases.extend(self._generate_numeric_boundaries(field_name, constraints))
        elif field_type.lower() in ["string", "str", "text"]:
            test_cases.extend(self._generate_string_boundaries(field_name, constraints))
        elif field_type.lower() in ["float", "decimal"]:
            test_cases.extend(self._generate_float_boundaries(field_name, constraints))
        
        return test_cases
    
    def validate_input(self, input_data: Dict, validation_rules: Dict) -> List[Dict]:
        """
        Validate input data against validation rules
        
        Args:
            input_data: Input data dictionary
            validation_rules: Dictionary of validation rules per field
                Example: {
                    "email": {"type": "string", "pattern": "email", "required": True},
                    "age": {"type": "int", "min": 0, "max": 120, "required": True}
                }
            
        Returns:
            List of validation results
        """
        results = []
        
        for field_name, rules in validation_rules.items():
            field_value = input_data.get(field_name)
            is_required = rules.get("required", False)
            
            # Check required fields
            if is_required and (field_value is None or field_value == ""):
                result = {
                    "field": field_name,
                    "validation_type": "required",
                    "passed": False,
                    "message": f"Required field '{field_name}' is missing or empty"
                }
                results.append(result)
                self.validation_results.append(result)
                continue
            
            if field_value is None:
                continue
            
            # Type validation
            if "type" in rules:
                type_result = self._validate_type(field_name, field_value, rules["type"])
                results.append(type_result)
                self.validation_results.append(type_result)
            
            # Pattern validation
            if "pattern" in rules:
                pattern_result = self._validate_pattern(field_name, field_value, rules["pattern"])
                results.append(pattern_result)
                self.validation_results.append(pattern_result)
            
            # Range validation
            if "min" in rules or "max" in rules:
                range_result = self._validate_range(field_name, field_value, rules)
                results.append(range_result)
                self.validation_results.append(range_result)
            
            # Length validation
            if "min_length" in rules or "max_length" in rules:
                length_result = self._validate_length(field_name, field_value, rules)
                results.append(length_result)
                self.validation_results.append(length_result)
        
        return results
    
    def generate_invalid_inputs(self, field_name: str, field_type: str) -> List[Any]:
        """
        Generate invalid input values for testing
        
        Args:
            field_name: Name of the field
            field_type: Expected type of the field
            
        Returns:
            List of invalid input values
        """
        invalid_inputs = []
        
        if field_type.lower() in ["int", "integer"]:
            invalid_inputs = [
                "not_a_number",
                "123.45",  # Float for int field
                "",  # Empty string
                None,
                "abc123",
                "!@#$%"
            ]
        elif field_type.lower() in ["string", "str"]:
            invalid_inputs = [
                123,  # Number for string field
                True,  # Boolean for string field
                None,
                [],  # Array for string field
                {}  # Object for string field
            ]
        elif field_type.lower() in ["float", "decimal"]:
            invalid_inputs = [
                "not_a_number",
                "",  # Empty string
                None,
                "abc",
                "!@#$%"
            ]
        elif field_type.lower() in ["bool", "boolean"]:
            invalid_inputs = [
                "true",  # String instead of boolean
                "false",
                "yes",
                "no",
                1,
                0,
                "1",
                "0"
            ]
        elif field_type.lower() == "email":
            invalid_inputs = [
                "not_an_email",
                "missing@domain",
                "@missinguser.com",
                "spaces in@email.com",
                "invalid..dots@email.com",
                ""
            ]
        
        return invalid_inputs
    
    def generate_edge_cases(self, field_name: str, field_type: str) -> List[Any]:
        """
        Generate edge case values for testing
        
        Args:
            field_name: Name of the field
            field_type: Type of the field
            
        Returns:
            List of edge case values
        """
        edge_cases = []
        
        if field_type.lower() in ["int", "integer", "number"]:
            edge_cases = [
                0,
                -1,
                1,
                2147483647,  # Max 32-bit int
                -2147483648,  # Min 32-bit int
                999999999999999  # Very large number
            ]
        elif field_type.lower() in ["string", "str", "text"]:
            edge_cases = [
                "",  # Empty string
                " ",  # Single space
                "a",  # Single character
                "a" * 1000,  # Very long string
                "a" * 10000,  # Extremely long string
                "test\nwith\nnewlines",
                "test\twith\ttabs",
                "test with  spaces",
                "test<script>alert('xss')</script>",  # XSS attempt
                "../../etc/passwd",  # Path traversal attempt
                "'; DROP TABLE users; --"  # SQL injection attempt
            ]
        elif field_type.lower() in ["float", "decimal"]:
            edge_cases = [
                0.0,
                -0.0,
                0.0000001,  # Very small
                999999.999999,  # Very large
                float('inf'),  # Infinity
                float('-inf'),  # Negative infinity
            ]
        
        return edge_cases
    
    def _generate_numeric_boundaries(self, field_name: str, constraints: Optional[Dict]) -> List[Dict]:
        """Generate numeric boundary test cases"""
        test_cases = []
        
        if constraints:
            min_val = constraints.get("min")
            max_val = constraints.get("max")
            
            if min_val is not None:
                test_cases.append({
                    "name": f"{field_name}_min_boundary",
                    "value": min_val,
                    "type": "boundary",
                    "description": f"Minimum boundary value for {field_name}"
                })
                test_cases.append({
                    "name": f"{field_name}_below_min",
                    "value": min_val - 1,
                    "type": "boundary",
                    "description": f"Value below minimum for {field_name}",
                    "expected_status": 400
                })
            
            if max_val is not None:
                test_cases.append({
                    "name": f"{field_name}_max_boundary",
                    "value": max_val,
                    "type": "boundary",
                    "description": f"Maximum boundary value for {field_name}"
                })
                test_cases.append({
                    "name": f"{field_name}_above_max",
                    "value": max_val + 1,
                    "type": "boundary",
                    "description": f"Value above maximum for {field_name}",
                    "expected_status": 400
                })
        else:
            # Default boundary cases
            test_cases.extend([
                {
                    "name": f"{field_name}_zero",
                    "value": 0,
                    "type": "boundary",
                    "description": f"Zero value for {field_name}"
                },
                {
                    "name": f"{field_name}_negative",
                    "value": -1,
                    "type": "boundary",
                    "description": f"Negative value for {field_name}",
                    "expected_status": 400
                },
                {
                    "name": f"{field_name}_very_large",
                    "value": 999999999,
                    "type": "boundary",
                    "description": f"Very large value for {field_name}"
                }
            ])
        
        return test_cases
    
    def _generate_string_boundaries(self, field_name: str, constraints: Optional[Dict]) -> List[Dict]:
        """Generate string boundary test cases"""
        test_cases = []
        
        if constraints:
            min_length = constraints.get("min_length")
            max_length = constraints.get("max_length")
            
            if min_length is not None:
                test_cases.append({
                    "name": f"{field_name}_min_length",
                    "value": "a" * min_length,
                    "type": "boundary",
                    "description": f"Minimum length string for {field_name}"
                })
                test_cases.append({
                    "name": f"{field_name}_below_min_length",
                    "value": "a" * (min_length - 1) if min_length > 0 else "",
                    "type": "boundary",
                    "description": f"String below minimum length for {field_name}",
                    "expected_status": 400
                })
            
            if max_length is not None:
                test_cases.append({
                    "name": f"{field_name}_max_length",
                    "value": "a" * max_length,
                    "type": "boundary",
                    "description": f"Maximum length string for {field_name}"
                })
                test_cases.append({
                    "name": f"{field_name}_above_max_length",
                    "value": "a" * (max_length + 1),
                    "type": "boundary",
                    "description": f"String above maximum length for {field_name}",
                    "expected_status": 400
                })
        else:
            # Default string boundary cases
            test_cases.extend([
                {
                    "name": f"{field_name}_empty",
                    "value": "",
                    "type": "boundary",
                    "description": f"Empty string for {field_name}",
                    "expected_status": 400
                },
                {
                    "name": f"{field_name}_single_char",
                    "value": "a",
                    "type": "boundary",
                    "description": f"Single character for {field_name}"
                },
                {
                    "name": f"{field_name}_very_long",
                    "value": "a" * 1000,
                    "type": "boundary",
                    "description": f"Very long string for {field_name}"
                }
            ])
        
        return test_cases
    
    def _generate_float_boundaries(self, field_name: str, constraints: Optional[Dict]) -> List[Dict]:
        """Generate float boundary test cases"""
        test_cases = []
        
        if constraints:
            min_val = constraints.get("min")
            max_val = constraints.get("max")
            
            if min_val is not None:
                test_cases.append({
                    "name": f"{field_name}_min_float",
                    "value": float(min_val),
                    "type": "boundary",
                    "description": f"Minimum float value for {field_name}"
                })
            
            if max_val is not None:
                test_cases.append({
                    "name": f"{field_name}_max_float",
                    "value": float(max_val),
                    "type": "boundary",
                    "description": f"Maximum float value for {field_name}"
                })
        
        return test_cases
    
    def _validate_type(self, field_name: str, value: Any, expected_type: str) -> Dict:
        """Validate field type"""
        type_mapping = {
            "string": str,
            "str": str,
            "int": int,
            "integer": int,
            "float": float,
            "bool": bool,
            "boolean": bool,
            "list": list,
            "array": list,
            "dict": dict,
            "object": dict
        }
        
        expected_python_type = type_mapping.get(expected_type.lower())
        if expected_python_type is None:
            return {
                "field": field_name,
                "validation_type": "type",
                "passed": True,
                "message": f"Unknown type '{expected_type}', skipping validation"
            }
        
        is_valid = isinstance(value, expected_python_type)
        
        return {
            "field": field_name,
            "validation_type": "type",
            "passed": is_valid,
            "expected_type": expected_type,
            "actual_type": type(value).__name__,
            "message": f"Type validation {'passed' if is_valid else 'failed'} for {field_name}"
        }
    
    def _validate_pattern(self, field_name: str, value: Any, pattern: str) -> Dict:
        """Validate field against pattern"""
        if not isinstance(value, str):
            return {
                "field": field_name,
                "validation_type": "pattern",
                "passed": False,
                "message": f"Pattern validation requires string type, got {type(value).__name__}"
            }
        
        # Common pattern shortcuts
        pattern_map = {
            "email": r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
            "url": r'^https?://[^\s/$.?#].[^\s]*$',
            "phone": r'^\+?[\d\s\-\(\)]+$',
            "uuid": r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            "date": r'^\d{4}-\d{2}-\d{2}$',
            "datetime": r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}'
        }
        
        regex_pattern = pattern_map.get(pattern.lower(), pattern)
        
        try:
            is_valid = bool(re.match(regex_pattern, value))
            return {
                "field": field_name,
                "validation_type": "pattern",
                "passed": is_valid,
                "pattern": pattern,
                "message": f"Pattern validation {'passed' if is_valid else 'failed'} for {field_name}"
            }
        except re.error:
            return {
                "field": field_name,
                "validation_type": "pattern",
                "passed": False,
                "message": f"Invalid regex pattern: {pattern}"
            }
    
    def _validate_range(self, field_name: str, value: Any, rules: Dict) -> Dict:
        """Validate numeric range"""
        if not isinstance(value, (int, float)):
            return {
                "field": field_name,
                "validation_type": "range",
                "passed": False,
                "message": f"Range validation requires numeric type, got {type(value).__name__}"
            }
        
        passed = True
        issues = []
        
        if "min" in rules and value < rules["min"]:
            passed = False
            issues.append(f"Value {value} is below minimum {rules['min']}")
        
        if "max" in rules and value > rules["max"]:
            passed = False
            issues.append(f"Value {value} is above maximum {rules['max']}")
        
        return {
            "field": field_name,
            "validation_type": "range",
            "passed": passed,
            "value": value,
            "constraints": {k: v for k, v in rules.items() if k in ["min", "max"]},
            "issues": issues,
            "message": f"Range validation {'passed' if passed else 'failed'} for {field_name}"
        }
    
    def _validate_length(self, field_name: str, value: Any, rules: Dict) -> Dict:
        """Validate string/array length"""
        if isinstance(value, str):
            length = len(value)
        elif isinstance(value, (list, dict)):
            length = len(value)
        else:
            return {
                "field": field_name,
                "validation_type": "length",
                "passed": False,
                "message": f"Length validation requires string, list, or dict, got {type(value).__name__}"
            }
        
        passed = True
        issues = []
        
        if "min_length" in rules and length < rules["min_length"]:
            passed = False
            issues.append(f"Length {length} is below minimum {rules['min_length']}")
        
        if "max_length" in rules and length > rules["max_length"]:
            passed = False
            issues.append(f"Length {length} is above maximum {rules['max_length']}")
        
        return {
            "field": field_name,
            "validation_type": "length",
            "passed": passed,
            "length": length,
            "constraints": {k: v for k, v in rules.items() if k in ["min_length", "max_length"]},
            "issues": issues,
            "message": f"Length validation {'passed' if passed else 'failed'} for {field_name}"
        }
    
    def get_all_results(self) -> List[Dict]:
        """Get all validation results"""
        return self.validation_results
    
    def clear_results(self):
        """Clear validation results"""
        self.validation_results = []


