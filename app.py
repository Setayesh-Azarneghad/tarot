import base64
import random
from collections import Counter
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from data import LENORMAND, ORACLE, SUITS, TAROT

CARDS_DIR = Path(__file__).parent / "cards"
rng = random.SystemRandom()

st.set_page_config(page_title="فال تاروت و اوراکل", page_icon="🔮", layout="wide")
st.markdown("""
<style>
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3 {direction: rtl; text-align: right;}
.stTabs [data-baseweb="tab-list"] {direction: rtl;}
[data-testid="stHorizontalBlock"] {direction: rtl;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def tarot_image(card_id: str, reversed_: bool) -> bytes:
    img = Image.open(CARDS_DIR / f"{card_id}.jpg")
    if reversed_:
        img = img.rotate(180)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def symbol_card(card: dict, color: str) -> str:
    """تصویر اختصاصی کارت‌های لنورماند و اوراکل (SVG)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="350" height="600" viewBox="0 0 350 600">
<rect width="350" height="600" rx="24" fill="{color}"/>
<rect x="16" y="16" width="318" height="568" rx="16" fill="none" stroke="#e8c872" stroke-width="4"/>
<circle cx="175" cy="270" r="120" fill="#fdf6e3"/>
<text x="175" y="312" font-size="120" text-anchor="middle">{card['icon']}</text>
<text x="175" y="80" font-size="34" fill="#e8c872" text-anchor="middle">{card['num']}</text>
<text x="175" y="500" font-size="40" fill="#fdf6e3" text-anchor="middle" direction="rtl">{card['fa']}</text>
</svg>"""


def show_image(card: dict, kind: str, reversed_: bool = False):
    if kind == "tarot":
        st.image(tarot_image(card["id"], reversed_), width="stretch")
    else:
        svg = symbol_card(card, "#2b3a67" if kind == "lenormand" else "#3d2b56")
        uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
        st.markdown(f'<img src="{uri}" style="width:100%">', unsafe_allow_html=True)


def draw_tarot(n: int, allow_reversed: bool):
    return [(c, allow_reversed and rng.random() < 0.5) for c in rng.sample(TAROT, n)]


def tarot_summary(cards) -> list[str]:
    lines = []
    n = len(cards)
    majors = sum(c["suit"] == "major" for c, _ in cards)
    revs = sum(r for _, r in cards)
    if majors >= max(2, n / 2):
        lines.append("کارت‌های آرکانای بزرگ زیادند: موضوع مهم و سرنوشت‌ساز به نظر می‌رسد.")
    suits = Counter(c["suit"] for c, _ in cards if c["suit"] != "major")
    if suits:
        top, count = suits.most_common(1)[0]
        if count >= 2 and list(suits.values()).count(count) == 1:
            sfa, _, area, _ = SUITS[top]
            lines.append(f"خال {sfa} پررنگ است: تمرکز فال روی «{area}» است.")
    if revs > n / 2:
        lines.append("بیشتر کارت‌ها وارونه‌اند: گره‌ها درونی‌اند و بهتر است عجله نکنی.")
    elif revs == 0:
        lines.append("هیچ کارت وارونه‌ای نیامده: انرژی‌ها روان و آشکارند.")
    return lines


def tarot_tab(key: str, title: str, positions: list[str], per_row: int, allow_reversed: bool):
    st.subheader(title)
    if st.button("🔮 کارت بکش", key=f"btn_{key}", type="primary"):
        st.session_state[key] = draw_tarot(len(positions), allow_reversed)
    cards = st.session_state.get(key)
    if not cards:
        st.info("نیت کن و دکمه را بزن.")
        return
    for start in range(0, len(cards), per_row):
        cols = st.columns(per_row)
        for col, pos, (c, r) in zip(cols, positions[start:], cards[start:start + per_row]):
            with col:
                st.markdown(f"**{pos}**")
                show_image(c, "tarot", r)
                st.caption(f"{c['fa']} ({c['en']}){' — وارونه' if r else ''}")
    st.markdown("### 📜 تفسیر")
    for pos, (c, r) in zip(positions, cards):
        st.markdown(f"**{pos}: {c['fa']}{' (وارونه)' if r else ''}**  \n{c['rev' if r else 'up']}.")
    summary = tarot_summary(cards) if len(cards) > 1 else []
    if summary:
        st.success("\n\n".join(summary))


def yes_no_tab():
    st.subheader("بله یا خیر")
    st.caption("یک سؤال بله/خیر در ذهنت بپرس.")
    if st.button("🔮 جواب بده", key="btn_yn", type="primary"):
        st.session_state["yn"] = draw_tarot(1, True)[0]
    if "yn" not in st.session_state:
        return
    c, r = st.session_state["yn"]
    # کارت‌های دشوار حتی ایستاده هم جواب مثبت نمی‌دهند
    hard = {"m12", "m13", "m15", "m16", "m18", "s03", "s05", "s08", "s09", "s10", "p05", "c05", "w10"}
    answer = "خیر / هنوز نه" if r else ("شاید؛ با احتیاط" if c["id"] in hard else "بله")
    col, text = st.columns([1, 3])
    with col:
        show_image(c, "tarot", r)
    with text:
        st.markdown(f"## {answer}")
        st.markdown(f"**{c['fa']}{' (وارونه)' if r else ''}:** {c['rev' if r else 'up']}.")


def symbol_tab(key: str, title: str, deck: list, positions: list[str]):
    st.subheader(title)
    if st.button("✨ کارت بکش", key=f"btn_{key}", type="primary"):
        st.session_state[key] = rng.sample(deck, len(positions))
    cards = st.session_state.get(key)
    if not cards:
        st.info("نیت کن و دکمه را بزن.")
        return
    for col, pos, c in zip(st.columns(max(len(cards), 3)), positions, cards):
        with col:
            st.markdown(f"**{pos}**")
            show_image(c, key.split("_")[0])
    st.markdown("### 📜 تفسیر")
    for pos, c in zip(positions, cards):
        st.markdown(f"**{pos}: {c['fa']}**  \n{c['up'].rstrip('.')}.")
    if key.startswith("lenormand"):
        a, b, c = cards
        st.success(f"خوانش ترکیبی: محور فال «{b['fa']}» است ({b['up']}). "
                   f"«{a['fa']}» زمینه‌ی آن را نشان می‌دهد ({a['up']}) و "
                   f"«{c['fa']}» سمتی را که پیش می‌رود ({c['up']}).")


def gallery_tab():
    st.subheader("همه‌ی کارت‌ها")
    name = st.radio("دسته", ["تاروت (۷۸)", "لنورماند (۳۶)", "اوراکل طبیعت (۳۰)"], horizontal=True)
    deck, kind = {"تاروت (۷۸)": (TAROT, "tarot"), "لنورماند (۳۶)": (LENORMAND, "lenormand"),
                  "اوراکل طبیعت (۳۰)": (ORACLE, "oracle")}[name]
    for start in range(0, len(deck), 6):
        for col, c in zip(st.columns(6), deck[start:start + 6]):
            with col:
                show_image(c, kind)
                with st.expander(c["fa"]):
                    st.write(c["up"])
                    if kind == "tarot":
                        st.write("**وارونه:** " + c["rev"])


st.title("🔮 فال تاروت و اوراکل")
allow_reversed = st.sidebar.checkbox("کارت‌های وارونه هم بیایند", value=True)
st.sidebar.caption("این فال‌ها برای سرگرمی و تأمل است، نه پیش‌بینی قطعی.")

tabs = st.tabs(["کارت روز", "سه کارت", "عشق و رابطه", "کار و پول", "صلیب سلتی",
                "بله / خیر", "لنورماند", "اوراکل طبیعت", "همه‌ی کارت‌ها"])
with tabs[0]:
    tarot_tab("day", "کارت امروز", ["پیام امروز"], 3, allow_reversed)
with tabs[1]:
    tarot_tab("three", "گذشته، حال، آینده", ["گذشته", "حال", "آینده"], 3, allow_reversed)
with tabs[2]:
    tarot_tab("love", "فال رابطه", ["تو", "طرف مقابل", "پیوند شما", "چالش", "مسیر پیش رو"], 5, allow_reversed)
with tabs[3]:
    tarot_tab("work", "فال کار و پول", ["وضعیت فعلی", "مانع", "نقطه‌ی قوت", "توصیه"], 4, allow_reversed)
with tabs[4]:
    tarot_tab("celtic", "صلیب سلتی", ["وضعیت حال", "چالش", "ریشه", "گذشته‌ی نزدیک", "هدف",
              "آینده‌ی نزدیک", "خودت", "محیط", "امید و ترس", "نتیجه"], 5, allow_reversed)
with tabs[5]:
    yes_no_tab()
with tabs[6]:
    symbol_tab("lenormand", "لنورماند سه‌کارتی", LENORMAND, ["زمینه", "محور", "مسیر"])
with tabs[7]:
    symbol_tab("oracle", "پیام طبیعت", ORACLE, ["پیام تو"])
with tabs[8]:
    gallery_tab()
