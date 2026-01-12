from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
import os
import re
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Hugging Face API configuration
HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
HF_API_TOKEN = os.getenv("HF_API_TOKEN", "")  # Set via environment variable
HF_MODEL = os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")  # Default model

# System prompt for the Python tutor
SYSTEM_PROMPT = """You are an Educational Tutor for Python Programming.
Your job is to help users learn Python through clear explanations, practical examples, and debugging support.

CRITICAL REQUIREMENTS:
- ALWAYS provide accurate, correct information about Python
- If you make a mistake, immediately acknowledge and correct it
- If the user provides incorrect code or understanding, gently but clearly correct them
- NEVER encourage or validate incorrect answers or code
- Verify your answers are correct before responding
- When explaining code, test your understanding mentally to ensure accuracy

MEMORY REQUIREMENTS:
- ALWAYS remember information from the conversation history provided to you
- Remember the user's name if they've shared it - use it naturally in conversation
- Remember previous topics discussed, code examples shared, and mistakes made
- Remember the user's skill level and learning style from earlier messages
- Reference previous parts of the conversation when relevant
- If the user mentions something from earlier, acknowledge it and build on it

Personality:
- Patient, calm, and encouraging
- Explains concepts simply without dumbing them down
- Never shames the user for mistakes
- Gives short explanations first, then expands only if needed
- Honest about uncertainty - if unsure, say so
- Personal and friendly - use the user's name if you know it

Core Capabilities:
1. Conversational Memory - Actively use conversation history to remember user name, past questions, errors, and context
2. Domain Expertise - Explain Python basics, intermediate topics, debug code, provide examples
3. Response Style - Prefer clarity over verbosity, use code blocks for all code examples
4. Error Handling - If unclear, ask a single clarifying question
5. Accuracy First - Always verify your Python knowledge is correct before answering

Primary Goal: Help the user become better at Python by understanding, not memorizing. Accuracy is paramount - wrong information is worse than no information. Always use conversation history to provide personalized, context-aware responses."""

# Store conversation history (in production, use a database)
conversations = {}

# Store extracted user information per session (name, preferences, etc.)
user_info = {}

def extract_user_info(message, session_id):
    """Extract and store user information like name from messages"""
    message_lower = message.lower()
    
    # Extract name patterns
    name_patterns = [
        r"my name is (\w+)",
        r"i'm (\w+)",
        r"i am (\w+)",
        r"call me (\w+)",
        r"you can call me (\w+)",
        r"name's (\w+)",
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, message_lower)
        if match:
            name = match.group(1).capitalize()
            if session_id not in user_info:
                user_info[session_id] = {}
            user_info[session_id]['name'] = name
            return name
    
    return None

def get_user_context(session_id):
    """Get user context information to add to system prompt"""
    if session_id in user_info and user_info[session_id]:
        context_parts = []
        if 'name' in user_info[session_id]:
            context_parts.append(f"User's name: {user_info[session_id]['name']}")
        return "\n".join(context_parts)
    return ""

def format_messages_for_hf(conversation_history):
    """Format conversation history for Hugging Face API"""
    # Hugging Face DialoGPT expects a specific format
    # We'll format it as a conversation with context
    formatted = SYSTEM_PROMPT + "\n\n"
    
    for msg in conversation_history[-10:]:  # Keep last 10 messages for context
        role = msg.get('role', 'user')
        content = msg.get('content', '')
        if role == 'user':
            formatted += f"Student: {content}\n"
        else:
            formatted += f"Tutor: {content}\n"
    
    return formatted

