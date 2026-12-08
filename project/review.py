"""Exercises 2 and 3: a critic agent and an automatic budget re-plan loop."""
import re

from agent import build_agent, run_travel_agent, to_text
from llm import get_llm


# ---------------- Exercise 2: critic agent ----------------
CRITIC_PROMPT = """You are a strict travel plan critic. Check the plan:
- Is there one section for each requested day?
- Are outdoor activities placed on rainy days? (that is bad)
- Is the line TOTAL_COST_USD present and coherent with the budget breakdown?
- Is the total within the maximum budget (if one is given)?
The first line of your answer must be exactly
'VERDICT: APPROVED' or 'VERDICT: REJECTED', then give at most 3 short reasons."""


async def critic_review(user_request: str, plan: str, max_budget=None) -> dict:
    message = (f"User request:\n{user_request}\n\n"
               f"Maximum budget (USD): {max_budget or 'not given'}\n\n"
               f"Plan to check:\n{plan}")
    answer = await get_llm().ainvoke(
        [("system", CRITIC_PROMPT), ("user", message)])
    text = to_text(answer.content)
    return {"approved": "VERDICT: APPROVED" in text.upper(), "feedback": text}


# ---------------- Exercise 3: budget constraint + re-plan ----------------
def read_total_cost(plan: str):
    match = re.search(r"TOTAL_COST_USD:\s*\$?\s*([\d,]+(?:\.\d+)?)", plan)
    return float(match.group(1).replace(",", "")) if match else None


async def plan_with_review(user_request: str, max_budget=None, max_attempts=2,
                           on_event=None):
    notify = on_event or (lambda text: None)
    agent = await build_agent()
    request = user_request
    if max_budget:
        request += f"\nMaximum budget: {max_budget} USD. The total must not exceed it."

    history = []
    for attempt in range(1, max_attempts + 1):
        notify(f"--- Attempt {attempt} of {max_attempts} ---")
        result = await run_travel_agent(request, agent, on_event)
        plan = result["output"]
        total = read_total_cost(plan)

        problems = []  # checked by Python code, not by the LLM
        if total is None:
            problems.append("The line 'TOTAL_COST_USD: <number>' is missing.")
        elif max_budget and total > max_budget:
            problems.append(
                f"Total cost {total} USD is over the maximum budget of {max_budget} USD. "
                "Keep the same number of days but call estimate_budget with "
                "style='budget' and choose free or cheap activities.")

        for p in problems:
            notify("Budget check failed: " + p.split(" Keep")[0])
        notify("Critic agent is reviewing the plan...")
        review = await critic_review(user_request, plan, max_budget)
        notify("Critic: " + ("APPROVED" if review["approved"] else "REJECTED"))
        history.append({"attempt": attempt, "plan": plan, "steps": result["steps"],
                        "total": total, "problems": problems, "review": review})

        if not problems and review["approved"]:
            break  # plan accepted
        if attempt < max_attempts:
            notify("Plan rejected: re-planning with the feedback")
        feedback = "\n".join(problems + [review["feedback"]])
        request = (f"{user_request}\n"
                   + (f"Maximum budget: {max_budget} USD.\n" if max_budget else "")
                   + f"Your previous plan was rejected for these reasons:\n{feedback}\n"
                   "Make a new plan that fixes these problems.")
    return history
