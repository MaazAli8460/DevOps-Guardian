try:
    from google.adk.agents.llm_agent import Agent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    print("All ADK imports successful!")
except Exception as e:
    print("Import error:", e)
