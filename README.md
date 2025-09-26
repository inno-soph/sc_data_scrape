# sc_data_scrape

Data scraping and cleaning pipeline for semiconductor supply chain news and financial information.

---

##  Project Overview

This repo contains scripts that integrate **OpenAI Responses API**, **Firecrawl**, and **Yahoo Finance** to collect and preprocess data for downstream analysis.

### Components

- **`batch_clean/`**  
  Uses the **OpenAI Responses Batch API** to clean scraped markdown files.  
  Removes fluff such as ads, cookie notices, footers, and navigation junk, keeping only the useful article content.

- **`extract_and_crawl.py`**  
  Extracts URLs from OpenAI Responses output, then crawls them with **Firecrawl API**.  
  Saves raw markdown versions of the articles for later cleaning.

- **`responses.py`**  
  Runs OpenAI prompts to retrieve URLs of relevant semiconductor news (developer/partner announcements, supply chain signals, etc.).  
  Outputs results into structured JSON/markdown reports.

- **`run_yahoo.py`**  
  Retrieves market and financial data for publicly listed companies using **Yahoo Finance (`yfinance`)**.


