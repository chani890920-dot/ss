import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import timedelta

# Streamlit 페이지 설정
st.set_page_config(
    page_title="건설장비 예지보전 대시보드",
    page_icon="⚙️",
    layout="wide"
)

# --- 0. 커스텀 CSS 스타일 정의 (KPI 카드 Aesthetic 및 제목 스타일 추가) ---
st.markdown(
    """
    <style>
    /* KPI 카드 스타일 */
    .kpi-card {
        background-color: #ffffff;
        border-radius: 8px;
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.05);
        padding: 20px;
        margin-bottom: 20px;
        text-align: center;
        border-left: 5px solid #007bff;
        height: 100%;
    }
    .kpi-card.risk {
        border-left: 5px solid #ff4b4b;
    }
    .kpi-label {
        color: #6c757d;
        font-size: 0.9em;
        margin-bottom: 5px;
        font-weight: 500;
    }
    .kpi-value {
        font-size: 2.0em;
        font-weight: 700;
        color: #212529;
        margin: 0;
    }
    .kpi-delta {
        font-size: 0.8em;
        color: #28a745;
        margin-top: 5px;
    }
    .kpi-delta.inverse {
        color: #dc3545;
    }
    
    /* === 🚀 새로운 제목/부제목 스타일 === */
    
    /* 탭 내부의 주 섹션 제목 (st.header 대체) */
    .section-header {
        font-weight: 600;
        font-size: 1.8em;
        color: #212529;
        border-bottom: 2px solid #dbdbdb;
        padding-bottom: 8px;
        margin-top: 30px; 
        margin-bottom: 20px;
    }
    
    /* 차트 위 부제목 (st.subheader 대체) */
    .chart-subheader {
        font-weight: 600;
        font-size: 1.25em;
        color: #4a4a4a;
        padding-left: 5px;
        border-left: 4px solid #007bff;
        margin-bottom: 15px;
        margin-top: 20px;
    }
    
    /* 사이드바 요약 박스 스타일 (추가) */
    .sidebar-summary-item {
        margin-bottom: 10px;
        font-size: 0.95em;
        line-height: 1.5;
    }

    .stApp {
        background-color: #f8f9fa;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --- 1. 데이터 로드 및 전처리 (주석: 데이터 준비) ---
@st.cache_data
def load_data(file_path):
    """CSV 파일을 로드하고 필요한 전처리를 수행합니다."""
    df = pd.read_csv(file_path)
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    df['Last_Service_Date'] = pd.to_datetime(df['Last_Service_Date'])
    bins = [0, 1000, 2500, 5000]
    labels = ['Low (<1000)', 'Medium (1000-2500)', 'High (>2500)']
    df['Op_Hours_Category'] = pd.cut(df['Operating_Hours'], bins=bins, labels=labels, right=False)
    return df

# 데이터 로드 (파일 이름을 직접 사용)
data_file_name = 'construction_machine_data.csv'
try:
    df = load_data(data_file_name)
except FileNotFoundError:
    st.error(f"'{data_file_name}' 파일을 찾을 수 없습니다. 파일 경로를 확인해 주세요.")
    st.stop()
except Exception as e:
    st.error(f"데이터 로드 중 오류 발생: {e}")
    st.stop()
    
# 원본 데이터프레임 복사본 생성
df_original = df.copy()

# --- 2. 사이드바 구성 및 필터링 (주석: 필터 위젯) ---

# --- [수정된 부분: 사이드바 요약 정보 추가] ---
total_components = df_original.shape[0]
total_machines = df_original['Machine_ID'].nunique()
overall_high_risk_count = df_original[df_original['Remaining_Useful_Life'] < 500].shape[0]

st.sidebar.markdown("### 📋 **전체 장비 현황 요약**")
st.sidebar.markdown(f"""
<div class="sidebar-summary-item">
    ▶️ **전체 부품 수:** <span style="font-weight:700; color:#007bff;">{total_components:,.0f} 개</span>
</div>
<div class="sidebar-summary-item">
    ▶️ **운영 장비 수:** <span style="font-weight:700; color:#007bff;">{total_machines:,.0f} 대</span>
</div>
<div class="sidebar-summary-item">
    🚨 **고위험 부품:** <span style="font-weight:700; color:#dc3545;">{overall_high_risk_count:,.0f} 개</span> (RUL &lt; 500)
</div>
""", unsafe_allow_html=True)
st.sidebar.markdown("---")
# ---------------------------------------------

st.sidebar.header("⚙️ 필터 옵션")

component_type_options = ['All'] + list(df_original['Component_Type'].unique())
selected_component_type = st.sidebar.selectbox(
    "부품 유형 선택:",
    options=component_type_options,
    index=0 
)

machine_id_options = ['All'] + list(df_original['Machine_ID'].unique())
selected_machine_id = st.sidebar.multiselect(
    "장비 ID 선택:",
    options=machine_id_options,
    default=['All'] 
)

min_hours = float(df_original['Operating_Hours'].min())
max_hours = float(df_original['Operating_Hours'].max())
selected_hours_range = st.sidebar.slider(
    "운영 시간 (Operating Hours) 범위:",
    min_value=min_hours,
    max_value=max_hours,
    value=(min_hours, max_hours),
    step=10.0
)

# 필터링 적용 로직 (유지)
df_filtered = df_original.copy()
if selected_component_type != 'All':
    df_filtered = df_filtered[df_filtered['Component_Type'] == selected_component_type]
if 'All' not in selected_machine_id and selected_machine_id:
    df_filtered = df_filtered[df_filtered['Machine_ID'].isin(selected_machine_id)]
df_filtered = df_filtered[
    (df_filtered['Operating_Hours'] >= selected_hours_range[0]) & 
    (df_filtered['Operating_Hours'] <= selected_hours_range[1])
]

if df_filtered.empty:
    st.warning("선택된 필터 조건에 해당하는 데이터가 없습니다. 필터를 조정해 주세요.")
    st.stop()

# --- 3. 메인 대시보드 제목 및 요약 정보 ---
st.title("🚧 건설장비 예지보전 분석 대시보드")
st.markdown("필터링된 데이터를 기반으로 장비 부품의 상태 및 잔여 수명 정보를 분석합니다.")

st.markdown("### 📊 핵심 성과 지표 (KPIs)")
kpi_cols = st.columns(3)

# KPI 1: 평균 잔여 수명 (RUL)
avg_rul = df_filtered['Remaining_Useful_Life'].mean()
with kpi_cols[0]:
    st.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">평균 잔여 수명 (RUL)</p>
            <p class="kpi-value">{avg_rul:,.0f} 시간</p>
            <p class="kpi-delta" style="color:#28a745;">높을수록 양호</p>
        </div>
        """,
        unsafe_allow_html=True
    )

