import argparse
import os
import sys
import json
import subprocess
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
                    "required": ["file_path"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path to the file to read",
                        }
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "The path of the file to write to",
                        },
                        "content": {
                            "type": "string",
                            "description": "The content to write to the file",
                        },
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "The command to execute",
                        }
                    },
                },
            },
        },
    ]

    messages = [
        {
            "role": "system",
            "content": "You are an agent. Use tools when necessary to complete the task.",
        },
        {
            "role": "user",
            "content": args.p,
        },
    ]

    while True:
        response = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=300,
        )

        if not response.choices:
            raise RuntimeError("no choices in response")

        message = response.choices[0].message
        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                raw_args = tool_call.function.arguments

                if isinstance(raw_args, str):
                    try:
                        args_dict = json.loads(raw_args)
                    except json.JSONDecodeError:
                        args_dict = {}
                else:
                    args_dict = raw_args or {}

                result = ""

                # -------- READ --------
                if tool_call.function.name == "Read":
                    file_path = args_dict.get("file_path")
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "r") as f:
                            result = f.read()

                # -------- WRITE --------
                elif tool_call.function.name == "Write":
                    file_path = args_dict.get("file_path")
                    content = args_dict.get("content", "")

                    if file_path:
                        os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
                        with open(file_path, "w") as f:
                            f.write(content)
                        result = "File written successfully"

                # -------- BASH --------
                elif tool_call.function.name == "Bash":
                    command = args_dict.get("command")
                    if command:
                        try:
                            completed = subprocess.run(
                                command,
                                shell=True,
                                capture_output=True,
                                text=True,
                                cwd=os.getcwd(),  # ensure same directory
                            )
                            result = completed.stdout + completed.stderr
                        except Exception as e:
                            result = str(e)

                # Append tool result
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    }
                )

            continue  # Continue loop

        # No tool calls → final response
        if message.content:
            print(message.content.strip())
            return


if __name__ == "__main__":
    main()