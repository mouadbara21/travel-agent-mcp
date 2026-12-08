"""Streamlit GUI for the agentic travel planner."""
import asyncio

import streamlit as st

from agent import run_travel_agent

st.set_page_config(page_title="Agentic Travel Planner")
st.title("Agentic Travel Planner (MCP)")

query = st.text_area(
    "Describe your trip",
    "Plan a 5-day trip to Barcelona with an estimated budget and "
    "suggested activities. Give the total also in MAD.")


def show_steps(steps):
    """Exercise 1: show each tool call."""
    if not steps:
        st.info("The agent did not call any tool.")
    for i, step in enumerate(steps, 1):
        with st.expander(f"Step {i}: {step['tool']}"):
            st.write("Arguments:")
            st.json(step["args"])
            st.write("Result:")
            st.code(step["result"], language="json")


if st.button("Plan My Trip"):
    with st.spinner("The agent is thinking and calling tools..."):
        result = asyncio.run(run_travel_agent(query))
    st.subheader("Tool calls")
    show_steps(result["steps"])
    st.subheader("Travel Plan")
    st.markdown(result["output"])
