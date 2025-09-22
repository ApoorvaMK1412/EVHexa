import tkinter as tk
import threading
import speech_recognition as sr
import pyttsx3
import webbrowser
import requests
from geopy.geocoders import Nominatim
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import os

# Import API keys from config.py
from config import (
    THINGSPEAK_CHANNEL_ID,
    THINGSPEAK_READ_API_KEY,
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI,
    OPENCHARGEMAP_API_KEY
)

# Initialize modules
recognizer = sr.Recognizer()
tts_engine = pyttsx3.init()
geolocator = Nominatim(user_agent="geoapiExercises")

# Spotify Setup
sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET,
    redirect_uri=SPOTIFY_REDIRECT_URI,
    scope='user-read-playback-state user-modify-playback-state user-read-currently-playing'
))

# ----------------- Functions -----------------

def speak(text):
    print(f"Assistant: {text}")
    tts_engine.say(text)
    tts_engine.runAndWait()

def listen():
    with sr.Microphone() as source:
        speak("Listening...")
        audio = recognizer.listen(source)
        try:
            command = recognizer.recognize_google(audio)
            print(f"You said: {command}")
            return command
        except sr.UnknownValueError:
            speak("Sorry, I didn't catch that.")
        except sr.RequestError:
            speak("Sorry, my speech service is down.")
        return ""

def get_thingspeak_data():
    try:
        url = f"https://api.thingspeak.com/channels/{THINGSPEAK_CHANNEL_ID}/feeds.json?api_key={THINGSPEAK_READ_API_KEY}&results=1"
        response = requests.get(url)
        data = response.json()
        feeds = data.get('feeds', [])
        if feeds:
            field2 = feeds[0].get('field2')
            return f"Battery: {field2}%" if field2 else "No battery data."
        return "No data found."
    except Exception as e:
        return f"Error: {e}"

def play_spotify_music(song_name):
    results = sp.search(q=song_name, limit=1)
    if results['tracks']['items']:
        track = results['tracks']['items'][0]
        devices = sp.devices()
        for d in devices['devices']:
            if d['is_active']:
                sp.start_playback(device_id=d['id'], uris=[track['uri']])
                speak(f"Playing {track['name']} by {track['artists'][0]['name']}")
                return
        speak("Please open Spotify and start playing a song first.")
    else:
        speak("Song not found on Spotify.")

def open_youtube():
    webbrowser.open("https://www.youtube.com")
    speak("Opening YouTube.")

def get_current_location():
    try:
        res = requests.get("https://ipinfo.io/json")
        location = res.json().get("loc", "")
        if location:
            lat, lon = map(float, location.split(","))
            return lat, lon
    except:
        speak("Could not determine your current location.")
    return None, None

def get_charging_station_availability(lat, lon, max_results=5): 
    url = f"https://api.openchargemap.io/v3/poi/?output=json&latitude={lat}&longitude={lon}&maxresults={max_results}&key={OPENCHARGEMAP_API_KEY}"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            stations = response.json()
            station_info = []
            for station in stations:
                name = station.get("AddressInfo", {}).get("Title", "Unknown")
                station_info.append(f"{name}")
            return station_info or ["No charging stations found nearby."]
        else:
            return [f"Error: Unable to fetch data. Status code {response.status_code}"]
    except Exception as e:
        return [f"Error: {e}"]

def open_charging_map():
    speak("Finding charging stations near you.")
    lat, lon = get_current_location()
    if lat and lon:
        webbrowser.open(f"https://www.google.com/maps/search/EV+charging+station/@{lat},{lon},14z")
        speak("Here are some EV charging stations near your location.")
        availability = get_charging_station_availability(lat, lon)
        for station in availability:
            speak(station)
    else:
        speak("Unable to get your location to find charging stations.")

def run_voice_command():
    command = listen().lower()
    if "battery" in command:
        info = get_thingspeak_data()
        speak(info)
    elif "spotify" in command or "play music" in command:
        speak("Which song?")
        song = listen()
        if song:
            play_spotify_music(song)
    elif "charging" in command:
        open_charging_map()
    elif "youtube" in command:
        open_youtube()
    else:
        speak("Sorry, I didn't understand that.")

# ----------------- GUI -----------------

def start_gui():
    window = tk.Tk()
    window.title("E V Hexa Assistant")
    window.geometry("400x400")

    tk.Label(window, text="E V Hexa Voice Assistant", font=("Helvetica", 16)).pack(pady=20)

    tk.Button(window, text="🎤 Voice Command", command=lambda: threading.Thread(target=run_voice_command).start()).pack(pady=10)
    tk.Button(window, text="🔋 Check Battery", command=lambda: threading.Thread(target=lambda: speak(get_thingspeak_data())).start()).pack(pady=10)
    tk.Button(window, text="▶ Play Spotify Song", command=lambda: threading.Thread(target=lambda: speak("Which song?") or play_spotify_music(listen())).start()).pack(pady=10)
    tk.Button(window, text="📍 Find Charging Station", command=lambda: threading.Thread(target=open_charging_map).start()).pack(pady=10)
    tk.Button(window, text="📺 Open YouTube", command=lambda: threading.Thread(target=open_youtube).start()).pack(pady=10)
    tk.Button(window, text="❌ Exit", command=window.quit).pack(pady=20)

    window.mainloop()

# ----------------- Main -----------------

if __name__ == "__main__":
    speak("Launching E V Hexa Assistant.")
    start_gui()
