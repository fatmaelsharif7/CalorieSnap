# 📸 CalorieSnap — AI Nutrition & Calorie Analyzer

**CalorieSnap** is an intelligent, RTL-friendly meal analysis web application built with **Streamlit** and **Google Gemini Vision API**. It analyzes food photos, estimates macronutrients (Protein, Carbs, Fats) and calories based on **USDA** standard values, and returns structured, consistent results through a sleek glassmorphism interface.

---

## ✨ Key Features

- **Computer Vision Meal Recognition:** Identifies dishes (including Middle Eastern & Egyptian cuisine) and cooking methods directly from meal photos.
- **Two Weight Input Modes:**
  - *Total Meal Weight:* Automatically distributes the net meal weight across detected components.
  - *Custom Ingredients & Weights:* Lets users specify exact ingredients and gram weights in a dynamic editor.
- **Structured Outputs with Pydantic:** Enforces strict JSON schema validation for meal names, components, weights, calories, macros, and nutrition notes.
- **Production-Ready Consistency:**
  - `temperature=0.0` for deterministic responses.
  - **SHA-256 Hash Caching** in `st.session_state` to serve instant, identical results for repeated inputs and save API quota.
  - **Python-side Totals Calculation** to guarantee macro/calorie totals always match the component breakdown table.
  - Automatic retry logic for transient `503` API errors.
- **Modern RTL UI:** Wide-layout dark glassmorphism theme, pastel pink & lavender accents, blurred food backdrop, and a custom dotted-dropzone uploader that swaps smoothly with the uploaded meal preview.

---

## 🛠️ Tech Stack

- **Frontend / App Framework:** Streamlit, Custom CSS (RTL, Glassmorphism)
- **AI / Vision:** Google GenAI SDK (`gemini-3.5-flash-lite`)
- **Data Validation & Processing:** Pydantic, Pandas, Pillow
- **Caching & Hashing:** Python `hashlib` (SHA-256)

---

## 🚀 Run Locally

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/fatmaelsharif7/CalorieSnap.git](https://github.com/fatmaelsharif7/CalorieSnap.git)
   cd CalorieSnap
