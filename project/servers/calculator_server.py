"""calculator-mcp : exact arithmetic for the agent (safe, no eval())."""
import ast
import operator

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("calculator-mcp", port=8005, stateless_http=True)

# Only these operations are allowed
OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.USub: operator.neg,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError("Only numbers and + - * / ** ( ) are allowed")


@mcp.tool()
def calculate(expression: str) -> dict:
    """Compute an arithmetic expression exactly, e.g. '180*5 + 250'.
    Allowed: numbers, + - * / ** and parentheses."""
    try:
        result = _eval(ast.parse(expression, mode="eval").body)
        return {"expression": expression, "result": round(result, 4)}
    except Exception as exc:
        return {"expression": expression, "error": str(exc)}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
