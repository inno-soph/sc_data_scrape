import os, json
import glob
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# --- Config: align with your current implementation ---
INPUT_DIR = Path("processed_markdown")     # Firecrawl output
BATCH_FILE = Path("clean_batch.jsonl")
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



with open(BATCH_FILE,"w", encoding="utf-8") as f: 
    for md_path in INPUT_DIR.glob("*.md"): 
        raw = md_path.read_text(encoding="utf-8",errors="ignore")

        req = {
            "custom_id": md_path.name,   # use filename to track results
            "method": "POST",
            "url": "/v1/responses",
            "body": {
                "model": "gpt-4.1-nano",
                "input": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": raw}
                ],
            },
        }

        f.write(json.dumps(req, ensure_ascii=False) + "\n")



from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

batch = client.batches.create(
    input_file=open("clean_batch.jsonl", "rb"),
    endpoint="/v1/responses",
    completion_window="24h",  # runs asynchronously within 24h
)
print("Batch created:", batch.id)
status = client.batches.retrieve(batch.id)
print(status.status) 

result = client.files.content(status.output_file_id)
with open("clean_batch_results.jsonl", "wb") as f:
    f.write(result.read())


OUTPUT_DIR = Path("cleaned_markdown")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open("clean_batch_results.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        fname = data["custom_id"] #filename
        cleaned = data["response"]["output_text"]  # cleaned markdown
        (OUTPUT_DIR / fname).write_text(cleaned, encoding="utf-8")
        print(f"Saved cleaned -> {fname}")
