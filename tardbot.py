import discord
from discord.ext import commands
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
import time
DISCORD_TOKEN = ""

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

model_name = "microsoft/DialoGPT-medium"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16)
model.eval()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

tokenizer.pad_token = tokenizer.eos_token

max_history_turns = 10

user_histories = {}

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}!")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    user_id = message.author.id
    if message.content.startswith("!"):
        user_input = message.content[1:]
    else:
        return

    if user_id not in user_histories:
        user_histories[user_id] = []

    history = user_histories[user_id]

    user_input_ids = tokenizer.encode(user_input[1:] + tokenizer.eos_token, return_tensors='pt').to(device)

    history.append(user_input_ids)
    if len(history) > max_history_turns:
        history = history[-max_history_turns:]
    user_histories[user_id] = history

    bot_input_ids = torch.cat(history, dim=-1)

    attention_mask = torch.ones(bot_input_ids.shape, dtype=torch.long).to(device)

    # Generate response

    chat_history_ids = model.generate(
        bot_input_ids,
        attention_mask=attention_mask,
        max_length=bot_input_ids.shape[-1] + 100,
        min_length=bot_input_ids.shape[-1] + 10,
        pad_token_id=tokenizer.eos_token_id,
        no_repeat_ngram_size=3,
        do_sample=True,
        top_k=50,
        top_p=0.95,
        temperature=0.8
    )



    response_ids = chat_history_ids[:, bot_input_ids.shape[-1]:]

    response_text = tokenizer.decode(response_ids[0], skip_special_tokens=True)

    history.append(response_ids)
    if len(history) > max_history_turns:
        history = history[-max_history_turns:]
    user_histories[user_id] = history

    # Send reply
    time.sleep(1)  # Simulate typing delay
#    await message.channel.send("<@496371325045309442> "+response_text) --For talking to other bot
    await message.channel.send(response_text)

bot.run(DISCORD_TOKEN)