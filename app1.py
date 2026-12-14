import streamlit as st
from supabase import create_client, Client
from PIL import Image, ImageOps
import io
from datetime import datetime

# --- 1. SUPABASE కనెక్షన్ (ఇక్కడ మీ వివరాలు ఇవ్వండి) ---
SUPABASE_URL = "మీ_SUPABASE_PROJECT_URL_ఇక్కడ_పేస్ట్_చేయండి"
SUPABASE_KEY = "మీ_SUPABASE_ANON_KEY_ఇక్కడ_పేస్ట్_చేయండి"

@st.cache_resource
def init_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase: Client = init_supabase()

# --- 2. ID CARD A4 పేజీలో మెర్జ్ చేసే ఫంక్షన్ ---
def merge_id_cards_to_a4(front_bytes, back_bytes):
    # 300 DPI వద్ద A4 సైజు (2480 x 3508 pixels)
    a4_width, a4_height = 2480, 3508
    a4_sheet = Image.new("RGB", (a4_width, a4_height), "white")
    
    # స్టాండర్డ్ ID Card సైజు (85.6mm x 54mm -> ~1011 x 638 pixels at 300 DPI)
    card_w, card_h = 1011, 638
    
    img_front = Image.open(io.BytesIO(front_bytes)).convert("RGB")
    img_back = Image.open(io.BytesIO(back_bytes)).convert("RGB")
    
    img_front = img_front.resize((card_w, card_h))
    img_back = img_back.resize((card_w, card_h))
    
    # కార్డు చుట్టూ సన్నని బార్డర్
    img_front = ImageOps.expand(img_front, border=3, fill="black")
    img_back = ImageOps.expand(img_back, border=3, fill="black")
    
    # A4 పేజీ పైన పక్కపక్కనే అతికించడం
    a4_sheet.paste(img_front, (180, 250))
    a4_sheet.paste(img_back, (1280, 250))
    
    output_buffer = io.BytesIO()
    a4_sheet.save(output_buffer, format="PDF", resolution=300.0)
    return output_buffer.getvalue()

# --- 3. పేజీ సెటప్ & కస్టమ్ UI ---
st.set_page_config(page_title="RVS Xerox & Prints", page_icon="🖨️", layout="wide")

