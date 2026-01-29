#!/usr/bin/env python3
"""
FastAPI Backend for API Test Tool
Provides endpoints for test case generation using TestCaseAgent
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional, Any, Union
import os
import asyncio
import httpx
import time
from dotenv import load_dotenv
import sys

# Set Windows Event Loop Policy for Playwright
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Load environment variables
load_dotenv()

# Import agents
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from agents.test_case_agent import TestCaseAgent
from agents.execution_agent import ExecutionAgent
from agents.ui_test_agent import UITestAgent
from agents.ui_test_generator_agent import UITestGeneratorAgent
from database import init_db, save_test_result, get_all_history, delete_history_item, clear_all_history

app = FastAPI(title="API Test Tool Backend", version="1.0.0")

# Initialize DB on module load (for when running via uvicorn command directly)
try:
    init_db()
except Exception as e:
    print(f"Warning: Could not initialize database: {e}")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000", "*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    print("🚀 Server starting up...")
    print("Registered routes:")
    for route in app.routes:
        print(f" - {route.path} [{route.methods}]")

# Pydantic models for request/response
class TestCaseRequest(BaseModel):
    endpoint: str
    method: str
    parameters: Optional[Dict] = None
    headers: Optional[Dict] = None
    testing_level: str = "Basic"
    max_test_cases: Optional[int] = None

class TestCaseResponse(BaseModel):
    success: bool
    test_cases: List[Dict]
    message: str
    total_generated: int

class TestExecutionResult(BaseModel):
    name: str
    type: str
    expected_status: Optional[int] = None
    actual_status: Optional[int] = None
    status: str  # 'pass', 'fail', 'warning'
    response_time: float
    response_body: Optional[Union[Dict, List]]
    error_message: Optional[str]
    selector: Optional[str] = None
    value: Optional[str] = None

class TestExecutionResponse(BaseModel):
    success: bool
    results: List[TestExecutionResult]
    summary: Dict[str, int]
    main_api_response: Optional[Union[Dict, List]]
    main_api_status: int
    main_response_time: float
    message: str


class UIAction(BaseModel):
    type: str # click, fill, wait, navigate
    selector: Optional[str] = None
    value: Optional[str] = None
    wait_after: Optional[float] = None

class UIExpectation(BaseModel):
    type: str # visible, text, url
    selector: Optional[str] = None
    value: Optional[str] = None

class UITestRequest(BaseModel):
    url: str
    actions: List[UIAction] = []
    expectations: List[UIExpectation] = []
    name: Optional[str] = "UI Test"

class UITestResponse(BaseModel):
    success: bool
    result: Dict

# Initialize agents
test_agent = None
execution_agent = None
ui_agent = None
ui_generator = None

try:
    test_agent = TestCaseAgent()
    execution_agent = ExecutionAgent()
    ui_agent = UITestAgent()
    ui_generator = UITestGeneratorAgent()
    print("✅ All agents initialized successfully")
except ValueError as e:
    print(f"❌ Error initializing TestCaseAgent: {e}")
    test_agent = None
    execution_agent = None

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "API Test Tool Backend is running", "agent_status": "ready" if test_agent else "error"}

@app.post("/generate-test-cases", response_model=TestCaseResponse)
async def generate_test_cases(request: TestCaseRequest):
    """Generate test cases based on API endpoint and testing level"""
    
    if not test_agent:
        raise HTTPException(status_code=500, detail="TestCaseAgent not initialized. Check GROQ_API_KEY.")
    
    try:
        # Validate testing level
        if request.testing_level not in ["Basic", "Advanced"]:
            request.testing_level = "Basic"
        
        print(f"Generating test cases for: {request.endpoint} ({request.method}) - Level: {request.testing_level}")
        
        # Generate test cases
        test_cases = test_agent.generate_test_cases(
            endpoint=request.endpoint,
            method=request.method,
            parameters=request.parameters,
            headers=request.headers,
            max_test_cases=request.max_test_cases,
            testing_level=request.testing_level
        )
        
        print(f"Generated {len(test_cases)} test cases")
        
        # If no test cases generated, return error instead of using fallback
        if len(test_cases) == 0:
            print("No test cases generated - LLM may be rate limited")
            raise HTTPException(
                status_code=429, 
                detail="Unable to generate test cases due to rate limit. Please try again later."
            )
        
        return TestCaseResponse(
            success=True,
            test_cases=test_cases,
            message=f"Successfully generated {len(test_cases)} {request.testing_level} test cases",
            total_generated=len(test_cases)
        )
        
    except Exception as e:
        print(f"Error generating test cases: {str(e)}")
        print(f"Full error details: {type(e).__name__}: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error generating test cases: {str(e)}")

@app.post("/execute-test-cases", response_model=TestExecutionResponse)
async def execute_test_cases(request: TestCaseRequest):
    """Execute test cases in parallel using ExecutionAgent"""
    
    if not test_agent or not execution_agent:
        raise HTTPException(status_code=500, detail="Agents not initialized. Check GROQ_API_KEY.")
    
    try:
        # Validate testing level
        if request.testing_level not in ["Basic", "Advanced"]:
            request.testing_level = "Basic"
        
        print(f"Generating and executing test cases for: {request.endpoint} ({request.method}) - Level: {request.testing_level}")
        
        # Generate test cases
        test_cases = test_agent.generate_test_cases(
            endpoint=request.endpoint,
            method=request.method,
            parameters=request.parameters,
            headers=request.headers,
            max_test_cases=request.max_test_cases,
            testing_level=request.testing_level
        )
        
        if len(test_cases) == 0:
            raise HTTPException(
                status_code=429, 
                detail="Groq API rate limit reached. Daily token limit (100,000) has been exhausted. Please try again tomorrow or upgrade your Groq plan."
            )
        
        print(f"Generated {len(test_cases)} test cases, executing in parallel...")
        
        # Execute test cases using execution agent (use async method directly)
        execution_results = await execution_agent.execute_test_cases(
            test_cases=test_cases,
            endpoint=request.endpoint,
            method=request.method,
            base_headers=request.headers or {},
            base_params=request.parameters or {},
            max_concurrent=10
        )
        
        # Convert execution results to TestExecutionResult format
        results = []
        for result in execution_results:
            status = result.get("status", "fail")
            
            expected = result.get("expected_status", 0)
            actual = result.get("actual_status", 0)
            test_name = result.get("test_name", "Test")
            response_body = result.get("response_body")
            
            # Helper to safely extract error text from response body
            api_error_msg = None
            if isinstance(response_body, dict):
                # Common error fields in APIs
                api_error_msg = response_body.get('error') or response_body.get('message') or response_body.get('detail')
            elif isinstance(response_body, str):
                api_error_msg = response_body[:50] + "..." if len(response_body) > 50 else response_body

            # Generate smart, context-aware messages
            if status == "pass":
                message = "✔ Test Passed"
            elif status == "warning":
                 message = f"⚠ Status Mismatch: Expected {expected}, got {actual}"
            else:  # fail
                if actual == 0:
                    message = "❌ Connection Error: Could not reach API"
                
                # Case 1: Positive Test Failed (Expected Success, Got Error)
                # We sent valid data, but API rejected it. The REASON is likely in the response body.
                elif expected < 300 and actual >= 400:
                    if api_error_msg:
                        message = f"❌ Request Rejected: API returned '{api_error_msg}'"
                    else:
                        message = f"❌ Functional Failure: API rejected valid request ({actual})"

                # Case 2: Negative Test Failed (Expected Error, Got Success) - SECURITY ISSUE
                # We sent bad data (described in test_name), but API accepted it.
                elif expected >= 400 and actual < 300:
                    # Simplify test name for the message if possible, or just use it.
                    # e.g. test_name="Missing Username Field" -> Message="API failed to validate: Missing Username Field"
                    message = f"❌ Security Gap: API accepted request despite '{test_name}'"
                
                # Case 3: Status Mismatch (e.g. Expected 400, Got 500)
                else:
                    if api_error_msg:
                         message = f"❌ Unexpected Behavior: Expected {expected}, got {actual} ('{api_error_msg}')"
                    else:
                         message = f"❌ Status Mismatch: Expected {expected}, got {actual}"

            results.append(TestExecutionResult(
                name=result.get("test_name", "Unnamed Test"),
                type=result.get("test_type", "unknown"),
                expected_status=result.get("expected_status", 200),
                actual_status=result.get("actual_status", 0),
                status=status,
                response_time=result.get("response_time", 0.0),
                response_body=result.get("response_body"),
                error_message=message
            ))
        
        # Calculate summary
        passed = len([r for r in results if r.status == 'pass'])
        failed = len([r for r in results if r.status == 'fail'])
        warnings = len([r for r in results if r.status == 'warning'])
        
        summary = {
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "warnings": warnings
        }
        
        # Get main API response
        main_api_response = None
        main_api_status = 200
        main_response_time = 0
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                start_time = time.time()
                
                if request.method.upper() == 'GET':
                    response = await client.get(request.endpoint, headers=request.headers, params=request.parameters)
                elif request.method.upper() == 'POST':
                    response = await client.post(request.endpoint, headers=request.headers, json=request.parameters)
                elif request.method.upper() == 'PUT':
                    response = await client.put(request.endpoint, headers=request.headers, json=request.parameters)
                elif request.method.upper() == 'DELETE':
                    response = await client.delete(request.endpoint, headers=request.headers, params=request.parameters)
                else:
                    response = await client.get(request.endpoint, headers=request.headers, params=request.parameters)
                
                main_response_time = (time.time() - start_time) * 1000
                main_api_status = response.status_code
                
                try:
                    if response.headers.get('content-type', '').startswith('application/json'):
                        main_api_response = response.json()
                    else:
                        main_api_response = {"raw_response": response.text}
                except:
                    main_api_response = {"raw_response": response.text}
                    
        except Exception as e:
            print(f"Main API call error: {e}")
            main_api_response = {"error": str(e)}
            main_api_status = 0
        

        
        # Save to database
        try:
            save_test_result(
                endpoint=request.endpoint,
                method=request.method,
                testing_level=request.testing_level,
                summary=summary,
                test_cases=[r.dict() for r in results]
            )
            print("✅ Test results saved to database")
        except Exception as e:
            print(f"❌ Error saving to database: {e}")
            
        return TestExecutionResponse(
            success=True,
            results=results,
            summary=summary,
            main_api_response=main_api_response,
            main_api_status=main_api_status,
            main_response_time=main_response_time,
            message=f"Successfully executed {len(results)} test cases in parallel"
        )
        
    except Exception as e:
        print(f"Error executing test cases: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error executing test cases: {str(e)}")

@app.post("/execute-ui-test", response_model=UITestResponse)
async def execute_ui_test(request: UITestRequest):
    """Execute a single UI test case using Playwright"""
    if not ui_agent:
        raise HTTPException(status_code=500, detail="UITestAgent not initialized.")
    
    try:
        print(f"Executing UI Test: {request.name} on {request.url}")
        
        test_case_dict = {
            "name": request.name,
            "url": request.url,
            "actions": [a.dict() for a in request.actions],
            "expectations": [e.dict() for e in request.expectations]
        }
        
        result = await ui_agent.execute_ui_test(test_case_dict)
        
        return UITestResponse(
            success=result["status"] == "pass",
            result=result
        )
    except Exception as e:
        print(f"Error executing UI test: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error executing UI test: {str(e)}")

class UIAGenRequest(BaseModel):
    url: str
    testing_level: str = "Basic"

@app.post("/execute-ai-ui-tests", response_model=TestExecutionResponse)
async def execute_ai_ui_tests(request: UIAGenRequest):
    """Generate and execute UI tests using AI"""
    if not ui_generator or not ui_agent:
        raise HTTPException(status_code=500, detail="Agents not initialized")

    try:
        print(f"Generating UI tests for {request.url} ({request.testing_level})")
        
        # 1. Generate Tests
        max_tests = 8 if request.testing_level == "Basic" else 20
        test_cases = await ui_generator.generate_ui_tests(request.url, request.testing_level, max_tests)
        
        print(f"Generated {len(test_cases)} UI test cases")
        
        # 2. Execute Tests with Limited Concurrency for optimal performance
        print("Executing UI tests with limited concurrency...")
        
        # Limit concurrent browser instances to prevent resource exhaustion
        semaphore = asyncio.Semaphore(5)  # Max 5 concurrent tests
        
        async def execute_with_semaphore(tc):
            async with semaphore:
                res = await ui_agent.execute_ui_test(tc)
                status_code = res.get("status_code")
                
                return TestExecutionResult(
                    name=res.get("test_name"),
                    type="ui_test",
                    expected_status=200 if status_code else None, 
                    actual_status=status_code,
                    status=res["status"],
                    response_time=res.get("execution_time", 0),
                    response_body={"logs": res.get("logs")},
                    error_message=res.get("error_message") if res["status"] == "fail" else "✔ Test Passed",
                    selector=res.get("selector"),
                    value=res.get("value")
                )
        
        # Execute all tests with controlled concurrency
        results = await asyncio.gather(*[execute_with_semaphore(tc) for tc in test_cases])
        results = list(results)
            
        # 3. Summary
        passed = len([r for r in results if r.status == 'pass'])
        failed = len([r for r in results if r.status == 'fail'])
        summary = {"total": len(results), "passed": passed, "failed": failed, "warnings": 0}
            
        # Save to database
        try:
            save_test_result(
                endpoint=request.url,
                method="UI-TEST",
                testing_level=request.testing_level,
                summary=summary,
                test_cases=[r.dict() for r in results]
            )
            print("✅ UI Test results saved to database")
        except Exception as e:
            print(f"❌ Error saving UI test to database: {e}")

        return TestExecutionResponse(
            success=True,
            results=results,
            summary=summary,
            main_api_response={"message": "UI Automation Completed"},
            main_api_status=200,
            main_response_time=0,
            message=f"Executed {len(results)} UI tests"
        )

    except Exception as e:
         print(f"Error during AI UI execution: {e}")
         raise HTTPException(status_code=500, detail=str(e))

@app.get("/testing-levels")
async def get_testing_levels():
    """Get available testing levels"""
    return {
        "levels": [
            {"name": "Basic", "description": "Essential test cases for core functionality"},
            {"name": "Advanced", "description": "Comprehensive test cases including edge cases and security"}
        ]
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "agent_ready": test_agent is not None,
        "ui_agent_ready": ui_agent is not None,
        "version": "1.0.0"
    }

@app.get("/history")
async def get_history():
    """Get test history"""
    try:
        history = get_all_history()
        return {"success": True, "history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching history: {str(e)}")

@app.delete("/history")
async def clear_history():
    """Clear all test history"""
    try:
        count = clear_all_history()
        return {"success": True, "message": f"Cleared {count} history items"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing history: {str(e)}")

@app.delete("/history/{item_id}")
async def delete_history(item_id: int):
    """Delete specific history item"""
    try:
        success = delete_history_item(item_id)
        if not success:
            raise HTTPException(status_code=404, detail="History item not found")
        return {"success": True, "message": "Item deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting item: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    # Initialize database on startup
    from database import init_db
    init_db()
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
