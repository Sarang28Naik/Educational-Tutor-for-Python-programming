# Python Tutor Bot

An interactive Python programming tutor chatbot using Hugging Face API with a beautiful HTML/CSS interface.

## Features

- 🤖 **Educational Python Tutor**: Patient, encouraging AI tutor focused on Python programming
- 💬 **Conversational Memory**: Remembers context from your conversation
- 🎨 **Beautiful Interface**: Modern, responsive HTML/CSS chat interface
- 🚀 **Hugging Face Integration**: Powered by Hugging Face Inference API
- 📚 **Code Formatting**: Properly formats code blocks and examples

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Hugging Face API Token (Required)

The new Hugging Face router API requires an API token. Set it up as follows:

1. Go to [Hugging Face](https://huggingface.co/) and create an account
2. Go to Settings → Access Tokens
3. Create a new token (read access is sufficient)
4. Set it as an environment variable:

**Windows (PowerShell):**
```powershell
$env:HF_API_TOKEN="your_token_here"
```

**Windows (CMD):**
```cmd
set HF_API_TOKEN=your_token_here
```

**Linux/Mac:**
```bash
export HF_API_TOKEN="your_token_here"
```

**Note**: The API token is required for the router.huggingface.co endpoint.

### 3. Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

### 4. Open in Browser

Navigate to `http://localhost:5000` in your web browser.

## Usage

1. **Ask Questions**: Type your Python questions in the input box
2. **Get Help**: The tutor will provide explanations, examples, and debugging help
3. **Learn Interactively**: The bot remembers your conversation context
4. **Clear Chat**: Click "Clear Chat" to start a new conversation

## System Prompt

The bot is configured as an Educational Tutor for Python Programming with:

- **Personality**: Patient, calm, and encouraging
- **Capabilities**: Explains concepts clearly, provides examples, helps debug code
- **Memory**: Maintains conversation context
- **Style**: Clear explanations with code examples in proper format

## Customization

### Changing the Model

You can change the Hugging Face model by setting the `HF_MODEL` environment variable:

**Windows (PowerShell):**
```powershell
$env:HF_MODEL="meta-llama/Llama-3.1-8B-Instruct"
```

**Windows (CMD):**
```cmd
set HF_MODEL=meta-llama/Llama-3.1-8B-Instruct
```

**Linux/Mac:**
```bash
export HF_MODEL="meta-llama/Llama-3.1-8B-Instruct"
```

Or edit the `HF_MODEL` variable in `app.py` directly.

Popular models that work with the router endpoint:
- `meta-llama/Llama-3.1-8B-Instruct` (default, instruction-tuned)
- `mistralai/Mistral-7B-Instruct-v0.2` (instruction-tuned)
- `HuggingFaceH4/zephyr-7b-beta` (instruction-tuned)

**Note**: The router endpoint uses OpenAI-compatible chat completions format. Not all models are available through this endpoint.

### Modifying the System Prompt

Edit the `SYSTEM_PROMPT` variable in `app.py` to change the bot's behavior and personality.

### Styling

Edit `static/css/style.css` to customize the appearance.

## Troubleshooting

### Model Loading

On first use, Hugging Face models may take 20-30 seconds to load. You'll see a "model is loading" message if this happens.

### Rate Limits

An API token is required for the router endpoint. Make sure you have set the `HF_API_TOKEN` environment variable.

### Connection Errors

If you see connection errors:
- Check your internet connection
- Verify the Hugging Face API is accessible
- Try again after a few seconds (model might be loading)

## License

Free to use and modify for educational purposes.


