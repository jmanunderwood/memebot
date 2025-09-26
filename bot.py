import requests
import json
import discord
import tomli as tomllib #I stole the code, so aliasing it to tomllib so I don't have to change anything else lmao
import ollama
import re
import os


# load config
with open("config.toml", 'rb') as f: 
    config_data = tomllib.load(f)

TOKEN = config_data['discord']['token']  
API_URL = 'http://localhost:11434/api/chat'

HISTORY_FILE_PATH = "history.json"

def load_conversation_history():
    if os.path.exists(HISTORY_FILE_PATH):
        with open(HISTORY_FILE_PATH, 'r') as file:
            return json.load(file)
    return []

def save_conversation_history():
    with open(HISTORY_FILE_PATH, 'w') as file:
        json.dump(conversation_history, file)

conversation_history = load_conversation_history() #List

intents = discord.Intents.default()
intents.message_content = True  
client = discord.Client(intents=intents)


def generate_response(prompt):
    conversation_history.append({
        "role": "user",
        "content": prompt
    })

    if len(conversation_history) > 10:
        conversation_history.pop(1)

    save_conversation_history()

    data = {
        "model": config_data['ollama']['model'],
        "messages": conversation_history, 
        "stream": False 
    }

    response = requests.post(API_URL, json=data)
    print("Raw Response Content:", response.text)  #Debug

    try: #Error catching, fuck you cam
        response_data = response.json()
        assistant_message = re.sub(r'<think>.*?</think>', '', response_data['message']['content'], flags=re.DOTALL).strip()

        conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })

        return assistant_message
    except requests.exceptions.JSONDecodeError:
        return "Error: Invalid API response"


@client.event
async def on_ready():
    print(f'Logged in as {client.user}')



@client.event
async def on_message(message):
    if message.author == client.user:
        return

#    if message.author.bot == True:
#           return

    if client.user.mentioned_in(message):
        prompt = message.content  
        prompt = f"{message.author.display_name} says: " + prompt
        try: #more shit ass best practices
        # prompt = message.content.replace(f"<@!{client.user.id}>", "").strip() --Why did I comment this out?
            async with message.channel.typing():
             if prompt:
                 response = generate_response(prompt)
                 await message.channel.send(response)
        except discord.errors.Forbidden:
            print(f"Error: Bot does not have permission to type in {message.channel.name}")
            return




client.run(TOKEN)