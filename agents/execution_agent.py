"""
ExecutionAgent: Executes test cases using httpx with comprehensive validation and parallel execution
"""
import asyncio
import httpx
import json
import os
import time
from dotenv import load_dotenv
from typing import List, Dict, Optional, Any
from pathlib import Path

# Load .env file from the project root directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Import validators
import sys
sys.path.append(str(Path(__file__).parent.parent))
from validators.response_validator import ResponseValidator
from validators.input_validator import InputValidator
from validators.schema_validator import SchemaValidator


class ExecutionAgent:
    def __init__(self, enable_performance_tests: bool = True):
        """
        Initialize ExecutionAgent with optional performance testing
        
        Args:
            enable_performance_tests: Enable performance testing
        """
        self.response_validator = ResponseValidator()
        self.input_validator = InputValidator()
        self.schema_validator = SchemaValidator()
        self.enable_performance_tests = enable_performance_tests
        
        # Performance thresholds (in seconds)
        self.performance_thresholds = {
            "excellent": 0.5,
            "good": 1.0,
            "acceptable": 2.0,
            "slow": 5.0
        }
    
    async def execute_test_cases(self, test_cases: List[Dict], endpoint: str, method: str, 
                              base_headers: Dict = None, base_params: Dict = None, 
                              max_concurrent: int = 10) -> List[Dict]:
        """
        Execute all test cases in parallel using httpx and return results
        
        Args:
            test_cases: List of test case dictionaries
            endpoint: Base API endpoint URL
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            base_headers: Base headers for all requests
            base_params: Base parameters for all requests
            max_concurrent: Maximum number of concurrent requests (default: 10)
            
        Returns:
            List of execution results with status, response_code, etc.
        """
        if base_headers is None:
            base_headers = {}
        if base_params is None:
            base_params = {}
            
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create tasks for parallel execution
            tasks = [
                self._execute_single_test_async(
                    client, test_case, endpoint, method, base_headers, base_params
                )
                for test_case in test_cases
            ]
            
            # Execute all tasks concurrently and gather results
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out exceptions and format results
            formatted_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    # Handle execution errors
                    test_case = test_cases[i]
                    formatted_results.append({
                        "test_name": test_case.get("name", "Unnamed Test"),
                        "test_type": test_case.get("type", "unknown"),
                        "status": "fail",
                        "response_code": 0,
                        "response_time": 0.0,
                        "response_body": None,
                        "error_message": str(result),
                        "expected_status": test_case.get("expected_status", 200),
                        "actual_status": 0,
                        "validation_results": {},
                        "performance_rating": "unknown"
                    })
                else:
                    formatted_results.append(result)
            
            return formatted_results

    async def _execute_single_test_async(self, client: httpx.AsyncClient, test_case: Dict, 
                                        endpoint: str, method: str, base_headers: Dict, 
                                        base_params: Dict) -> Dict:
        """
        Execute a single test case asynchronously using httpx
        
        Args:
            client: httpx async client
            test_case: Single test case dictionary
            endpoint: API endpoint URL
            method: HTTP method
            base_headers: Base headers
            base_params: Base parameters
            
        Returns:
            Dictionary with test execution results
        """
        start_time = time.time()
        
        try:
            # Merge base headers/parameters with test case specific ones
            headers = {**base_headers, **test_case.get('headers', {})}
            params = {**base_params, **test_case.get('parameters', {})}
            
            # Prepare request based on method
            if method.upper() == 'GET':
                response = await client.get(endpoint, headers=headers, params=params)
            elif method.upper() == 'POST':
                response = await client.post(endpoint, headers=headers, json=params)
            elif method.upper() == 'PUT':
                response = await client.put(endpoint, headers=headers, json=params)
            elif method.upper() == 'DELETE':
                response = await client.delete(endpoint, headers=headers, params=params)
            elif method.upper() == 'PATCH':
                response = await client.patch(endpoint, headers=headers, json=params)
            else:
                response = await client.get(endpoint, headers=headers, params=params)
            
            response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            # Parse response body
            try:
                if response.headers.get('content-type', '').startswith('application/json'):
                    response_body = response.json()
                else:
                    response_body = {"raw_response": response.text}
            except:
                response_body = {"raw_response": response.text}
            
            # Determine test status
            expected_status = test_case.get('expected_status', 200)
            actual_status = response.status_code
            
            if actual_status == expected_status:
                status = 'pass'
            elif actual_status >= 400:
                status = 'fail'
            else:
                status = 'warning'
            
            # Perform validations
            validation_results = {}
            try:
                # Response validation
                if self.response_validator:
                    validation_results['response'] = self.response_validator.validate_response(
                        response, test_case.get('validation_rules', {})
                    )
                
                # Input validation
                if self.input_validator and params:
                    validation_results['input'] = self.input_validator.validate_input(
                        params, test_case.get('input_schema', {})
                    )
                
                # Schema validation
                if self.schema_validator and response_body:
                    validation_results['schema'] = self.schema_validator.validate_schema(
                        response_body, test_case.get('response_schema', {})
                    )
            except Exception as e:
                validation_results['error'] = str(e)
            
            # Performance rating
            performance_rating = "unknown"
            if self.enable_performance_tests:
                response_time_seconds = response_time / 1000
                if response_time_seconds <= self.performance_thresholds["excellent"]:
                    performance_rating = "excellent"
                elif response_time_seconds <= self.performance_thresholds["good"]:
                    performance_rating = "good"
                elif response_time_seconds <= self.performance_thresholds["acceptable"]:
                    performance_rating = "acceptable"
                elif response_time_seconds <= self.performance_thresholds["slow"]:
                    performance_rating = "slow"
                else:
                    performance_rating = "very_slow"
            
            return {
                "test_name": test_case.get("name", "Unnamed Test"),
                "test_type": test_case.get("type", "unknown"),
                "status": status,
                "response_code": actual_status,
                "response_time": response_time,
                "response_body": response_body,
                "error_message": None,
                "expected_status": expected_status,
                "actual_status": actual_status,
                "validation_results": validation_results,
                "performance_rating": performance_rating,
                "test_description": test_case.get("description", ""),
                "headers_used": headers,
                "parameters_used": params
            }
            
        except httpx.TimeoutException:
            response_time = (time.time() - start_time) * 1000
            return {
                "test_name": test_case.get("name", "Unnamed Test"),
                "test_type": test_case.get("type", "unknown"),
                "status": "fail",
                "response_code": 0,
                "response_time": response_time,
                "response_body": None,
                "error_message": "Request timeout",
                "expected_status": test_case.get("expected_status", 200),
                "actual_status": 0,
                "validation_results": {},
                "performance_rating": "timeout"
            }
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            return {
                "test_name": test_case.get("name", "Unnamed Test"),
                "test_type": test_case.get("type", "unknown"),
                "status": "fail",
                "response_code": 0,
                "response_time": response_time,
                "response_body": None,
                "error_message": str(e),
                "expected_status": test_case.get("expected_status", 200),
                "actual_status": 0,
                "validation_results": {},
                "performance_rating": "error"
            }

    def execute_test_cases_sync(self, test_cases: List[Dict], endpoint: str, method: str,
                               base_headers: Dict = None, base_params: Dict = None,
                               max_concurrent: int = 10) -> List[Dict]:
        """
        Synchronous wrapper for execute_test_cases
        
        Args:
            test_cases: List of test case dictionaries
            endpoint: Base API endpoint URL
            method: HTTP method
            base_headers: Base headers for all requests
            base_params: Base parameters for all requests
            max_concurrent: Maximum number of concurrent requests
            
        Returns:
            List of execution results
        """
        return asyncio.run(self.execute_test_cases(
            test_cases, endpoint, method, base_headers, base_params, max_concurrent
        ))