st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        padding: 25px;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 20px;
    }
    .service-card {
        background-color: #ffffff;
        border-left: 5px solid #e60000;
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        color: #111;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
    <div class="main-header">
        <h1>🖨️ RVS XEROX & PRINTS</h1>
        <p>Fast Printing • Auto ID Card Layout • Airtel Digital Services | Jonnalagaruvu, Bhimavaram</p>
        <p>📞 9133665887 | 8522868463</p>
    </div>
""", unsafe_allow_html=True)

menu = st.sidebar.radio("మెనూ (Navigation)", ["🛒 Customer Order & Services", "🔐 Admin Dashboard"])

# ==========================================
# CUSTOMER VIEW
# ==========================================
if menu == "🛒 Customer Order & Services":
    col1, col2 = st.columns([1.2, 1])

    with col1:
        st.subheader("📤 మీ ప్రింట్ ఆర్డర్ పంపండి")
        service_type = st.selectbox("సర్వీస్ ఎంచుకోండి (Select Service)", [
            "Black & White Xerox / Print",
            "Color Printout",
            "ID Card (Front & Back on Single A4 Page)",
            "Passport Size Photos",
            "Lamination & Spiral Binding"
        ])

        with st.form("order_form", clear_on_submit=True):
            c_name = st.text_input("మీ పేరు (Name)*")
            c_phone = st.text_input("మొబైల్ నంబర్ (Mobile Number)*")
            
            c1, c2 = st.columns(2)
            with c1:
                p_size = st.selectbox("పేజీ సైజు", ["A4", "A3", "Legal", "Photo Paper"])
            with c2:
                copies = st.number_input("కాపీలు (Copies)", min_value=1, value=1)

            # ID Card అయితే ప్రత్యేకంగా 2 అప్‌లోడ్ బాక్సులు
            if service_type == "ID Card (Front & Back on Single A4 Page)":
                st.info("💡 ముందు (Front) మరియు వెనుక (Back) ఫోటోలు అప్‌లోడ్ చేయండి. ఆటోమేటిక్‌గా ఒకే A4 పేజీలో సెట్ అవుతుంది.")
                id_front = st.file_uploader("ID Card Front Side (ముందు వైపు)", type=["jpg", "jpeg", "png"])
                id_back = st.file_uploader("ID Card Back Side (వెనుక వైపు)", type=["jpg", "jpeg", "png"])
                normal_files = None
            else:
                normal_files = st.file_uploader("ఫైల్స్ అప్‌లోడ్ చేయండి (PDF, JPG, PNG)", type=["pdf", "jpg", "jpeg", "png"], accept_multiple_files=True)
                id_front, id_back = None, None

            notes = st.text_input("ఇతర సూచనలు (ఉదా: Both sides print)")
            submitted = st.form_submit_button("🚀 ఆర్డర్ పంపండి (Submit Order)")

            if submitted:
                if not c_name or not c_phone:
                    st.error("⚠️ పేరు మరియు మొబైల్ నంబర్ తప్పనిసరి!")
                else:
                    order_id = f"RVS-{datetime.now().strftime('%d%H%M%S')}"
                    uploaded_urls = []

                    with st.spinner("మీ ఫైల్స్ అప్‌లోడ్ అవుతున్నాయి..."):
                        # ID Card మెర్జ్ లాజిక్
                        if service_type == "ID Card (Front & Back on Single A4 Page)":
                            if not id_front or not id_back:
                                st.error("⚠️ దయచేసి ID Card ముందు మరియు వెనుక రెండు ఫోటోలు అప్‌లోడ్ చేయండి.")
                                st.stop()
                            merged_pdf = merge_id_cards_to_a4(id_front.getvalue(), id_back.getvalue())
                            file_path = f"{order_id}_ID_Card_A4_Ready.pdf"
                            supabase.storage.from_("print_files").upload(file_path, merged_pdf, {"content-type": "application/pdf"})
                            public_url = supabase.storage.from_("print_files").get_public_url(file_path)
                            uploaded_urls.append(public_url)
                        
                        # సాధారణ ఫైల్స్ అప్‌లోడ్
                        else:
                            if not normal_files:
                                st.error("⚠️ కనీసం ఒక ఫైల్ అప్‌లోడ్ చేయండి.")
                                st.stop()
                            for f in normal_files:
                                file_path = f"{order_id}_{f.name}"
                                supabase.storage.from_("print_files").upload(file_path, f.getvalue(), {"content-type": f.type})
                                public_url = supabase.storage.from_("print_files").get_public_url(file_path)
                                uploaded_urls.append(public_url)

                        # డేటాబేస్ లో ఆర్డర్ సేవ్ చేయడం
                        supabase.table("orders").insert({
                            "order_id": order_id,
                            "customer_name": c_name,
                            "phone": c_phone,
                            "service": service_type,
                            "page_size": p_size,
                            "copies": copies,
                            "file_urls": ",".join(uploaded_urls),
                            "notes": notes
                        }).execute()

                    st.success(f"✅ ఆర్డర్ విజయవంతంగా అందింది! Order ID: **{order_id}**")
                    st.balloons()

    with col2:
        st.subheader("🌟 మా ఇతర సేవలు (Our Services)")
        st.markdown("""
        <div class="service-card">
            <h4>📱 Airtel Digital Services</h4>
            <ul>
                <li><b>Airtel MNP:</b> మీ నంబర్ మారకుండా Airtel లోకి పోర్ట్ చేయబడును.</li>
                <li><b>New 5G SIMs:</b> తక్షణ యాక్టివేషన్‌తో కొత్త సిమ్ కార్డులు.</li>
                <li><b>Airtel Payments Bank:</b> మనీ ట్రాన్స్‌ఫర్, క్యాష్ విత్‌డ్రా & అకౌంట్ ఓపెనింగ్.</li>
            </ul>
        </div>
        <div class="service-card" style="border-left-color: #2c5364;">
            <h4>📄 Xerox & Online Services</h4>
            <ul>
                <li>B&W మరియు కలర్ ప్రింటింగ్ (A4 / A3 / Legal)</li>
                <li>ఆధార్, పాన్, ఓటర్ ID కార్డ్ PVC & లామినేషన్</li>
                <li>స్పైరల్ బైండింగ్ మరియు ఆన్‌లైన్ అప్లికేషన్లు</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# ADMIN DASHBOARD
# ==========================================
elif menu == "🔐 Admin Dashboard":
    st.subheader("📊 Live Orders Dashboard (శాశ్వత డేటాబేస్)")
    pwd = st.sidebar.text_input("Admin Password:", type="password")
    
    if pwd == "rvs123":
        if st.button("🔄 Refresh Orders (కొత్త ఆర్డర్లు చూడండి)"):
            st.rerun()

        response = supabase.table("orders").select("*").order("id", desc=True).execute()
        orders = response.data

        if not orders:
            st.info("ఇంకా ఎలాంటి ఆర్డర్లు రాలేదు.")
        else:
            for order in orders:
                with st.expander(f"🆕 {order['order_id']} | {order['customer_name']} ({order['phone']}) — {order['service']}", expanded=True):
                    c1, c2 = st.columns([1.5, 1])
                    with c1:
                        st.write(f"**Service:** {order['service']}")
                        st.write(f"**Size & Copies:** {order['page_size']} — **{order['copies']} Copies**")
                        st.write(f"**Notes:** {order['notes']}")
                    with c2:
                        st.write("**Print Ready Files (క్లిక్ చేసి డౌన్‌లోడ్ చేసుకోండి):**")
                        urls = order['file_urls'].split(",")
                        for idx, url in enumerate(urls, 1):
                            st.markdown(f"📄 [Download Print File {idx}]({url})")
    elif pwd != "":
        st.error("❌ తప్పు పాస్‌వర్డ్!")
