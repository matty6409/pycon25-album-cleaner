
# Album Cleaner

This project was presented at PyCon2025 ([See the slides here!](https://docs.google.com/presentation/d/1QdTcPsQ1tEWBcStgiwOtDJu1KcjBHbNaK8gFhCtGhOk/edit?usp=sharing))!


Intelligent music file organizer using LLMs and Spotify API with clean architecture and agentic quality assurance.

## 🏗️ Architecture

**Clean Architecture** implementation:
- **Domain Layer**: Rich entities with business rules
- **Application Layer**: Use cases with dependency inversion
- **Infrastructure Layer**: External service implementations
- **Presentation Layer**: CLI with dependency injection

**Key Design Patterns**:
- **LangGraph Workflow**: Conditional branching for RAG vs Naive cleaning
- **Agentic QA**: LLM-powered feedback loops with retry logic
- **Plugin Architecture**: Swappable LLM providers (OpenRouter, Perplexity, DeepSeek)
- **Repository Pattern**: Abstracted file operations and API integrations

## 🛠️ Tech Stack

- **Python 3.12+** • **LangChain** • **LangGraph** • **Pydantic**
- **Spotipy** • **OpenCC** • **Poetry**

## 🚀 Technical Skills

- **LLM Integration**: Multi-provider support with structured outputs
- **API Orchestration**: Spotify Web API with intelligent search enhancement
- **Workflow Automation**: LangGraph for complex state management
- **Quality Assurance**: AI-powered validation with confidence scoring
- **Multi-language Support**: English/Traditional Chinese with auto-conversion
- **Clean Code**: SOLID principles, dependency injection, type safety, clean architecture


## 📋 Quick Start

```bash
poetry install
export OPENROUTER_API_KEY="your_key"
python -m src.presentation.app --base_path /path/to/albums
```

## 🎯 Example

```
Input:  Jay Chou - Fantasy Plus/
        ├── 01 愛在西元前.mp3

Output: [Jay Chou] Fantasy Plus/
         ├── 01 愛在西元前.mp3
```

Showcases advanced software engineering with AI integration and production-ready architecture.

### Supported Input Directory Formats:
- `Artist - Album` (most common)
- `Artist《Album》[Format]` (Chinese albums with format tags)
- `Artist_Album` or `Artist.Album` (underscore/dot separated)
- `[Artist] Album` (already in target format)
- `Album Name Only` (treated as album by "Unknown Artist")
- Any directory containing audio files (MP3, FLAC, WAV, etc.)

### Output Format:
All processed albums will be organized as: `[Artist] Album Name/`

```bash
python src/presentation/app.py --base_path /path/to/albums
```

### Core Options:
- `--base_path`: Root directory containing album folders (required)
- `--language`: English or "Traditional Chinese" (default: English)
- `--output_mode`: copy or in_place (default: copy)
- `--llm_provider`: perplexity or deepseek (default: perplexity)
- `--pure_translation`: Use pure translation mode with OpenCC only (bypasses LLM processing, auto-detects Chinese)

### Advanced Options:
- `--max_retries`: Maximum LLM retry attempts (default: 2)
- `--max_business_retries`: Maximum business logic retry attempts (default: 2)
- `--max_search_retries`: Maximum Spotify search retry attempts (default: 3)
- `--enable_qa_review`: Enable LLM quality assurance review (default: True)
- `--disable_qa_review`: Disable LLM quality assurance review
- `--qa_confidence_threshold`: Minimum QA confidence score threshold (default: 0.6)

### Basic Usage:
```bash
# Process albums with default settings
python src/presentation/app.py --base_path src/tests/test_data --llm_provider deepseek

# Process with Traditional Chinese and enhanced retries
python src/presentation/app.py --base_path /path/to/music \
  --language "Traditional Chinese" \
  --max_business_retries 2 \
  --max_search_retries 3 \
  --qa_confidence_threshold 0.6

# Use pure translation mode (OpenCC only, no LLM processing)
# Note: Automatically detects and converts simplified Chinese to traditional
python src/presentation/app.py --base_path /path/to/music \
  --pure_translation
```

This will process albums including English (Adele, BTS) and Chinese (周杰倫) albums. Results will be placed in a `cleaned/` directory with detailed progress logs.

## Processing Flow

1. **Album Discovery**: Scan base directory for any folders containing audio files (MP3, FLAC, WAV, etc.)
2. **Directory Parsing**: Intelligently extract artist and album names from various directory naming conventions
3. **File Analysis**: Extract local audio files and analyze existing track structure
4. **Enhanced Official Data Retrieval**: Multi-retry Spotify search with QA-suggested alternatives
5. **Intelligent LLM Mapping**: Use AI to map local files to official track names with language consistency
6. **Quality Assurance Review**: LLM-powered validation against business rules and language requirements
7. **Business Logic Retries**: Retry entire mapping process if QA approval fails
8. **File Operations**: Execute copy or rename operations to standardized `[Artist] Album Name` format
9. **Automatic Language Conversion**: Apply Traditional Chinese conversion automatically when simplified Chinese is detected

## Expected Input Format

The Album Cleaner accepts directories with various naming conventions:

- **Flexible Album Folders**: 
  - `Artist - Album Name`
  - `Artist《Album Name》[Format]` (Chinese format)
  - `Artist_Album_Name` 
  - `Artist.Album.Name`
  - `[Artist] Album Name` (already clean)
  - Or any directory containing audio files
- **Track Files**: `1. Song Name.ext`, `01 Song Name.ext`, `Song Name.ext`, etc.
- **Supported Audio Formats**: `.flac`, `.wav`, `.mp3`, `.m4a`, `.dsf`, `.aiff`, etc.

The system intelligently parses directory names and uses Spotify + LLM to identify the correct artist and album information.

## Output Format

- **Standardized Directories**: `[Artist] Album Name/` format
- **Standardized Track Names**: `01 Official Track Name.ext`
- **Cleaned Organization**: Results placed in `cleaned/` directory at the same level as your music folder (copy mode)
- **Preserved Extensions**: Original file extensions maintained

### Example Transformation:
```
Before:
├── Jay Chou - Fantasy Plus
│   ├── 01 愛在西元前.mp3
│   └── 02 爸我回來了.mp3
├── Adele_25
│   ├── Hello.mp3
│   └── When We Were Young.mp3

After (in cleaned/Music/ directory):
├── [Jay Chou] Fantasy Plus
│   ├── 01 愛在西元前.mp3
│   └── 02 爸我回來了.mp3
├── [Adele] 25
│   ├── 01 Hello.mp3
│   └── 02 When We Were Young.mp3
```

## Quality Assurance System

The Album Cleaner includes an intelligent QA system that validates results and provides enhancement suggestions:

### **LLM-Powered Validation**
- Reviews all filename mappings against business rules
- Validates language consistency (e.g., ensures Traditional Chinese tracks aren't mapped to English names)
- Checks track numbering, formatting, and completeness
- Provides confidence scores and detailed feedback

### **Intelligent Search Enhancement**
- Suggests alternative search terms when Spotify searches fail
- Analyzes failed searches to recommend better artist/album name variations
- Enables agentic search improvement with multiple retry strategies
- Learns from search patterns to improve success rates

### **Business Logic Retries**
- Automatic retry of entire mapping process when QA approval fails
- Configurable retry thresholds and confidence score requirements
- Detailed feedback about issues and recommendations for improvement
- Prevents low-quality results from being processed

## Processing Modes

### 1. Official Track Mapping with QA (Preferred)
- Enhanced Spotify search with multiple retry strategies
- QA service suggests alternative search terms for failed searches
- Maps local files to official track names with validation
- LLM quality assurance review validates mappings against business rules
- Provides highest accuracy with intelligent fallback options
- Maintains proper track numbering and language consistency

### 2. LLM-Only Cleaning with QA (Fallback)
- Used when Spotify data unavailable after all search attempts
- Pure LLM-based filename cleaning with QA validation
- Still maintains track numbering, structure, and language requirements
- QA service validates results for consistency and formatting
- Works for any language/region with quality enforcement

### 3. Pure Translation Mode (Automatic Chinese Detection)
- Bypasses all LLM processing and Spotify searches
- Uses OpenCC directly to convert filenames from Simplified to Traditional Chinese
- Automatically detects simplified Chinese characters and converts them
- No QA validation or intelligent mapping
- Fastest option for simple S2T Chinese conversion
- Works offline with no API calls

## Testing

Run the tests with:

```bash
poetry run pytest
```

## Dependencies

- **Python 3.12+**
- **spotipy**: Spotify API client
- **langchain**: LLM framework
- **pydantic**: Data validation
- **opencc**: Chinese character conversion
- **natsort**: Natural sorting
- **pyyaml**: YAML processing

## License

MIT License. See [LICENSE](LICENSE) for details.
