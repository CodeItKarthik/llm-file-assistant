import json
import os
import cohere
from fs_tools import list_files, read_file, search_in_file, write_file

# Automatically reads CO_API_KEY from your environment variables
co = cohere.ClientV2()

AVAILABLE_TOOLS = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}

# Cohere ClientV2 uses the same JSON tool schema structure
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read resume or text files (PDF, TXT, DOCX), extract text"
                " content, and return metadata."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": (
                            "Path to the file (e.g., './resumes/john_doe.pdf')"
                        ),
                    }
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": (
                "List all files in a directory with metadata, optionally"
                " filtered by file extension."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": (
                            "Directory path to search (e.g., './resumes' or '.')"
                        ),
                    },
                    "extension": {
                        "type": "string",
                        "description": (
                            "Optional file extension filter like '.pdf', '.txt',"
                            " or '.docx'"
                        ),
                    },
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write text content to a file. Automatically creates parent"
                " directories if needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": (
                            "Destination file path (e.g.,"
                            " './output/summary.txt')"
                        ),
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write to the file",
                    },
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": (
                "Search for a keyword (case-insensitive) inside a PDF, TXT, or"
                " DOCX file and get matching snippets."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the file to search in",
                    },
                    "keyword": {
                        "type": "string",
                        "description": (
                            "Keyword or phrase to search for (e.g., 'Python',"
                            " 'Machine Learning')"
                        ),
                    },
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
]


def run_assistant(user_query: str):
  messages = [
      {
          "role": "system",
          "content": (
              "You are a helpful file system and HR resume assistant. "
              "Use the provided file system tools to inspect directories, read"
              " resumes, "
              "search for skills/keywords, and save reports when asked."
          ),
      },
      {"role": "user", "content": user_query},
  ]

  print(f"\nUser: {user_query}")

  # Multi-step tool-use loop
  while True:
    response = co.chat(
        model="command-a-plus-05-2026",
        messages=messages,
        tools=TOOLS_SCHEMA,
    )

    # Append the assistant's response (including any tool_plan and tool_calls)
    messages.append(response.message)

    # If no tool calls were requested, print the final text answer and exit
    if not response.message.tool_calls:
      final_text = "".join(
          item.text
          for item in response.message.content
          if getattr(item, "text", None)
      )
      print(f"\nAssistant:\n{final_text}")
      break

    # Execute every requested tool
    for tool_call in response.message.tool_calls:
      func_name = tool_call.function.name
      func_args = json.loads(tool_call.function.arguments)

      print(f"  [Tool Call] {func_name}({func_args})")

      tool_function = AVAILABLE_TOOLS.get(func_name)
      if tool_function:
        result = tool_function(**func_args)
      else:
        result = {"status": "error", "error": f"Unknown tool: {func_name}"}

      # Cohere expects tool outputs formatted as document objects inside a list
      messages.append({
          "role": "tool",
          "tool_call_id": tool_call.id,
          "content": [
              {"type": "document", "document": {"data": json.dumps(result)}}
          ],
      })


if __name__ == "__main__":
  # Create sample resumes
  write_file(
      "./sample_resumes/alice_smith.txt",
      "Alice Smith\nSenior Backend Engineer\nSkills: Python, FastAPI, Docker,"
      " PostgreSQL.\nExperience: 6 years building scalable APIs.",
  )
  write_file(
      "./sample_resumes/bob_jones.txt",
      "Bob Jones\nFrontend Developer\nSkills: React, TypeScript, CSS.\n"
      "Experience: 4 years building web applications.",
  )

  # Run multi-step query
  query = (
      "Check all files in './sample_resumes', find out which candidate knows"
      " Python, read their full resume, and save a short summary of their"
      " profile to './output/python_candidate.txt'."
  )
  run_assistant(query)
