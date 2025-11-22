from flask import Flask, render_template, request, jsonify
import os
import re
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def load_knowledge_base():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    knowledge_path = os.path.join(current_dir, 'knowledge', 'knowledge.txt')
    
    try:
        with open(knowledge_path, 'r', encoding='utf-8') as file:
            return file.read()
    except Exception as e:
        return f"Error: {str(e)}"

def search_knowledge(query, knowledge_content):
    """Simple search to find relevant parts of knowledge"""
    lines = knowledge_content.split('\n')
    relevant_lines = []
    
    query_lower = query.lower()
    for line in lines:
        if query_lower in line.lower():
            relevant_lines.append(line)
    
    return '\n'.join(relevant_lines) if relevant_lines else knowledge_content

def make_links_clickable(text):
    """Convert URLs in text to clickable HTML links"""
    # Regex pattern to match URLs
    url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
    
    def replace_with_link(match):
        url = match.group(0)
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return f'<a href="{url}" target="_blank" rel="noopener noreferrer" class="chat-link">{url}</a>'
    
    # Replace URLs with clickable links
    text_with_links = re.sub(url_pattern, replace_with_link, text)
    
    return text_with_links

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        user_message = request.json.get('message')
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        # Load knowledge
        knowledge_content = load_knowledge_base()
        
        # Find relevant knowledge for this specific question
        relevant_knowledge = search_knowledge(user_message, knowledge_content)
        
        system_prompt = f"""
        You are a helpful assistant. Use this specific information to answer the user's question:
        
        RELEVANT KNOWLEDGE:
        {relevant_knowledge}
        
        Instructions:
        - Answer based on the knowledge provided above
        - If the information isn't in the knowledge, say "I don't have specific information about this in my knowledge base, but generally..."
        - Be accurate and helpful
        - When providing URLs, make sure to include the full URL including https://
        """
        
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=1024,
            temperature=0.7,
        )
        
        bot_reply = response.choices[0].message.content
        
        # Make links clickable in the response
        bot_reply_with_links = make_links_clickable(bot_reply)
        
        return jsonify({'response': bot_reply_with_links})
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'error': 'An error occurred'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)