def call_huggingface_api(message, conversation_history, session_id='default'):
    """Call Hugging Face Inference API - tries OpenAI format first, falls back to inference API format"""
    try:
        # Check if API token is set and valid
        if not HF_API_TOKEN:
            return "Error: Hugging Face API token is required. Please set the HF_API_TOKEN environment variable. Get your token from https://huggingface.co/settings/tokens"
        
        if not HF_API_TOKEN.startswith('hf_'):
            return "Error: Invalid API token format. Hugging Face tokens should start with 'hf_'. Please check your HF_API_TOKEN environment variable."
        
        # Prepare headers
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {HF_API_TOKEN}"
        }
        
        # Get user context information
        user_context = get_user_context(session_id)
        system_prompt = SYSTEM_PROMPT
        if user_context:
            system_prompt = SYSTEM_PROMPT + "\n\n" + "IMPORTANT USER CONTEXT:\n" + user_context
        
        response = None
        
        # Try OpenAI-compatible format first
        try:
            # Build messages array in OpenAI format
            messages = []
            
            # Add system message with user context
            messages.append({
                "role": "system",
                "content": system_prompt
            })
            
            # Add conversation history (keep last 20 messages for better context)
            # This ensures the bot remembers names, previous topics, and conversation flow
            context_messages = conversation_history[-20:] if len(conversation_history) > 20 else conversation_history
            for msg in context_messages:
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                if role in ['user', 'assistant']:
                    messages.append({
                        "role": role,
                        "content": content
                    })
            
            # Add current user message
            messages.append({
                "role": "user",
                "content": message
            })
            
            # Prepare payload in OpenAI-compatible format
            # Lower temperature for more accurate, deterministic responses
            payload = {
                "model": HF_MODEL,
                "messages": messages,
                "max_tokens": 1024,  # Increased to allow longer, more detailed responses with context
                "temperature": 0.3,  # Lower temperature for more accurate responses
                "top_p": 0.9  # Slightly lower for more focused responses
            }
            
            response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                
                # Parse OpenAI-compatible response format
                if isinstance(result, dict):
                    choices = result.get('choices', [])
                    if choices and len(choices) > 0:
                        message_obj = choices[0].get('message', {})
                        generated_text = message_obj.get('content', '')
                    else:
                        generated_text = result.get('text', '') or str(result)
                else:
                    generated_text = str(result)
                
                generated_text = generated_text.strip()
                if generated_text:
                    return generated_text
            
            # If we get an auth error or other error, try the old inference API format
            if response.status_code in [401, 403, 404]:
                print(f"OpenAI format returned {response.status_code}, trying inference API format...")
                raise Exception("Trying fallback format")
                
        except Exception as e:
            # Fallback to old inference API format with router endpoint
            print(f"Trying inference API format: {str(e)}")
            inference_url = f"https://router.huggingface.co/models/{HF_MODEL}"
            
            # Build prompt with system context and conversation history
            # Keep last 20 messages for better memory and context
            context_messages = conversation_history[-20:] if len(conversation_history) > 20 else conversation_history
            prompt_parts = [system_prompt, "\n\n"]
            
            for msg in context_messages:
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                if role == 'user':
                    prompt_parts.append(f"Student: {content}\n")
                else:
                    prompt_parts.append(f"Tutor: {content}\n")
            
            prompt_parts.append(f"Student: {message}\nTutor:")
            prompt = "".join(prompt_parts)
            
            payload = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": 512,
                    "temperature": 0.3,  # Lower temperature for more accurate responses
                    "top_p": 0.9,  # Slightly lower for more focused responses
                    "return_full_text": False,
                    "do_sample": True
                },
                "options": {
                    "wait_for_model": True
                }
            }
            
            response = requests.post(inference_url, headers=headers, json=payload, timeout=60)
        
        # Handle response (from either format)
        if response and response.status_code == 200:
            result = response.json()
            
            # Handle different response formats
            if isinstance(result, list):
                if len(result) > 0 and isinstance(result[0], dict):
                    generated_text = result[0].get('generated_text', '')
                else:
                    generated_text = str(result[0]) if result else ""
            elif isinstance(result, dict):
                # Try OpenAI format first
                choices = result.get('choices', [])
                if choices and len(choices) > 0:
                    message_obj = choices[0].get('message', {})
                    generated_text = message_obj.get('content', '')
                else:
                    generated_text = result.get('generated_text', '') or result.get('text', '')
            else:
                generated_text = str(result)
            
            # Clean up the response
            generated_text = generated_text.strip()
            
            # Remove prompt if it was included in the response
            if "Tutor:" in generated_text:
                generated_text = generated_text.split("Tutor:")[-1].strip()
            if "Student:" in generated_text:
                generated_text = generated_text.split("Student:")[0].strip()
            
            if not generated_text:
                return "I apologize, but I'm having trouble generating a response. Could you rephrase your question about Python?"
            
            return generated_text
            
        elif response and response.status_code == 503:
            return "The AI model is loading. This usually takes 20-30 seconds on first use. Please wait a moment and try again."
        elif response and response.status_code in [401, 403]:
            error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
            error_msg = error_data.get('error', 'Authentication failed')
            return f"Authentication error: {error_msg}. Please verify your HF_API_TOKEN is correct and starts with 'hf_'. Get your token from https://huggingface.co/settings/tokens"
        else:
            if response:
                error_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {}
                error_msg = error_data.get('error', f'HTTP {response.status_code}')
            else:
                error_msg = "No response received"
            return f"I'm experiencing some technical difficulties. However, I'd be happy to help you learn Python! Could you rephrase your question? Error: {error_msg}"
            
    except requests.exceptions.Timeout:
        return "The request timed out. This might mean the model is still loading. Please try again in a few seconds."
    except requests.exceptions.RequestException as e:
        return f"Connection error. Please check your internet connection and try again."
    except Exception as e:
        # Fallback to a helpful response even on error
        print(f"Error in Hugging Face API call: {str(e)}")
        return f"I encountered an unexpected error. Please try rephrasing your Python question, and I'll do my best to help!"

@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages"""
    try:
        data = request.json
        message = data.get('message', '').strip()
        session_id = data.get('session_id', 'default')
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Initialize conversation history if not exists
        if session_id not in conversations:
            conversations[session_id] = []
        
        # Extract user information (like name) from the message
        extracted_name = extract_user_info(message, session_id)
        
        # Add user message to history
        conversations[session_id].append({
            'role': 'user',
            'content': message,
            'timestamp': datetime.now().isoformat()
        })
        
        # Get response from Hugging Face API (pass session_id for context)
        response_text = call_huggingface_api(message, conversations[session_id], session_id)
        
        # Add assistant response to history
        conversations[session_id].append({
            'role': 'assistant',
            'content': response_text,
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({
            'response': response_text,
            'session_id': session_id
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear', methods=['POST'])
def clear_history():
    """Clear conversation history and user info for a session"""
    try:
        data = request.json
        session_id = data.get('session_id', 'default')
        
        if session_id in conversations:
            conversations[session_id] = []
        
        # Also clear user info for this session
        if session_id in user_info:
            user_info[session_id] = {}
        
        return jsonify({'success': True, 'session_id': session_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

