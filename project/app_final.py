"""Streamlit GUI for the agentic travel planner."""
import asyncio

import streamlit as st

from agent import run_travel_agent
from review import plan_with_review

st.set_page_config(page_title="Agentic Travel Planner")
st.title("Agentic Travel Planner (MCP)")

with st.sidebar:
    st.header("Options")
    use_review = st.checkbox("Critic + budget check (exercises 2 and 3)")
    max_budget = st.number_input("Maximum budget in USD (0 = no limit)",
                                 min_value=0, value=0, step=50)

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
    if not use_review:
        with st.spinner("The agent is thinking and calling tools..."):
            result = asyncio.run(run_travel_agent(query))
        st.subheader("Tool calls")
        show_steps(result["steps"])
        st.subheader("Travel Plan")
        st.markdown(result["output"])
    else:
        with st.spinner("Planning, reviewing and re-planning if needed..."):
            history = asyncio.run(plan_with_review(query, max_budget or None))
        for h in history:
            ok = not h["problems"] and h["review"]["approved"]
            with st.expander(f"Attempt {h['attempt']} - total {h['total']} USD - "
                             f"{'APPROVED' if ok else 'REJECTED'}"):
                show_steps(h["steps"])
                for p in h["problems"]:
                    st.error(p)
                st.write("Critic:")
                st.write(h["review"]["feedback"])
        final = history[-1]
        st.subheader("Final Travel Plan")
        st.markdown(final["plan"])
        if final["problems"] or not final["review"]["approved"]:
            st.warning("Last attempt still has problems (max attempts reached).")
        else:
            st.success("Plan approved by the critic and within budget.")