# KPI 2: 평균 진동 (Vibration)
avg_vibration = df_filtered['Vibration'].mean()
with kpi_cols[1]:
    st.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">평균 진동 수치</p>
            <p class="kpi-value">{avg_vibration:.2f}</p>
            <p class="kpi-delta" style="color:#28a745;">낮을수록 양호</p>
        </div>
        """,
        unsafe_allow_html=True
    )

# KPI 3: 고위험 부품 수 (RUL < 500)
high_risk_count = df_filtered[df_filtered['Remaining_Useful_Life'] < 500].shape[0]
total_components = df_filtered.shape[0]
with kpi_cols[2]:
    st.markdown(
        f"""
        <div class="kpi-card risk">
            <p class="kpi-label">고위험 부품 수 (RUL < 500)</p>
            <p class="kpi-value" style="color:#dc3545;">{high_risk_count:,.0f} / {total_components:,.0f} 개</p>
            <p class="kpi-delta inverse">주의 필요</p>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("---")


# --- 4. 탭 구성 ---
tab1, tab2, tab3 = st.tabs(["주요 현황 분석", "상관관계 분석", "데이터 테이블"])

# 탭 1: 주요 현황 분석
with tab1:
    st.markdown('<h2 class="section-header">⚙️ Component 상태 현황 및 분포</h2>', unsafe_allow_html=True)
    
    col_chart_1, col_chart_2 = st.columns(2)
    
    # 차트 1: Component_Type별 잔여 수명 (RUL) 분포
    with col_chart_1:
        st.markdown('<p class="chart-subheader">📦 부품 유형별 RUL 분포 (상자 그림)</p>', unsafe_allow_html=True)
        fig_box = px.box(
            df_filtered,
            x='Component_Type',
            y='Remaining_Useful_Life',
            color='Component_Type',
            title='Component Type별 Remaining Useful Life 분포',
            height=400
        )
        fig_box.update_layout(xaxis_title="부품 유형", yaxis_title="잔여 수명 (RUL)")
        st.plotly_chart(fig_box, use_container_width=True)

    # 차트 2: Component_Type별 평균 지표 막대 차트
    with col_chart_2:
        st.markdown('<p class="chart-subheader">📊 부품 유형별 평균 지표</p>', unsafe_allow_html=True)
        
        metric_choice = st.selectbox(
            "막대 차트 지표 선택:",
            options=['Vibration', 'Temperature', 'Pressure'],
            key='metric_select_tab1'
        )
        
        df_agg = df_filtered.groupby('Component_Type')[metric_choice].mean().reset_index()
        
        fig_bar = px.bar(
            df_agg,
            x='Component_Type',
            y=metric_choice,
            color='Component_Type',
            title=f'Component Type별 평균 {metric_choice}',
            height=400
        )
        fig_bar.update_layout(xaxis_title="부품 유형", yaxis_title=f"평균 {metric_choice}")
        st.plotly_chart(fig_bar, use_container_width=True)
        
    st.markdown("---")
    
    # RUL 히스토그램 및 요약 통계
    st.markdown('<h2 class="section-header">⏱️ 잔여 수명 (RUL) 분포 상세</h2>', unsafe_allow_html=True)
    
    col_hist, col_summary = st.columns([2, 1]) 

    with col_hist:
        st.markdown("##### **RUL 히스토그램**") 
        fig_hist = px.histogram(
            df_filtered,
            x='Remaining_Useful_Life',
            nbins=30,
            color='Component_Type',
            marginal='box',
            title='전체 부품의 잔여 수명 분포',
            height=400
        )
        fig_hist.update_layout(xaxis_title="잔여 수명 (RUL)", yaxis_title="개수")
        st.plotly_chart(fig_hist, use_container_width=True)
        
    with col_summary:
        st.markdown("##### **RUL 요약 통계**")
        rul_summary = df_filtered['Remaining_Useful_Life'].describe().to_frame()
        st.dataframe(rul_summary, use_container_width=True)
        st.markdown(f"**총 {df_filtered.shape[0]}개** 부품 데이터 분석")


