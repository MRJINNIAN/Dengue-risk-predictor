import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta
import time

st.set_page_config(page_title="智御疫潮·先知系统", page_icon="🦟", layout="centered")

# ---------- 全局 CSS（包含手机适配） ----------
st.markdown("""
<style>
    /* 基础样式 */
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

    /* ========== 手机适配 ========== */
    @media (max-width: 600px) {
        .main > div {
            padding-left: 0.5rem !important;
            padding-right: 0.5rem !important;
        }
        .big-title {
            font-size: 1.8rem !important;
            white-space: normal !important;
            word-break: keep-all;
        }
        .sub-header {
            font-size: 0.9rem !important;
        }
        .risk-card {
            padding: 1rem !important;
        }
        .risk-level {
            font-size: 1.6rem !important;
        }
        .stSlider, .stButton button {
            width: 100% !important;
        }
        .stHorizontal {
            flex-direction: column !important;
        }
        .stExpanderHeader {
            padding: 0.4rem 0.8rem !important;
            font-size: 0.9rem !important;
        }
        .stDownloadButton button {
            width: 100% !important;
        }
        .stLineChart, .stTable, .dataframe {
            overflow-x: auto !important;
        }
        .sidebar .sidebar-content {
            width: 80% !important;
        }
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="big-title">🦟 智御疫潮 · 登革先知</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">基于气象大数据的登革热风险预警系统</div>', unsafe_allow_html=True)

# ---------- 初始化历史记录 ----------
if "history" not in st.session_state:
    st.session_state.history = []

# ---------- 非线性得分函数 ----------
def temp_score(t: float) -> float:
    if t < 15:
        return 0.0
    elif 15 <= t < 24:
        return (t - 15) / 9 * 100
    elif 24 <= t <= 30:
        return 100.0
    elif 30 < t <= 35:
        return 100 - (t - 30) / 5 * 100
    else:
        return 0.0

def humidity_score(h: float) -> float:
    if h < 40 or h > 90:
        return 0.0
    elif 40 <= h < 60:
        return (h - 40) / 20 * 100
    elif 60 <= h <= 80:
        return 100.0
    else:
        return 100 - (h - 80) / 10 * 100

def rainfall_score(r: float) -> float:
    if r <= 0:
        return 0.0
    elif r < 5:
        return (r / 5) * 30
    elif 5 <= r < 20:
        return 30 + (r - 5) / 15 * 40
    elif 20 <= r <= 50:
        return 70 + (r - 20) / 30 * 30
    else:
        return 100.0

def calc_risk_index(temp: float, humi: float, rain: float) -> float:
    t_s = temp_score(temp)
    h_s = humidity_score(humi)
    r_s = rainfall_score(rain)
    interaction = (t_s * h_s) / 100.0
    total = t_s * 0.35 + h_s * 0.35 + r_s * 0.20 + interaction * 0.10
    return min(max(total, 0.0), 100.0)

# ---------- 从 secrets 读取敏感信息 ----------
try:
    QWEATHER_KEY = st.secrets["qweather"]["key"]
    API_HOST = st.secrets["qweather"]["host"]
    AMAP_KEY = st.secrets["amap"]["key"]
except KeyError:
    st.error("⚠️ 未找到 API 密钥配置，请在 Streamlit Cloud 的 Secrets 中设置 qweather.key, qweather.host 和 amap.key")
    st.stop()

def get_city_by_ip():
    try:
        url = f"https://restapi.amap.com/v3/ip?key={AMAP_KEY}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "1" and data.get("city"):
                return data["city"]
    except Exception as e:
        st.error(f"IP定位失败: {e}")
    return None

def get_haikou_weather():
    try:
        location_id = "101310208"  # 海口固定ID
        now_url = f"https://{API_HOST}/v7/weather/now?location={location_id}&key={QWEATHER_KEY}"
        now_resp = requests.get(now_url, timeout=5)
        if now_resp.status_code != 200 or now_resp.json().get("code") != "200":
            return None
        now_data = now_resp.json()["now"]
        temp = float(now_data["temp"])
        humi = float(now_data["humidity"])
        daily_url = f"https://{API_HOST}/v7/weather/3d?location={location_id}&key={QWEATHER_KEY}"
        daily_resp = requests.get(daily_url, timeout=5)
        rain = 0.0
        if daily_resp.status_code == 200:
            daily_data = daily_resp.json()
            if daily_data.get("code") == "200":
                rain = float(daily_data["daily"][0]["precip"])
        return temp, humi, rain
    except Exception as e:
        st.error(f"获取海口气象数据失败: {e}")
    return None

def get_default_weather():
    return 28.5, 78.0, 15.0

# ---------- 加载历史数据（7日趋势） ----------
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

# ---------- 初始化：自动定位并获取海口气象 ----------
if "temp_default" not in st.session_state:
    with st.spinner("正在定位并获取气象数据..."):
        city = get_city_by_ip()
        if city:
            st.info(f"📍 识别到您当前城市：{city}（系统以海口为示范城市，展示海口气象）")
        else:
            st.info("📍 无法自动定位，将展示海口气象数据")
        weather = get_haikou_weather()
        if weather:
            st.session_state.temp_default = weather[0]
            st.session_state.humi_default = weather[1]
            st.session_state.rain_default = weather[2]
            st.success("已获取海口实时天气及今日降雨预报")
        else:
            st.session_state.temp_default, st.session_state.humi_default, st.session_state.rain_default = get_default_weather()
            st.info("无法获取实时天气，已设为海口典型夏季数据（可手动调整）")

# ---------- 侧边栏：历史查询记录 ----------
with st.sidebar:
    st.markdown("### 📜 最近查询记录")
    if st.session_state.history:
        for rec in st.session_state.history[:10]:
            st.markdown(
                f"""
                **{rec['timestamp']}**  
                🌡️ {rec['temp']}°C · 💧 {rec['humi']}% · 🌧️ {rec['rain']}mm  
                🟡 风险指数: {rec['risk_score']} · {rec['level']}
                ---
                """
            )
    else:
        st.caption("暂无查询记录，点击「生成风险预测报告」后显示。")

# ---------- UI 输入部分 ----------
with st.container():
    st.subheader("📊 输入气象参数")
    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider("平均气温 (°C)", 15.0, 40.0,
                                value=float(st.session_state.temp_default),
                                step=0.1,
                                help="蚊媒最适活动温度 24–30℃")
        humidity = st.slider("平均湿度 (%)", 40.0, 100.0,
                             value=float(st.session_state.humi_default),
                             step=1.0,
                             help="蚊媒最适湿度 60–80%")
    with col2:
        rainfall = st.slider("日降雨量 (mm)", 0.0, 200.0,
                             value=float(st.session_state.rain_default),
                             step=1.0,
                             help=">20mm显著增加积水风险，>50mm达高风险")

    # 重新获取天气按钮 - 居中显示
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        if st.button("🔄 重新获取海口实时天气", use_container_width=True):
            with st.spinner("获取中..."):
                weather = get_haikou_weather()
                if weather:
                    st.session_state.temp_default = weather[0]
                    st.session_state.humi_default = weather[1]
                    st.session_state.rain_default = weather[2]
                    st.rerun()
                else:
                    st.error("获取失败，请稍后重试或手动调整")

# ---------- 生成报告按钮 ----------
if st.button("🚀 生成风险预测报告", use_container_width=True):
    with st.spinner('正在计算气象风险指数...'):
        time.sleep(0.5)
        risk_score = calc_risk_index(temperature, humidity, rainfall)

        # 风险分级与建议
        if risk_score > 60:
            level = "高风险"
            color = "#d32f2f"
            advice = f"⚠️ 气象风险指数 {risk_score:.1f}（＞60），蚊媒增殖条件极佳，需立即启动应急响应。"
            detailed_advice = """
            **防控措施：**
            - **家庭**：清除积水容器（花盆托盘、空调接水盘）；投放灭蚊幼剂；安装纱窗。
            - **社区**：组织翻盆倒罐；检查雨水井、排水沟，投放灭蚊幼剂；启动应急消杀。
            - **个人**：着浅色长袖衣裤，使用含DEET驱蚊剂；避免晨昏外出；发热、皮疹、关节痛及时就诊。
            - **疾控**：启动应急监测，加强病例搜索与健康宣教。
            """
        elif risk_score >= 30:
            level = "中风险"
            color = "#ed6c02"
            advice = f"💡 气象风险指数 {risk_score:.1f}（30-60），气象条件利于蚊媒活动，建议加强监测与清理。"
            detailed_advice = """
            **防控措施：**
            - **家庭**：每周清理积水；水生植物换水；倒置闲置容器。
            - **社区**：加强公共区域巡查，清理垃圾与积水点；发布防蚊提示。
            - **个人**：户外使用驱蚊剂；使用蚊帐；了解登革热症状。
            """
        else:
            level = "低风险"
            color = "#388e3c"
            advice = f"✅ 气象风险指数 {risk_score:.1f}（＜30），气象条件不利于蚊媒大规模繁殖，保持常规监测。"
            detailed_advice = """
            **防控措施：**
            - **家庭**：保持环境整洁，避免积水堆积。
            - **社区**：常规清洁即可。
            - **个人**：基本防护，无需特殊措施。
            """

        # 保存历史记录
        record = {
            "timestamp": datetime.now().strftime("%m-%d %H:%M"),
            "temp": round(temperature, 1),
            "humi": round(humidity, 1),
            "rain": round(rainfall, 1),
            "risk_score": round(risk_score, 1),
            "level": level
        }
        st.session_state.history.insert(0, record)
        if len(st.session_state.history) > 10:
            st.session_state.history.pop()

        # 显示风险卡片
        st.markdown(f"""
        <div class="risk-card">
            <div style="font-size:1rem; color:#666">当前气象风险等级</div>
            <div class="risk-level" style="color:{color}">{level}</div>
            <div style="margin-top:1rem">{advice}</div>
            <div class="sub-metric">风险指数 = 温度得分×0.35 + 湿度得分×0.35 + 降雨得分×0.20 + (温湿得分乘积/100)×0.10<br>温度24-30℃、湿度60-80%、日降雨≥50mm得满分。</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown(detailed_advice)

        # 未来7天趋势（折叠面板）
        with st.expander("📈 未来7天海口历史同期气候背景风险（点击展开）"):
            baseline_df = load_climate_risk_baseline()
            if not baseline_df.empty:
                today = datetime.now()
                trend_dates = []
                trend_risks = []
                for i in range(1, 8):
                    future_date = today + timedelta(days=i)
                    mmdd = future_date.strftime('%m-%d')
                    row = baseline_df[baseline_df['mmdd'] == mmdd]
                    risk_hist = row.iloc[0]['risk'] if not row.empty else baseline_df['risk'].mean()
                    trend_risks.append(risk_hist)
                    trend_dates.append(future_date.strftime('%m-%d'))
                chart_df = pd.DataFrame({"历史同期平均风险指数": trend_risks}, index=trend_dates)
                st.line_chart(chart_df)
                st.caption("注：基于过去5年同一天风险得分均值，反映季节趋势（以海口为参考）。")
            else:
                st.warning("历史气象数据未加载，无法展示趋势。")

        # 科普模块（折叠面板）
        with st.expander("📖 登革热核心知识"):
            st.markdown("""
            - **病原与传播**：登革病毒（DENV，1-4型），经伊蚊（埃及伊蚊、白纹伊蚊）叮咬传播，无人传人。
            - **典型临床表现**：突发高热（39-40℃）、三红（面、颈、胸部潮红）、三痛（头痛、眼眶痛、肌肉关节痛）、皮疹。
            - **潜伏期与就医**：3-14天（通常5-8天）。出现上述症状且有蚊虫叮咬或疫区暴露史者，应**立即就医**，避免使用阿司匹林/布洛芬（出血风险）。
            - **家庭防蚊**：①清积水（每周一次）；②水生植物换水；③安装纱窗、使用蚊帐；④使用合格驱蚊产品。
            - **常见误区**：抗生素无效；二次感染可能更严重（抗体依赖性增强）；海南全年需防蚊。
            """)

        # 导出报告 HTML - 居中显示下载按钮
        st.markdown("---")
        advice_html = detailed_advice.replace('\n', '<br>')
        report_html = f"""
        <html>
        <head><meta charset="UTF-8"><title>登革热风险报告</title></head>
        <body style="font-family: 'Inter', sans-serif; max-width: 800px; margin: 0 auto; padding: 20px;">
        <h1 style="color: #1e56a0;">🦟 智御疫潮 · 登革热风险报告</h1>
        <p><strong>生成时间：</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        <hr>
        <h2>📊 气象参数</h2>
        <ul>
            <li>平均气温：{temperature} °C</li>
            <li>平均湿度：{humidity} %</li>
            <li>日降雨量：{rainfall} mm</li>
        </ul>
        <h2>⚠️ 风险评估</h2>
        <p style="font-size: 1.2rem; font-weight: bold; color: {color};">{level}</p>
        <p>{advice}</p>
        <h2>📋 防控措施</h2>
        {advice_html}
        <hr>
        <p style="color: gray;">本报告由智御疫潮·登革先知系统生成，仅供参考。如有不适请及时就医。</p>
        </body>
        </html>
        """
        col_download = st.columns([1, 2, 1])[1]
        with col_download:
            st.download_button(
                label="📥 下载报告 (HTML)",
                data=report_html.encode("utf-8"),
                file_name=f"dengue_risk_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                mime="text/html",
                use_container_width=True
            )
        st.caption("点击下载 HTML 报告文件，保存后可打开或打印")

        st.markdown("---")
        st.markdown("#### 💬 需要更专业的建议？")
        st.caption("可向DeepSeek智能助手进一步咨询。")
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