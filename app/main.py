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
                "content": "You are a helpful assistant. If the user asks about the contents of a file, you MUST call the Read function to retrieve it. Do not answer from memory."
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
        max_tokens=50,
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    print("Logs from your program will appear here!", file=sys.stderr)

    message = chat.choices[0].message

    # Handle tool calls
    if message.tool_calls:
        for tc in message.tool_calls:
            raw_args = tc.function.arguments

            if isinstance(raw_args, str):
                args_dict = json.loads(raw_args)
            else:
                args_dict = raw_args

            if tc.function.name == "Read":
                with open(args_dict["file_path"], "r") as f:
                    print(f.read())
                return

    # If no tool call, print normal content
    if message.content:
        print(message.content)


if __name__ == "__main__":
    main()