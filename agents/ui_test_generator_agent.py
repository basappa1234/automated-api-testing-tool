"""
UITestGeneratorAgent: Generates UI automation test cases using Groq API with Playwright-based analysis
"""
from langchain_groq import ChatGroq
from playwright.async_api import async_playwright
import json
import os
import re
from typing import Optional, List, Dict
from dotenv import load_dotenv
from pathlib import Path
import time
import asyncio

# Load .env file from the project root directory
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

class UITestGeneratorAgent:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables")
        
        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            groq_api_key=api_key,
            temperature=0.9,  # Increased for more varied test cases
            top_p=0.95  # Nucleus sampling for additional diversity
        )
        self.max_retries = 3

    async def analyze_page(self, url: str) -> Dict[str, str]:
        """
        Visits the page and extracts a simplified structure for the LLM
        """
        print(f"Analyzing page: {url}")
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                await page.goto(url, timeout=30000)
                
                # Extract simplified DOM structure
                # We focus on interactive elements: inputs, buttons, links
                dom_data = await page.evaluate("""() => {
                    const elements = [];
                    
                    // Helper to get useful attributes
                    const getAttrs = (el) => {
                        const attrs = [];
                        if(el.id) attrs.push('id=' + el.id);
                        if(el.name) attrs.push('name=' + el.name);
                        if(el.type) attrs.push('type=' + el.type);
                        if(el.placeholder) attrs.push('placeholder=' + el.placeholder);
                        if(el.innerText && el.innerText.length < 50) attrs.push('text=' + el.innerText.trim());
                        if(el.className && typeof el.className === 'string') attrs.push('class=' + el.className.split(' ').slice(0,2).join('.'));
                        if(el.tagName === 'A') attrs.push('href=' + el.getAttribute('href'));
                        return attrs.join(', ');
                    };

                    const interactables = document.querySelectorAll('button, input, select, textarea, a');
                    interactables.forEach(el => {
                        if (el.offsetWidth > 0 && el.offsetHeight > 0) { // Visible only
                             elements.push(`<${el.tagName.toLowerCase()} ${getAttrs(el)}>`);
                        }
                    });

                    return {
                        title: document.title,
                        url: window.location.href,
                        elements: elements.slice(0, 100) // Limit to avoid hitting context limits
                    };
                }""")
                
                return dom_data
            except Exception as e:
                print(f"Error analyzing page: {e}")
                return {"title": "Error", "url": url, "elements": []}
            finally:
                await browser.close()
    
    async def generate_ui_tests(self, url: str, testing_level: str = "Basic", max_test_cases: int = 8) -> List[Dict]:
        """
        Generate UI test cases based on page analysis
        """
        # Analyze page first
        page_data = await self.analyze_page(url)
        page_context = f"Title: {page_data.get('title')}\nElements:\n" + "\n".join(page_data.get('elements', []))
        
        return self._generate_llm_ui_tests(url, page_context, max_test_cases, testing_level)

    def _generate_llm_ui_tests(self, url: str, page_context: str, max_test_cases: int, testing_level: str) -> List[Dict]:
        """Generate test cases via LLM"""
        
        print(f"Requesting {max_test_cases} test cases for {testing_level} level")
        prompt = self._build_llm_prompt(url, page_context, max_test_cases, testing_level)
        
        try:
            response_msg = self.llm.invoke(prompt)
            response = getattr(response_msg, 'content', str(response_msg))
            test_cases = self._parse_response(response, url)
            
            print(f"LLM generated {len(test_cases)} test cases")
            
            # Limit
            if len(test_cases) > max_test_cases:
                print(f"Trimming from {len(test_cases)} to {max_test_cases}")
                test_cases = test_cases[:max_test_cases]
            
            print(f"Returning {len(test_cases)} test cases")
            return test_cases
        except Exception as e:
            print(f"LLM Generation Error: {e}")
            return []

    def _build_llm_prompt(self, url: str, page_context: str, target_count: int, testing_level: str) -> str:
        
        import datetime
        import random
        
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        random_seed = random.randint(100000, 999999)
        
        # Rotate focus areas to ensure variety
        focus_areas = [
            "user authentication flows, form validation, and error handling",
            "navigation patterns, page transitions, and link functionality", 
            "input field behaviors, button interactions, and UI responsiveness",
            "edge cases, boundary conditions, and unexpected user inputs",
            "accessibility features, keyboard navigation, and screen reader compatibility",
            "search functionality, filtering options, and data validation"
        ]
        focus = random.choice(focus_areas)
        
        requirements = ""
        if testing_level == "Basic":
            requirements = """- Focus on HAPPY PATHS: Login with valid inputs, navigation to main links.
            - Simple assertions: "Welcome message is visible", "URL changed".
            - Avoid complex negative scenarios."""
        else:
            requirements = """- Include ERROR SCENARIOS: Empty inputs, invalid data formats.
            - Include BOUNDARY TESTS: Max length inputs.
            - Verify validation messages are displayed."""

        return f"""
        You are an expert UI automation engineer using Playwright. 
        Generate {target_count} UNIQUE and CREATIVE UI test scenarios for the following web page.
        
        CRITICAL: You MUST generate COMPLETELY DIFFERENT tests than before!
        - Use varied test names and descriptions
        - Test different user workflows and interactions
        - Be creative and think of edge cases
        - DO NOT repeat previous test scenarios
        
        Random Seed: {random_seed}
        Timestamp: {timestamp}
        Special Focus Area: {focus}

        PAGE CONTEXT:
        URL: {url}
        {page_context}

        TESTING REQUIREMENTS ({testing_level}):
        {requirements}
        - Generate EXACTLY {target_count} test cases.
        
        SELECTOR BEST PRACTICES (CRITICAL):
          1. PREFER stable Playwright locators:
             a) Test IDs: [data-testid="value"] (Best Practice)
             b) Roles: role=button[name="Submit"] (Most Robust)
             c) Labels: label="Email Address" (For Inputs)
             d) Text Engine: text="Sign In"  (For Links/Buttons)
             e) IDs: #element-id
          2. DROPDOWN HANDLING (CRITICAL):
             - NEVER try to type into a dropdown.
             - Action 1: Click the dropdown trigger (e.g. role=combobox or text="Select Method").
             - Action 2: Click the option (e.g. role=option[name="POST"] or text="POST").
          3. AVOID BRITTLE SELECTORS:
             - Placeholders (Values change, labels are stable).
             - Generic classes (.btn, .input).
             - Complex XPath/CSS.
             
          4. WAITING STRATEGY:
             - The agent handles implicit waits.
             - Add explicit 'wait' steps ONLY for long asynchronous processes.

        CRITICAL VALIDATION RULES:
          1. SPA / TAB NAVIGATION:
             - DO NOT check for URL changes if the app is a Single Page App (SPA) unless strictly necessary.
             - INSTEAD, check for VISIBILITY of unique content (e.g. "REST API Testing" heading).
          2. Use UI-BASED interactions only.
          3. DO NOT expect HTTP Status Codes.
          4. If verification is successful, the test PASSES.

        OUTPUT FORMAT (JSON):
        {{
            "test_cases": [
                {{
                    "name": "Change HTTP Method to POST",
                    "url": "{url}",
                    "actions": [
                        {{ "type": "click", "selector": "role=combobox", "value": "" }},
                        {{ "type": "click", "selector": "role=option[name='POST']", "value": "" }},
                        {{ "type": "fill", "selector": "label=Endpoint URL", "value": "https://api.example.com" }}
                    ],
                    "expectations": [
                        {{ "type": "text", "selector": "role=combobox", "value": "POST" }}
                    ]
                }}
            ]
        }}

        selector_strategy_notes: "Use 'label=Name' for inputs and 'role=type[name=Value]' for clickable elements."
        """

    def _parse_response(self, response: str, url: str) -> List[Dict]:
        try:
            # Extract JSON
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            
            data = json.loads(response)
            test_cases = data.get("test_cases", [])
            
            # Sanitize
            for tc in test_cases:
                if "url" not in tc or not tc["url"]:
                    tc["url"] = url
            
            return test_cases
        except Exception as e:
            print(f"JSON Parse Error: {e}")
            # Fallback
            return [{
                "name": "Failed to generate tests",
                "url": url,
                "actions": [],
                "expectations": []
            }]
