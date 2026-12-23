import os
import time
import hashlib
import streamlit as st
import pandas as pd
from PIL import Image
from pydantic import BaseModel, Field
from typing import List
from google import genai
from google.genai import types

# 1. إعدادات الصفحة (Wide Layout لاستغلال الشاشة كلها)
st.set_page_config(
    page_title="CalorieSnap | AI Nutrition",
    page_icon="📸",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. تهيئة الكاش في Session State لضمان ثبات النتائج وتوفير الـ API Quota
if "analysis_cache" not in st.session_state:
    st.session_state["analysis_cache"] = {}

# 3. تصميم Frontend مع خلفية صورة أكل معمولة Blur وتنسيق RTL
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif !important;
    }

    /* خلفية صورة أكل + طبقة Blur غامقة عشان الكلام يكون واضح */
    .stApp {
        direction: rtl;
        text-align: right;
        background: transparent;
        color: #f8fafc;
    }
    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        background-image:
            linear-gradient(rgba(15, 17, 26, 0.72), rgba(15, 17, 26, 0.80)),
            url("https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=1920&q=80");
        background-size: cover;
        background-position: center;
        filter: blur(8px);
        transform: scale(1.06);
        z-index: -1;
    }

    /* إخفاء الهيدر والفوتر الافتراضي */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .block-container {
        padding-top: 1.8rem !important;
        padding-bottom: 2rem !important;
        max-width: 1380px;
    }

    /* الهيدر العلوي */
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
        font-weight: 600;
        font-size: 0.95rem;
        direction: ltr;
    }

    /* زرار الحساب */
    div.stButton > button {
        background: linear-gradient(90deg, #c084fc, #f472b6) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 12px 20px !important;
        font-size: 1.05rem !important;
        font-weight: 800 !important;
        transition: all 0.25s ease !important;
        box-shadow: 0 8px 20px rgba(192, 132, 252, 0.3) !important;
    }
    div.stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 26px rgba(244, 114, 182, 0.45) !important;
    }

    /* إخفاء الليبل اللي فوق مربع الرفع */
    [data-testid="stFileUploader"] label {
        display: none !important;
    }

    /* تحويل مربع الرفع لنفس الديزاين المنقط الشفاف بالظبط */
    [data-testid="stFileUploaderDropzone"] {
        background: rgba(255, 255, 255, 0.04) !important;
        border: 2px dashed rgba(245, 208, 254, 0.35) !important;
        border-radius: 16px !important;
        min-height: 220px !important;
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

    /* إخفاء كل المحتوى الافتراضي بتاع Streamlit جوه المربع */
    [data-testid="stFileUploaderDropzone"] > div,
    [data-testid="stFileUploaderDropzone"] > span,
    [data-testid="stFileUploaderDropzone"] svg,
    [data-testid="stFileUploaderDropzoneInstructions"] {
        display: none !important;
    }

    /* أيقونة الطبق والنص في النص بالظبط */
    [data-testid="stFileUploaderDropzone"]::before {
        content: "🍽️" !important;
        font-size: 2.8rem !important;
        line-height: 1 !important;
        margin-bottom: 12px !important;
        display: block !important;
    }
    [data-testid="stFileUploaderDropzone"]::after {
        content: "اضغطي هنا أو اسحبي صورة الأكل\AJPG · JPEG · PNG" !important;
        white-space: pre-wrap !important;
        color: #f8fafc !important;
        font-family: 'Cairo', sans-serif !important;
        font-size: 1.05rem !important;
        font-weight: 700 !important;
        line-height: 1.9 !important;
        display: block !important;
    }

    /* زرار Browse شفاف ومغطي المربع كله عشان الضغط في أي مكان يفتح الملفات */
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

    /* اسم الوجبة - متناسق مع ألوان الباستيل بينك واللافندر */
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

    /* كروت الماكروز */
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
        direction: ltr;
        display: inline-block;
    }

    /* إطار الصورة */
    div[data-testid="stImage"] img {
        border-radius: 16px;
        border: 1px solid rgba(255, 255, 255, 0.16);
        max-height: 440px;
        object-fit: cover;
        width: 100%;
    }

    /* مربع الملاحظات */
    .notes-box {
        background: rgba(196, 181, 253, 0.14);
        border-right: 4px solid #c4b5fd;
        border-radius: 12px;
        padding: 12px 16px;
        margin-top: 12px;
        color: #f3e8ff;
        font-size: 0.95rem;
    }
    </style>
