import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os
from analyzer import MapoDataProcessor, QualityOfLifeAnalyzer

# Streamlit Cloud(Linux) 및 Windows 한글 폰트 대응
for font_path in ["/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "C:/Windows/Fonts/malgun.ttf"]:
    if os.path.exists(font_path):
        font_name = fm.FontProperties(fname=font_path).get_name()
        plt.rc("font", family=font_name)
        break
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="마포구 주거비 대비 삶의 질 분석", layout="wide")
st.title("공공데이터 기반 마포구 주거비 대비 삶의 질 분석 프로그램")
st.caption("팀: 코드에러 | 데이터: 마포구 5개 공공데이터 CSV")

try:
    processor = MapoDataProcessor(".")
    raw_df = processor.load_and_aggregate()
    analyzer = QualityOfLifeAnalyzer(raw_df)
except Exception as e:
    st.error(f"데이터 로드 중 오류가 발생했습니다: {e}")
    st.stop()

with st.sidebar:
    st.header("사용자 조건 설정")
    budget = st.slider("희망 최대 월 주거비 (만원)", min_value=75, max_value=130, value=100, step=5)
    st.subheader("인프라 중요도 가중치")
    w_shop = st.slider("쇼핑·생활 (대규모점포)", 0, 10, 5)
    w_edu = st.slider("교육·학습 (학교·학원)", 0, 10, 8)
    w_park = st.slider("여가·건강 (공원체육시설)", 0, 10, 6)
    w_wel = st.slider("돌봄·복지 (사회복지시설)", 0, 10, 4)

weights = {"쇼핑": w_shop, "교육": w_edu, "여가": w_park, "복지": w_wel}

try:
    result_df = analyzer.evaluate(weights, float(budget))
    low_df = analyzer.evaluate(weights, float(max(75, budget - 15)))
    high_df = analyzer.evaluate(weights, float(budget + 15))
except ValueError as ve:
    st.warning(str(ve))
    st.stop()

st.subheader("맞춤 추천 TOP 3")
cols = st.columns(3)
for idx, (_, row) in enumerate(result_df.head(3).iterrows()):
    with cols[idx]:
        st.metric(
            label=f"{int(row['순위'])}위 · {row['동']} ({row['예산충족']})",
            value=f"가성비 {row['가성비지수']}",
            delta=f"인프라 {row['인프라종합점수']}점 / 월 {int(row['기준월주거비(만원)'])}만",
        )

st.info(
    f"예산 시나리오 비교 — 긴축(-15만 원): **{low_df.iloc[0]['동']}** 1위 | "
    f"현재({budget}만 원): **{result_df.iloc[0]['동']}** 1위 | "
    f"여유(+15만 원): **{high_df.iloc[0]['동']}** 1위"
)

left_col, right_col = st.columns([1.2, 1])
with left_col:
    st.subheader("전체 동별 순위표")
    show_cols = [
        "순위", "동", "기준월주거비(만원)", "예산충족",
        "인프라종합점수", "가성비지수", "대규모점포", "학원교습소", "학교", "공원체육시설", "사회복지시설"
    ]
    st.dataframe(result_df[show_cols], use_container_width=True, hide_index=True)

with right_col:
    st.subheader("상위 8개 동 가성비 지수")
    top8 = result_df.head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.barh(top8["동"], top8["가성비지수"], color="#2563EB")
    ax.set_xlabel("가성비 지수")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    st.pyplot(fig)
