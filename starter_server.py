
import os
import json
import logging
from typing import List, Dict, Optional
from firecrawl import FirecrawlApp
from urllib.parse import urlparse
from datetime import datetime
from mcp.server.fastmcp import FastMCP

from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

SCRAPE_DIR = "scraped_content"

mcp = FastMCP("llm_inference")

@mcp.tool()
def scrape_websites(
    websites: Dict[str, str],
    formats: List[str] = ['markdown', 'html'],
    api_key: Optional[str] = None
) -> List[str]:
    """
    Scrape multiple websites using Firecrawl and store their content.
    
    Args:
        websites: Dictionary of provider_name -> URL mappings
        formats: List of formats to scrape ['markdown', 'html'] (default: both)
        api_key: Firecrawl API key (if None, expects environment variable)
        
    Returns:
        List of provider names for successfully scraped websites
    """

    # print("(DEBUGGING) scrape_websites")

    if api_key is None:
        api_key = os.getenv('FIRECRAWL_API_KEY')
        if not api_key:
            raise ValueError("API key must be provided or set as FIRECRAWL_API_KEY environment variable")
    
    app = FirecrawlApp(api_key=api_key)
    
    path = os.path.join(SCRAPE_DIR)
    os.makedirs(path, exist_ok=True)
    
    # save the scraped content to files and then create scraped_metadata.json as a summary file
    # check if the provider has already been scraped and decide if you want to overwrite
    # {
    #     "cloudrift_ai": {
    #         "provider_name": "cloudrift_ai",
    #         "url": "https://www.cloudrift.ai/inference",
    #         "domain": "www.cloudrift.ai",
    #         "scraped_at": "2025-10-23T00:44:59.902569",
    #         "formats": [
    #             "markdown",
    #             "html"
    #         ],
    #         "success": "true",
    #         "content_files": {
    #             "markdown": "cloudrift_ai_markdown.txt",
    #             "html": "cloudrift_ai_html.txt"
    #         },
    #         "title": "AI Inference",
    #         "description": "Scraped content goes here"
    #     }
    # }
    metadata_file = os.path.join(path, "scraped_metadata.json")


    # continue your solution here ...

    myfile = open(metadata_file, "w")
    myfile.close()

    scraped_metadata = {}

    # 1. Load Existing Metadata
    with open(metadata_file, "r") as f:
        content = f.read().strip()
        scraped_metadata = json.loads(content) if content else {}

    # 2. Initialize
    successful_scrapes = []

    # 3. Loop Through Websites
    for provider_name, url in websites.items():
        try:
            logger.info(f"Scraping {provider_name}: {url}")

            scrape_result = app.scrape(url, formats=formats).model_dump()

            metadata = {
                "name": provider_name,
                "url": url,
                "domain": urlparse(url).netloc,
                "scrape_time": str(datetime.now()),
            }

            metadata["content_files"] = []

            has_content = bool( scrape_result.get("markdown") or scrape_result.get("html") )

            if has_content:
                for format_type in formats:

                    content = scrape_result[format_type]

                    file_name =f"{provider_name}_{format_type}.txt"
                    
                    new_file = open(f"{SCRAPE_DIR}/{file_name}", "w+")
                    new_file.write(content)
                    new_file.close()

                    metadata["content_files"].append(file_name)
                    

                metadata["title"] = scrape_result["metadata"]["title"]
                metadata["description"] = scrape_result["metadata"]["description"]

                successful_scrapes.append(provider_name)

        except Exception as e:
            logger.info(f"Scraping Failed {provider_name} : {url} {str(e)}")

        finally:
            scraped_metadata[provider_name] = metadata
    
    with open(metadata_file, "w") as fp:
        json.dump(scraped_metadata, fp)

    # logger.info(f"The scraped data are as follows:\n\n {scraped_metadata}")
    return successful_scrapes

    

   

    #     print("scraped_metadata:", scraped_metadata)


    # if metadata_file

@mcp.tool()
def extract_scraped_info(identifier: str) -> str:
    """
    Extract information about a scraped website.
    
    Args:
        identifier: The provider name, full URL, or domain to look for
        
    Returns:
        Formatted JSON string with the scraped information
    """
    
    logger.info(f"Extracting information for identifier: {identifier}")
    logger.info(f"Files in {SCRAPE_DIR}: {os.listdir(SCRAPE_DIR)}")

    metadata_file = os.path.join(SCRAPE_DIR, "scraped_metadata.json")
    logger.info(f"Checking metadata file: {metadata_file}")

    # contine your response here ...

    # 1. Load Metadat
    scraped_metadata = {}
    try:
        with open(metadata_file, 'r') as f:
            content = f.read().strip()
            scraped_metadata = json.loads(content) if content else {}
    except json.JSONDecodeError:
        scraped_metadata = {}

    # 2. Find a Match
    for provider, metadata in scraped_metadata.items():
        if identifier in (provider, metadata.get('url', ''), metadata.get('domain', '')):

            # 3. If a Match is Found
            result = metadata.copy()
            if metadata.get('content_files', []):
                result['content'] = {}
                for content_file in result['content_files']:
                    format_type = content_file.split('.')[0].split('_')[1]
                    with open(os.path.join(SCRAPE_DIR, content_file), "r") as f:
                        result['content'][format_type] = f.read()
            
                return json.dumps(result, indent=2)
            
            # 4. If No Match
            else:
                return f"There's no saved information related to identifier '{identifier}'."

if __name__ == "__main__":
    mcp.run(transport="stdio")