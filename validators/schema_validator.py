"""
Schema Validator: Validates API responses against JSON schemas
"""
import json
from typing import Dict, List, Optional, Any
try:
    import jsonschema
    JSONSCHEMA_AVAILABLE = True
except ImportError:
    JSONSCHEMA_AVAILABLE = False


class SchemaValidator:
    """Validates API responses against JSON schemas"""
    
    def __init__(self):
        self.validation_results = []
    
    def validate_against_schema(self, response_body: Any, schema: Dict) -> Dict:
        """
        Validate response against JSON schema
        
        Args:
            response_body: Response body to validate
            schema: JSON schema definition
            
        Returns:
            Validation result dictionary
        """
        if not JSONSCHEMA_AVAILABLE:
            return {
                "validation_type": "schema",
                "passed": False,
                "message": "jsonschema library not available. Install with: pip install jsonschema",
                "error": "Library not available"
            }
        
        try:
            jsonschema.validate(instance=response_body, schema=schema)
            result = {
                "validation_type": "schema",
                "passed": True,
                "message": "Response matches schema"
            }
        except jsonschema.ValidationError as e:
            result = {
                "validation_type": "schema",
                "passed": False,
                "message": f"Schema validation failed: {e.message}",
                "error": str(e),
                "error_path": list(e.path) if e.path else [],
                "error_schema_path": list(e.schema_path) if e.schema_path else []
            }
        except jsonschema.SchemaError as e:
            result = {
                "validation_type": "schema",
                "passed": False,
                "message": f"Invalid schema: {e.message}",
                "error": str(e)
            }
        except Exception as e:
            result = {
                "validation_type": "schema",
                "passed": False,
                "message": f"Unexpected error during schema validation: {str(e)}",
                "error": str(e)
            }
        
        self.validation_results.append(result)
        return result
    
    def infer_schema(self, response_body: Any) -> Dict:
        """
        Infer JSON schema from response body
        
        Args:
            response_body: Response body to infer schema from
            
        Returns:
            Inferred JSON schema
        """
        if isinstance(response_body, dict):
            schema = {
                "type": "object",
                "properties": {},
                "required": []
            }
            
            for key, value in response_body.items():
                schema["properties"][key] = self._infer_type_schema(value)
                # Assume all fields are required (can be made configurable)
                schema["required"].append(key)
            
            return schema
        elif isinstance(response_body, list):
            if len(response_body) > 0:
                item_schema = self._infer_type_schema(response_body[0])
                return {
                    "type": "array",
                    "items": item_schema
                }
            else:
                return {
                    "type": "array",
                    "items": {}
                }
        else:
            return self._infer_type_schema(response_body)
    
    def _infer_type_schema(self, value: Any) -> Dict:
        """Infer schema for a single value"""
        if value is None:
            return {"type": "null"}
        elif isinstance(value, bool):
            return {"type": "boolean"}
        elif isinstance(value, int):
            return {"type": "integer"}
        elif isinstance(value, float):
            return {"type": "number"}
        elif isinstance(value, str):
            return {"type": "string"}
        elif isinstance(value, dict):
            schema = {
                "type": "object",
                "properties": {},
                "required": []
            }
            for key, val in value.items():
                schema["properties"][key] = self._infer_type_schema(val)
                schema["required"].append(key)
            return schema
        elif isinstance(value, list):
            if len(value) > 0:
                item_schema = self._infer_type_schema(value[0])
                return {
                    "type": "array",
                    "items": item_schema
                }
            else:
                return {"type": "array"}
        else:
            return {"type": "string"}  # Default fallback
    
    def validate_required_fields(self, response_body: Dict, required_fields: List[str]) -> Dict:
        """
        Validate that all required fields are present (simpler version without jsonschema)
        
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
    
    def get_all_results(self) -> List[Dict]:
        """Get all validation results"""
        return self.validation_results
    
    def clear_results(self):
        """Clear validation results"""
        self.validation_results = []


