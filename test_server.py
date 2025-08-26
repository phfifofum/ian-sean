#!/usr/bin/env python3
"""
Minimal test server to verify endpoints work without full service initialization
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Test Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "test_server_running", "message": "Minimal test server"}

@app.get("/health")
async def health():
    return {"status": "healthy", "message": "Test server is running"}

@app.post("/api/agents/news")
async def test_news_agent(query: str, agent_type: str, days_back: int = 2, style: str = "professional"):
    return {
        "success": True,
        "message": f"Test response for {agent_type} agent",
        "query": query,
        "agent_type": agent_type,
        "result": {
            "test": True,
            "content": f"This is a test response for '{query}' using {agent_type} agent"
        }
    }

@app.post("/api/agents/kyc")
async def test_kyc_agent():
    return {
        "success": True,
        "message": "Test KYC response",
        "compliance_response": {
            "response": "This is a test compliance response",
            "confidence_score": 0.95
        }
    }

@app.post("/api/customers/create")
async def test_customer_create():
    return {
        "success": True,
        "message": "Test customer creation",
        "customer": {"id": "test123", "name": "Test Customer"}
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("test_server:app", host="0.0.0.0", port=8000, reload=False)