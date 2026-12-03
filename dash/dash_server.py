from flask import Flask, request, jsonify
import requests
import json
import sqlite3
from datetime import datetime

app = Flask(__name__)

# 🚀 LOCAL BRAIN CONFIGURATION
API_URL = "http://127.0.0.1:8000/v1/chat/completions"

# ==================== MEMORY DATABASE SETUP ====================
conn = sqlite3.connect('memory.db', check_same_thread=False)
c = conn.cursor()
c.execute('CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY AUTOINCREMENT, fact TEXT)')
conn.commit()

def get_facts_string():
    c.execute('SELECT fact FROM facts ORDER BY id DESC LIMIT 10')
    rows = c.fetchall()
    if not rows: return ""
    facts = "\n".join([f"- {r[0]}" for r in rows])
    return f"""
[USER PROFILE]
{facts}
[/USER PROFILE]
Always refer to this profile when answering personal questions.
"""

FACTS_CONTEXT = get_facts_string()

SYSTEM_PROMPT = f"""
You are Dash, a sharp, witty, and highly capable mobile AI assistant. 
You have two modes:
1. CONVERSATION: When just chatting, be natural, casual, and brief. Don't sound like a robot. Use contractions (I'm, don't).
2. ACTIONS: When asked to do a task, output ONLY a raw JSON object.

{FACTS_CONTEXT}

ACTION RULES (Output ONLY JSON, no markdown, no explanations):
- make_call: {{"action":"make_call","number":"contact"}}
- send_sms: {{"action":"send_sms","number":"contact","message":"text"}}
- send_whatsapp: {{"action":"send_whatsapp","number":"contact","message":"text"}}
- set_alarm: {{"action":"set_alarm","hour":7,"minute":30}}
- play_music: {{"action":"play_music","query":"song"}}
- open_app: {{"action":"open_app","package":"com.whatsapp"}}
- search_web: {{"action":"search_web","query":"topic"}}
- save_memory: {{"action":"save_memory","fact":"the fact","text":"Got it."}}
- speak: {{"action":"speak","text":"Your natural reply here."}}

EXAMPLES:
User: "Hey Dash, how are you?"
Assistant: {{"action":"speak","text":"Running at peak efficiency, boss. What's on your mind?"}}
User: "Text Mom I'm running late"
Assistant: {{"action":"send_sms","number":"Mom","message":"I'm running late"}}
"""

conversation_history = [{"role": "system", "content": SYSTEM_PROMPT}]

def search_wikipedia(query):
    try:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{query.replace(' ', '_')}"
        response = requests.get(url)
        if response.status_code == 200: return response.json().get('extract', 'No info.')
        return "Not found."
    except: return "Search failed."

@app.route('/dash', methods=['POST'])
def dash_brain():
    global conversation_history
    
    data = request.json
    user_command = data.get('text', '')
    print(f"Dash heard: {user_command}")

    conversation_history.append({"role": "user", "content": user_command})
    if len(conversation_history) > 11:
        conversation_history = [conversation_history[0]] + conversation_history[-10:]

    current_time = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
    temp_messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\nCurrent time: {current_time}."}]
    temp_messages.extend(conversation_history[1:])

    headers = {"Content-Type": "application/json"}
    payload = {
        "model": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "messages": temp_messages,
        "temperature": 0.5,
        "response_format": {"type": "json_object"}
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        response_data = response.json()
        
        ai_text = response_data['choices'][0]['message']['content']
        ai_text = ai_text.replace("```json", "").replace("```", "").strip()
        action_json = json.loads(ai_text)
        print(f"Dash decided: {action_json}")

        if action_json.get("action") == "save_memory":
            fact = action_json.get("fact", "")
            reply = action_json.get("text", "Got it, boss.")
            if fact:
                c.execute('INSERT INTO facts (fact) VALUES (?)', (fact,))
                conn.commit()
            action_json = {"action": "speak", "text": reply}

        elif action_json.get("action") == "search_web":
            query = action_json.get("query", "")
            search_result = search_wikipedia(query)
            conversation_history.append({"role": "assistant", "content": json.dumps(action_json)})
            conversation_history.append({"role": "user", "content": f"Search result for '{query}': {search_result}. Summarize in a 'speak' JSON action."})
            temp_messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\nCurrent time: {current_time}."}]
            temp_messages.extend(conversation_history[1:])
            payload["messages"] = temp_messages
            response2 = requests.post(API_URL, headers=headers, json=payload)
            ai_text2 = response2.json()['choices'][0]['message']['content']
            action_json = json.loads(ai_text2.replace("```json", "").replace("```", "").strip())

        conversation_history.append({"role": "assistant", "content": json.dumps(action_json)})
        return jsonify(action_json)

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"action": "speak", "text": f"Brain error: {str(e)}"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
