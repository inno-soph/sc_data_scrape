import os
import glob
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# --- Config: align with your current implementation ---
INPUT_DIR = Path("processed_markdown")     # Firecrawl output
OUTPUT_DIR = Path("cleaned_markdown")      # Cleaned markdown output
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv()
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
MODEL = "gpt-4.1-nano"
client = OpenAI(api_key=OPENAI_KEY)

# --- Prompt for cleaning ---
SYSTEM_PROMPT = """You are a cleaning agent for scraped news articles.
Input is a markdown document scraped from the web.
Output must be the same markdown but with ALL fluff removed:
- ads, cookies, disclaimers, paywall messages
- unrelated "read more", "subscribe", or "follow us" prompts
- duplicate footers, headers, navigation junk
Keep ONLY the news content that is useful for a news analysis agent.
Do not add commentary, just return the cleaned markdown text."""

def clean_markdown(content: str) -> str:
    response = client.responses.create(
        model=MODEL,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content}
        ]
    )
    return response.output[0].content[0].text


def main():
    md_files = glob.glob(str(INPUT_DIR / "*.md"))

    for md_file in md_files:
        file_name = Path(md_file).name
        out_file = OUTPUT_DIR / file_name 

        if out_file.exists():
            print(f"Skipping {file_name}, already cleaned.")
            continue

        with open(md_file, "r", encoding="utf-8") as f:
            content = f.read()

        cleaned = clean_markdown(content)

        with open(out_file, "w", encoding="utf-8") as f:
            f.write(cleaned)

        print(f"Cleaned {md_file} -> {out_file}")


if __name__ == "__main__":
    main()