""", unsafe_allow_html=True)

# 4. تعريف الـ Schema باستخدام Pydantic
class FoodComponent(BaseModel):
    name: str = Field(description="اسم المكون بالعربي")
    estimated_weight_grams: float = Field(description="الوزن التقديري أو المحدد للمكون بالجرام")
    calories: float = Field(description="السعرات الحرارية للمكون")
    protein_g: float = Field(description="البروتين بالجرام")
    carbs_g: float = Field(description="الكربوهيدرات بالجرام")
    fat_g: float = Field(description="الدهون بالجرام")

class MealAnalysis(BaseModel):
    meal_name: str = Field(description="الاسم العام للوجبة")
    components: List[FoodComponent] = Field(description="قائمة المكونات")
    total_calories: float = Field(description="إجمالي السعرات الحرارية للوجبة")
    notes: str = Field(description="ملاحظات سريعة عن الوجبة أو طريقة الطهي (مثلا مقلي ولا مشوي)")

# 5. دالة لعمل بصمة (SHA-256 Hash) للصورة + المدخلات
def make_cache_key(image_bytes: bytes, mode: str, weight_or_ingredients: str) -> str:
    hasher = hashlib.sha256()
    hasher.update(image_bytes)
    hasher.update(f"|{mode}|{weight_or_ingredients}".encode("utf-8"))
    return hasher.hexdigest()

# 6. قراءة الـ API Key تلقائي
api_key = st.secrets["GEMINI_API_KEY"] if "GEMINI_API_KEY" in st.secrets else os.getenv("GEMINI_API_KEY")

# 7. الهيدر العلوي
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

# 8. تقسيم الصفحة لعمودين: يمين (الإدخال + الزرار + النتيجة) | شمال (رفع ومعاينة الصورة فقط)
col_input, col_output = st.columns([1.2, 1], gap="large")

with col_output:
    uploaded_file = st.file_uploader("ارفعي صورة الأكلة (إجباري)", type=["jpg", "jpeg", "png"])
    image = Image.open(uploaded_file) if uploaded_file is not None else None

    if image is not None:
        # إخفاء مربع الرفع المنقط عشان الصورة تطلع في مكانه بالظبط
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
        "طريقة إدخال الأوزان:",
        ["وزن إجمالي للوجبة", "تحديد المكونات والأوزان"],
        horizontal=True
    )

    total_weight = None
    edited_df = None

    if mode == "وزن إجمالي للوجبة":
        total_weight = st.number_input(
            "الوزن الإجمالي الصافي للوجبة (بالجرام بدون الطبق):",
            min_value=1, value=250, step=10
        )
    else:
        st.caption("اكتبي المكونات وأوزانها بالجرام (دوسي **`+`** تحت الجدول لتزويد صفوف):")
        empty_ingredients = pd.DataFrame(columns=["المكون", "الوزن (جم)"])
        edited_df = st.data_editor(
            empty_ingredients,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "المكون": st.column_config.TextColumn("المكون", required=True),
                "الوزن (جم)": st.column_config.NumberColumn("الوزن (جم)", min_value=1, step=10, required=True),
            }
        )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
    calculate_btn = st.button("✨ احسب السعرات والماكروز", use_container_width=True)

    # تنفيذ الحساب وعرض النتيجة تحت الزرار في الجنب اليمين
    if calculate_btn:
        if not api_key:
            st.error("الـ API Key مش متظبط في إعدادات السيرفر (GEMINI_API_KEY).")
        elif image is None:
            st.error("من فضلك ارفعي صورة الأكلة الأول — الصورة إجبارية!")
        else:
            ingredients_text = ""
            cache_payload = ""

            if mode == "وزن إجمالي للوجبة":
                cache_payload = str(total_weight)
            else:
                valid_rows = edited_df.dropna(subset=["المكون", "الوزن (جم)"])
                valid_rows = valid_rows[valid_rows["المكون"].astype(str).str.strip() != ""]
                if valid_rows.empty:
                    st.error("من فضلك اكتبي مكون واحد على الأقل مع وزنه!")
                    st.stop()
                ingredients_text = "\n".join(
                    f"- {row['المكون']}: {row['الوزن (جم)']} جرام"
                    for _, row in valid_rows.iterrows()
                )
                cache_payload = ingredients_text

            # توليد مفتاح الكاش من الصورة والمدخلات
            image_bytes = uploaded_file.getvalue()
            cache_key = make_cache_key(image_bytes, mode, cache_payload)

            try:
                if cache_key in st.session_state["analysis_cache"]:
                    result = st.session_state["analysis_cache"][cache_key]
                else:
                    with st.spinner("🔍 جاري تحليل الصورة وحساب السعرات..."):
                        client = genai.Client(api_key=api_key)

                        if mode == "وزن إجمالي للوجبة":
                            prompt = f"""
                            أنت خبير تغذية محترف. حلل صورة الطعام دي، علما بأن الوزن الإجمالي الصافي للوجبة هو {total_weight} جرام (بدون الطبق).
                            1. تعرف على الوجبة ومكوناتها بدقة (حتى لو أكل مصري أو عربي زي كشري أو محشي أو فول).
                            2. وزع الوزن الإجمالي ({total_weight} جم) بشكل منطقي على المكونات الظاهرة في الصورة بحيث يساوي مجموع أوزان المكونات {total_weight} جم بالضبط.
                            3. اعتمد في حساب السعرات والماكروز على القيم الغذائية القياسية من قاعدة بيانات USDA لكل 100 جرام.
                            4. احسب السعرات والماكروز (بروتين، كارب، دهون) لكل مكون بناءً على وزنه المقدر.
                            """
                        else:
                            prompt = f"""
                            أنت خبير تغذية محترف. حلل صورة الطعام دي، علما بأن المستخدم حدد المكونات وأوزانها الصافية كالتالي:
                            {ingredients_text}

                            1. التزم بالأوزان المكتوبة بالضبط لكل مكون في حساباتك.
                            2. استعن بالصورة لمعرفة طريقة الطهي (مثلاً مقلي، مشوي، بزيت أو بصوص) أو لو في أي تفاصيل إضافية وأضف ده في الملاحظات وفي الحساب.
                            3. اعتمد في حساب السعرات والماكروز على القيم الغذائية القياسية من قاعدة بيانات USDA لكل 100 جرام.
                            4. احسب السعرات والماكروز (بروتين، كارب، دهون) لكل مكون.
                            """

                        # Auto-Retry تلقائي في حالة خطأ 503 + temperature=0.0 للثبات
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
                        # حفظ النتيجة في الكاش
                        st.session_state["analysis_cache"][cache_key] = result

                # حساب الإجماليات برمجيًا في بايثون لضمان دقة الجمع وتطابقه مع الجدول
                total_calories = sum(item.calories for item in result.components)
                total_protein = sum(item.protein_g for item in result.components)
                total_carbs = sum(item.carbs_g for item in result.components)
                total_fat = sum(item.fat_g for item in result.components)

                st.markdown(f"""
                    <div class="meal-banner">
                        <h3>🍽️ الوجبة: {result.meal_name}</h3>
                    </div>
                    <div class="macro-grid">
                        <div class="macro-card m-cal">
                            <div class="macro-label">🔥 السعرات</div>
                            <div class="macro-value">{total_calories:.0f} kcal</div>
                        </div>
                        <div class="macro-card m-pro">
                            <div class="macro-label">💪 بروتين</div>
                            <div class="macro-value">{total_protein:.1f} g</div>
                        </div>
                        <div class="macro-card m-carb">
                            <div class="macro-label">🌾 كارب</div>
                            <div class="macro-value">{total_carbs:.1f} g</div>
                        </div>
                        <div class="macro-card m-fat">
                            <div class="macro-label">🥑 دهون</div>
                            <div class="macro-value">{total_fat:.1f} g</div>
                        </div>
                    </div>
                """, unsafe_allow_html=True)

                df = pd.DataFrame([
                    {
                        "المكون": item.name,
                        "الوزن (جم)": round(item.estimated_weight_grams),
                        "السعرات (kcal)": round(item.calories),
                        "بروتين (جم)": round(item.protein_g, 1),
                        "كارب (جم)": round(item.carbs_g, 1),
                        "دهون (جم)": round(item.fat_g, 1),
                    }
                    for item in result.components
                ])
                st.dataframe(df, use_container_width=True, hide_index=True)

                st.markdown(f"""
                    <div class="notes-box">
                        <strong>💡 ملاحظات:</strong> {result.notes}
                    </div>
                """, unsafe_allow_html=True)

            except Exception as e:
                st.error(f"حصل خطأ: {e}")