# 탭 2: 상관관계 분석
with tab2:
    st.markdown('<h2 class="section-header">🔗 센서 지표와 RUL의 상관관계 분석</h2>', unsafe_allow_html=True)
    
    col_scatter_1, col_scatter_2 = st.columns(2)

    sensor_x = col_scatter_1.selectbox(
        "X축 센서 지표:",
        options=['Vibration', 'Temperature', 'Pressure', 'Operating_Hours'],
        index=1,
        key='sensor_x_select'
    )
    
    sensor_y = col_scatter_2.selectbox(
        "Y축 지표:",
        options=['Remaining_Useful_Life', 'Vibration', 'Temperature', 'Pressure'],
        index=0,
        key='sensor_y_select'
    )
    
    st.markdown(f'<p class="chart-subheader">🔍 산점도: **{sensor_x}** vs **{sensor_y}**</p>', unsafe_allow_html=True)
    
    fig_scatter = px.scatter(
        df_filtered,
        x=sensor_x,
        y=sensor_y,
        color='Component_Type',
        hover_data=['Component_ID', 'Machine_ID'],
        title=f'{sensor_x} vs {sensor_y} (부품 유형별)',
        height=500,
        opacity=0.7,
    )
    fig_scatter.update_layout(xaxis_title=sensor_x, yaxis_title=sensor_y)
    st.plotly_chart(fig_scatter, use_container_width=True)


# 탭 3: 데이터 테이블
with tab3:
    st.header("📄 필터링된 원본 데이터 미리보기")
    
    num_rows = st.slider("표시할 행 개수:", min_value=10, max_value=df_filtered.shape[0], value=50, step=10)
    
    st.dataframe(df_filtered.head(num_rows), use_container_width=True)

# --- 5. 추가 정보 (주석: 대시보드 푸터) ---
st.sidebar.markdown("""
---
**대시보드 정보**
* 데이터: 건설장비 부품 센서 데이터
* 최종 업데이트: 2025-09-26
""")

# 필터링 상태 표시 (선택 사항)
st.sidebar.info(f"현재 선택된 데이터 개수: {df_filtered.shape[0]} / {df_original.shape[0]}")