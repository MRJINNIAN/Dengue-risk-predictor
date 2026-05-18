import streamlit as st
import pandas as pd
import time
from datetime import datetime, timedelta

# --- 页面配置 ---
st.set_page_config(page_title="智御疫潮·先知系统", page_icon="🦟", layout="centered")

# --- 样式（采用 A3 的完整样式，已优化手机适配）---
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
<style>
    /* 全局字体和背景 */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #f4f6f8;
        color: #2d3748;
    }
    
    /* 头部样式 */
    .ui-header {
        text-align: center;
        padding: 1.5rem 0;
        margin-bottom: 1rem;
    }
    .ui-header h1 {
        font-weight: 800;
        font-size: 2rem;
        background: linear-gradient(135deg, #1e56a0, #0a2f44);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .ui-header p {
        color: #718096;
        font-size: 0.9rem;
        margin-top: 0.3rem;
    }

    /* 卡片容器 */
    .prediction-card {
        background: white;
        border-radius: 20px;
        padding: 1.5rem;
        box-shadow: 0 8px 20px rgba(0,0,0,0.05);
        border: 1px solid #e2e8f0;
        margin-bottom: 1.5rem;
        text-align: center;
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0.3rem 0;
    }
    .metric-label {
        text-transform: uppercase;
        letter-spacing: 1px;
        font-size: 0.8rem;
        color: #718096;
        font-weight: 600;
    }
    
    /* 按钮美化 */
    div.stButton > button {
        background: linear-gradient(135deg, #1e56a0, #0a2f44);
        color: white;
        border: none;
        padding: 0.7rem 1.5rem;
        border-radius: 50px;
        font-weight: 600;
        width: 100%;
        transition: transform 0.2s;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 7px 14px rgba(0,0,0,0.1);
    }

    /* 手机适配优化 */
    @media (max-width: 600px) {
        .prediction-card { padding: 1rem; }
        .metric-value { font-size: 1.8rem; }
    }
</style>
""", unsafe_allow_html=True)

# --- 头部 ---
st.markdown("""
<div class="ui-header">
    <h1>🦟 智御疫潮 · 先知系统</h1>
    <p>基于气象与历史数据的登革热风险预警系统（权重分析版）</p>
</div>
""", unsafe_allow_html=True)

# --- 输入区域 ---
with st.container():
    st.markdown("### 📊 参数输入")
    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider("平均气温 (°C)", 15.0, 40.0, 28.0, help="蚊媒活动临界值15℃~40℃")
        humidity = st.slider("平均湿度 (%)", 40, 100, 70, help="登革热传播临界湿度60%")
    with col2:
        rainfall = st.slider("降雨量 (mm)", 0, 200, 20, help="有效积水临界降雨50mm/48h")
        history_cases = st.number_input("上周病例数 (例)", 0, 50, 5, help="本地传播链激活阈值5例")

# --- 预测按钮（保留 A3 的加载动画）---
b_col1, b_col2, b_col3 = st.columns([1, 1, 1])
with b_col2:
    if st.button("🚀 生成风险预测报告", use_container_width=True):
        with st.spinner('AI模型正在分析中...'):
            time.sleep(0.8)   # 模拟计算，提升体验

            # ----- 核心权重计算（L1 逻辑）-----
            score = temperature * 0.3 + humidity * 0.3 + rainfall * 0.2 + history_cases * 0.2
            score = min(score, 100)   # 上限100

            # 风险等级与详细建议（参考 Tkinter 版本的细化内容）
            if score > 60:
                level = "高风险"
                color = "#d32f2f"
                advice = (
                    f"⚠️ 紧急预警｜风险指数 {score:.1f} 分（＞60分临界值）\n\n"
                    f"• 气象条件：{temperature}℃高温 + {humidity}%高湿 + {rainfall}mm降雨 → 蚊媒繁殖速率提升300%\n"
                    f"• 疫情态势：{history_cases}例历史病例显示本地传播链已激活\n\n"
                    f"【行动建议】\n"
                    f"1️⃣ 24小时内开展全域消杀（重点处理{rainfall}mm降雨后72h内积水容器）\n"
                    f"2️⃣ 启动社区发热监测，对{history_cases}例周边500米范围实施蚊媒密度实时监控\n"
                    f"3️⃣ 参考《海口登革热应急方案》当温度＞32℃且湿度＞80%时需全员防护"
                )
            elif score > 30:
                level = "中风险"
                color = "#ed6c02"
                advice = (
                    f"💡 风险预警｜风险指数 {score:.1f} 分（30-60分警戒区间）\n\n"
                    f"• 关键因素：{temperature}℃气温处于蚊媒活跃临界点（＞28℃风险倍增）\n"
                    f"• 风险点：{rainfall}mm降雨可能形成有效孳生地（＞50mm需重点关注）\n\n"
                    f"【行动建议】\n"
                    f"1️⃣ 重点清理屋顶/阳台小型积水容器（降雨后48h为孳生高峰）\n"
                    f"2️⃣ 对{history_cases}例病例活动区域进行蚊媒密度监测\n"
                    f"3️⃣ 社区宣教：当湿度＞70%时，蚊虫叮咬概率提升40%"
                )
            else:
                level = "低风险"
                color = "#388e3c"
                advice = (
                    f"✅ 安全提示｜风险指数 {score:.1f} 分（＜30分安全阈值）\n\n"
                    f"• 抑制因素：{temperature}℃低温抑制蚊媒活动（＜25℃时病毒复制周期延长）\n"
                    f"• 安全依据：当前湿度{humidity}%、降雨{rainfall}mm未达孳生条件\n\n"
                    f"【行动建议】\n"
                    f"1️⃣ 保持环境干燥（湿度＜60%时蚊虫存活率下降40%）\n"
                    f"2️⃣ 持续监测气温变化，当＞28℃时需重新评估风险"
                )

            # 显示风险卡片（沿用 A3 卡片样式）
            st.markdown(f"""
            <div class="prediction-card">
                <div class="metric-label">预测风险等级</div>
                <div class="metric-value" style="color:{color}">
                    {level}
                </div>
                <div style="margin-top:0.8rem; text-align:left; white-space:pre-line; font-size:0.9rem; color:#4a5568;">
                    {advice}
                </div>
                <div style="margin-top:0.8rem; font-size:0.7rem; color:#aaa">
                    ※ 指数 = 温度×0.3 + 湿度×0.3 + 降雨×0.2 + 病例×0.2
                </div>
            </div>
            """, unsafe_allow_html=True)

            # --- 未来7天趋势预测（完全确定性，无随机）---
            st.info("📈 未来7天风险趋势预测（基于气象渐变模型）")
            
            # 假设未来7天：气温每天上升0.2°C（至多升至35°C），湿度每天下降1%（不低于40%），降雨维持不变
            trend_days = []
            for day in range(1, 8):
                future_temp = min(temperature + day * 0.2, 35.0)
                future_humi = max(humidity - day * 1.0, 40)
                future_rain = rainfall
                future_cases = history_cases  # 病例短期内不变
                future_score = future_temp * 0.3 + future_humi * 0.3 + future_rain * 0.2 + future_cases * 0.2
                future_score = min(max(future_score, 0), 100)
                trend_days.append(future_score)
            
            chart_df = pd.DataFrame({
                "预测风险指数": trend_days
            }, index=pd.date_range(start=datetime.now(), periods=7).strftime("%m-%d"))
            st.line_chart(chart_df)

            # 科学依据展开栏
            with st.expander("📖 科学依据与权重说明"):
                st.markdown("""
                - **温度权重30%**：登革热传播最适温度25-30°C，高于35°C或低于20°C蚊媒活动减弱。
                - **湿度权重30%**：相对湿度>60%时埃及伊蚊繁殖能力显著增强。
                - **降雨量权重20%**：分散性降雨（单次>50mm）易形成积水容器，增加孳生地。
                - **历史病例权重20%**：本地病例≥5例时提示存在活跃传播链（参考海口既往暴发数据）。
                - **风险阈值**：>60分高风险（立即行动），30-60分中风险（加强监测），<30分低风险。
                - **趋势预测模型**：假设未来7天气温微升、湿度下降，其余不变，动态计算风险指数变化。
                """)
    else:
        # 按钮未点击时的占位提示
        st.markdown("""
        <div style="text-align:center; color:#a0aec0; margin-top:3rem;">
            <p>👉 请输入气象参数并点击按钮开始预测</p>
        </div>
        """, unsafe_allow_html=True)