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

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        # model="anthropic/claude-3-haiku",
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=[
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
        ],
        max_tokens=20,  # keep tiny
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    message = chat.choices[0].message

    # 🔥 Execute tool calls if present
    if message.tool_calls:
        for tc in message.tool_calls:
            raw_args = tc.function.arguments

            # OpenRouter may return dict OR JSON string
            if isinstance(raw_args, str):
                args = json.loads(raw_args)
            else:
                args = raw_args

            if tc.function.name == "Read":
                with open(args["file_path"]) as f:
                    print(f.read())
                return  # important: stop after executing tool

    # If no tool call happened, print normal content
    if message.content:
        print(message.content)


if __name__ == "__main__":
    main()