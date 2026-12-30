# PromptLab AI

An AI-powered chatbot built using Python, Streamlit, and the Groq API. PromptLab AI provides an interactive environment for exploring ideas, generating responses, and experimenting with AI model behaviour.

## Features

- **AI Chatbot:** Interact with an AI assistant and receive helpful responses.
- **Conversation History:** Save and revisit previous conversations.
- **New Chat:** Start separate conversations without mixing previous chat context.
- **Custom System Instructions:** Configure the assistant's behaviour and response style.
- **Model Parameters:** Adjust Temperature, Top-P, and Maximum Completion Tokens.
- **Structured JSON Responses:** Generate responses in a structured JSON format.
- **Copy and Edit:** Copy messages and edit previous user prompts.
- **Light and Dark Themes:** Switch between two appearance modes.

## Technology Stack

- Python
- Streamlit
- Groq API
- GPT-OSS 20B (`openai/gpt-oss-20b`)

## Project Structure

```text
PromptLab-AI/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── assets/
│   └── styles.css
├── components/
│   ├── chat.py
│   ├── settings.py
│   ├── sidebar.py
│   └── styles.py
├── core/
│   ├── conversation_store.py
│   ├── groq_client.py
│   └── prompts.py
├── tests/
└── .streamlit/
    └── config.toml
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kajalsoni-2412/PromptLab-AI.git
cd PromptLab-AI
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Key

Create a `.env` file in the project root using `.env.example` as a template.

Add your own Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Never share or upload your actual API key.

### 5. Run the Application

```bash
streamlit run app.py
```

## Testing

Run the test suite using:

```bash
python -m unittest discover -s tests -v
```

## Security

- API keys are stored locally in `.env`.
- The `.env` file is excluded from Git.
- `.env.example` contains only a placeholder.

## Author

**Kajal Soni**

---

*PromptLab AI – Explore ideas. Experiment with prompts. Interact with AI.*
