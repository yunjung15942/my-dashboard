import streamlit as st  # 화면을 만드는 라이브러리
import pandas as pd  # 표 데이터를 다루는 라이브러리 (Python 안의 엑셀)
from pathlib import Path  # 파일 위치를 다루는 도구 (파이썬 기본 기능)

# ── 기본 설정 ──────────────────────────────────────────
st.set_page_config(page_title="영업팀 매출 현황", layout="wide")  # 페이지를 넓게 사용
st.title("영업팀 매출 현황")
st.caption("데이터 기준: 2026년 1~10월 · 출처: sales_sample.csv")

DATA_FILE = Path(__file__).parent / "sales_sample.csv"  # app.py와 같은 폴더 기준(상대경로)
NEEDED_COLS = ["date", "region", "category", "sales", "quantity"]  # 꼭 있어야 하는 열


# ── 1) 데이터 불러오기 ──────────────────────────────────
@st.cache_data  # 결과를 기억해 두어, 조건을 바꿀 때마다 파일을 다시 읽지 않음
def load_data(path):
    df = pd.read_csv(path, encoding="utf-8-sig")  # 엑셀 저장 시 생기는 BOM까지 처리
    return df


# 방어 코드 ①: 데이터 파일이 없을 때
if not DATA_FILE.exists():
    st.error(f"데이터 파일 '{DATA_FILE.name}'을(를) 찾을 수 없습니다. "
             "app.py와 같은 폴더에 파일이 있는지, 파일 이름이 맞는지 확인해 주세요.")
    st.stop()  # 여기서 화면 그리기를 멈춤

df = load_data(DATA_FILE)

# 방어 코드 ②: 필요한 열이 없을 때
missing = [c for c in NEEDED_COLS if c not in df.columns]
if missing:
    st.error(f"데이터에 필요한 열이 없습니다: {', '.join(missing)}. "
             "CSV 첫 줄(머리글)의 열 이름을 확인해 주세요.")
    st.stop()

df["date"] = pd.to_datetime(df["date"])  # date 열을 날짜로 바꿈
df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()  # 월별 집계용 열

# ── 2) 사이드바 조건 (필터) ─────────────────────────────
st.sidebar.header("조건 선택")

regions = sorted(df["region"].unique())
sel_regions = st.sidebar.multiselect("지역", regions, default=regions)  # 여러 개, 기본 전체

categories = ["전체"] + sorted(df["category"].unique())
sel_category = st.sidebar.selectbox("카테고리", categories)  # 하나만, '전체' 포함

min_d, max_d = df["date"].min().date(), df["date"].max().date()
sel_start, sel_end = st.sidebar.slider("기간", min_value=min_d, max_value=max_d,
                                       value=(min_d, max_d), format="YYYY-MM-DD")

# 세 조건을 모두 만족하는 행만 골라 filtered에 담음
filtered = df[
    df["region"].isin(sel_regions)  # 고른 지역 중 하나
    & df["date"].dt.date.between(sel_start, sel_end)  # 기간 안
]
if sel_category != "전체":
    filtered = filtered[filtered["category"] == sel_category]

st.sidebar.markdown(f"**선택 조건: {len(filtered)}건 / 전체 {len(df)}건**")

# ── 3) 0건 처리 ────────────────────────────────────────
# 필터 바로 아래, 지표·그래프 위에서 검사
if filtered.empty:
    st.info("선택한 조건에 맞는 데이터가 없습니다. "
            "왼쪽에서 지역을 하나 이상 고르거나 기간·카테고리를 넓혀 보세요.")
    st.stop()  # 지표·그래프·표를 그리지 않고 멈춤

# ── 4) 화면: 요약 / 상세 데이터 ─────────────────────────
tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])

with tab_summary:
    total = int(filtered["sales"].sum())
    orders = len(filtered)
    avg = total / orders
    c1, c2, c3 = st.columns(3)
    c1.metric("총 매출", f"{total:,}원")
    c2.metric("주문 건수", f"{orders:,}건")
    c3.metric("평균 주문액", f"{avg:,.0f}원")

    g1, g2 = st.columns(2)
    with g1:
        st.subheader("월별 매출 추이")
        monthly = filtered.groupby("month")["sales"].sum()  # 월별 합계
        st.line_chart(monthly)
    with g2:
        st.subheader("지역별 매출 (큰 순서)")
        by_region = (filtered.groupby("region")["sales"].sum()
                     .sort_values(ascending=False))  # 지역별 합계, 큰 순서
        st.bar_chart(by_region, sort=False)  # 정렬한 순서 그대로 표시

    st.markdown("---")
    top = by_region.index[0]
    st.markdown(f"**이 화면으로 내릴 수 있는 경영 판단:** 선택한 조건에서 매출이 가장 큰 지역은 "
                f"**{top}**입니다. 월별 추이가 꺾이는 달과 지역을 확인해 다음 분기 영업 인력과 "
                "프로모션 예산을 어디에 더 배정할지 판단할 수 있습니다.")

with tab_detail:
    show = filtered[NEEDED_COLS].sort_values("date")
    st.dataframe(show, width="stretch", hide_index=True)  # 화면 폭 맞춤, 행 번호 숨김
