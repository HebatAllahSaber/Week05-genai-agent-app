# GenAI Project: Chat and Agent App

A Streamlit chatbot that remembers the conversation and can call three tools.
The model calls and the tool loop are written in plain Python, with no LLM frameworks.

## Features
- Chat interface in Streamlit
- Remembers the whole conversation (sent to the model on every turn)
- Sidebar to edit the system prompt, temperature and maximum tokens
- "New conversation" button that clears the history
- Three tools the model can call:

| Tool | What it does | Parameters |
|---|---|---|
| `calculator` | One arithmetic operation, without `eval()` | `a`, `b`, `operation` (add, subtract, multiply, divide) |
| `lookup_product` | Looks up a product's price, stock and category in `products.json` | `name` |
| `get_weather` | Current weather of a city from OpenWeatherMap | `city` |

## How it works
1. The conversation is kept in `st.session_state.history`.
2. On every turn the app sends `[system prompt] + history` to the model with the tool descriptions.
3. If the model replies with `tool_calls`, the app runs each tool, adds the result as a `tool` message, and asks the model again.
4. When the model replies with text, the answer is shown and saved in the history.

## Technologies
- Python 3.10+
- `streamlit` – user interface
- `requests` – HTTP calls to the OpenAI Chat Completions API and OpenWeatherMap
- `python-dotenv` – reads the API keys from `.env`
- Model: `gpt-6-luna` (OpenAI)

## Setup
```
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Put your OpenAI and OpenWeatherMap keys in `.env` (it is not committed).

## Run
```
streamlit run app.py
```

## Example questions
- How much do 3 laptops cost?
- Is the backpack in stock?
- What is the weather in Alexandria?
- What did I ask you first? (tests the memory)

## Credits
The code was written with the help of an AI assistant (Claude). I reviewed every line and can explain how it works.
