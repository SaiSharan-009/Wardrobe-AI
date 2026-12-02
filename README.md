# WardrobeAI - Beginner Edition

## What this app does
- Uploads clothing images to Cloudinary.
- Saves clothing metadata and Cloudinary image URLs in MongoDB Atlas.
- Recommends a Top + Bottom + Shoes combination for a selected occasion and weather.
- Calculates a transparent mathematical suitability score.
- Sends the outfit and score to Gemini for a Best / Good / Pass-style evaluation and styling advice.

## Requirements
- Python 3.12 recommended
- MongoDB Atlas account
- Cloudinary account
- Google Gemini API key

## Windows setup

1. Extract the ZIP file.
2. Open the extracted `WardrobeAI_Beginner` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create and activate a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

6. Copy `.env.example` and rename the copy to `.env`.
7. Fill in your MongoDB Atlas URI, Cloudinary credentials, and Gemini API key.
8. Run the application:

   ```powershell
   streamlit run app.py
   ```

9. Open the local URL printed in the terminal (usually http://localhost:8501).

## MongoDB Atlas setup
- Create a free cluster.
- Create a database user and password.
- In Network Access, add your current IP address.
- In your cluster, choose Connect > Drivers > Python and copy the URI.
- Replace the username/password placeholders and paste it into `.env`.
- The app automatically creates the `wardrobeai` database and `clothes` collection after the first successful upload.

## Cloudinary setup
- Open the Cloudinary Console.
- Copy Cloud Name, API Key, and API Secret into `.env`.
- The app uploads images into the `wardrobeai` folder.

## Gemini setup
- Create an API key in Google AI Studio.
- Paste it into `GEMINI_API_KEY` in `.env`.
- The app uses the `gemini-2.5-flash` model name.

## Demonstration flow
1. Upload a Top, Bottom, and Shoes item.
2. For each item, select suitable occasions and weather.
3. Open Outfit recommendation.
4. Choose Smart Casual and Rainy.
5. Click Recommend my outfit.
6. Show the calculated score and Gemini's evaluation.
7. Open My wardrobe to show saved MongoDB records and Cloudinary images.

## Notes
- The score is a transparent demo heuristic, not a trained fashion model.
- Weather is selected manually; this beginner version does not call a live weather API.
- Gemini's verdict and tips are generated live when the API key and quota are valid.
- Do not share your `.env` file or commit it to GitHub.
