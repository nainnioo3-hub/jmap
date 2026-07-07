import pandas as pd
import streamlit as st
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

st.set_page_config(page_title="제주 카페 지도", page_icon="☕", layout="wide")

DATA_PATH = "제주카페.xlsx"

# 표준산업분류명별 고정 색상 팔레트 (범례/마커 색이 항상 동일하도록)
PALETTE = [
    "#e6194B", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990",
    "#dcbeff", "#9A6324", "#800000", "#aaffc3", "#808000",
    "#ffd8b1", "#000075",
]


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_excel(path)
    cols = [
        "상호명", "표준산업분류명", "상권업종대분류명", "상권업종중분류명",
        "시군구명", "행정동명", "도로명주소", "지번주소", "경도", "위도",
    ]
    df = df[cols].dropna(subset=["경도", "위도"]).reset_index(drop=True)
    return df


df = load_data(DATA_PATH)

categories = sorted(df["표준산업분류명"].dropna().unique().tolist())
color_map = {cat: PALETTE[i % len(PALETTE)] for i, cat in enumerate(categories)}

st.title("☕ 제주 카페 지도 시각화")
st.caption("표준산업분류명 기준으로 원하는 업종을 선택해 제주도 지도에서 위치를 확인하세요.")

with st.sidebar:
    st.header("필터")
    regions = sorted(df["시군구명"].dropna().unique().tolist())
    selected_regions = st.multiselect("시군구", regions, default=regions)

    default_categories = categories
    selected_categories = st.multiselect(
        "표준산업분류명", categories, default=default_categories
    )

    keyword = st.text_input("상호명 검색", "")

filtered = df[
    df["시군구명"].isin(selected_regions) & df["표준산업분류명"].isin(selected_categories)
]
if keyword:
    filtered = filtered[filtered["상호명"].str.contains(keyword, case=False, na=False)]

st.markdown(f"**검색 결과: {len(filtered):,}개**")

if filtered.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
else:
    center = [filtered["위도"].mean(), filtered["경도"].mean()]
    m = folium.Map(location=center, zoom_start=10, tiles="CartoDB positron")
    cluster = MarkerCluster().add_to(m)

    for _, row in filtered.iterrows():
        color = color_map.get(row["표준산업분류명"], "#333333")
        popup_html = (
            f"<b>{row['상호명']}</b><br>"
            f"업종: {row['표준산업분류명']}<br>"
            f"주소: {row['도로명주소'] if pd.notna(row['도로명주소']) else row['지번주소']}"
        )
        folium.CircleMarker(
            location=[row["위도"], row["경도"]],
            radius=6,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=row["상호명"],
        ).add_to(cluster)

    legend_items = "".join(
        f'<div style="display:flex;align-items:center;margin-bottom:4px;">'
        f'<span style="width:12px;height:12px;background:{color_map[c]};'
        f'display:inline-block;margin-right:6px;border-radius:50%;"></span>'
        f'<span style="font-size:12px;">{c}</span></div>'
        for c in selected_categories
    )
    legend_html = f"""
    <div style="position:fixed; bottom:30px; left:30px; z-index:9999;
                background:white; padding:10px 14px; border-radius:8px;
                box-shadow:0 1px 4px rgba(0,0,0,0.3); max-height:260px; overflow-y:auto;">
        <div style="font-weight:600;margin-bottom:6px;">표준산업분류명</div>
        {legend_items}
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    st_folium(m, width=None, height=650, use_container_width=True)

    with st.expander("데이터 표로 보기"):
        st.dataframe(
            filtered[["상호명", "표준산업분류명", "시군구명", "행정동명", "도로명주소"]],
            use_container_width=True,
            hide_index=True,
        )
