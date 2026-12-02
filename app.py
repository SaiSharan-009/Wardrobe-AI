import os
from datetime import datetime, timezone

import cloudinary
import cloudinary.uploader
import streamlit as st
from dotenv import load_dotenv
from google import genai
from pymongo import MongoClient
from pymongo.server_api import ServerApi

load_dotenv()

st.set_page_config(page_title="WardrobeAI", page_icon="👕", layout="wide")

# ---------- CONNECTIONS ----------
@st.cache_resource
def get_database():
    uri = os.getenv("MONGODB_URI", "").strip()
    if not uri:
        raise ValueError("MONGODB_URI is missing in your .env file.")
    client = MongoClient(
        uri,
        server_api=ServerApi("1"),
        serverSelectionTimeoutMS=10000
    )
    client.admin.command("ping")
    return client["wardrobeai"]["clothes"]

def configure_cloudinary():
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    api_key = os.getenv("CLOUDINARY_API_KEY", "").strip()
    api_secret = os.getenv("CLOUDINARY_API_SECRET", "").strip()
    if not all([cloud_name, api_key, api_secret]):
        raise ValueError("Cloudinary credentials are missing in your .env file.")
    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True
    )

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing in your .env file.")
    return genai.Client(api_key=api_key)

# ---------- SCORING ----------
def score_item(item, occasion, weather):
    """Return a transparent 0-100 suitability score for one clothing item."""
    occasion_tags = item.get("occasions") or []
    weather_tags = item.get("weather") or []

    occasion_score = 100 if occasion in occasion_tags else 45
    weather_score = 100 if weather in weather_tags else 40

    # Simple, explainable scoring. These weights add up to 100%.
    total = (0.55 * occasion_score) + (0.45 * weather_score)
    return round(total)

def choose_best(items, category, occasion, weather):
    candidates = [x for x in items if x.get("category") == category]
    if not candidates:
        return None
    return max(candidates, key=lambda x: score_item(x, occasion, weather))

