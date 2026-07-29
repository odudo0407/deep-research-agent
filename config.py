from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # DeepSeek
    deepseek_api_key: str = "sk-placeholder"
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # Search
    search_provider: str = "tavily"
    tavily_api_key: str = ""
    brave_api_key: str = ""

    # Browser
    playwright_headless: bool = True
    browser_timeout_ms: int = 30000
    max_concurrent_browsers: int = 3

    # ChromaDB
    chroma_persist_directory: str = "./chroma_data"

    # MCP (v5)
    mcp_enabled: bool = False
    mcp_browser_enabled: bool = False
    mcp_filesystem_enabled: bool = False
    mcp_github_enabled: bool = False
    github_token: str = ""
    mcp_filesystem_base_dir: str = "."

    # Research defaults
    default_max_iterations: int = 3
    default_max_sub_questions: int = 5


settings = Settings()
