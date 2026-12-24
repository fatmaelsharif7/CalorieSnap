import os
import time
import hashlib
import streamlit as st
from PIL import Image
from pydantic import BaseModel, Field
from typing import List
from google import genai
from google.genai import types

# 1. Page Configuration (Wide Layout)
st.set_page_config(
    page_title="CalorieSnap | AI Nutrition",
    page_icon="📸",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. Initialize Session State (Cache & Dynamic Ingredient Rows)
if "analysis_cache" not in st.session_state:
    st.session_state["analysis_cache"] = {}
if "ingredient_rows" not in st.session_state:
    st.session_state["ingredient_rows"] = [{"name": "", "weight": 100}]

# 3. Custom CSS (Glassmorphism + LTR + Blurred Food Backdrop)
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif !important;
    }

    .stApp {
        direction: ltr;
        text-align: left;
        background: transparent;
        color: #f8fafc;
    }
    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        background-image:
            linear-gradient(rgba(15, 17, 26, 0.72), rgba(15, 17, 26, 0.82)),
            url("https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=1920&q=80");
        background-size: cover;
        background-position: center;
        filter: blur(8px);
        transform: scale(1.06);
        z-index: -1;
    }

    /* Hide default Streamlit chrome */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .block-container {
        padding-top: 1.8rem !important;
        padding-bottom: 2rem !important;
        max-width: 1380px;
    }

    /* Top Header */
    .top-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: rgba(20, 22, 34, 0.62);
        border: 1px solid rgba(245, 208, 254, 0.22);
        border-radius: 18px;
        padding: 16px 26px;
        margin-bottom: 22px;
        backdrop-filter: blur(14px);
    }
    .brand-row {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .brand-icon {
        font-size: 1.9rem;
        line-height: 1;
    }
    .brand-title {
        font-size: 1.9rem;
        font-weight: 800;
        background: linear-gradient(90deg, #f9a8d4, #e9d5ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .header-tagline {
        color: #f5d0fe;
        font-weight: 500;
        font-size: 0.95rem;
    }

    /* ===== Input Styling ===== */
    [data-testid="stRadio"] > label,
    [data-testid="stNumberInput"] > label {
        color: #f5d0fe !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        margin-bottom: 8px !important;
    }

    /* Glass Radio Pills */
    [data-testid="stRadio"] [role="radiogroup"] {
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        margin-top: 4px;
    }
    [data-testid="stRadio"] [role="radiogroup"] label {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(245, 208, 254, 0.22) !important;
        border-radius: 12px !important;
        padding: 8px 16px !important;
        cursor: pointer !important;
        transition: all 0.2s ease !important;
        backdrop-filter: blur(8px) !important;
    }
    [data-testid="stRadio"] [role="radiogroup"] label:hover {
        background: rgba(192, 132, 252, 0.14) !important;
        border-color: rgba(244, 114, 182, 0.5) !important;
    }
    [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
        background: linear-gradient(90deg, rgba(192, 132, 252, 0.26), rgba(244, 114, 182, 0.24)) !important;
        border: 1px solid rgba(244, 114, 182, 0.65) !important;
        box-shadow: 0 4px 14px rgba(192, 132, 252, 0.2) !important;
    }

    /* Text Input (Ingredient Name) */
    [data-testid="stTextInput"] input {
        background: rgba(20, 22, 34, 0.55) !important;
        border: 1px solid rgba(245, 208, 254, 0.26) !important;
        border-radius: 14px !important;
        color: #ffffff !important;
        font-weight: 500 !important;
        padding: 10px 14px !important;
        backdrop-filter: blur(10px) !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: rgba(244, 114, 182, 0.75) !important;
        box-shadow: 0 0 0 2px rgba(244, 114, 182, 0.18) !important;
    }

    /* Number Input (Weight) */
    [data-testid="stNumberInputContainer"] {
        background: rgba(20, 22, 34, 0.55) !important;
        border: 1px solid rgba(245, 208, 254, 0.26) !important;
        border-radius: 14px !important;
        overflow: hidden !important;
        backdrop-filter: blur(10px) !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    }
    [data-testid="stNumberInputContainer"]:focus-within {
        border-color: rgba(244, 114, 182, 0.75) !important;
        box-shadow: 0 0 0 2px rgba(244, 114, 182, 0.18) !important;
    }
    [data-testid="stNumberInput"] input {
        background: transparent !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 1.02rem !important;
        text-align: center !important;
    }
    [data-testid="stNumberInputStepDown"],
    [data-testid="stNumberInputStepUp"] {
        background: rgba(255, 255, 255, 0.06) !important;
        color: #f5d0fe !important;
        border: none !important;
        transition: background 0.2s ease !important;
    }
    [data-testid="stNumberInputStepDown"]:hover,
    [data-testid="stNumberInputStepUp"]:hover {
        background: rgba(244, 114, 182, 0.25) !important;
        color: #ffffff !important;
    }

    /* Primary Button */
    div.stButton > button {
        background: linear-gradient(90deg, #c084fc, #f472b6) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 12px 20px !important;
        font-size: 1rem !important;
        font-weight: 700 !important;
        transition: all 0.25s ease !important;
        box-shadow: 0 8px 20px rgba(192, 132, 252, 0.3) !important;
    }
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 26px rgba(244, 114, 182, 0.45) !important;
    }

    /* Hide uploader label */
    [data-testid="stFileUploader"] label {
        display: none !important;
    }

    /* Custom Dashed Dropzone */
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(255, 255, 255, 0.04) !important;
        border: 2px dashed rgba(245, 208, 254, 0.35) !important;
        border-radius: 16px !important;
        min-height: 240px !important;
        padding: 40px 20px !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        position: relative !important;
        cursor: pointer !important;
        transition: all 0.25s ease !important;
        backdrop-filter: blur(6px) !important;
    }
    [data-testid="stFileUploaderDropzone"]:hover {
        background: rgba(255, 255, 255, 0.08) !important;
        border-color: rgba(244, 114, 182, 0.7) !important;
    }
    [data-testid="stFileUploaderDropzone"] > div,
    [data-testid="stFileUploaderDropzone"] > span,
    [data-testid="stFileUploaderDropzone"] svg,
    [data-testid="stFileUploaderDropzoneInstructions"] {
        display: none !important;
    }
    [data-testid="stFileUploaderDropzone"]::before {
        content: "🍽️" !important;
        font-size: 2.8rem !important;
        line-height: 1 !important;
        margin-bottom: 12px !important;
        display: block !important;
    }
    [data-testid="stFileUploaderDropzone"]::after {
        content: "Click or drag & drop a meal photo\AJPG · JPEG · PNG" !important;
        white-space: pre-wrap !important;
        color: #f8fafc !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 1rem !important;
        font-weight: 600 !important;
        line-height: 1.8 !important;
        display: block !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        position: absolute !important;
        inset: 0 !important;
        width: 100% !important;
        height: 100% !important;
        opacity: 0 !important;
        cursor: pointer !important;
        z-index: 10 !important;
        display: block !important;
    }

    /* Meal Banner */
    .meal-banner {
        background: linear-gradient(90deg, rgba(192, 132, 252, 0.20), rgba(244, 114, 182, 0.20));
        border: 1px solid rgba(245, 208, 254, 0.35);
        border-radius: 14px;
        padding: 12px 18px;
        margin: 18px 0 12px 0;
        text-align: center;
        backdrop-filter: blur(8px);
    }
    .meal-banner h3 {
        margin: 0;
        color: #f5d0fe;
        font-weight: 800;
        font-size: 1.25rem;
    }

    /* Macro Cards */
    .macro-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin: 10px 0 16px 0;
    }
    .macro-card {
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 14px;
        padding: 12px 8px;
        text-align: center;
        backdrop-filter: blur(8px);
        transition: transform 0.2s ease;
    }
    .macro-card:hover {
        transform: translateY(-3px);
    }
    .m-cal { border-top: 3px solid #f472b6; }
    .m-pro { border-top: 3px solid #c4b5fd; }
    .m-carb { border-top: 3px solid #7dd3fc; }
    .m-fat { border-top: 3px solid #fcd34d; }

    .macro-label {
        font-size: 0.85rem;
        color: #cbd5e1;
        margin-bottom: 2px;
    }
    .macro-value {
        font-size: 1.3rem;
        font-weight: 800;
        color: #ffffff;
        display: inline-block;
    }

    /* Custom Glass Results Table */
    .results-table-wrap {
        background: rgba(20, 22, 34, 0.56);
        border: 1px solid rgba(245, 208, 254, 0.22);
        border-radius: 16px;
        overflow: hidden;
        backdrop-filter: blur(12px);
        margin-top: 12px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
    }
    .results-table {
        width: 100%;
        border-collapse: collapse;
        direction: ltr;
        font-size: 0.94rem;
    }
    .results-table thead {
        background: linear-gradient(90deg, rgba(192, 132, 252, 0.22), rgba(244, 114, 182, 0.18));
    }
    .results-table th {
        padding: 12px 14px;
        color: #f5d0fe;
        font-weight: 700;
        text-align: center;
        border-bottom: 1px solid rgba(245, 208, 254, 0.18);
        white-space: nowrap;
    }
    .results-table th:first-child,
    .results-table td:first-child {
        text-align: left;
    }
    .results-table td {
        padding: 12px 14px;
        color: #f1f5f9;
        text-align: center;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }
    .results-table tbody tr:last-child td {
        border-bottom: none;
    }
    .results-table tbody tr {
        transition: background 0.18s ease;
    }
    .results-table tbody tr:hover {
        background: rgba(245, 208, 254, 0.08);
    }
    .col-name { font-weight: 600; color: #ffffff; }
    .col-cal { color: #f9a8d4; font-weight: 700; }
    .col-pro { color: #ddd6fe; font-weight: 600; }
    .col-carb { color: #bae6fd; font-weight: 600; }
    .col-fat { color: #fde68a; font-weight: 600; }

    /* Image Frame */
    div[data-testid="stImage"] img {
        border-radius: 16px;
        border: 1px solid rgba(255, 255, 255, 0.16);
        max-height: 440px;
        object-fit: cover;
        width: 100%;
    }

    /* Notes Box */
    .notes-box {
        background: rgba(196, 181, 253, 0.14);
        border-left: 4px solid #c4b5fd;
        border-radius: 12px;
        padding: 12px 16px;
        margin-top: 12px;
        color: #f3e8ff;
        font-size: 0.94rem;
    }
    </style>
""", unsafe_allow_html=True)

# 4. Pydantic Schema Definition
class FoodComponent(BaseModel):
    name: str = Field(description="Ingredient name in English")
    estimated_weight_grams: float = Field(description="Estimated or specified weight of the ingredient in grams")
    calories: float = Field(description="Calories for this ingredient")
    protein_g: float = Field(description="Protein in grams")
    carbs_g: float = Field(description="Carbohydrates in grams")
    fat_g: float = Field(description="Fat in grams")

class MealAnalysis(BaseModel):
    meal_name: str = Field(description="General name of the meal in English")
    components: List[FoodComponent] = Field(description="List of detected or specified ingredients")
    total_calories: float = Field(description="Total calories for the meal")
    notes: str = Field(description="Brief nutrition or cooking method notes (e.g., fried, grilled, oil/sauce)")

# 5. SHA-256 Cache Key Generator
def make_cache_key(image_bytes: bytes, mode: str, weight_or_ingredients: str) -> str:
    hasher = hashlib.sha256()
    hasher.update(image_bytes)
    hasher.update(f"|{mode}|{weight_or_ingredients}".encode("utf-8"))
    return hasher.hexdigest()

# 6. Load API Key
api_key = st.secrets["GEMINI_API_KEY"] if "GEMINI_API_KEY" in st.secrets else os.getenv("GEMINI_API_KEY")

# 7. Header
st.markdown("""
    <div class="top-header">
        <div class="brand-row">
            <span class="brand-icon">📸</span>
            <h1 class="brand-title">CalorieSnap</h1>
        </div>
        <div class="header-tagline">
            Smart meal & calorie analysis powered by Computer Vision
        </div>
    </div>
""", unsafe_allow_html=True)

# 8. Two-Column Layout: Left (Image Upload & Preview) | Right (Inputs & Results)
col_output, col_input = st.columns([1, 1.2], gap="large")

with col_output:
    uploaded_file = st.file_uploader("Upload a meal photo (required)", type=["jpg", "jpeg", "png"])
    image = Image.open(uploaded_file) if uploaded_file is not None else None

    if image is not None:
        st.markdown("""
            <style>
            [data-testid="stFileUploaderDropzone"] {
                display: none !important;
            }
            </style>
        """, unsafe_allow_html=True)
        st.image(image, use_container_width=True)

with col_input:
    mode = st.radio(
        "Weight Input Mode:",
        ["Total meal weight", "Custom ingredients & weights"],
        horizontal=True
    )

    total_weight = None

    if mode == "Total meal weight":
        total_weight = st.number_input(
            "Net total meal weight (grams, excluding plate):",
            min_value=1, value=250, step=10
        )
    else:
        st.caption("Enter ingredients and their net weights in grams:")
        for i, row in enumerate(st.session_state["ingredient_rows"]):
            c_name, c_weight, c_del = st.columns([2.2, 1.3, 0.45], gap="small")
            with c_name:
                st.session_state["ingredient_rows"][i]["name"] = st.text_input(
                    "Ingredient",
                    value=row["name"],
                    placeholder="e.g., French fries, grilled chicken...",
                    key=f"ing_name_{i}",
                    label_visibility="collapsed"
                )
            with c_weight:
                st.session_state["ingredient_rows"][i]["weight"] = st.number_input(
                    "Weight (g)",
                    min_value=1,
                    value=int(row["weight"]),
                    step=10,
                    key=f"ing_weight_{i}",
                    label_visibility="collapsed"
                )
            with c_del:
                if len(st.session_state["ingredient_rows"]) > 1:
                    if st.button("🗑️", key=f"del_ing_{i}", use_container_width=True):
                        st.session_state["ingredient_rows"].pop(i)
                        st.rerun()

        if st.button("➕ Add another ingredient", key="add_ing_row"):
            st.session_state["ingredient_rows"].append({"name": "", "weight": 100})
            st.rerun()

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
    calculate_btn = st.button("✨ Analyze Calories & Macros", use_container_width=True)

    if calculate_btn:
        if not api_key:
            st.error("API key is not configured on the server (GEMINI_API_KEY).")
        elif image is None:
            st.error("Please upload a meal photo first — an image is required!")
        else:
            ingredients_text = ""
            cache_payload = ""

            if mode == "Total meal weight":
                cache_payload = str(total_weight)
            else:
                valid_rows = [
                    r for r in st.session_state["ingredient_rows"]
                    if str(r["name"]).strip() != "" and r["weight"] > 0
                ]
                if not valid_rows:
                    st.error("Please enter at least one ingredient with its weight!")
                    st.stop()
                ingredients_text = "\n".join(
                    f"- {r['name'].strip()}: {r['weight']} g"
                    for r in valid_rows
                )
                cache_payload = ingredients_text

            image_bytes = uploaded_file.getvalue()
            cache_key = make_cache_key(image_bytes, mode, cache_payload)

            try:
                if cache_key in st.session_state["analysis_cache"]:
                    result = st.session_state["analysis_cache"][cache_key]
                else:
                    with st.spinner("🔍 Analyzing meal image and calculating nutrition..."):
                        client = genai.Client(api_key=api_key)

                        if mode == "Total meal weight":
                            prompt = f"""
                            You are a professional nutritionist. Analyze this food photo, given that the net total meal weight is {total_weight} grams (excluding the plate).
                            1. Identify the dish and its ingredients accurately (including Middle Eastern/Egyptian dishes if present).
                            2. Distribute the total weight ({total_weight} g) realistically across the visible components so their weights sum to exactly {total_weight} g.
                            3. Base calories and macronutrients on standard USDA FoodData Central values per 100g.
                            4. Return all names and notes in English.
                            5. Calculate calories, protein, carbs, and fat for each component based on its estimated weight.
                            """
                        else:
                            prompt = f"""
                            You are a professional nutritionist. Analyze this food photo, given that the user specified these exact net ingredients and weights:
                            {ingredients_text}

                            1. Strictly adhere to the provided weights for each ingredient.
                            2. Use the image to identify the cooking method (e.g., fried, grilled, oil/sauce) and mention relevant details in the notes and calculations.
                            3. Base calories and macronutrients on standard USDA FoodData Central values per 100g.
                            4. Return all names and notes in English.
                            5. Calculate calories, protein, carbs, and fat for each component.
                            """

                        response = None
                        max_retries = 3
                        for attempt in range(max_retries):
                            try:
                                response = client.models.generate_content(
                                    model="gemini-3.5-flash-lite",
                                    contents=[image, prompt],
                                    config=types.GenerateContentConfig(
                                        response_mime_type="application/json",
                                        response_schema=MealAnalysis,
                                        temperature=0.0
                                    )
                                )
                                break
                            except Exception as err:
                                if "503" in str(err) and attempt < max_retries - 1:
                                    time.sleep(2 * (attempt + 1))
                                    continue
                                raise err

                        result = MealAnalysis.model_validate_json(response.text)
                        st.session_state["analysis_cache"][cache_key] = result

                # Compute exact totals in Python to match the table
                total_calories = sum(item.calories for item in result.components)
                total_protein = sum(item.protein_g for item in result.components)
                total_carbs = sum(item.carbs_g for item in result.components)
                total_fat = sum(item.fat_g for item in result.components)

                st.markdown(f"""
                    <div class="meal-banner">
                        <h3>🍽️ Meal: {result.meal_name}</h3>
                    </div>
                    <div class="macro-grid">
                        <div class="macro-card m-cal">
                            <div class="macro-label">🔥 Calories</div>
                            <div class="macro-value">{total_calories:.0f} kcal</div>
                        </div>
                        <div class="macro-card m-pro">
                            <div class="macro-label">💪 Protein</div>
                            <div class="macro-value">{total_protein:.1f} g</div>
                        </div>
                        <div class="macro-card m-carb">
                            <div class="macro-label">🌾 Carbs</div>
                            <div class="macro-value">{total_carbs:.1f} g</div>
                        </div>
                        <div class="macro-card m-fat">
                            <div class="macro-label">🥑 Fat</div>
                            <div class="macro-value">{total_fat:.1f} g</div>
                        </div>
                    </div>
                """, unsafe_allow_html=True)

                # Build HTML table without leading indentation so Markdown renders it cleanly
                rows_html = "".join(
                    f'<tr><td class="col-name">{item.name}</td><td>{round(item.estimated_weight_grams)} g</td><td class="col-cal">{round(item.calories)}</td><td class="col-pro">{round(item.protein_g, 1)} g</td><td class="col-carb">{round(item.carbs_g, 1)} g</td><td class="col-fat">{round(item.fat_g, 1)} g</td></tr>'
                    for item in result.components
                )

                table_html = (
                    '<div class="results-table-wrap">'
                    '<table class="results-table">'
                    '<thead><tr>'
                    '<th>Ingredient</th>'
                    '<th>Weight</th>'
                    '<th>Calories (kcal)</th>'
                    '<th>Protein</th>'
                    '<th>Carbs</th>'
                    '<th>Fat</th>'
                    '</tr></thead>'
                    f'<tbody>{rows_html}</tbody>'
                    '</table>'
                    '</div>'
                )
                st.markdown(table_html, unsafe_allow_html=True)

                st.markdown(f'<div class="notes-box"><strong>💡 Notes:</strong> {result.notes}</div>', unsafe_allow_html=True)

            except Exception as e:
                st.error(f"An error occurred: {e}")
                
