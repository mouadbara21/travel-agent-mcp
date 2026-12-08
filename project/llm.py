"""Chooses the LLM. Default: Ollama running inside the Codespace."""
import os

from langchain_ollama import ChatOllama


def get_llm():
    provider = os.getenv("LLM_PROVIDER", "ollama")

    if provider == "groq":  # optional: free cloud API, much faster
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            base_url="https://api.groq.com/openai/v1",
            api_key=os.environ["GROQ_API_KEY"],
            temperature=0,
        )

    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
        temperature=0,   # same question -> same tool choices
        num_ctx=8192,    # enough memory for 5 tool descriptions + results
        num_predict=1024,  # max length of one answer (avoids very long runs)
        keep_alive="30m",  # keep the model in memory between requests
    )
