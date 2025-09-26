
import os, json
from dotenv import load_dotenv
from pathlib import Path
from openai import OpenAI
from typing import Dict, List
import regex as re
from datetime import datetime, timedelta

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY")) 

RESPONSES_DIR = Path("responses_raw")
RESPONSES_DIR.mkdir(parents=True, exist_ok=True)

METADATA_DIR = Path("metadata")
METADATA_DIR.mkdir(parents=True, exist_ok=True)

INDEX_PATH = Path("reports_index.json")

def safe_name(s: str) -> str:
    """
    Normalize to a safe filename: keep letters, digits, some punctuation; collapse spaces/underscores.
    Works for non-ASCII too by leaving characters but removing filesystem-hostile ones.
    """
    # Replace separators with single underscore
    s = re.sub(r"[ \t/\\|:;]+", "_", s)
    # Remove characters that are unsafe on Windows/macOS/Linux
    s = re.sub(r'[<>?"*\x00-\x1F]', "", s)
    # Collapse repeats
    s = re.sub(r"_+", "_", s).strip("_")
    # Fallback if name becomes empty
    return s or "suppliers"

ALIASES: Dict[str, str] = {
    "AIXTRON": "AIXTRON SE (Germany, deposition equipment)",
    "长电科技": "JCET Group (Jiangsu Changjiang Electronics Technology, 长电科技)",
    "华天科技": "HT-Tech (Tianshui Huatian Technology, 华天科技)",
    "日月新半导体有限公司": "ASE Technology Holding / Powertech Semiconductor (日月新半导体有限公司, Taiwan OSAT)",
    "AMAT": "Applied Materials, Inc. (AMAT, USA)",
    "AJ Corporation": "AJ Corporation (semiconductor materials/services, Korea)",
    "ASML": "ASML Holding N.V. (Netherlands, lithography)",
    "Naura": "NAURA Technology Group (北方华创, Beijing Naura)",
    "TEL": "Tokyo Electron Limited (TEL, Japan)",
    "GENES TECH CO. LTD": "GENES Tech (精测, Taiwan semiconductor test services)",
    "Semilab": "Semilab Zrt (Hungary, metrology and inspection)",
    "KLA": "KLA Corporation (USA, process control & inspection)",
    "Scientech": "Scientech Corporation (Taiwan test/inspection equipment, 先進科技)",
    "Betone": "Betone Technology (semiconductor materials, China)",
    "CAMECA": "CAMECA Instruments (France, metrology & materials analysis, part of Ametek)",
    "Raytrex Technologies Co., Ltd": "Raytrex Technologies (雷鐳科技, Taiwan semiconductor solutions)",
    "SEMICAT KOREA INC": "SEMICAT Korea (semiconductor cleaning/chemicals, Korea)",
    "Okmetic Oy": "Okmetic Oy (Finland, silicon wafers, owned by NSIG China)",
    "Ferrotec Shanghai Semiconductor Wafer Co., Ltd": "Ferrotec Shanghai Semiconductor Wafer (subsidiary of Ferrotec Holdings, Japan/China)",
    "Zhonghuan Advanced Semiconductor Technology Co.,Ltd.": "TCL Zhonghuan Advanced Semiconductor (中环先进半导体, China)"
} 

SUPPLIERS: List[str] = [
    "AIXTRON","长电科技","华天科技","日月新半导体有限公司","AMAT","AJ Corporation",
    "ASML","Naura","TEL","GENES TECH CO. LTD","Semilab","KLA","Scientech",
    "Betone","CAMECA","Raytrex Technologies Co., Ltd","SEMICAT KOREA INC",
    "Okmetic Oy","Ferrotec Shanghai Semiconductor Wafer Co., Ltd",
    "Zhonghuan Advanced Semiconductor Technology Co.,Ltd.",
] 

def create_report(supplier, index_file, content):
    """Create a markdown report and update a persistent JSON index."""
    dt_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    supplier_token = safe_name(supplier)
    md_name = f"{supplier_token}_{dt_str}.md" 
    md_path = RESPONSES_DIR / md_name 
    
    md_path.write_text(content, encoding="utf-8")

    # append to index (always) 
    record = {"supplier": supplier_token, "datetime": dt_str, "filename": str(md_path)}

    if index_file.exists():
        try: 
            data = json.loads(index_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError: 
            data = []
    else: 
        data = []
            
    data.append(record)
    index_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    return md_path


if __name__ == "__main__":
    end_date = datetime.today() 
    start_date = end_date - timedelta(days=14) 

    start_str = start_date.strftime("%B %d, %Y")  # e.g. "September 08, 2025"
    end_str   = end_date.strftime("%B %d, %Y")    # e.g. "September 22, 2025"
  
    for supplier in SUPPLIERS:
        resp = client.responses.create(
        model="gpt-4.1",
        input=[
            {
            "role": "user",
            "content": (
                "You are a semiconductor industry analyst briefing a global supply chain leader."
                f"Provide a list of non-paywalled trustworthy URLs reporting on {ALIASES[supplier]} developer/partner announcements and supply chain risk management issues."
                #f"Limit results to the period between {start_str} to {end_str}."
                f"Limit articles to the period between June 25,2025 to July 25, 2025."
                "Return results into a markdown report with detailed context and implications for supply chain leaders"
                "After the summaries, include a Sources section listing all unique full source links."
            ),
            } 
        ],
        tools=[{"type": "web_search"}],
        text={"format": {"type": "text"}} 
        )
        content = f"# {supplier}\n\n" + (resp.output_text or "").strip() + "\n"
        
        md_path = create_report(
            supplier=supplier,
            index_file=INDEX_PATH,
            content=content
        )

        print(f"Created: {md_path}")

    print(f"Updated index: {INDEX_PATH.resolve()}")
