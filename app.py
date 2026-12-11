# GenAI Project: Chat and Agent App
# A Streamlit chatbot that remembers the conversation and can call 3 tools.
# No LLM frameworks: the message list and the tool loop are plain Python.

import os
import json
import requests
import streamlit as st
from dotenv import load_dotenv

# ---------- 1. Settings from the .env file ----------
load_dotenv()
openai_key = os.getenv("OPENAI_API_KEY")
weather_key = os.getenv("OPENWEATHER_API_KEY")
model = os.getenv("OPENAI_MODEL", "gpt-6-luna")

openai_url = "https://api.openai.com/v1/chat/completions"

# the small "database" for the lookup tool
with open("products.json", encoding="utf-8") as f:
    products = json.load(f)


# ---------- 2. The three tools ----------
def calculator(a, b, operation):
    # no eval(): only these four operations are allowed
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        if b == 0:
            return "Error: cannot divide by zero"
        return a / b
    else:
        return "Error: unknown operation " + operation


def lookup_product(name):
    name = name.lower().strip()
    if name in products:
        return {"product": name, **products[name]}
    return "Product not found. Available products: " + ", ".join(products)


def get_weather(city):
    if not weather_key:
        return "Error: OPENWEATHER_API_KEY is missing in .env"

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": weather_key, "units": "metric"}
    response = requests.get(url, params=params)

    if response.status_code != 200:
        return "Could not find weather for " + city

    data = response.json()
    return {
        "city": data["name"],
        "country": data["sys"]["country"],
        "temperature_c": data["main"]["temp"],
        "description": data["weather"][0]["description"],
        "humidity_percent": data["main"]["humidity"],
        "wind_speed_m_s": data["wind"]["speed"],
    }


# ---------- 3. Describe the tools to the model ----------
tools = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Do one arithmetic operation on two numbers",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"},
                    "operation": {
                        "type": "string",
                        "enum": ["add", "subtract", "multiply", "divide"],
                    },
                },
                "required": ["a", "b", "operation"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_product",
            "description": "Look up a product in the shop to get its price in EGP, stock and category",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Product name, for example laptop"}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, for example Cairo"}
                },
                "required": ["city"],
            },
        },
    },
]


def run_tool(name, args):
    if name == "calculator":
        return calculator(args["a"], args["b"], args["operation"])
    elif name == "lookup_product":
        return lookup_product(args["name"])
    elif name == "get_weather":
        return get_weather(args["city"])
    return "Unknown tool " + name


# ---------- 4. Send the whole message list to the model ----------
def ask_model(messages, temperature, max_tokens):
    headers = {"Authorization": "Bearer " + openai_key}
    body = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
        "reasoning_effort": "none",  # gpt-6-luna needs this to use tools here
    }
    response = requests.post(openai_url, headers=headers, json=body)

    if response.status_code != 200:
        st.error(f"Error {response.status_code}: {response.text}")
        st.stop()

    return response.json()["choices"][0]["message"]


# ---------- 5. Sidebar: settings and New conversation ----------
st.sidebar.title("Settings")
system_prompt = st.sidebar.text_area(
    "System prompt",
    "You are a helpful shop assistant. Use the tools for prices, "
    "calculations and weather. Answer in plain text.",
)
temperature = st.sidebar.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
max_tokens = st.sidebar.number_input("Maximum tokens", 50, 4000, 500, 50)

if st.sidebar.button("New conversation"):
    st.session_state.history = []

# the conversation history (user, assistant and tool messages)
if "history" not in st.session_state:
    st.session_state.history = []


# ---------- 6. The chat ----------
st.title("Chat and Agent App")

if not openai_key:
    st.error("Please add OPENAI_API_KEY to the .env file")
    st.stop()

# show the old messages
for message in st.session_state.history:
    if message["role"] in ("user", "assistant") and message.get("content"):
        st.chat_message(message["role"]).write(message["content"])

question = st.chat_input("Ask me something")

if question:
    st.session_state.history.append({"role": "user", "content": question})
    st.chat_message("user").write(question)

    with st.chat_message("assistant"):
        # system prompt first, then the whole conversation, on every turn
        messages = [{"role": "system", "content": system_prompt}] + st.session_state.history
        reply = ask_model(messages, temperature, max_tokens)

        # the tool loop: run the tools the model asks for, then ask again
        while reply.get("tool_calls"):
            st.session_state.history.append(reply)

            for tool_call in reply["tool_calls"]:
                name = tool_call["function"]["name"]
                args = json.loads(tool_call["function"]["arguments"])
                result = run_tool(name, args)
                st.caption(f"Used tool: {name} {args} -> {result}")

                st.session_state.history.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(result),
                })

            messages = [{"role": "system", "content": system_prompt}] + st.session_state.history
            reply = ask_model(messages, temperature, max_tokens)

        st.write(reply["content"])
        st.session_state.history.append({"role": "assistant", "content": reply["content"]})
