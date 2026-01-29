import asyncio
from agents.ui_test_generator_agent import UITestGeneratorAgent

async def test_generator():
    agent = UITestGeneratorAgent()
    url = "https://the-internet.herokuapp.com/login"
    
    print(f"Generating tests for {url}...")
    tests = await agent.generate_ui_tests(url, "Basic", 2)
    
    print("\nGenerated Tests:")
    for t in tests:
        print(f"\nTest: {t.get('name')}")
        print(f"Actions: {len(t.get('actions', []))}")
        print(f"Expectations: {len(t.get('expectations', []))}")
        print(t)

if __name__ == "__main__":
    asyncio.run(test_generator())
