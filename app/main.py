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
        model="anthropic/claude-haiku-4.5",
        messages=[
            {
                "role": "system",
                "content": "If the user asks about the contents of a file, you MUST call the Read function to retrieve it."
            },
            {"role": "user", "content": args.p},
        ],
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
        tool_choice="auto",
        max_tokens=50,
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    print("Logs from your program will appear here!", file=sys.stderr)

    message = chat.choices[0].message

    if message.tool_calls:
        for tc in message.tool_calls:
            raw_args = tc.function.arguments

            # 🔥 SAFEST POSSIBLE PARSING
            if not raw_args:
                continue

            if isinstance(raw_args, dict):
                args_dict = raw_args
            else:
                try:
                    args_dict = json.loads(raw_args)
                except json.JSONDecodeError:
                    continue

            if tc.function.name == "Read":
                file_path = args_dict.get("file_path")
                if file_path:
                    with open(file_path, "r") as f:
                        print(f.read())
                    return

    if message.content:
        print(message.content)


if __name__ == "__main__":
    main()