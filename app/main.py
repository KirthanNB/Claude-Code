import argparse
import os
import sys
import json
# from dotenv import load_dotenv
# load_dotenv()
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    # Debug logs go to stderr
    print("Logs from your program will appear here!", file=sys.stderr)

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read",
                        }
                    },
                    "required": ["file_path"],
                },
            },
        }
    ]

    # ✅ Initialize conversation history
    messages = [
        {
            "role": "system",
            "content": "You are an agent. Use tools when necessary to complete the task."
        },
        {
            "role": "user",
            "content": args.p
        }
    ]

    # ✅ Agent loop
    while True:
        response = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=200,
        )

        if not response.choices:
            raise RuntimeError("no choices in response")

        message = response.choices[0].message

        # Add assistant message to history
        messages.append(message)

        # 🔥 If model wants to call tools
        if message.tool_calls:
            for tool_call in message.tool_calls:
                raw_args = tool_call.function.arguments

                # Safely parse arguments
                if isinstance(raw_args, str):
                    try:
                        args_dict = json.loads(raw_args)
                    except json.JSONDecodeError:
                        args_dict = {}
                else:
                    args_dict = raw_args or {}

                result = ""

                if tool_call.function.name == "Read":
                    file_path = args_dict.get("file_path")
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "r") as f:
                            result = f.read()

                # ❗ Do NOT print tool results
                # Append tool result to conversation
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

            # Continue loop after executing tools
            continue

        # ✅ No tool calls → final answer
        if message.content:
            print(message.content.strip())
            return


if __name__ == "__main__":
    main()