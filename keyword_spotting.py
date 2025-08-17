import speech_recognition as sr
import time
import geocoder
from twilio.rest import Client
from datetime import datetime

# ===== USER SETTINGS =====
MIC_INDEX = 0  # Working mic from your test
TRIGGER_KEYWORDS = {"help", "save me", "save-me", "saveme", "hello"}
SEND_TO_NUMBER = " "  # Destination phone number
TWILIO_FROM_NUMBER = " "
TWILIO_ACCOUNT_SID = " "
TWILIO_AUTH_TOKEN = " "
ALERT_COOLDOWN_SECS = 60
FALLBACK_LOCATION_TEXT = "Location unavailable. Please call immediately."
# =========================

def send_sms(body: str):
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    message = client.messages.create(
        body=body,
        from_=TWILIO_FROM_NUMBER,
        to=SEND_TO_NUMBER
    )
    print(f"SMS sent. SID: {message.sid}")

def get_location():
    try:
        g = geocoder.ip("me")
        if g.ok and g.latlng:
            lat, lon = g.latlng
            return lat, lon
    except:
        pass
    return None

def format_location_message(lat, lon):
    maps_link = f"https://maps.google.com/?q={lat},{lon}"
    return f"ALERT: Trigger word detected.\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n" \
           f"Location: {lat:.6f}, {lon:.6f}\n{maps_link}"

def format_fallback_message():
    return f"ALERT: Trigger word detected.\n{FALLBACK_LOCATION_TEXT}\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

def normalize_text(t: str):
    return t.lower().strip()

def contains_trigger(text: str):
    t = normalize_text(text)
    return any(k in t for k in TRIGGER_KEYWORDS)

if __name__ == "__main__":
    r = sr.Recognizer()
    mic = sr.Microphone(device_index=MIC_INDEX)

    last_alert_time = 0
    print(f"Using microphone index {MIC_INDEX}")

    with mic as source:
        print("Adjusting for ambient noise... stay quiet.")
        r.adjust_for_ambient_noise(source, duration=1)

    while True:
        with mic as source:
            print("Listening for trigger words...")
            audio = r.listen(source, timeout=5, phrase_time_limit=4)

        try:
            text = r.recognize_google(audio)
            print(f"Heard: {text}")
            if contains_trigger(text):
                now = time.time()
                if now - last_alert_time >= ALERT_COOLDOWN_SECS:
                    loc = get_location()
                    if loc:
                        lat, lon = loc
                        msg = format_location_message(lat, lon)
                    else:
                        msg = format_fallback_message()
                    send_sms(msg)
                    last_alert_time = now
                else:
                    print("Alert cooldown active.")
        except sr.UnknownValueError:
            print("Could not understand audio.")
        except sr.RequestError as e:
            print(f"Google Speech Recognition error: {e}")

        time.sleep(0.2)

