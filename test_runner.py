import os
import asyncio
from google.adk.agents.llm_agent import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

# Let's import the types module
try:
    from google.adk import types
    print("Imported types from google.adk")
except ImportError:
    try:
        from google.genai import types
        print("Imported types from google.genai")
    except ImportError:
        import google.genai.types as types
        print("Imported types from google.genai.types")

async def main():
    print("GEMINI_API_KEY present:", "GEMINI_API_KEY" in os.environ)

    # Define a simple agent
    agent = Agent(
        model="gemini-2.5-flash",
        name="test_agent",
        instruction="Greet the user and tell them your name."
    )

    # Initialize Session Service and Runner
    session_service = InMemorySessionService()
    runner = Runner(
        app_name="test_app",
        agent=agent,
        session_service=session_service,
    )

    # Create a session
    session = await session_service.create_session(user_id="user_123", app_name="test_app")
    print("Session created:", session.id)

    # Prepare user content
    msg = types.Content(
        role="user",
        parts=[types.Part.from_text(text="Hello agent!")]
    )

    # Run a message
    try:
        events_gen = runner.run(
            user_id="user_123",
            session_id=session.id,
            new_message=msg
        )
        print("runner.run returned type:", type(events_gen))
        
        # If it's a coroutine, we await it.
        if asyncio.iscoroutine(events_gen):
            events = await events_gen
            print("Awaited runner.run:", events)
        else:
            for ev in events_gen:
                print("Sync Event:", ev, type(ev))
                # Let's try to inspect event properties
                print("Event fields:", dir(ev))
                if hasattr(ev, "content"):
                    print("Event content:", ev.content)
                    
    except Exception as e:
        print("Execution failed:", e)

if __name__ == "__main__":
    asyncio.run(main())