def gemini_verdict(occasion, weather, outfit, score):
    client = get_gemini_client()
    outfit_text = "\n".join(
        f"- {item['category']}: {item['name']} (color: {item['color']})"
        for item in outfit
    )
    prompt = f"""
You are a practical personal stylist. Evaluate this outfit.
Occasion: {occasion}
Weather: {weather}
Items:
{outfit_text}

The application's mathematical compatibility score is {score}/100.
Use this score as given; do not change it or invent another score.
Return:
1. Verdict: exactly one of Best, Good, or Pass.
2. One short explanation.
3. One practical styling tip.
4. One weather-related suggestion.
Be honest and concise. If the combination is incomplete or unsuitable, say so.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    text = getattr(response, "text", None)
    return text.strip() if text and text.strip() else "Gemini returned an empty response."

# ---------- UI ----------
st.title("👕 WardrobeAI")
st.caption("Upload clothes, store them in MongoDB + Cloudinary, and get AI outfit recommendations.")

with st.sidebar:
    st.header("Project status")
    st.write("Database: MongoDB Atlas")
    st.write("Image storage: Cloudinary")
    st.write("AI stylist: Google Gemini")
    st.divider()
    st.info("Add your API keys to the .env file before using the app.")

tab_upload, tab_recommend, tab_wardrobe = st.tabs(
    ["📤 Upload clothing", "✨ Outfit recommendation", "🧥 My wardrobe"]
)

# ---------- UPLOAD ----------
with tab_upload:
    st.subheader("Upload a clothing item")
    uploaded_file = st.file_uploader(
        "Choose a clothing image",
        type=["jpg", "jpeg", "png", "webp"]
    )

    col1, col2 = st.columns(2)
    with col1:
        item_name = st.text_input("Item name", placeholder="Blue casual shirt")
        category = st.selectbox(
            "Category", ["Top", "Bottom", "Shoes", "Outerwear", "Accessory"]
        )
        color = st.selectbox(
            "Main color",
            ["Black", "White", "Blue", "Navy", "Grey", "Brown", "Beige",
             "Green", "Red", "Yellow", "Other"]
        )
    with col2:
        occasions = st.multiselect(
            "Suitable occasions",
            ["Casual", "Smart Casual", "Formal", "Party", "Sports"],
            default=["Casual", "Smart Casual"]
        )
        weather_tags = st.multiselect(
            "Suitable weather",
            ["Sunny", "Rainy", "Cold", "Cloudy", "Hot"],
            default=["Sunny", "Cloudy"]
        )

    if uploaded_file:
        st.image(uploaded_file, caption="Selected clothing image", width=220)

    if st.button("Upload item to Cloudinary + MongoDB", type="primary"):
        if not uploaded_file:
            st.error("Please choose an image first.")
        elif not item_name.strip():
            st.error("Please enter an item name.")
        elif not occasions or not weather_tags:
            st.error("Select at least one occasion and one weather type.")
        else:
            try:
                collection = get_database()
                configure_cloudinary()

                upload_result = cloudinary.uploader.upload(
                    uploaded_file.getvalue(),
                    folder="wardrobeai",
                    resource_type="image"
                )
                document = {
                    "name": item_name.strip(),
                    "category": category,
                    "color": color,
                    "occasions": occasions,
                    "weather": weather_tags,
                    "image_url": upload_result["secure_url"],
                    "cloudinary_public_id": upload_result["public_id"],
                    "created_at": datetime.now(timezone.utc)
                }
                try:
                    inserted = collection.insert_one(document)
                except Exception:
                    cloudinary.uploader.destroy(upload_result["public_id"])
                    raise
                st.success(f"Uploaded successfully! MongoDB ID: {inserted.inserted_id}")
                st.image(upload_result["secure_url"], caption="Image saved in Cloudinary", width=220)
            except Exception as error:
                st.error(f"Upload failed: {error}")
                st.caption("Check your .env credentials, Atlas Network Access, and internet connection.")

# ---------- RECOMMENDATION ----------
with tab_recommend:
    st.subheader("Find an outfit")
    occasion_choice = st.selectbox(
        "Occasion", ["Smart Casual", "Casual", "Formal", "Party", "Sports"]
    )
    weather_choice = st.selectbox(
        "Weather", ["Rainy", "Sunny", "Cold", "Cloudy", "Hot"]
    )
    if st.button("Recommend my outfit", type="primary"):
        try:
            collection = get_database()
            items = list(collection.find({}, {"_id": 0}))
            if not items:
                st.warning("Your wardrobe is empty. Upload at least one item first.")
            else:
                outfit = []
                missing = []
                for category_name in ["Top", "Bottom", "Shoes"]:
                    chosen = choose_best(items, category_name, occasion_choice, weather_choice)
                    if chosen:
                        outfit.append(chosen)
                    else:
                        missing.append(category_name)

                if missing:
                    st.warning("Upload these categories to complete an outfit: " + ", ".join(missing))

                if outfit:
                    item_scores = [
                        score_item(x, occasion_choice, weather_choice) for x in outfit
                    ]
                    mathematical_score = round(sum(item_scores) / len(item_scores))
                    st.markdown("### Recommended items")
                    columns = st.columns(len(outfit))
                    for column, item in zip(columns, outfit):
                        with column:
                            st.image(item.get("image_url", ""), use_container_width=True)
                            st.write(f"**{item['name']}**")
                            st.caption(f"{item['category']} • {item['color']}")
                            st.caption(
                                f"Suitability: {score_item(item, occasion_choice, weather_choice)}/100"
                            )

                    st.metric("Mathematical outfit score", f"{mathematical_score}/100")

                    if len(outfit) == 3:
                        st.markdown("### Gemini's final evaluation")
                        with st.spinner("Gemini is evaluating your outfit..."):
                            evaluation = gemini_verdict(
                                occasion_choice, weather_choice, outfit, mathematical_score
                            )
                        st.write(evaluation)
                    else:
                        st.info("Add the missing clothing categories to get a complete outfit and Gemini evaluation.")
        except Exception as error:
            st.error(f"Recommendation failed: {error}")
            st.caption("Check your MongoDB and Gemini API settings.")

# ---------- WARDROBE ----------
with tab_wardrobe:
    st.subheader("Items saved in MongoDB")
    if st.button("Refresh wardrobe"):
        st.rerun()
    try:
        collection = get_database()
        saved_items = list(collection.find().sort("created_at", -1))
        if not saved_items:
            st.info("No clothing items uploaded yet.")
        else:
            st.success(f"{len(saved_items)} item(s) found in MongoDB.")
            for item in saved_items:
                left, right = st.columns([1, 3])
                with left:
                    st.image(item.get("image_url", ""), use_container_width=True)
                with right:
                    st.write(f"**{item['name']}**")
                    st.write(
                        f"Category: {item['category']} | Color: {item['color']}"
                    )
                    st.write("Occasions: " + ", ".join(item.get("occasions", [])))
                    st.write("Weather: " + ", ".join(item.get("weather", [])))
                    image_url = item.get("image_url", "")
                    if image_url:
                        st.markdown(f"[Open Cloudinary image]({image_url})")
                st.divider()
    except Exception as error:
        st.error(f"Could not load wardrobe: {error}")
