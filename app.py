import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import time

st.set_page_config(page_title="智御疫潮·先知系统", page_icon="🦟", layout="centered")

st.markdown("""
<style>
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #f4f6f8;
        color: #2d3748;
    }
    .big-title {
        text-align: center;
        font-weight: 800;
        background: linear-gradient(135deg, #1e56a0, #0a2f44);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        white-space: nowrap;
        font-size: clamp(1.4rem, 6vw, 2.5rem);
    }
    .sub-header {
        text-align: center;
        color: #718096;
        font-size: 1rem;
        margin-top: 0rem;
        margin-bottom: 2rem;
    }
    .risk-card {
        background: white;
        border-radius: 20px;
        padding: 1.5rem;
        box-shadow: 0 8px 20px rgba(0,0,0,0.05);
        border: 1px solid #e2e8f0;
        text-align: center;
        margin: 1rem 0;
    }
    .risk-level {
        font-size: 2.2rem;
        font-weight: 800;
    }
    .sub-metric {
        font-size: 0.8rem;
        color: #666;
        margin-top: 0.5rem;
    }
    div.stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 50px;
        font-weight: 600;
        width: 100%;
        box-shadow: 0 4px 6px rgba(50, 50, 93, 0.11), 0 1px 3px rgba(0, 0, 0, 0.08);
        transition: transform 0.2s;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 7px 14px rgba(50, 50, 93, 0.1), 0 3px 6px rgba(0, 0, 0, 0.08);
    }
    @media (max-width: 600px) {
        .big-title {
            white-space: normal;
            word-break: keep-all;
            line-height: 1.2;
        }
        .risk-level {
            font-size: 1.8rem;
        }
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="big-title">🦟 智御疫潮 · 登革先知</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">基于气象大数据的登革热风险预警系统（单峰模型）</div>', unsafe_allow_html=True)

# ------------------------------
# 单峰风险函数（符合生物学常识）
# ------------------------------
def temp_risk(t: float) -> float:
    """温度风险：最适28°C，15-28°C线性升到100，28-40°C线性降到0"""
    if t <= 15:
        return 0.0
    elif 15 < t <= 28:
        return (t - 15) / 13 * 100
    elif 28 < t <= 40:
        return 100 - (t - 28) / 12 * 100
    else:
        return 0.0

def humidity_risk(h: float) -> float:
    """湿度风险：最适70-80%，40-70%线性升到100，80-100%线性降到60（高湿仍有风险）"""
    if h <= 40:
        return 0.0
    elif 40 < h <= 70:
        return (h - 40) / 30 * 100
    elif 70 < h <= 80:
        return 100.0
    elif 80 < h <= 100:
        return 100 - (h - 80) / 20 * 40   # 100%时降至60
    else:
        return 60.0

def rainfall_risk(r: float) -> float:
    """降雨风险：0-50mm线性0-100，≥50mm满分"""
    if r <= 0:
        return 0.0
    elif r >= 50:
        return 100.0
    else:
        return (r / 50) * 100

def calc_risk_index(temp: float, humi: float, rain: float) -> float:
    """
    综合风险指数 0~100
    权重：温度0.35，湿度0.35，降雨0.20，温湿交互0.10
    """
    t_r = temp_risk(temp)
    h_r = humidity_risk(humi)
    r_r = rainfall_risk(rain)
    interaction = (t_r * h_r) / 100.0
    total = t_r * 0.35 + h_r * 0.35 + r_r * 0.20 + interaction * 0.10
    return min(max(total, 0.0), 100.0)

# ------------------------------
# 加载历史数据并计算每个日期的气候基线风险得分
# ------------------------------
@st.cache_data
def load_climate_risk_baseline():
    try:
        df = pd.read_csv('haikou_daily.csv', parse_dates=['date'])
        df['mmdd'] = df['date'].dt.strftime('%m-%d')
        df['risk'] = df.apply(lambda row: calc_risk_index(row['temp'], row['humi'], row['rain']), axis=1)
        baseline = df.groupby('mmdd')['risk'].mean().reset_index()
        return baseline
    except FileNotFoundError:
        st.error("未找到历史气象数据文件（haikou_daily.csv），请先下载并放置于应用目录。")
        return pd.DataFrame(columns=['mmdd', 'risk'])

# ------------------------------
# UI 输入部分
# ------------------------------
with st.container():
    st.subheader("📊 输入气象参数")
    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider("平均气温 (°C)", 15.0, 40.0, 28.0, help="最适28℃，过高或过低风险下降")
        humidity = st.slider("平均湿度 (%)", 0, 100, 70, help="最适70-80%，过干过湿风险下降")
    with col2:
        rainfall = st.slider("日降雨量 (mm)", 0, 200, 20, help="≥50mm满分，越多积水风险越高")

if st.button("🚀 生成风险预测报告", use_container_width=True):
    with st.spinner('正在计算气象风险指数...'):
        time.sleep(0.5)
        risk_score = calc_risk_index(temperature, humidity, rainfall)
        
        if risk_score > 60:
            level = "高风险"
            color = "#d32f2f"
            advice = f"⚠️ 紧急预警：气象风险指数 {risk_score:.1f} 分（＞60分）。当前气象条件极适宜蚊媒繁殖，建议立即启动应急预案，重点消杀积水区域。"
        elif risk_score >= 30:
            level = "中风险"
            color = "#ed6c02"
            advice = f"💡 风险预警：气象风险指数 {risk_score:.1f} 分（30-60分）。气象条件有利于蚊媒活动，建议加强监测，清理小型积水。"
        else:
            level = "低风险"
            color = "#388e3c"
            advice = f"✅ 安全提示：气象风险指数 {risk_score:.1f} 分（＜30分）。气象条件不利于蚊媒大规模繁殖，保持常规监测即可。"
        
        st.markdown(f"""
        <div class="risk-card">
            <div style="font-size:1rem; color:#666">当前气象风险等级</div>
            <div class="risk-level" style="color:{color}">{level}</div>
            <div style="margin-top:1rem">{advice}</div>
            <div class="sub-metric">风险指数 = 温度风险×0.35 + 湿度风险×0.35 + 降雨风险×0.20 + (温湿交互)×0.10<br>（温度最适28℃，湿度最适70-80%，降雨≥50mm满分）</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.info("📈 未来7天海口历史同期气候背景风险（基于2021-2025年气象数据）")
        baseline_df = load_climate_risk_baseline()
        if not baseline_df.empty:
            today = datetime.now()
            trend_dates = []
            trend_risks = []
            for i in range(1, 8):
                future_date = today + timedelta(days=i)
                mmdd = future_date.strftime('%m-%d')
                row = baseline_df[baseline_df['mmdd'] == mmdd]
                if not row.empty:
                    risk_hist = row.iloc[0]['risk']
                else:
                    risk_hist = baseline_df['risk'].mean()
                trend_risks.append(risk_hist)
                trend_dates.append(future_date.strftime('%m-%d'))
            chart_df = pd.DataFrame({"历史同期平均风险指数": trend_risks}, index=trend_dates)
            st.line_chart(chart_df)
            st.caption("注：基于海口过去5年历史气象数据，展示同日期平均风险，反映季节规律。")
        else:
            st.warning("历史气象数据未加载，无法展示趋势。")
        
        st.markdown("---")
        st.markdown("#### 💬 需要更专业的建议？")
        st.caption("随时向DeepSeek智能助手提问。")
        col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
        with col_btn2:
            st.markdown(
                '''
                <a href="https://chat.deepseek.com" target="_blank" style="text-decoration: none;">
                    <button style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white; border: none; padding: 0.75rem 2rem; border-radius: 50px;
                    font-weight: 600; width: 100%; cursor: pointer; font-size: 1rem;">
                    🌟 向DeepSeek智能助手提问
                    </button>
                </a>
                ''',
                unsafe_allow_html=True
            )
else:
    st.markdown("<p style='text-align:center; color:gray; margin-top:3rem'>👈 请输入气象参数并点击按钮开始预测</p>", unsafe_allow_html=True)