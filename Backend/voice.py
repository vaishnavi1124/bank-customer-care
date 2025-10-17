# Backend\voice.py

import os
import time
import speech_recognition as sr
import pyttsx3
from openai import OpenAI
from dotenv import load_dotenv
 
# Load environment variables from .env
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
 
# Initialize OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)
 
# Initialize TTS engine
tts = pyttsx3.init()
tts.setProperty('rate', 180)
tts.setProperty('volume', 1.0)
 
# Initialize microphone
recognizer = sr.Recognizer()
mic = sr.Microphone()
 
# Speak function
def speak(text):
    print("🤖 Chatbot:", text)
    tts.say(text)
    tts.runAndWait()
 
# Chatbot function using new OpenAI API syntax
def ask_gpt(prompt, chat_history):
    chat_history.append({"role": "user", "content": prompt})
    try:
        response = client.chat.completions.create(
            model="gpt-4",  # or "gpt-3.5-turbo"
            messages=chat_history,
            temperature=0.7,
            max_tokens=150,
        )
        reply = response.choices[0].message.content.strip()
        chat_history.append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        print("❌ OpenAI Error:\n", e)
        return "Sorry, I couldn't process that."
 
# Main loop
def main():
    print("🎤 Voice Chatbot Ready! Speak into your mic. Say 'exit' to quit.")
    chat_history = [{"role": "system", "content": "You are a helpful and fast AI assistant."}]
 
    while True:
        try:
            with mic as source:
                recognizer.adjust_for_ambient_noise(source)
                print("🎙️ Listening...")
                audio = recognizer.listen(source, timeout=5)
 
            user_input = recognizer.recognize_google(audio)
            print("👤 You:", user_input)
 
            if user_input.lower() in ["exit", "quit", "stop"]:
                speak("Goodbye!")
                break
 
            reply = ask_gpt(user_input, chat_history)
            speak(reply)
 
        except sr.WaitTimeoutError:
            print("⏱️ Timeout: No speech detected.")
        except sr.UnknownValueError:
            print("❌ Could not understand audio.")
        except sr.RequestError as e:
            print(f"🔌 STT error: {e}")
        except KeyboardInterrupt:
            speak("Shutting down. Goodbye!")
            break
 
if __name__ == "__main__":
    main()
 
 