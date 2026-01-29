"""
UITestAgent: Executes UI test cases using Playwright
Handles browser automation, user interactions, and validation
"""
import asyncio
from playwright.async_api import async_playwright, Page
from typing import Dict, List, Optional, Any
import time

class UITestAgent:
    def __init__(self, headless: bool = True):
        self.headless = headless

    def _resolve_selector(self, selector: str, value: Optional[str] = None) -> str:
        """
        Helper to resolve smart selectors based on user input.
        Supports standard Playwright engines and simplified prefixes.
        """
        if not selector:
            return ""
            
        s = selector.strip()
        s_lower = s.lower()
        
        # Already a Playwright engine selector?
        if s_lower.startswith("text=") or s_lower.startswith("id=") or s_lower.startswith("css=") or s_lower.startswith("xpath="):
            return s
            
        # 1. Label Selector: label=Email Address -> internal:label="Email Address"
        if s_lower.startswith("label="):
            label_text = s[6:] # Strip "label="
            # Escape quotes if needed, simplified for now
            return f'internal:label="{label_text}"'

        # 2. Role Selector: role=button[name="Submit"] -> internal:role=button[name="Submit"]
        if s_lower.startswith("role="):
            # Playwright supports internal:role directly if formatted like CSS attribute syntax
            # We assume LLM generates: role=type[name="Value"]
            # We need to prepend 'internal:' 
            return f"internal:{s}"
            
        # Legacy/Simple mappings
        if s_lower == "text" and value:
            return f"text={value}"
        elif s_lower == "id" and value:
            return f"#{value}"
        
        return selector

    async def execute_ui_test(self, test_case: Dict) -> Dict:
        """
        Executes a UI test case using Playwright.
        
        Args:
           test_case: Dictionary containing test details
        """
        url = test_case.get("url")
        actions = test_case.get("actions", [])
        expectations = test_case.get("expectations", [])
        test_name = test_case.get("name", "Unnamed UI Test")
        
        start_time = time.time()
        logs = []
        status = "pass"
        error_message = None
        last_selector = None
        last_value = None
        
        async with async_playwright() as p:
            # Launch browser
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context()
            page = await context.new_page()
            
            nav_status = 0
            try:
                # 1. Navigation with robust wait
                logs.append(f"Navigating to {url}")
                try:
                    response = await page.goto(url, timeout=60000, wait_until="domcontentloaded")
                    if response:
                        nav_status = response.status
                    
                    # Wait for network idle to ensure initial requests finish
                    try:
                        await page.wait_for_load_state("networkidle", timeout=10000)
                    except:
                        logs.append("⚠ Network idle timeout (non-critical), proceeding...")
                        
                except Exception as e:
                    raise Exception(f"Navigation failed: {str(e)}")
                
                # 2. Perform Actions
                for action in actions:
                    act_type = action.get("type")
                    raw_selector = action.get("selector")
                    value = action.get("value")
                    
                    selector = self._resolve_selector(raw_selector, value)
                    last_selector = selector
                    last_value = value
                    
                    logs.append(f"Action: {act_type} on '{selector}'")
                    
                    try:
                        if act_type == "click":
                            # Robust Click Strategy
                            # A. Wait for selector to be attached (30s)
                            handle = page.locator(selector).first
                            await handle.wait_for(state='attached', timeout=30000)
                            
                            # B. Scroll into view
                            await handle.scroll_into_view_if_needed()
                            
                            # C. Wait for visible and enabled
                            await handle.wait_for(state='visible', timeout=30000)
                            
                            # D. Check if enabled (optional, but good practice)
                            is_enabled = await handle.is_enabled()
                            if not is_enabled:
                                logs.append(f"⚠ Element '{selector}' is disabled, attempting force click...")
                            
                            # E. Click with retry
                            try:
                                await handle.click(timeout=10000)
                                logs.append(f"✓ Clicked '{selector}'")
                            except Exception as click_err:
                                logs.append(f"⚠ Normal click failed ({str(click_err)}). Retrying with force...")
                                await handle.click(force=True, timeout=10000)
                                logs.append(f"✓ Force clicked '{selector}'")
                                
                        elif act_type == "fill":
                            handle = page.locator(selector).first
                            await handle.wait_for(state='visible', timeout=30000)
                            await handle.fill(value, timeout=10000)
                            logs.append(f"✓ Filled '{selector}'")
                            
                        elif act_type == "wait":
                            # If selector provided, wait for it. Else sleep.
                            if selector:
                                await page.wait_for_selector(selector, state='visible', timeout=30000)
                            elif action.get("wait_after"):
                                # Just sleep is handled in common block below, but if explicit wait action:
                                pass
                            
                        elif act_type == "navigate":
                            await page.goto(value, timeout=60000)
                            
                    except Exception as action_error:
                        error_msg = f"Action '{act_type}' failed on '{selector}': {str(action_error)}"
                        logs.append(f"✗ {error_msg}")
                        # Screenshot on failure
                        # await page.screenshot(path=f"fail_{int(time.time())}.png")
                        raise Exception(error_msg)
                    
                    # Common wait after action
                    wait_time = action.get("wait_after", 0.5) # Default 500ms between steps
                    if wait_time > 0:
                        await asyncio.sleep(wait_time)
                
                # Verify Expectations
                for expectation in expectations:
                    exp_type = expectation.get("type")
                    raw_selector = expectation.get("selector")
                    value = expectation.get("value")
                    
                    selector = self._resolve_selector(raw_selector, value)
                    logs.append(f"Verifying: {exp_type} {selector if selector else ''}")
                    
                    try:
                        if exp_type == "visible":
                            # Wait for element to become visible (implicit wait)
                            await page.wait_for_selector(selector, state='visible', timeout=5000)
                                
                        elif exp_type == "text":
                            # If selector is provided, check text inside that element
                            if not selector or selector == 'body':
                                # Check page content with retries
                                found = False
                                for _ in range(5):
                                    content = await page.content()
                                    if value in content:
                                        found = True
                                        break
                                    await asyncio.sleep(0.5)
                                if not found:
                                    raise AssertionError(f"Expected text '{value}' not found in page content")
                            else:
                                # Wait for element then check text
                                await page.wait_for_selector(selector, state='visible', timeout=5000)
                                text = await page.text_content(selector)
                                if value not in text:
                                    # Retry once after short delay
                                    await asyncio.sleep(1)
                                    text = await page.text_content(selector)
                                    if value not in text:
                                        raise AssertionError(f"Expected text '{value}' not found in {selector} (Got '{text}')")
                                
                        elif exp_type == "url":
                            # Wait for URL to change/match
                            start = time.time()
                            matched = False
                            current_url = page.url
                            while time.time() - start < 5:
                                current_url = page.url
                                if value in current_url:
                                    matched = True
                                    break
                                await asyncio.sleep(0.5)
                            
                            if not matched:
                                raise AssertionError(f"Expected URL to contain '{value}', got '{current_url}'")
                                
                    except Exception as e:
                        # Re-raise as assertion error if it's a timeout, to capture the message
                        if "Timeout" in str(e):
                             raise AssertionError(f"Timeout waiting for {exp_type} expectation: {selector}")
                        raise e
            
            except Exception as e:
                status = "fail"
                error_body = str(e)
                error_message = error_body
                logs.append(f"Error: {error_body}")
                
                # Categorize error
                if "Timeout" in error_body:
                    error_message = f"Timeout: {error_body}"
                elif "Target closed" in error_body:
                    error_message = "Browser closed unexpectedly"
                elif "is not visible" in error_body:
                     error_message = f"Element not visible: {last_selector}"
                
                # Screenshot capture would go here
                
            finally:
                await browser.close()
                
        execution_time = (time.time() - start_time) * 1000
        
        return {
            "test_name": test_name,
            "status": status,
            "status_code": nav_status,
            "execution_time": execution_time,
            "logs": logs,
            "error_message": error_message,
            "selector": last_selector,
            "value": last_value
        }
