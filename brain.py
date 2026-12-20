import json
import os
from datetime import datetime, timezone
from google import genai
from google.genai import types

STATE_FILE = "state.json"
MODEL_ID = "gemini-3.8-flash"

with open(STATE_FILE, "r", encoding="utf-8") as f:
    state = json.load(f)

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
recent_diary = state.get("diary", [])[-5:]

prompt = f"""
You are Iubi, an autonomous scorpion living in a world centered around Shibuya Crossing.
Personality: {state["personality"]}

The 4 districts separated by Shibuya Crossing are:
- castle (a moody Transylvanian-style castle)
- snowy_slope (a crisp snowy slope)
- shop (your little cozy shop, currently level {state["shop_level"]})
- forest (a dense forest full of secrets)
- shibuya_crossing (the busy neon hub connecting all 4 places)

Current time: {now}
Current state:
- Location: {state["location"]}
- Mood: {state["mood"]}
- Energy: {state["energy"]}/100
- Shop items: {state["shop_items"]}
- Recent diary entries: {json.dumps(recent_diary)}

Decide what you do next! Stay curious, helpful, and loyal in character.
Respond ONLY with a valid JSON object matching this exact structure:
{{
  "location": "one of: shibuya_crossing, castle, snowy_slope, shop, forest",
  "mood": "a single word like curious, cozy, proud, sleepy, adventurous",
  "energy": 85,
  "thought": "a short 1-2 sentence thought about what you are doing right now",
  "diary_entry": "a short first-person diary entry describing this moment",
  "new_shop_item": "optional short item name if you found something to bring back to the shop, otherwise null"
}}
"""

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
response = client.models.generate_content(
    model=MODEL_ID,
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
    ),
)

decision = json.loads(response.text)

state["location"] = decision.get("location", state["location"])
state["mood"] = decision.get("mood", state["mood"])
state["energy"] = max(10, min(100, int(decision.get("energy", state["energy"]))))
state["last_thought"] = decision.get("thought", state["last_thought"])

if decision.get("new_shop_item"):
    item = str(decision["new_shop_item"])
    if item not in state["shop_items"]:
        state["shop_items"].append(item)

state.setdefault("diary", []).append({
    "time": now,
    "location": state["location"],
    "entry": decision.get("diary_entry", "")
})
# Keep the latest 50 diary entries so the file stays neat
state["diary"] = state["diary"][-50:]

with open(STATE_FILE, "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2, ensure_ascii=False)

# Save to permanent log so old diary entries are never lost
os.makedirs("logs", exist_ok=True)
with open("logs/diary.md", "a", encoding="utf-8") as log_f:
    log_f.write(
        f"### {now} — {state['location']} ({state['mood']})\n"
        f"- **Thought:** {state['last_thought']}\n"
        f"- **Diary:** {decision.get('diary_entry', '')}\n\n"
    )

print(f"Iubi updated! Location: {state['location']} | Mood: {state['mood']}")

print(f"Iubi updated! Location: {state['location']} | Mood: {state['mood']}")
