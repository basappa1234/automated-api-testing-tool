
import sys
import asyncio
import uvicorn
import os

# Set policy explicitly before anything else
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if __name__ == "__main__":
    # We need to run uvicorn with the factory or string to allow reload, 
    # but we must ensure the loop is set correctly in the reloader process too.
    # Passing loop="asyncio" to uvicorn usually makes it use the installed policy.
    
    print(f"Starting server with event loop policy: {asyncio.get_event_loop_policy()}")
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=False, 
        loop="asyncio"
    )
