"""실행: streamlit run app.py"""
import os

import pandas as pd
import streamlit as st

import laundry_rules as rules
import vision

st.set_page_config(page_title="세탁 도우미", page_icon="🧺")
st.title("🧺 세탁 도우미")

key = st.sidebar.text_input("Gemini API 키", os.environ.get("GEMINI_API_KEY", ""), type="password")
st.sidebar.markdown("[무료 키 발급받기](https://aistudio.google.com/apikey)")
st.sidebar.caption("무료 등급에서는 올린 사진이 Google 제품 개선에 쓰일 수 있습니다.")
st.sidebar.caption("키가 없어도 아래 표에 직접 입력해서 쓸 수 있습니다.")

st.subheader("1. 옷 사진 올리기")
photos = st.file_uploader("한 장에 옷 한 벌씩", type=["jpg", "jpeg", "png", "webp"],
                          accept_multiple_files=True)
labels = {}
for p in photos:
    left, right = st.columns([1, 3])
    left.image(p)
    labels[p.file_id] = right.file_uploader(
        f"{p.name}의 세탁 라벨 (선택)", type=["jpg", "jpeg", "png", "webp"], key=p.file_id)

st.session_state.setdefault("rows", [])
st.session_state.setdefault("version", 0)

if st.button("사진 분석하기", type="primary", disabled=not (photos and key)):
    rows = []
    with st.spinner("분석 중..."):
        for p in photos:
            label = labels[p.file_id]
            try:
                rows.append(vision.analyze(key, p.getvalue(), label.getvalue() if label else None))
            except Exception as e:  # 한 장이 실패해도 나머지는 계속
                if getattr(e, "code", None) == 429:
                    st.error(f"{p.name}: 무료 사용 한도를 넘었습니다. 잠시 후 다시 시도하세요.")
                else:
                    st.error(f"{p.name}: {e}")
    st.session_state.rows = rows
    st.session_state.version += 1

if photos and not key:
    st.warning("사진 분석을 하려면 왼쪽 사이드바에 API 키를 입력하세요.")

st.subheader("2. 확인하고 고치기")
st.caption("AI가 틀릴 수 있으니 확인해 주세요. 맨 아래 빈 줄에서 직접 추가할 수도 있습니다.")
columns = ["이름", "색상", "소재", "이염 위험", "라벨 세탁", "라벨 건조기"]
choices = {"색상": rules.COLORS, "소재": rules.MATERIALS, "이염 위험": rules.BLEED,
           "라벨 세탁": rules.LABEL_WASH, "라벨 건조기": rules.LABEL_DRYER}
defaults = {"색상": "밝은색", "소재": "면", "이염 위험": "낮음",
            "라벨 세탁": "확인 안 됨", "라벨 건조기": "확인 안 됨"}
table = st.data_editor(
    pd.DataFrame(st.session_state.rows, columns=columns),
    num_rows="dynamic", hide_index=True, key=f"table{st.session_state.version}",
    column_config={c: st.column_config.SelectboxColumn(c, options=o, default=defaults[c], required=True)
                   for c, o in choices.items()},
)

items = []
for n, row in enumerate(table.to_dict("records"), 1):
    item = {c: row[c] if isinstance(row[c], str) and row[c] else defaults.get(c, f"옷 {n}")
            for c in columns}
    items.append(item)

st.subheader("3. 세탁 방법")
if not items:
    st.info("사진을 분석하거나 표에 옷을 입력하면 결과가 나옵니다.")
for no, load in enumerate(rules.plan(items), 1):
    with st.container(border=True):
        st.markdown(f"**{no}. {load['그룹']} · {load['코스']}**")
        st.text(f"옷: {', '.join(load['옷'])}\n세탁: {load['세탁']}\n건조: {load['건조']}")
