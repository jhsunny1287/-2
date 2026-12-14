import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from analyzer import MapoDataProcessor, QualityOfLifeAnalyzer, DONG_COORDS

st.set_page_config(
    page_title="마포구 주거비 대비 삶의 질 분석",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 커스텀 CSS로 카드 및 배너 디자인 개선
st.markdown("""
<style>
    .main-banner {
        background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
        padding: 1.6rem 2rem;
        border-radius: 14px;
        color: white;
        margin-bottom: 1.4rem;
    }
    .main-banner h1 { margin: 0; font-size: 1.75rem; font-weight: 700; }
    .main-banner p { margin: 0.4rem 0 0 0; opacity: 0.9; font-size: 0.95rem; }
    .rank-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 5px solid #2563EB;
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    }
    .rank-card.gold { border-top-color: #F59E0B; }
    .rank-badge {
        display: inline-block;
        background: #EFF6FF;
        color: #1D4ED8;
        font-weight: 700;
        font-size: 0.8rem;
        padding: 2px 10px;
        border-radius: 999px;
        margin-bottom: 6px;
    }
    .rank-title { font-size: 1.35rem; font-weight: 700; color: #0F172A; margin: 2px 0; }
    .rank-score { font-size: 1.6rem; font-weight: 800; color: #2563EB; margin: 4px 0; }
    .rank-sub { font-size: 0.85rem; color: #475569; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-banner">
    <h1>🏙️ 공공데이터 기반 마포구 주거비 대비 삶의 질 분석</h1>
    <p>팀 코드에러 · 서울시 마포구 5대 생활 인프라(쇼핑·교육·여가·복지) & 주거비 가성비 시뮬레이터</p>
</div>
""", unsafe_allow_html=True)

try:
    processor = MapoDataProcessor(".")
    raw_df = processor.load_and_aggregate()
    analyzer = QualityOfLifeAnalyzer(raw_df)
except Exception as e:
    st.error(f"데이터 로드 중 오류가 발생했습니다: {e}")
    st.stop()

with st.sidebar:
    st.header("🎛️ 내 조건 및 우선순위")
    budget = st.slider("희망 최대 월 주거비 (만원)", min_value=75, max_value=130, value=100, step=5)

    st.markdown("---")
    st.subheader("생활 인프라 중요도 (0~10)")
    w_shop = st.slider("🛒 쇼핑·생활 (대규모점포)", 0, 10, 5)
    w_edu = st.slider("🎓 교육·학습 (학교·학원)", 0, 10, 8)
    w_park = st.slider("🏃 여가·건강 (공원체육시설)", 0, 10, 6)
    w_wel = st.slider("🤝 돌봄·복지 (사회복지시설)", 0, 10, 4)

    only_within = st.checkbox("예산 내 지역만 필터링해서 보기", value=False)

weights = {"쇼핑": w_shop, "교육": w_edu, "여가": w_park, "복지": w_wel}

try:
    result_df = analyzer.evaluate(weights, float(budget))
    low_df = analyzer.evaluate(weights, float(max(75, budget - 15)))
    high_df = analyzer.evaluate(weights, float(budget + 15))
except ValueError as ve:
    st.warning(str(ve))
    st.stop()

if only_within:
    view_df = result_df[result_df["예산충족"] == "예산 내"].reset_index(drop=True)
else:
    view_df = result_df.copy()

# 좌표 매핑 추가
view_df["lat"] = view_df["동"].map(lambda d: DONG_COORDS[d][0])
view_df["lon"] = view_df["동"].map(lambda d: DONG_COORDS[d][1])

# 상단 TOP 3 카드
st.subheader("🏆 내 조건 맞춤 추천 TOP 3")
top3 = view_df.head(3)
cols = st.columns(3)
medals = ["🥇 1위 추천", "🥈 2위 추천", "🥉 3위 추천"]

for idx, (_, row) in enumerate(top3.iterrows()):
    card_cls = "rank-card gold" if idx == 0 else "rank-card"
    # 가장 높은 세부 지표 찾기
    sub_scores = {
        "쇼핑 우수": row["쇼핑점수"],
        "교육 우수": row["교육점수"],
        "여가·체육 우수": row["여가점수"],
        "복지 우수": row["복지점수"],
    }
    best_tag = max(sub_scores, key=sub_scores.get)
    with cols[idx]:
        st.markdown(f"""
        <div class="{card_cls}">
            <span class="rank-badge">{medals[idx]} · {row['예산충족']} · {best_tag}</span>
            <div class="rank-title">{row['동']}</div>
            <div class="rank-score">가성비 {row['가성비지수']}점</div>
            <div class="rank-sub">인프라 종합 {row['인프라종합점수']}점 · 기준 월 주거비 <b>{int(row['기준월주거비(만원)'])}만 원</b></div>
        </div>
        """, unsafe_allow_html=True)

st.write("")
st.info(
    f"💡 **예산 변화 시나리오 비교** — "
    f"긴축(-15만 원): **{low_df.iloc[0]['동']}** 1위  |  "
    f"현재({budget}만 원): **{result_df.iloc[0]['동']}** 1위  |  "
    f"여유(+15만 원): **{high_df.iloc[0]['동']}** 1위"
)

tab1, tab2, tab3 = st.tabs(["📊 종합 분석 & 지도", "🕸️ 상위 지역 세부 지표 비교", "📋 전체 데이터 순위표"])

with tab1:
    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.markdown("#### 상위 10개 동 가성비 vs 인프라 점수")
        top10 = view_df.head(10).iloc[::-1]
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            y=top10["동"], x=top10["가성비지수"], name="가성비 지수",
            orientation="h", marker_color="#2563EB"
        ))
        fig_bar.add_trace(go.Bar(
            y=top10["동"], x=top10["인프라종합점수"], name="인프라 종합점수",
            orientation="h", marker_color="#10B981"
        ))
        fig_bar.update_layout(
            barmode="group", height=420, margin=dict(l=10, r=10, t=20, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with c2:
        st.markdown("#### 마포구 동별 가성비 분포 지도")
        fig_map = px.scatter_mapbox(
            view_df,
            lat="lat",
            lon="lon",
            size="가성비지수",
            color="예산충족",
            hover_name="동",
            hover_data={"기준월주거비(만원)": True, "인프라종합점수": True, "가성비지수": True, "lat": False, "lon": False},
            color_discrete_map={"예산 내": "#2563EB", "예산 초과": "#EF4444"},
            zoom=12.3,
            height=420,
        )
        fig_map.update_layout(mapbox_style="carto-positron", margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig_map, use_container_width=True)

with tab2:
    st.markdown("#### 상위 5개 동 4대 인프라 균형도 (레이더 차트)")
    top5 = view_df.head(5)
    categories = ["쇼핑점수", "교육점수", "여가점수", "복지점수"]
    fig_radar = go.Figure()
    for _, r in top5.iterrows():
        vals = [r[c] for c in categories]
        fig_radar.add_trace(go.Scatterpolar(
            r=vals + [vals[0]],
            theta=["쇼핑·생활", "교육·학습", "여가·체육", "돌봄·복지", "쇼핑·생활"],
            fill="toself",
            name=f"{int(r['순위'])}위 {r['동']}"
        ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        height=450,
        margin=dict(l=40, r=40, t=30, b=30),
    )
    st.plotly_chart(fig_radar, use_container_width=True)

with tab3:
    st.markdown("#### 전체 행정동 세부 지표 및 시설 수")
    show_cols = [
        "순위", "동", "기준월주거비(만원)", "예산충족",
        "인프라종합점수", "가성비지수",
        "대규모점포", "학원교습소", "학교", "공원체육시설", "사회복지시설"
    ]
    st.dataframe(view_df[show_cols], use_container_width=True, hide_index=True)
