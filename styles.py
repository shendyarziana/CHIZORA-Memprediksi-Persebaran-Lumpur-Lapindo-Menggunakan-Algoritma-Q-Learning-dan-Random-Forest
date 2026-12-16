import streamlit as st


def inject_chizora_styles():
    """Menyuntikkan sistem desain custom earth-tone CHIZORA ke dalam Streamlit."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

        :root {
            --deep-espresso: #38291F;
            --dark-brown: #493527;
            --warm-bronze: #9A7138;
            --antique-gold: #B38A4A;
            --sand-beige: #D8C5A5;
            --ivory-bg: #F5F1E8;
            --warm-white: #FFFCF6;
            --border-bronze: rgba(154, 113, 56, 0.32);
            --shadow-soft: 0 10px 30px rgba(56, 41, 31, 0.07);
            --shadow-hover: 0 16px 36px rgba(56, 41, 31, 0.13);
        }

        /* ===== ANIMATIONS ===== */
        @keyframes spinSlow {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        @keyframes pulseRadar {
            0% { transform: scale(0.88); opacity: 0.72; }
            70% { transform: scale(1.22); opacity: 0.0; }
            100% { transform: scale(0.88); opacity: 0.0; }
        }

        @keyframes fadeInUp {
            0% { opacity: 0; transform: translateY(10px); }
            100% { opacity: 1; transform: translateY(0); }
        }

        @keyframes shimmerGold {
            0% { background-position: -200% center; }
            100% { background-position: 200% center; }
        }

        @keyframes floatSubtle {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-4px); }
        }

        /* ===== GLOBAL CANVAS & TOPOGRAPHIC BACKGROUND ===== */
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            color: var(--deep-espresso);
        }

        .stApp {
            background-color: var(--ivory-bg);
            background-image:
                radial-gradient(circle at 12% 10%, rgba(216, 197, 165, 0.42) 0%, transparent 45%),
                radial-gradient(circle at 88% 85%, rgba(179, 138, 74, 0.14) 0%, transparent 48%),
                linear-gradient(160deg, #F5F1E8 0%, #EFE8D8 52%, #F5F1E8 100%);
            background-attachment: fixed;
        }

        [data-testid="stAppViewContainer"]::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 0;
            opacity: 0.34;
            background-image: url("data:image/svg+xml,%3Csvg width='520' height='520' viewBox='0 0 520 520' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%239A7138' stroke-width='0.75' stroke-opacity='0.24'%3E%3Cpath d='M-40 120 C 80 60, 180 190, 310 140 C 420 98, 480 40, 560 95'/%3E%3Cpath d='M-40 155 C 95 95, 195 220, 325 175 C 430 138, 490 80, 560 130'/%3E%3Cpath d='M-40 190 C 110 135, 210 255, 340 210 C 440 175, 500 120, 560 165'/%3E%3Cpath d='M-30 340 C 90 290, 170 410, 295 370 C 400 336, 465 270, 550 320'/%3E%3Cpath d='M-30 375 C 105 325, 185 445, 310 405 C 415 370, 480 305, 550 355'/%3E%3Cpath d='M60 -20 C 120 90, 40 210, 110 310 C 170 395, 95 470, 145 550'/%3E%3Cpath d='M380 -20 C 330 85, 430 190, 365 295 C 310 385, 410 460, 355 550'/%3E%3Ccircle cx='260' cy='260' r='165' stroke-dasharray='3 7'/%3E%3Ccircle cx='260' cy='260' r='225' stroke-dasharray='2 9'/%3E%3C/g%3E%3C/svg%3E");
            background-size: 520px 520px;
        }

        [data-testid="stMainBlockContainer"] {
            position: relative;
            z-index: 1;
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1380px;
            animation: fadeInUp 0.45s ease-out;
        }

        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        #MainMenu, footer {
            visibility: hidden;
        }

        /* ===== SIDEBAR — DEEP ESPRESSO & BRONZE ARCHITECTURE ===== */
        section[data-testid="stSidebar"] {
            background-color: #38291F !important;
            background-image:
                radial-gradient(circle at 20% 12%, rgba(179, 138, 74, 0.16) 0%, transparent 45%),
                linear-gradient(180deg, #38291F 0%, #2D2018 55%, #38291F 100%) !important;
            border-right: 1.5px solid rgba(179, 138, 74, 0.38);
            box-shadow: 6px 0 28px rgba(32, 22, 15, 0.25);
        }

        section[data-testid="stSidebar"]::before {
            content: "";
            position: absolute;
            inset: 0;
            pointer-events: none;
            opacity: 0.22;
            background-image: url("data:image/svg+xml,%3Csvg width='260' height='420' viewBox='0 0 260 420' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='%23D8C5A5' stroke-width='0.7'%3E%3Cpath d='M-20 70 Q 90 30, 170 95 T 280 80'/%3E%3Cpath d='M-20 105 Q 100 65, 180 130 T 280 115'/%3E%3Cpath d='M-20 270 Q 80 220, 165 295 T 280 275'/%3E%3Cpath d='M-20 305 Q 95 255, 175 330 T 280 310'/%3E%3Cline x1='24' y1='0' x2='24' y2='420' stroke-dasharray='2 6'/%3E%3Cline x1='236' y1='0' x2='236' y2='420' stroke-dasharray='2 6'/%3E%3C/g%3E%3C/svg%3E");
        }

        section[data-testid="stSidebar"] * {
            color: #F5F1E8;
        }

        /* Sidebar Navigation Buttons — Rata Kiri Lurus */
        section[data-testid="stSidebar"] .stButton > button,
        section[data-testid="stSidebar"] button {
            width: 100% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            text-align: left !important;
            background: rgba(73, 53, 39, 0.35) !important;
            color: #E7DCC8 !important;
            border: 1px solid rgba(216, 197, 165, 0.14) !important;
            border-radius: 11px !important;
            padding: 0.68rem 1.15rem !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            letter-spacing: 0.2px;
            transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1) !important;
            margin-bottom: 4px !important;
        }

        section[data-testid="stSidebar"] button > div,
        section[data-testid="stSidebar"] button [data-testid="stMarkdownContainer"],
        section[data-testid="stSidebar"] button p {
            width: 100% !important;
            display: flex !important;
            justify-content: flex-start !important;
            text-align: left !important;
            margin: 0 !important;
            font-variant-numeric: tabular-nums !important;
        }

        section[data-testid="stSidebar"] .stButton > button:hover {
            background: linear-gradient(90deg, rgba(154, 113, 56, 0.42) 0%, rgba(179, 138, 74, 0.22) 100%) !important;
            border-color: rgba(179, 138, 74, 0.65) !important;
            color: #FFFCF6 !important;
            transform: translateX(4px);
            box-shadow: 0 4px 16px rgba(179, 138, 74, 0.22);
        }

        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #9A7138 0%, #B38A4A 60%, #8C632D 100%) !important;
            color: #FFFCF6 !important;
            border: 1px solid #E5C896 !important;
            font-weight: 700 !important;
            box-shadow: 0 6px 20px rgba(179, 138, 74, 0.38), inset 0 1px 0 rgba(255, 252, 246, 0.32) !important;
        }

        /* ===== MAIN AREA BUTTONS ===== */
        [data-testid="stMainBlockContainer"] .stButton > button {
            border-radius: 10px !important;
            font-weight: 700 !important;
            font-size: 0.88rem !important;
            letter-spacing: 0.4px !important;
            padding: 0.58rem 1.25rem !important;
            transition: all 0.26s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }

        [data-testid="stMainBlockContainer"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #493527 0%, #38291F 55%, #5A412F 100%) !important;
            color: #FFFCF6 !important;
            border: 1.5px solid #B38A4A !important;
            box-shadow: 0 6px 18px rgba(56, 41, 31, 0.22) !important;
        }

        [data-testid="stMainBlockContainer"] .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #9A7138 0%, #B38A4A 100%) !important;
            color: #FFFCF6 !important;
            border-color: #38291F !important;
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(154, 113, 56, 0.35) !important;
        }

        [data-testid="stMainBlockContainer"] .stButton > button[kind="secondary"] {
            background: var(--warm-white) !important;
            color: var(--deep-espresso) !important;
            border: 1.5px solid var(--warm-bronze) !important;
            box-shadow: 0 3px 10px rgba(56, 41, 31, 0.06) !important;
        }

        [data-testid="stMainBlockContainer"] .stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #9A7138 0%, #B38A4A 100%) !important;
            color: #FFFCF6 !important;
            border-color: #9A7138 !important;
            transform: translateY(-1px);
            box-shadow: 0 8px 18px rgba(154, 113, 56, 0.25) !important;
        }

        /* Download Button Styling */
        [data-testid="stDownloadButton"] > button {
            background: linear-gradient(135deg, #9A7138 0%, #B38A4A 100%) !important;
            color: #FFFCF6 !important;
            border: 1px solid #38291F !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            padding: 0.55rem 1.2rem !important;
            transition: all 0.25s ease !important;
        }
        [data-testid="stDownloadButton"] > button:hover {
            background: linear-gradient(135deg, #38291F 0%, #493527 100%) !important;
            border-color: #B38A4A !important;
            transform: translateY(-2px);
        }

        /* ===== HERO BANNER & EDITORIAL HEADERS ===== */
        .chizora-hero {
            position: relative;
            overflow: hidden;
            background: linear-gradient(135deg, #FFFCF6 0%, #F4ECDC 58%, #EADCC3 100%);
            border: 1.5px solid rgba(154, 113, 56, 0.42);
            border-radius: 18px;
            padding: 26px 32px;
            margin-bottom: 22px;
            box-shadow: 0 14px 36px rgba(56, 41, 31, 0.09);
        }

        .chizora-hero::after {
            content: "";
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, #38291F, #9A7138, #D8C5A5, #B38A4A, #38291F);
            background-size: 200% auto;
            animation: shimmerGold 6s linear infinite;
        }

        .hero-kicker {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 2px;
            text-transform: uppercase;
            color: #9A7138;
            background: rgba(154, 113, 56, 0.11);
            border: 1px solid rgba(154, 113, 56, 0.32);
            padding: 4px 12px;
            border-radius: 999px;
            margin-bottom: 10px;
        }

        .hero-title {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 2.15rem;
            font-weight: 800;
            color: #38291F;
            letter-spacing: 1.5px;
            line-height: 1.1;
            margin: 0;
        }

        .hero-subtitle {
            font-size: 1.02rem;
            font-weight: 600;
            color: #493527;
            margin-top: 6px;
            margin-bottom: 12px;
        }

        .hero-meta-strip {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 14px;
            padding-top: 12px;
            border-top: 1px solid rgba(154, 113, 56, 0.28);
            font-size: 12.5px;
            color: #493527;
        }

        .hero-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(255, 252, 246, 0.85);
            border: 1px solid rgba(154, 113, 56, 0.3);
            padding: 4px 11px;
            border-radius: 8px;
            font-weight: 600;
        }

        .globe-spin {
            animation: spinSlow 28s linear infinite;
            transform-origin: center;
        }

        .radar-ping {
            animation: pulseRadar 3.2s ease-out infinite;
            transform-origin: center;
        }

        /* ===== ELEGANT METRIC CARDS (01 - 04) ===== */
        .metric-card {
            position: relative;
            overflow: hidden;
            background: linear-gradient(155deg, #FFFCF6 0%, #F7F1E4 100%);
            border: 1px solid rgba(154, 113, 56, 0.34);
            border-radius: 15px;
            padding: 18px 20px;
            height: 100%;
            box-shadow: var(--shadow-soft);
            transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1);
        }

        .metric-card:hover {
            transform: translateY(-4px);
            border-color: #B38A4A;
            box-shadow: var(--shadow-hover);
        }

        .metric-card::before {
            content: "";
            position: absolute;
            top: 0; left: 0;
            width: 4px; height: 100%;
            background: linear-gradient(180deg, #9A7138, #B38A4A);
        }

        .metric-corner-tr {
            position: absolute;
            top: 8px; right: 8px;
            width: 14px; height: 14px;
            border-top: 1.5px solid rgba(154, 113, 56, 0.45);
            border-right: 1.5px solid rgba(154, 113, 56, 0.45);
        }

        .metric-watermark-icon {
            position: absolute;
            right: 12px;
            bottom: 8px;
            opacity: 0.11;
            pointer-events: none;
            transition: transform 0.35s ease, opacity 0.35s ease;
        }

        .metric-card:hover .metric-watermark-icon {
            transform: scale(1.08) rotate(-4deg);
            opacity: 0.18;
        }

        .metric-idx {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 700;
            color: #9A7138;
            letter-spacing: 1.4px;
            margin-bottom: 4px;
        }

        .metric-label {
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: #6B513E;
            margin-bottom: 6px;
        }

        .metric-value {
            font-size: 1.58rem;
            font-weight: 800;
            color: #38291F;
            line-height: 1.15;
            margin-bottom: 6px;
        }

        .metric-foot {
            font-size: 11.5px;
            color: #7A604C;
            border-top: 1px dashed rgba(154, 113, 56, 0.28);
            padding-top: 6px;
        }

        /* ===== SECTION HEADERS WITH BRONZE ACCENT LINE ===== */
        .section-header-box {
            margin-top: 18px;
            margin-bottom: 14px;
            padding-bottom: 8px;
            border-bottom: 1px solid rgba(154, 113, 56, 0.3);
            position: relative;
        }

        .section-header-box::after {
            content: "";
            position: absolute;
            bottom: -1.5px; left: 0;
            width: 96px; height: 2.5px;
            background: linear-gradient(90deg, #9A7138, #B38A4A);
        }

        .section-kicker {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 700;
            letter-spacing: 2px;
            color: #9A7138;
            text-transform: uppercase;
        }

        .section-title {
            font-size: 1.24rem;
            font-weight: 800;
            color: #38291F;
            letter-spacing: 0.3px;
            margin-top: 2px;
        }

        /* ===== MODEL SELECTION CARDS ===== */
        .model-card {
            position: relative;
            background: var(--warm-white);
            border: 1.5px solid rgba(154, 113, 56, 0.35);
            border-radius: 16px;
            padding: 20px 22px;
            box-shadow: var(--shadow-soft);
            transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1);
            margin-bottom: 10px;
        }

        .model-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--shadow-hover);
            border-color: #9A7138;
        }

        .model-card.selected {
            background: linear-gradient(150deg, #FFFCF6 0%, #F5ECD9 100%);
            border: 2px solid #B38A4A;
            box-shadow: 0 12px 30px rgba(179, 138, 74, 0.22), inset 0 0 0 1px rgba(179, 138, 74, 0.25);
        }

        .badge-selected {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: linear-gradient(135deg, #9A7138, #B38A4A);
            color: #FFFCF6;
            font-size: 10.5px;
            font-weight: 800;
            letter-spacing: 1.2px;
            padding: 4px 11px;
            border-radius: 999px;
            text-transform: uppercase;
            box-shadow: 0 3px 10px rgba(154, 113, 56, 0.3);
        }

        .badge-standby {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            background: #EFE7D6;
            color: #6E5644;
            border: 1px solid rgba(154, 113, 56, 0.3);
            font-size: 10.5px;
            font-weight: 700;
            letter-spacing: 1px;
            padding: 4px 11px;
            border-radius: 999px;
            text-transform: uppercase;
        }

        /* ===== EDITORIAL TABLE STYLING ===== */
        .chizora-table-wrap {
            background: var(--warm-white);
            border: 1.5px solid rgba(154, 113, 56, 0.38);
            border-radius: 14px;
            overflow: hidden;
            box-shadow: var(--shadow-soft);
            margin-bottom: 16px;
        }

        table.chizora-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9rem;
        }

        table.chizora-table thead th {
            background: linear-gradient(180deg, #493527 0%, #38291F 100%);
            color: #FFFCF6;
            font-weight: 700;
            text-transform: uppercase;
            font-size: 0.78rem;
            letter-spacing: 0.9px;
            padding: 13px 15px;
            text-align: left;
            border-bottom: 2px solid #B38A4A;
        }

        table.chizora-table tbody tr:nth-child(odd) {
            background-color: #FFFCF6;
        }

        table.chizora-table tbody tr:nth-child(even) {
            background-color: #F3ECDD;
        }

        table.chizora-table tbody tr {
            transition: background-color 0.2s ease;
            border-bottom: 1px solid rgba(154, 113, 56, 0.2);
        }

        table.chizora-table tbody tr:hover {
            background-color: #E7D8BE;
        }

        table.chizora-table tbody td {
            padding: 11px 15px;
            color: #38291F;
            font-weight: 500;
        }

        /* ===== MAP FLOATING PANEL & FRAME ===== */
        .map-frame-header {
            background: linear-gradient(135deg, rgba(255, 252, 246, 0.94), rgba(242, 233, 215, 0.92));
            border: 1.5px solid rgba(154, 113, 56, 0.42);
            border-radius: 14px;
            padding: 14px 18px;
            margin-bottom: 12px;
            box-shadow: var(--shadow-soft);
        }

        .map-side-panel {
            background: rgba(255, 252, 246, 0.92);
            backdrop-filter: blur(8px);
            border: 1.5px solid rgba(154, 113, 56, 0.42);
            border-radius: 15px;
            padding: 18px;
            box-shadow: var(--shadow-soft);
        }

        /* ===== FOOTER DECORATION ===== */
        .chizora-footer {
            margin-top: 34px;
            padding: 18px 24px;
            background: linear-gradient(135deg, #38291F 0%, #493527 100%);
            border: 1.5px solid #B38A4A;
            border-radius: 14px;
            color: #F5F1E8;
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            box-shadow: 0 10px 26px rgba(56, 41, 31, 0.16);
        }

        /* Selectbox & TextInput Earth-Tone Polish */
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div {
            background-color: #FFFCF6 !important;
            border-color: rgba(154, 113, 56, 0.45) !important;
            border-radius: 10px !important;
            color: #38291F !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )