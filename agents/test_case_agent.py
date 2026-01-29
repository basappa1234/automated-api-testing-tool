"""
TestCaseAgent: Generates test cases using Groq API with LLM-based dynamic generation
Uses testing levels: Basic (simple tests) or Advanced (comprehensive tests)
"""
from langchain_groq import ChatGroq
import json
import os
import re
from typing import Optional, List, Dict
from dotenv import load_dotenv
from pathlib import Path
import time

# Load .env file from the project root directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class TestCaseAgent:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            groq_api_key=api_key,
            temperature=0.7
        )
        self.max_retries = 3
    
    def generate_test_cases(self, endpoint: str, method: str, parameters: Optional[dict] = None, headers: Optional[dict] = None, max_test_cases: Optional[int] = None, testing_level: str = "Basic"):
        """
        Generate test cases using Groq LLM based on testing level
        Uses AI (Groq LLM) with dynamic test case generation
        
        Args:
            endpoint: API endpoint URL
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            parameters: Dictionary of parameters
            headers: Dictionary of headers
            max_test_cases: Maximum number of test cases to generate (None for default limit)
            testing_level: "Basic" for simple tests or "Advanced" for comprehensive tests
            
        Returns:
            List of test case dictionaries
        """
        # Validate testing_level
        if testing_level not in ["Basic", "Advanced"]:
            testing_level = "Basic"
        
        # Set target number of test cases based on testing level
        if max_test_cases is None:
            max_test_cases = 8 if testing_level == "Basic" else 20
        
        # If testing_level is Basic and max_test_cases is higher, cap it
        if testing_level == "Basic" and max_test_cases > 15:
            max_test_cases = 15
        
        return self._generate_llm_test_cases(endpoint, method, parameters, headers, max_test_cases, testing_level)
    
    def _generate_llm_test_cases(self, endpoint: str, method: str, parameters: Optional[dict] = None, headers: Optional[dict] = None, max_test_cases: int = 8, testing_level: str = "Basic") -> List[Dict]:
        """
        Generate test cases using LLM based on testing level
        
        Args:
            endpoint: API endpoint URL
            method: HTTP method
            parameters: Dictionary of parameters
            headers: Dictionary of headers
            max_test_cases: Target number of test cases
            testing_level: "Basic" or "Advanced"
            
        Returns:
            List of test case dictionaries
        """
        all_generated_cases = []
        
        # For large requests (>=15), use chunked generation approach
        if max_test_cases >= 15:
            chunk_size = 12
            chunks_needed = (max_test_cases + chunk_size - 1) // chunk_size
            
            for chunk_num in range(chunks_needed):
                chunk_target = min(chunk_size, max_test_cases - len(all_generated_cases))
                if chunk_target <= 0:
                    break
                
                try:
                    chunk_cases = self._generate_llm_chunk(endpoint, method, parameters, headers, chunk_target, testing_level, chunk_num + 1)
                    
                    if chunk_cases:
                        # Add unique test cases
                        existing_names = {tc.get("name", "").lower().strip() for tc in all_generated_cases}
                        for tc in chunk_cases:
                            name = tc.get("name", "").lower().strip()
                            if name and name not in existing_names:
                                all_generated_cases.append(tc)
                                existing_names.add(name)
                        
                        print(f"Chunk {chunk_num + 1}: Generated {len(chunk_cases)} test cases, total: {len(all_generated_cases)}")
                        
                        if len(all_generated_cases) >= max_test_cases:
                            break
                    else:
                        print(f"Chunk {chunk_num + 1} failed: No test cases generated")
                        
                except Exception as e:
                    print(f"Error generating chunk {chunk_num + 1}: {e}")
                    continue
        
        # If we still need more test cases, try again
        if len(all_generated_cases) < max_test_cases:
            remaining_needed = max_test_cases - len(all_generated_cases)
            
            for attempt in range(self.max_retries):
                try:
                    test_cases = self._generate_llm_chunk(endpoint, method, parameters, headers, remaining_needed, testing_level, attempt + 1)
                    
                    if test_cases:
                        # Add unique test cases
                        existing_names = {tc.get("name", "").lower().strip() for tc in all_generated_cases}
                        for tc in test_cases:
                            name = tc.get("name", "").lower().strip()
                            if name and name not in existing_names:
                                all_generated_cases.append(tc)
                                existing_names.add(name)
                        
                        print(f"Generation attempt {attempt + 1}: Added {len(test_cases)} test cases, total: {len(all_generated_cases)}")
                        
                        if len(all_generated_cases) >= max_test_cases:
                            break
                    else:
                        print(f"Attempt {attempt + 1} failed: No test cases generated. Retrying...")
                        time.sleep(1)
                        
                except Exception as e:
                    print(f"LLM error on attempt {attempt + 1}: {e}")
                    if attempt < self.max_retries - 1:
                        print("Retrying...")
                        time.sleep(2)
                    else:
                        print(f"Failed to generate test cases after {self.max_retries} attempts: {str(e)}")
        
        # Ensure all test cases have the endpoint set and sanitized
        for test_case in all_generated_cases:
            test_endpoint = test_case.get("endpoint", "")
            test_endpoint = self._sanitize_endpoint(test_endpoint)
            if not test_endpoint or test_endpoint == "":
                test_endpoint = endpoint
            test_case["endpoint"] = self._sanitize_endpoint(test_endpoint)
            if not test_case.get("method"):
                test_case["method"] = method
        
        # Limit to max_test_cases
        if len(all_generated_cases) > max_test_cases:
            all_generated_cases = all_generated_cases[:max_test_cases]
        
        return all_generated_cases
    
    def _generate_llm_chunk(self, endpoint: str, method: str, parameters: Optional[dict] = None, headers: Optional[dict] = None, target_count: int = 8, testing_level: str = "Basic", chunk_num: int = 1) -> List[Dict]:
        """
        Generate a chunk of test cases using LLM
        
        Args:
            endpoint: API endpoint URL
            method: HTTP method
            parameters: Dictionary of parameters
            headers: Dictionary of headers
            target_count: Target number of test cases for this chunk
            testing_level: "Basic" or "Advanced"
            chunk_num: Chunk number for logging
            
        Returns:
            List of test case dictionaries
        """
        try:
            prompt = self._build_llm_prompt(endpoint, method, parameters, headers, target_count, testing_level)
            response_msg = self.llm.invoke(prompt)
            response = getattr(response_msg, 'content', str(response_msg))
            test_cases = self._parse_response(response, endpoint, method, target_count)
            return test_cases
        except Exception as e:
            print(f"Error generating LLM chunk {chunk_num}: {e}")
            return []
    
    def _build_llm_prompt(self, endpoint: str, method: str, parameters: Optional[dict] = None, headers: Optional[dict] = None, target_count: int = 8, testing_level: str = "Basic") -> str:
        """
        Build the LLM prompt based on testing level
        
        Args:
            endpoint: API endpoint URL
            method: HTTP method
            parameters: Dictionary of parameters
            headers: Dictionary of headers
            target_count: Target number of test cases
            testing_level: "Basic" or "Advanced"
            
        Returns:
            Prompt string for the LLM
        """
        # Filter out internal schema fields
        actual_params = {}
        if parameters:
            actual_params = {k: v for k, v in parameters.items() if not k.startswith('_')}
        
        # Build field specifications
        field_specs_text = ""
        if actual_params:
            field_lines = []
            for key, value in actual_params.items():
                value_type = type(value).__name__
                try:
                    example = json.dumps(value)
                except TypeError:
                    example = str(value)
                field_lines.append(f"- {key}: type {value_type}, example {example}")
            field_specs_text = "Field Specifications:\n" + "\n".join(field_lines)
        
        # Build testing requirements based on level
        if testing_level == "Basic":
            testing_requirements = """BASIC TESTING LEVEL - Generate simple and essential test cases only:
            - Focus on FUNCTIONAL TESTS: Valid requests with correct data
            - Include INPUT VALIDATION TESTS: Missing required fields, wrong data types
            - Include WRONG INPUT TESTS: Invalid email format, empty strings, invalid values
            - Include MISSING FIELDS TESTS: Required fields missing
            - Do NOT include: Deep security tests, SQL injection, XSS, load tests, stress tests, header manipulation, brute-force attempts
            - Keep test cases simple and focused on core functionality
            - Target: Generate exactly {target_count} test cases""".format(target_count=target_count)
        else:  # Advanced
            testing_requirements = """ADVANCED TESTING LEVEL - Generate full deep coverage test cases:
            - Include FUNCTIONAL TESTS: Valid requests with correct data
            - Include INPUT VALIDATION TESTS: Missing fields, wrong types, format validation
            - Include NEGATIVE TESTS: Invalid data, boundary values, edge cases
            - Include SECURITY TESTS: SQL injection attempts, XSS payloads, header manipulation
            - Include MALFORMED INPUT TESTS: Invalid JSON structures, encoding issues
            - Include SCHEMA VALIDATION TESTS: Invalid data types, constraint violations
            - Include PERFORMANCE/LOAD TESTS: Large payloads, many concurrent requests
            - Include AUTHENTICATION/AUTHORIZATION ABUSE TESTS: Brute-force attempts, privilege escalation
            - Include EDGE CASES: Empty values, special characters, unicode, extreme values
            - Be thorough and comprehensive in coverage
            - Target: Generate exactly {target_count} test cases""".format(target_count=target_count)
        
        prompt = f"""
        You are an expert API testing specialist. Generate {target_count} diverse and context-specific test cases for the following API endpoint.
        
        API DETAILS:
        Endpoint: {endpoint}
        Method: {method}
        Parameters: {json.dumps(actual_params) if actual_params else "None"}
        Headers: {json.dumps(headers) if headers else "None"}
        {field_specs_text if field_specs_text else ""}
        
        {testing_requirements}
        
        CRITICAL INSTRUCTIONS - READ CAREFULLY:
        
        1. API CONTEXT ANALYSIS:
           - Extract the domain from the endpoint: 
             * If contains "users" → User Management API
             * If contains "posts" → Blog/Content API  
             * If contains "comments" → Comments API
             * If contains "products" → Product Catalog API
             * If contains "orders" → Order Management API
             * If contains "auth" → Authentication API
           - Understand the specific resource being accessed
           - Consider the relationship between resources (e.g., posts → comments)
        
        2. TEST CASE NAMING - BE EXTREMELY SPECIFIC:
           - NEVER use generic names like "Valid Request", "Invalid Data", "Missing Field"
           - ALWAYS include the specific resource and action:
             * "Valid User Creation with Email and Name" (not "Valid Request")
             * "Missing Email Field in User Registration" (not "Missing Field") 
             * "Invalid Email Format in User Creation" (not "Invalid Format")
             * "Valid Comment Creation for Post ID 1" (not "Valid Request")
             * "Missing PostId in Comment Retrieval" (not "Missing Field")
        
        3. CONTEXT-SPECIFIC PARAMETERS:
           - Use the actual parameter names provided
           - Create realistic test values based on the API domain
           - For user APIs: use realistic names, emails, roles
           - For post APIs: use realistic titles, content, author info
           - For comment APIs: use realistic comment text, user references
        
        4. METHOD-AWARE TESTING:
           - GET: Focus on retrieval, filtering, pagination, sorting
           - POST: Focus on creation, validation, required fields, duplicates
           - PUT/PATCH: Focus on updates, partial updates, invalid updates
           - DELETE: Focus on resource removal, non-existent resources
        
        5. REALISTIC ERROR SCENARIOS:
           - Reference actual business rules for this API type
           - Use domain-specific validation (email format, username constraints, etc.)
           - Consider relationships between resources
        
        EXAMPLES FOR DIFFERENT APIS:
        
        User API (POST /api/users):
        - "Valid User Registration with Email and Password"
        - "Missing Email Address in User Creation"
        - "Invalid Email Format in User Registration"
        - "Duplicate Email Address Registration Attempt"
        
        Comments API (GET /posts/1/comments):
        - "Valid Comment Retrieval for Post ID 1"
        - "Missing PostId Parameter in Comment Query"
        - "Invalid PostId Format in Comment Request"
        - "Empty Comment List for Valid Post"
        
        Product API (PUT /api/products/123):
        - "Valid Product Update with Price and Name"
        - "Missing Product Name in Update Request"
        - "Invalid Price Format in Product Update"
        - "Non-Existent Product ID Update Attempt"
        
        Generate test cases in JSON format:
        {{
            "test_cases": [
                {{
                    "name": "EXTREMELY SPECIFIC test case name mentioning the exact resource and action",
                    "type": "valid|invalid|missing_fields|boundary|edge_case|security|malformed|authentication",
                    "method": "{method}",
                    "endpoint": "{endpoint}",
                    "parameters": {{"use_actual_param_names": "with_realistic_values"}},
                    "headers": {{"Content-Type": "application/json"}},
                    "expected_status": 200,
                    "description": "Specific description explaining what this test validates for this particular API endpoint"
                }}
            ]
        }}
        
        REMEMBER: Each test case must be UNIQUE to this specific endpoint and use domain-specific terminology!
        """
        
        return prompt
    
    def _sanitize_endpoint(self, url: str) -> str:
        """Remove HTTP method prefix from URL if present"""
        if not url:
            return url
        url = url.strip()
        # Remove common HTTP method prefixes (case-insensitive)
        methods = ["GET ", "POST ", "PUT ", "DELETE ", "PATCH ", "HEAD ", "OPTIONS "]
        for method in methods:
            if url.upper().startswith(method.upper()):
                url = url[len(method):].strip()
        return url
    
    def _parse_response(self, response: str, endpoint: str, method: str, max_test_cases: Optional[int] = None):
        """Parse LLM response and extract test cases"""
        try:
            # Try to extract JSON from the response
            response_text = str(response)
            
            # Remove markdown code blocks if present
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            # Clean up JavaScript syntax that might be in the JSON
            def replace_repeat(match):
                char = match.group(1).strip('"\'')
                count = int(match.group(2))
                return json.dumps(char * count)
            
            response_text = re.sub(r'"([^"]+)"\.repeat\((\d+)\)', replace_repeat, response_text)
            response_text = re.sub(r"'([^']+)'\.repeat\((\d+)\)", replace_repeat, response_text)
            
            # Parse JSON
            data = json.loads(response_text)
            test_cases = data.get("test_cases", [])
            
            # Validate and filter test cases
            filtered_test_cases = []
            for test_case in test_cases:
                # Ensure endpoint is set from the original endpoint if empty
                if not test_case.get("endpoint"):
                    test_case["endpoint"] = endpoint
                # Ensure method is uppercase
                if test_case.get("method"):
                    test_case["method"] = test_case["method"].upper()
                
                filtered_test_cases.append(test_case)
            
            # Limit test cases if max_test_cases is provided
            if max_test_cases and len(filtered_test_cases) > max_test_cases:
                filtered_test_cases = filtered_test_cases[:max_test_cases]
            
            return filtered_test_cases
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error parsing JSON response: {e}")
            print(f"Response was: {response[:500]}...")
            # Return a default valid test case
            return [{
                "name": "Default Valid Test Case",
                "type": "valid",
                "method": method,
                "endpoint": endpoint,
                "parameters": {},
                "headers": {},
                "expected_status": 200,
                "description": "Default test case"
            }]
