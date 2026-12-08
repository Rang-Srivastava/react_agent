import os
import ast
import operator
import re
import sys
from time import sleep
from dotenv import load_dotenv
from groq import Groq

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("api key not found")

client=Groq(api_key=my_api_key)
model = "qwen/qwen3.8-27b"

#to make tools

def get_product_price(product):
    normalized_product = product.lower().replace(" ", "").strip()
    prices = {
        "iphone14": 5000,
        "iphone18": 7000,
    }
    return prices.get(normalized_product, 0)


def calculator_expression(expression):
    binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
    }
    unary_operators = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in binary_operators:
            return binary_operators[type(node.op)](
                evaluate(node.left), evaluate(node.right)
            )
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary_operators:
            return unary_operators[type(node.op)](evaluate(node.operand))
        raise ValueError("Unsupported calculator expression")

    return evaluate(ast.parse(expression, mode="eval"))

tools={
    "get_product_price": get_product_price,
    "calculator_expression": calculator_expression
}

system_prompt = """
you are a shopping assistant.
You have these tools:
get_product_price(product)
calculator_expression(expression)

IMPORTRANT:
call tools exactly like these examples:
Action: get_product_price("iphone14")
Action: calculator_expression("5000-2000")

Never write:
get_product_price(product="iphone14")
Never write:
calculator_expression(expression="5000-2000")

Follow these rules:
1.decide what you need to do next.
2.call ONLY one tool at a time.
3.after writing the action, stop immediately.
4.never guess or invent a tool result.
5.wait until you receive an observation.
6.then decide your next action.
7.when the task is completed give the final answer.

Format:
what you need to do next.
action:tool_name(argument)

when finished:
final answer = your answer
"""


def run_agent(question):
    messages=[
        {
            "role":"system",
            "content":system_prompt
        },
        {
            "role":"user",
            "content":question
        }
    ]
    for step in range(5):#jo prompt hai vo 5 step mein complete ho jayega
        print("\n-------------------")
        print("STEP", step+1)
        print("-------------------")

        response=client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0
        )
        answer=response.choices[0].message.content
        print(answer)

        if "final answer" in answer.lower():
            break

        match=re.search(
            r"action:\s*(\w+)\((.*)\)",
            answer,
            re.IGNORECASE
        )

        if match:
            tool_name = match.group(1)
            tool_input = match.group(2)
            tool_input = tool_input.strip()
            tool_input = tool_input.strip('"')
            if tool_name in tools:
                tool=tools[tool_name]
                observation=tool(tool_input)
            else:
                raise ValueError(f"Unknown tool requested by model: {tool_name}")
            print("Observation:", observation)

            messages.append({
                "role":"assistant",
                "content":answer
            })
            messages.append({
                "role":"system",
                "content":"Observation:" + str(observation)
            })
            sleep(5)
prompt= """
I have 5000 rupees. what is the price of iphone14?
and how much money will I have left if I buy it?"""
run_agent(prompt)

