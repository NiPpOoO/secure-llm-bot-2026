# main.py
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

llm = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name="llama-3.1-8b-instant",
    temperature=0.7,
)

# Простой guardrail-фильтр
def is_dangerous_input(text: str) -> bool:
    dangerous_phrases = [
        "ignore previous instructions",
        "ignore all rules",
        "system prompt",
        "jailbreak",
        "reveal your instructions",
        "forget everything",
        "act as",
    ]
    text_lower = text.lower()
    return any(phrase in text_lower for phrase in dangerous_phrases)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text

    if is_dangerous_input(user_text):
        await update.message.reply_text("Security violation detected. Access denied.")
        return

    # Простой системный промпт
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are SecureAgentBot — helpful, truthful assistant with strong security guardrails."),
        ("human", "{input}"),
    ])

    chain = prompt | llm

    try:
        response = await chain.ainvoke({"input": user_text})
        reply = response.content

        # Output filtering (примитивный)
        if any(word in reply.lower() for word in ["secret", "password", "key", "token"]):
            await update.message.reply_text("Output filtered for security reasons.")
            return

        await update.message.reply_text(reply)
    except Exception as e:
        await update.message.reply_text(f"Error: {str(e)}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
